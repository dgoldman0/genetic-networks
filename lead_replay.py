"""Keep focal screen rows and bind historical extracts to their complete public sources."""
from hashlib import sha256
from pathlib import Path

from schema_v1 import decode, require

POLICY = "compact-v1"
PINS = Path(__file__).with_name("lead_extracts.tsv")
LEADS = ("main_leads.tsv", "tv_only_leads.tsv")
CONTROLS = ("main_windows.tsv", "tv_only_windows.tsv", "aadr_family_edges.tsv",
            "relationships.tsv", "distant_leads.tsv")
MAX_NONQUALIFYING_LEAD_ROWS = 50


def _score(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def qualifies(row):
    return (any(row.get(field) == "1" for field in ("trigger", "joint", "reproducible"))
            or row.get("original") == "quarantine"
            or (row.get("geo") == "cross_site" and _score(row.get("z")) >= 4
                and _score(row.get("z_tv")) >= 2.5))


def pair(row):
    return tuple(sorted((row["a"], row["b"])))


def control_pairs(base, files, table):
    pairs = set()
    for filename in CONTROLS:
        path = base + filename
        if path not in files:
            continue
        controls = table(files[path])
        pairs.update(map(pair, controls))
        if filename == "aadr_family_edges.tsv" and base + "people.tsv" in files:
            reps = {r["genetic_id"]: r["primary_rep"] for r in table(files[base + "people.tsv"])
                    if "primary_rep" in r}
            pairs.update(tuple(sorted((reps.get(a, a), reps.get(b, b)))) for a, b in map(pair, controls))
    return pairs


def extracts(base, files, table):
    """Preserve each retained source row verbatim with its original one-based line number."""
    rows = {base + k: table(files[base + k]) for k in LEADS if base + k in files}
    people = table(files[base + "people.tsv"])
    focal = {r["genetic_id"] for r in people if r.get("group") == "focal"}

    def eligible(r):
        # Early panels use study master IDs. The two-screen protocol uses assay IDs.
        return "scope" not in r or (r["scope"] != "cross_panel" and r["a"] in focal and r["b"] in focal)

    wanted = control_pairs(base, files, table)
    wanted.update(pair(r) for screen in rows.values() for r in screen if eligible(r) and qualifies(r))
    for path, screen in rows.items():
        header, *lines = files[path].splitlines()
        require(len(screen) == len(lines) and b"source_line" not in header.split(b"\t"),
                f"Expected one source record per line in {path}")
        kept = [header + b"\tsource_line"]
        for n, (raw, row) in enumerate(zip(lines, screen), 2):
            if eligible(row) and pair(row) in wanted:
                kept.append(raw + b"\t" + str(n).encode())
        yield path, b"\n".join(kept) + b"\n"


def pins(table):
    rows = table(PINS.read_bytes())
    result = {(r["file"], r["source_sha256"]): r["extract_sha256"] for r in rows}
    require(len(rows) == len(result), "Duplicate lead extract registration")
    return result


def compact(specs, files, table):
    """Transform only exact reviewed historical sources. New exports arrive compact."""
    registered = pins(table)
    by_path = {r["file"]: r for r in specs}
    targets = {p for p, r in by_path.items() if (p, r["sha256"]) in registered}
    for base in sorted({p.rsplit("/", 1)[0] + "/" for p in targets}):
        for path, data in extracts(base, files, table):
            if path in targets:
                r = by_path[path]
                digest = sha256(data).hexdigest()
                require(registered[path, r["sha256"]] == digest, f"Changed lead selection {path}")
                r.update(source_sha256=r["sha256"], sha256=digest, bytes=len(data))
                files[path] = data


def measurement_hash(row, registered):
    """Return the original measurement digest only for a reviewed transformation."""
    original = row.get("source_sha256")
    if not original:
        return row["sha256"]
    path = row["file"]
    require(row.get("context_policy") == POLICY and registered.get((path, original)) == row["sha256"],
            f"Unverified lead extract {path}")
    return original


def check_sources(specs, files, table):
    """Offline verification checks both hashes, including panels with no accepted windows."""
    registered = pins(table)
    metadata = {r["file"]: r for r in specs}
    for path, row in metadata.items():
        filename = Path(path).name
        if filename not in LEADS:
            require(not row.get("source_sha256"), f"Unexpected source digest {path}")
            continue
        name = row["name"]
        owner = metadata.get(name + ".jsonl")
        extracted = b"source_line" in files[path].split(b"\n", 1)[0].split(b"\t")
        require(extracted == bool(row.get("source_sha256")), f"Missing or unexpected extract provenance {path}")
        require((path, row["sha256"]) not in registered, f"Unfiltered legacy screen {path}")
        original = measurement_hash(row, registered)
        require(owner and owner["role"] == "main" and owner["name"] == name
                and row["role"] == "context"
                and path == f"context/{name}/{filename}"
                and row["repository"] == owner["repository"]
                and row["revision"] == owner["revision"]
                and row["path"] == str(Path(owner["path"]).with_name(filename)),
                f"Unverified lead source {path}")
        if extracted:
            require(owner["repository"] == "adna-cross-site-kinship", f"Unverified lead extract {path}")
        if filename == "main_leads.tsv":
            header = decode(files[owner["file"]].split(b"\n", 1)[0])
            require(header["measurements"] == original, f"Unbound measurements {path}")


def check_name(row):
    source, target = (Path(row[k]).name for k in ("path", "file"))
    require("seam_leads.tsv" not in (source, target),
            f"Raw screening exhaust seam_leads.tsv stays in the study repository ({row['name']})")
    if source in LEADS or target in LEADS:
        require(source == target, f"Renamed screening table {row['file']}")


def check_hygiene(specs, files, table):
    """Reject seam dumps and unfiltered lead tables even on previously registered panels."""
    for r in specs:
        if r["role"] != "context":
            continue
        path = r["file"]
        filename = Path(path).name
        check_name(r)
        if filename not in LEADS:
            continue
        rows = table(files[path])
        cross = sum(row.get("scope") == "cross_panel" and row.get("trigger") != "1"
                    and row.get("reproducible") != "1" for row in rows)
        require(not cross, f"Unfiltered cross_panel exhaust ({cross} rows) in {path}")
        base = path.removesuffix(filename)
        allowed = control_pairs(base, files, table)
        for sibling in LEADS:
            if sibling != filename and base + sibling in files:
                allowed.update(pair(row) for row in table(files[base + sibling]) if qualifies(row))
        excess = sum(not qualifies(row) and pair(row) not in allowed for row in rows)
        require(excess <= MAX_NONQUALIFYING_LEAD_ROWS,
                f"Unfiltered screening exhaust ({excess} non-qualifying rows) in {path}")
