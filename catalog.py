"""Build a portable, read-only union from committed genetic-network panels."""
import argparse
from collections import Counter, defaultdict
import csv
import fcntl
from hashlib import sha256
import io
import os
from pathlib import Path
import subprocess
import tempfile
import uuid

import extensions
import family_review
import pair_reviews
import jewish_review
import regional_intervals
import regional_lineages as lineages
import combined_lineages as combined
import supplemental_lineages as supplemental
from schema_v1 import Panel, Span, decode, encode, label, number, require
from regional_sources import (AEGEAN_BA, ALL_REGIONS, ALL_REGIONAL_ROLES, AMERICAS, ANATOLIA, BALKANS, CARPATHIAN, EUROPE_STEPPE_PREHISTORIC, GLOBAL_EXPANSION, IBERIA, IRON_AGE_NW, ITALY, KAZAKH_ELITE_NOMADS, MAGHREB_CANARIES, MEDIEVAL_MED, MEDIEVAL_NW, NUBIA_KULUBNARTI, OCEANIA_ISEA, PUNIC_GREEK, REGIONS, REGIONAL_ROLES, SARMATIAN_WIELBARK, SILK_ROAD, SLAVIC_PERIOD,
                              STEPPE, STEPPE_ALTAI, STUDY66_TRACK_B, STUDY71_WEST_EURASIAN_ROOTS, SWAHILI_COAST, VIKING_SCANDINAVIA, active_regions, regional_rosters, check_family, check_intervals)

HERE = Path(__file__).resolve().parent
SCHEMA_DIGEST = "7e65fb357155cbf81542014e707918566a1d093a482b2cab79a3f7395f0a9c4b"


def digest(data):
    return sha256(data).hexdigest()


def table(data):
    return list(csv.DictReader(io.StringIO(data.decode()), delimiter="\t", strict=True))


def tsv(rows):
    f = io.StringIO()
    w = csv.DictWriter(f, list(rows[0]), delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return f.getvalue().encode()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], timeout=30)


PACIFIC_ROLES = "context/pacific/pedigrees.jsonl"
JEWISH_ROLES = "context/jewish/pedigrees.jsonl"
EXPLORATORY_ROLES = "context/jewish/exploratory.jsonl"
LEVANT_MODERN_ROLES = "context/levant_modern/pedigrees.jsonl"
MERGED_ROLES = "context/merged/pedigrees.jsonl"
DATE_OVERRIDES = "context/merged/date_overrides.tsv"
STUDY66_DATE_OVERRIDES = "context/study66_directed_pedigrees/birth_date_overrides.tsv"
HISTORICAL_PROFILES = "context/merged/historical_profiles.tsv"


def person_networks(person):
    return person["source_networks"] if "source_networks" in person else person["networks"]


def rebind(data, source, merged, network="pacific", roster=None, deferred=None):
    """Carry reviewed historical context to identical profiles in this particular union."""
    require(network in {"pacific", "jewish"} or network in ALL_REGIONS, "Unknown family context")
    regional = network in ALL_REGIONS
    require(regional == (roster is not None), "Missing reviewed roster")
    deferred = {} if deferred is None else deferred
    def eligible(who):
        # Only the reviewed regional source can supply evidence for a shared profile.
        # The Jewish file stays restricted to its own unshared profiles.
        nets = person_networks(merged.people[who])
        return (who in source.people and who not in source.reserved and who not in merged.reserved
                and (nets == [network] or
                     (regional and nets == sorted(["jewish", network])
                      and who in roster))
                and merged.people[who]["assay"] == source.people[who]["assay"])

    lines, births, arms, used_deferred = [], set(), set(), set()
    for line in data.decode().splitlines():
        row = decode(line)
        require(row["release"] == source.digest, "Outdated pedigree evidence")
        require(isinstance(row["source"],str) and row["source"].strip(), "Missing pedigree reference")
        if row["kind"] == "birth":
            who = row["person"]
            require(set(row) == {"person","source","release","kind","early","late","sex"} and
                    type(row["early"]) is int and type(row["late"]) is int and
                    row["early"] <= row["late"] and row["sex"] in {"?","M","F"}, "Birth range")
            require(who not in births and eligible(who), "Review pedigree identity")
            if regional:
                p = roster[who]
                sex = lineages.SEX_MAP.get(p["sex"], p["sex"])
                require((row["early"],row["late"],row["sex"]) ==
                        (int(p["early"])-100, int(p["late"]), sex), "Regional birth record")
            births.add(who)
        else:
            require(row["kind"] == "arm" and row["evidence"] in
                    {"recorded","hold","parent_child","lead","screen_segment"}, "Unknown pedigree evidence")
            require(set(row) == {"kind","release","source","a","b","evidence","copy","markers",
                                  "parent","detection"} and row["copy"] == "unknown"
                    and row["detection"] is None, "Review changed observation fields")
            n = row["markers"]
            require((type(n) is int and n >= 0) or (network == "jewish" and n is None),
                    "Invalid marker count")
            pair = tuple(sorted((row["a"], row["b"])))
            if network == "jewish" and pair in deferred:
                reg = deferred[pair]
                require(pair not in arms and row["evidence"] == "recorded" and row["parent"] == "unknown"
                        and all(w in source.people and person_networks(merged.people[w]) == sorted(["jewish", reg])
                                and merged.people[w]["assay"] == source.people[w]["assay"] for w in pair),
                        "Invalid deferred shared pedigree comparison")
                arms.add(pair)
                used_deferred.add(pair)
                continue
            require(pair[0] != pair[1] and pair not in arms and all(map(eligible, pair)),
                    "Invalid pedigree comparison")
            require(row["parent"] == "unknown" or (row["evidence"] == "parent_child"
                    and row["parent"] in pair), "Invalid parental direction")
            arms.add(pair)
        lines.append(encode(dict(row,release=merged.digest,source=network+"/"+row["source"]))+"\n")
    if network == "jewish":
        unshared = {w for w in source.people if eligible(w)}
        require(births in (source.roots, unshared) and arms and used_deferred == deferred.keys(),
                "Incomplete family context")
    else:
        require(births == source.people.keys() and arms and used_deferred == deferred.keys(),
                "Incomplete family context")
    return "".join(lines).encode()


def jewish_context(files, source, alternative, merged, approved, pac, med, deferred=None):
    """Check both release bindings and the evidence carried by each contact."""
    rows = table(files["context/jewish/people.tsv"])
    people = {r["id"]: r for r in rows}
    masters = {r["master_id"]: r["id"] for r in rows}
    require(len(masters) == len(people) == len(rows) and people.keys() == source.people.keys()
            and source.people == alternative.people, "Jewish roster")
    require(not masters.keys() & {r["master_id"] for r in pac.values()}, "Duplicate Pacific master ID")
    for who, r in people.items():
        profile = source.people[who]
        require(r["master_id"] not in {"", "..", "NA"} and r["build"] == source.build and
                r["root"] == str(int(profile["root"])) and all(r[k] == profile[k]
                for k in ("site","assay","mean_ce","date","review")), "Jewish profile changed")
        if who in med:
            require(all(r[k] == approved[who][k] for k in ("master_id","skeletal_code")),
                    "Review shared Jewish identity")
    for who, r in med.items():
        require(masters.get(r["master_id"],who) == who, "Review Mediterranean master ID")

    main = [decode(line) for line in files[JEWISH_ROLES].decode().splitlines()]
    alt = [decode(line) for line in files[EXPLORATORY_ROLES].decode().splitlines()]
    require(alt == [dict(r, release=alternative.digest) for r in main],
            "Exploratory evidence differs from primary context")
    result = rebind(files[JEWISH_ROLES], source, merged, "jewish", deferred=deferred)
    counts = [Counter(tuple(sorted((l.a,l.b))) for l in panel.links)
              for panel in (source, alternative)]
    arms = {}
    for r in main:
        if r["kind"] == "birth":
            require(r["sex"] == people[r["person"]]["sex"], "Recorded sex changed")
        else:
            arms[tuple(sorted((r["a"], r["b"])))] = r
    seen = set()
    for r in table(files["context/jewish/relationships.tsv"]):
        p = r["a"], r["b"]
        require(p[0] < p[1] and p not in seen and set(p) <= people.keys(),
                "Invalid relationship row")
        seen.add(p)
        require([int(r[k]) for k in ("main_segments","exploratory_segments")] ==
                [c[p] for c in counts], "Segment counts changed")
        if r["evidence"] in {"measured_only","time_review"}:
            require(p not in arms, "Unreviewed family contact")
            continue
        arm = arms.pop(p, None)
        markers = None if r["markers"] == "NA" else int(r["markers"])
        require(arm and markers == arm["markers"] and all(r[k] == arm[k]
                for k in ("evidence","parent","source")), "Jewish comparison changed")
    require(not arms and all(c.keys() <= seen for c in counts), "Missing relationship record")
    for panel in (source, alternative):
        proposals = {(p.origin, p.target, *p.span.values()) for p in panel.candidates.values()}
        for r in table(files["context/jewish/reviews.tsv"]):
            key = (r["a"], r["b"], int(r["chrom"]), int(r["start_bp"]), int(r["end_bp"]),
                   r["start_cm"], r["end_cm"])
            require(r["proposal"] in {"pending","retired"} and
                    (key in proposals) == (r["proposal"] == "pending"), "Review proposal status")
    return result


def levant_modern_context(files, alt, merged):
    """Validate the standalone Study 52 modern-entry alternative panel and its pedigree file."""
    require(alt.build == "GRCh37" and alt.minimum == 4, "Incompatible Levant modern build or overlap")
    require(alt.people.keys() <= merged.people.keys(), "Unknown Levant modern historical person")
    require(alt.modern.isdisjoint(merged.modern), "Levant modern participant collision")
    for who, lp in alt.people.items():
        mp = merged.people[who]
        require(lp["master_id"] == mp["master_id"] and lp["assay"] == mp["assay"]
                and lp["mean_ce"] == mp["mean_ce"] and not lp["reserved"],
                "Review Levant modern identity " + who)
    births, arms = set(), set()
    for line in files[LEVANT_MODERN_ROLES].decode().splitlines():
        row = decode(line)
        require(row["release"] == alt.digest, "Outdated Levant modern pedigree evidence")
        require(isinstance(row["source"], str) and row["source"].strip(), "Missing Levant modern pedigree reference")
        if row["kind"] == "birth":
            who = row["person"]
            require(set(row) == {"person", "source", "release", "kind", "early", "late", "sex"}
                    and type(row["early"]) is int and type(row["late"]) is int
                    and row["early"] <= row["late"] and row["sex"] in {"?", "M", "F"}
                    and who in alt.people and who not in births, "Invalid Levant modern birth record")
            births.add(who)
        else:
            require(row["kind"] == "arm" and row["evidence"] in
                    {"recorded", "hold", "parent_child", "lead", "screen_segment"}, "Unknown Levant modern arm")
            require(set(row) == {"kind", "release", "source", "a", "b", "evidence", "copy", "markers",
                                 "parent", "detection"} and row["copy"] == "unknown"
                    and row["detection"] is None and type(row["markers"]) is int and row["markers"] >= 0,
                    "Review Levant modern arm fields")
            pair = tuple(sorted((row["a"], row["b"])))
            require(pair[0] != pair[1] and pair not in arms and set(pair) <= alt.people.keys(),
                    "Invalid Levant modern arm pair")
            require(row["parent"] == "unknown" or (row["evidence"] == "parent_child" and row["parent"] in pair),
                    "Invalid Levant modern parental direction")
            arms.add(pair)
    require(births == alt.people.keys() and arms, "Incomplete Levant modern pedigree context")


# Pre-cleanup panels that already carried raw seam_leads.tsv or unfiltered lead tables in sources.tsv.
# New panels must omit seam_leads.tsv and filter main_leads.tsv / tv_only_leads.tsv to replay-relevant rows.
LEGACY_SEAM_LEADS_PANELS = frozenset({
    *GLOBAL_EXPANSION, *STUDY66_TRACK_B, *STUDY71_WEST_EURASIAN_ROOTS,
})
LEGACY_UNFILTERED_LEADS_PANELS = frozenset({
    *GLOBAL_EXPANSION, *STUDY66_TRACK_B, *STUDY71_WEST_EURASIAN_ROOTS,
    *EUROPE_STEPPE_PREHISTORIC, *VIKING_SCANDINAVIA, *SLAVIC_PERIOD,
    *SWAHILI_COAST, *SARMATIAN_WIELBARK, *KAZAKH_ELITE_NOMADS,
    *AMERICAS, *OCEANIA_ISEA, *STEPPE_ALTAI, *NUBIA_KULUBNARTI,
    *MAGHREB_CANARIES, *MEDIEVAL_NW, *MEDIEVAL_MED, *IRON_AGE_NW,
    *AEGEAN_BA, *CARPATHIAN, *PUNIC_GREEK, *ANATOLIA, *BALKANS,
    *ITALY, *IBERIA, *STEPPE, "xinjiang",
})
MAX_NONQUALIFYING_LEAD_ROWS = 50


def _float_or_zero(value):
    if not value or value in ("NA", "-"):
        return 0.0
    try:
        return float(value)
    except ValueError:
        return 0.0


def _lead_qualifies(row):
    return (
        row.get("trigger") == "1"
        or row.get("joint") == "1"
        or row.get("reproducible") == "1"
        or row.get("original") == "quarantine"
        or (
            row.get("geo") == "cross_site"
            and _float_or_zero(row.get("z")) >= 4.0
            and _float_or_zero(row.get("z_tv")) >= 2.5
        )
    )


def _pair_key(row):
    a, b = row.get("a", ""), row.get("b", "")
    return (a, b) if a <= b else (b, a)


def check_context_hygiene(specs, files):
    """Reject raw screening exhaust (seam_leads.tsv or bulk non-qualifying lead rows) on newly registered panels."""
    for r in specs:
        if r["role"] != "context":
            continue
        dest = Path(r["file"])
        name = r["name"]
        if dest.name == "seam_leads.tsv":
            require(name in LEGACY_SEAM_LEADS_PANELS,
                    f"Raw screening exhaust seam_leads.tsv stays in the study repository ({name})")
        if dest.name in ("main_leads.tsv", "tv_only_leads.tsv") and name not in LEGACY_UNFILTERED_LEADS_PANELS:
            rows = table(files[r["file"]])
            cross_non_trig = sum(
                1 for row in rows
                if row.get("scope") == "cross_panel" and row.get("trigger") != "1" and row.get("reproducible") != "1"
            )
            require(cross_non_trig == 0,
                    f"Unfiltered cross_panel exhaust ({cross_non_trig} rows) in {r['file']}; filter before registering")
            parent_dir = dest.parent
            allowed_pairs = set()
            for companion in ("main_windows.tsv", "tv_only_windows.tsv", "aadr_family_edges.tsv", "distant_leads.tsv"):
                cpath = str(parent_dir / companion)
                if cpath in files:
                    allowed_pairs.update(_pair_key(crow) for crow in table(files[cpath]))
            sibling = "tv_only_leads.tsv" if dest.name == "main_leads.tsv" else "main_leads.tsv"
            spath = str(parent_dir / sibling)
            if spath in files:
                allowed_pairs.update(_pair_key(srow) for srow in table(files[spath]) if _lead_qualifies(srow))
            non_qual = sum(
                1 for row in rows
                if not _lead_qualifies(row) and _pair_key(row) not in allowed_pairs
            )
            require(non_qual <= MAX_NONQUALIFYING_LEAD_ROWS,
                    f"Unfiltered screening exhaust ({non_qual} non-qualifying rows) in {r['file']}; filter before registering")


def specifications():
    specs = table((HERE / "sources.tsv").read_bytes())
    require(len({r["file"] for r in specs}) == len(specs), "duplicate destination")
    require(regional_intervals.INPUTS <= {r["file"] for r in specs}, "Missing regional interval sources")
    for r in specs:
        require(r["role"] in {"main", "evidence", "alternative", "archive", "replay", "context"}, r)
        require(Path(r["repository"]).name == r["repository"], r)
        for k in ("path", "file"):
            p = Path(r[k])
            require(not p.is_absolute() and ".." not in p.parts and "work" not in p.parts, r)
            is_table = r["role"] == "context" and r["file"] not in {
                PACIFIC_ROLES, JEWISH_ROLES, EXPLORATORY_ROLES, LEVANT_MODERN_ROLES, *ALL_REGIONAL_ROLES.values()}
            require(p.suffix == (".tsv" if is_table else ".jsonl"), r)
        if r["role"] == "context" and Path(r["file"]).name == "seam_leads.tsv":
            require(r["name"] in LEGACY_SEAM_LEADS_PANELS,
                    f"Raw screening exhaust seam_leads.tsv stays in the study repository ({r['name']})")
    return specs


def collect(parent, *, pair_policy=pair_reviews.POLICY):
    specs = specifications()
    pins = {}
    # Keep new, unclassified panels portable but outside the approved union.
    for repo in sorted({r["repository"] for r in specs} | {"jewish-genetics"}):
        root = parent / repo
        ref = git(root, "rev-parse", "--verify", "refs/heads/main^{commit}").decode().strip()
        known = {r["path"] for r in specs if r["repository"] == repo}
        for path in git(root, "ls-tree", "-r", "--name-only", "-z", ref).decode().split("\0"):
            if (not path.endswith("/outputs/panel.jsonl") or path in known
                    or "work" in Path(path).parts or "baseline" in Path(path).parts):
                continue
            require(all(part.isprintable() and part not in (".", "..") for part in Path(path).parts)
                    and not Path(path).is_absolute(), path)
            name = repo + "/" + path.removesuffix("/outputs/panel.jsonl")
            specs.append(dict(name=name, role="additional", repository=repo, path=path,
                              file="additional/" + name + ".jsonl"))
        reg_paths = [r["path"] for r in specs if r["repository"] == repo and r["role"] != "additional"]
        add_paths = [r["path"] for r in specs if r["repository"] == repo and r["role"] == "additional"]
        # Read one committed tree per repository even if a writer commits during collection,
        # and keep quarantined additional/ panels from shifting registered source revisions.
        if reg_paths:
            rev = git(root, "log", "-1", "--format=%H", ref, "--", *reg_paths).decode().strip()
            require(rev, repo)
            pins[(repo, False)] = rev
        if add_paths:
            rev = git(root, "log", "-1", "--format=%H", ref, "--", *add_paths).decode().strip()
            require(rev, repo)
            pins[(repo, True)] = rev
    files = {}
    for row in specs:
        repo = row["repository"]
        rev = pins[(repo, row["role"] == "additional")]
        dest = row["file"]
        data = git(parent / repo, "show", rev + ":" + row["path"])
        require(data, dest)
        row.update(revision=rev, bytes=len(data), sha256=digest(data))
        if pair_policy is not None:
            row["pair_policy"] = pair_policy
        files[dest] = data
    files["manifest.tsv"] = tsv(specs)
    check_context_hygiene(specs, files)
    files["identities.tsv"] = (HERE / "identities.tsv").read_bytes()
    files["maps.tsv"] = (HERE / "maps.tsv").read_bytes()
    require(lineages.PACIFIC_INPUTS in files, "Missing Pacific annotation provenance")
    require(combined.TABLES <= files.keys(), "Missing five-panel lineage sources")
    files[lineages.ARCHIVE] = (HERE / lineages.ARCHIVE).read_bytes()
    return files


def parsed(data):
    rows = [decode(line) for line in data.decode().splitlines()]
    return rows, Panel(rows)


def counts(name, role, panel):
    pairs = {tuple(sorted((s.a, s.b))) for s in panel.links}
    return dict(name=name, role=role, historical=len(panel.people), origins=len(panel.roots),
                participants=len(panel.modern), entries=len(panel.entries), linked_pairs=len(pairs),
                segments=len(panel.links), proposals=len(panel.candidates))


def validate_id(who, members, approved, evidence):
    """The same spelling alone cannot authorize collapsing people across studies."""
    names = sorted(members)
    if len(names) == 1:
        return
    identity = approved.get(who)
    require(identity and identity["networks"].split(",") == names,
            f"Unreviewed shared identifier {who} in {names}")
    for field in ("site", "mean_ce", "assay", "date", "review", "reserved"):
        values = {r[field] for r in members.values()}
        require(len(values) == 1, f"{who} differs in {field}")
        if field in identity:
            require(values == {identity[field]}, f"{who} changed {field}")
    for field in ("master_id", "skeletal_code"):
        require(evidence[who][field] == identity[field], f"{who} changed {field}")
    require(all(x.get("master_id", identity["master_id"]) == identity["master_id"]
                for x in members.values()), f"Conflicting master ID for {who}")


def load_maps(files, required_sources):
    """Validate maps.tsv declaring coordinate-map IDs for canonical-registry-v1 sources."""
    rows = table(files["maps.tsv"])
    require(rows and tuple(rows[0].keys()) == ("source", "map_id", "method", "notes"), "Invalid maps.tsv header")
    maps = {}
    for r in rows:
        src = label(r["source"]).strip()
        map_id = label(r["map_id"]).strip()
        method = label(r["method"]).strip()
        label(r["notes"])
        require(src not in maps, "Duplicate maps.tsv source " + src)
        maps[src] = dict(source=src, map_id=map_id, method=method, notes=r["notes"].strip())
    missing = sorted(set(required_sources) - maps.keys())
    require(not missing, "Missing maps.tsv declaration for " + ", ".join(missing))
    return maps


def parse_evidence_layer(name, data, expected_map_id):
    """Parse and validate a role=evidence cohort layer referencing canonical people."""
    raw = [decode(line) for line in data.decode().splitlines() if line.strip()]
    require(raw, "Empty evidence layer " + name)
    header, *rows = raw
    require(header.get("kind") == "evidence_layer" and header.get("schema") == 1, "Unknown evidence layer " + name)
    require(label(header.get("name", "")) and label(header.get("build", "")) == "GRCh37"
            and number(header.get("min_cm", 0)) == 4, "Incompatible evidence layer build or overlap " + name)
    require(label(header.get("map_id", "")) == expected_map_id,
            f"Evidence layer map_id mismatch for {name}: {header.get('map_id')!r} != {expected_map_id!r}")
    checks, links, arms = [], [], []
    seen_links, seen_arms = set(), set()
    for row in rows:
        kind = row.get("kind")
        if kind == "person_check":
            who = label(row.get("id", ""))
            check = {"id": who}
            for k in ("master_id", "assay"):
                if k in row:
                    check[k] = label(row[k])
            checks.append(check)
        elif kind == "link":
            a, b = label(row.get("a", "")), label(row.get("b", ""))
            span = Span.parse(row["span"])
            ref = label(row.get("ref", ""))
            require(a != b, "Self link in evidence layer " + name)
            key = (*sorted((a, b)), span)
            require(key not in seen_links, "Repeated segment in evidence layer " + name)
            seen_links.add(key)
            links.append((dict(kind="link", a=a, b=b, span=row["span"], ref=ref), span, key))
        elif kind == "arm":
            a, b = label(row.get("a", "")), label(row.get("b", ""))
            require(a != b, "Self arm in evidence layer " + name)
            require(row.get("evidence") in {"recorded", "hold", "parent_child", "lead", "screen_segment"},
                    "Unknown evidence layer arm " + name)
            require(set(row) == {"kind", "source", "a", "b", "evidence", "copy", "markers", "parent", "detection"}
                    and row["copy"] == "unknown" and row["detection"] is None
                    and type(row["markers"]) is int and row["markers"] >= 0
                    and label(row["source"]), "Invalid evidence layer arm fields " + name)
            pair = tuple(sorted((a, b)))
            require(pair not in seen_arms, "Repeated arm pair in evidence layer " + name)
            require(row["parent"] == "unknown" or (row["evidence"] == "parent_child" and row["parent"] in pair),
                    "Invalid parental direction in evidence layer " + name)
            seen_arms.add(pair)
            arms.append((pair, row))
        else:
            raise ValueError(f"Unknown evidence layer record kind {kind!r} in {name}")
    require(links or arms, "Evidence layer carries no links or arms " + name)
    return dict(header=header, checks=checks, links=links, arms=arms)


def evidence_counts(name, layer):
    people = set()
    pairs = set()
    for row, _, _ in layer["links"]:
        people.update((row["a"], row["b"]))
        pairs.add(tuple(sorted((row["a"], row["b"]))))
    for pair, _ in layer["arms"]:
        people.update(pair)
    return dict(name=name, role="evidence", historical=len(people), origins=0,
                participants=0, entries=0, linked_pairs=len(pairs),
                segments=len(layer["links"]), proposals=0)


EVIDENCE_UPGRADE_FROM = {
    "screen_segment": {"lead", "recorded"},
    "hold": {"lead", "recorded"},
}


def _legacy_rebind_evidence_layers(evidence_layers, merged, existing_pedigrees):
    """Append or monotonically upgrade role=evidence pedigree arms and verify no merged link crosses a hold."""
    existing_arms = {}
    arm_line_idx = {}
    holds = {}
    out_lines = []
    for line in existing_pedigrees.decode().splitlines():
        if not line.strip():
            continue
        idx = len(out_lines)
        out_lines.append(line + "\n")
        row = decode(line)
        if row["kind"] == "arm":
            pair = tuple(sorted((row["a"], row["b"])))
            existing_arms[pair] = row
            arm_line_idx[pair] = idx
            if row["evidence"] == "hold":
                holds[pair] = row["source"]
    extra_holds = []
    for name, (_, layer) in sorted(evidence_layers.items()):
        for pair, row in layer["arms"]:
            require(all(w in merged.people and w not in merged.reserved for w in pair),
                    f"Unknown or reserved person in evidence layer arm {name}: {pair}")
            rebound = dict(row, release=merged.digest, source=name + "/" + row["source"])
            if pair in existing_arms:
                prev = existing_arms[pair]
                if prev["evidence"] == row["evidence"] and prev["parent"] == row["parent"]:
                    continue
                if (prev["evidence"] in EVIDENCE_UPGRADE_FROM.get(row["evidence"], ())
                        and prev["parent"] == "unknown" and row["parent"] == "unknown"):
                    out_lines[arm_line_idx[pair]] = encode(rebound) + "\n"
                    existing_arms[pair] = rebound
                    if row["evidence"] == "hold":
                        holds[pair] = rebound["source"]
                        extra_holds.append(dict(kind="hold", a=pair[0], b=pair[1], source=rebound["source"]))
                    continue
                require(False, f"Conflicting evidence layer arm {name}: {pair}")
            existing_arms[pair] = rebound
            arm_line_idx[pair] = len(out_lines)
            out_lines.append(encode(rebound) + "\n")
            if row["evidence"] == "hold":
                holds[pair] = rebound["source"]
                extra_holds.append(dict(kind="hold", a=pair[0], b=pair[1], source=rebound["source"]))
    for link in merged.links:
        pair = tuple(sorted((link.a, link.b)))
        require(pair not in holds, f"Measured link crosses held pair {pair}")
    return "".join(out_lines).encode(), extra_holds


def rebind_evidence_layers(evidence_layers, merged, existing_pedigrees):
    """Reconcile compatible arms while retaining the original observations."""
    rows = [decode(line) for line in existing_pedigrees.decode().splitlines() if line.strip()]
    owners = {}
    additions = defaultdict(list)
    for index, row in enumerate(rows):
        if row["kind"] == "arm":
            key = tuple(sorted((row["a"], row["b"])))
            require(key not in owners, f"Conflicting arm ownership: {key}")
            owners[key] = index
    for name, (_, layer) in evidence_layers.items():
        for key, row in layer["arms"]:
            require(all(x in merged.people and x not in merged.reserved for x in key),
                    f"Unknown or reserved person in evidence layer arm {name}: {key}")
            additions[key].append(dict(row, release=merged.digest, source=name + "/" + row["source"]))

    holds = {key for key, i in owners.items() if rows[i]["evidence"] == "hold"}
    extra_holds = []
    for key in sorted(additions):
        i = owners.get(key)
        owner = rows[i] if i is not None else None
        candidates = additions[key] + ([owner] if owner else [])
        parents = {r["parent"] for r in candidates if r["parent"] != "unknown"}
        # A later layer cannot clear a standing identity hold or withdraw a
        # measured screen by submitting only a lead.
        require(len(parents) <= 1 and
                not (key in holds and any(r["evidence"] != "hold" for r in candidates)) and
                not (owner and owner["evidence"] == "screen_segment" and
                     any(r["evidence"] == "lead" for r in candidates)),
                f"Conflicting evidence layer arm: {key}")
        def preference(r):
            return (("hold", "parent_child", "recorded", "screen_segment", "lead").index(r["evidence"]),
                    r["parent"] == "unknown", r is not owner, r["source"])
        chosen = min(candidates, key=preference)
        if i is None:
            rows.append(chosen)
        else:
            rows[i] = chosen
        if chosen["evidence"] == "hold" and key not in holds:
            holds.add(key)
            extra_holds.append(dict(kind="hold", a=key[0], b=key[1], source=chosen["source"]))
    for link in merged.links:
        key = tuple(sorted((link.a, link.b)))
        require(key not in holds, f"Measured link crosses held pair {key}")
    return "".join(encode(r) + "\n" for r in rows).encode(), extra_holds


def manifest_policy(manifest):
    policies = {r.get("pair_policy") for r in table(manifest)}
    require(policies in ({None}, {pair_reviews.POLICY}), "Unknown or mixed pair policy")
    return next(iter(policies))


def merge(panels, approved, evidence, rosters=None, *, maps=None, evidence_layers=None):
    canonical = maps is not None
    evidence_layers = {} if evidence_layers is None else evidence_layers
    members = defaultdict(dict)
    modern, seeds = set(), set()
    records, origins, links, provenance = [], [], [], {}
    active = defaultdict(set)
    active_maps = defaultdict(set)
    seen_links = set()
    for name, (meta, rows, panel) in panels.items():
        require(panel.build == "GRCh37" and panel.minimum == 4, "incompatible build or overlap")
        prov = dict(sha256=meta["sha256"], revision=meta["revision"],
                    panel=rows[0]["name"], repository=meta["repository"],
                    source=meta["path"])
        if canonical:
            prov["map_id"] = maps[name]["map_id"]
        provenance[name] = prov
        for who, person in panel.people.items():
            members[who][name] = person
        require(not modern.intersection(panel.modern), "unreviewed modern participant collision")
        modern.update(panel.modern)
        seed_ids = {e.seed for e in panel.entries}
        require(not seeds.intersection(seed_ids), "unreviewed starting interval collision")
        seeds.update(seed_ids)
        map_id = maps[name]["map_id"] if canonical else name
        for row in rows:
            kind = row["kind"]
            if kind == "participant":
                records.append(dict(row, network=name))
            elif kind == "entry":
                active[row["origin"]].add(name)
                active_maps[row["origin"]].add(map_id)
                entry_row = dict(row, network=name)
                if canonical:
                    entry_row["map_id"] = map_id
                origins.append(entry_row)
            elif kind == "link":
                span = Span.parse(row["span"])
                key = (*sorted((row["a"], row["b"])), span)
                active[row["a"]].add(name)
                active[row["b"]].add(name)
                active_maps[row["a"]].add(map_id)
                active_maps[row["b"]].add(map_id)
                seen_links.add(key)
                link_row = dict(row, ref=name + "/" + row["ref"], network=name)
                if canonical:
                    link_row["map_id"] = map_id
                links.append(link_row)
    people, membership = [], []
    people_by_id = {}
    for who, group in sorted(members.items()):
        validate_id(who, group, approved, evidence)
        roots = sorted(k for k, v in group.items() if v["root"])
        if canonical:
            person = dict(next(iter(group.values())), source_networks=sorted(group),
                          root=bool(roots), root_in=roots)
        else:
            person = dict(next(iter(group.values())), networks=sorted(group),
                          root=bool(roots), root_in=roots)
        if rosters is not None:
            person["master_id"] = rosters[next(iter(group))][who]["master_id"]
            for rname in ("middle_east", "iron_age_kazakhstan", "roman_iberia", "roman_italy", "roman_balkans", "roman_anatolia", "punic_greek_med", "carpathian_migration", "aegean_anatolia_ba", "iron_age_nw_europe", "medieval_mediterranean", "medieval_nw_europe", "maghreb_canaries", "nubia_kulubnarti", "steppe_altai", "oceania_isea", "americas", "sarmatian_wielbark", "kazakh_elite_nomads", "swahili_coast", "slavic_period", "viking_scandinavia", "central_europe_steppe_ba", "central_europe_neolithic_ca", "pontic_volga_steppe_ba", *GLOBAL_EXPANSION, *STUDY66_TRACK_B, *STUDY71_WEST_EURASIAN_ROOTS):
                if rname in group:
                    person["archive_assessment"] = group[rname]["archive_assessment"]
        elif len(group) > 1:
            person["master_id"] = approved[who]["master_id"]
        people.append(person)
        people_by_id[who] = person
    for name, (meta, layer) in sorted(evidence_layers.items()):
        require(canonical, "Evidence layers require canonical-registry-v1 (maps.tsv)")
        map_id = maps[name]["map_id"]
        provenance[name] = dict(sha256=meta["sha256"], revision=meta["revision"],
                                panel=layer["header"]["name"], repository=meta["repository"],
                                source=meta["path"], role="evidence", map_id=map_id)
        for check in layer["checks"]:
            who = check["id"]
            require(who in people_by_id, f"Unknown person in evidence layer {name}: {who}")
            cp = people_by_id[who]
            if "master_id" in check:
                require(cp.get("master_id") == check["master_id"],
                        f"Master ID mismatch in evidence layer {name}: {who}")
            if "assay" in check:
                require(cp.get("assay") == check["assay"],
                        f"Assay mismatch in evidence layer {name}: {who}")
        for row, _, key in layer["links"]:
            a, b = row["a"], row["b"]
            require(a in people_by_id and b in people_by_id
                    and not people_by_id[a]["reserved"] and not people_by_id[b]["reserved"],
                    f"Unknown or reserved link endpoint in evidence layer {name}: {a}, {b}")
            active[a].add(name)
            active[b].add(name)
            active_maps[a].add(map_id)
            active_maps[b].add(map_id)
            if key in seen_links:
                continue
            seen_links.add(key)
            links.append(dict(row, ref=name + "/" + row["ref"], network=name, map_id=map_id))
    # Cross-map coordinate equivalence is never assumed: reject incompatible maps at any shared endpoint.
    for who, used in active_maps.items():
        require(len(used) == 1, f"Review genetic maps before joining evidence at {who}")
    for who in sorted(people_by_id):
        group = members[who]
        roots = sorted(k for k, v in group.items() if v["root"])
        row = dict(id=who, panels=",".join(sorted(group)), roots=",".join(roots),
                   segment_or_entry_source=",".join(sorted(active[who])))
        if canonical:
            row["map_id"] = ",".join(sorted(active_maps[who]))
        membership.append(row)
    if canonical:
        map_summary = {k: maps[k]["map_id"] for k in sorted(set(panels) | set(evidence_layers))}
        header = dict(kind="panel", name="Public networks / primary evidence", build="GRCh37",
                      schema=1, min_cm="4", sources=provenance, maps=map_summary,
                      protocol="canonical-registry-v1")
    else:
        header = dict(kind="panel", name="Public networks / primary evidence", build="GRCh37",
                      schema=1, min_cm="4", sources=provenance, protocol="source-labelled-union-v1")
    merged = [header, *people, *records, *origins, *links]
    panel = Panel(merged)
    if canonical:
        require(len(panel.links) == len(seen_links), "lost links")
    else:
        require(len(panel.links) == sum(len(p.links) for _, _, p in panels.values()), "lost links")
    require(not panel.candidates, "work requests must stay in the source panels")
    return "".join(encode(r) + "\n" for r in merged).encode(), membership, panel


LEGACY_28_PANEL_RELEASE = "dc80a7b6bedb8db195b3ad3a0367a9960c2357a7b09e26de7481b296d172ae5a"
CURATED_CONTEXT = (
    "map.tsv", "distant_leads.tsv", "seam_leads.tsv", "seam_bridges.tsv", "stage3_validation_summary.tsv",
    "stage3_pair_summary.tsv", "stage3_shi008_c4255_audit.tsv", "norwich_leads.tsv",
    "relationships.tsv", "reviews.tsv", "intersection.tsv", "mediterranean_summary.tsv",
    "hajji_firuz.tsv", "iran_lineages.tsv", "review.tsv", "additions.tsv",
    "targeted_audit.tsv", "lucena_f4_contrasts.tsv", "carrion_coverage_audit.tsv",
    "mtwapa_sensitivity.tsv", "cross_panel_and_stage2.tsv", "sp_c008_c010_trios.tsv",
    "niederwuensch_fold_diagnostic.tsv", "y_crosswalk_isogg1573.tsv",
    "stage2_official_haproh_summary.tsv", "stage2_tract_audit.tsv",
    "placements_summary.tsv", "concordance_summary.tsv",
    "within_site_baselines.tsv", "stage2_audit.tsv", "stage2_tracts.tsv", "trios.tsv", "clusters.tsv",
    "final_disposition.tsv", "stage2_global_summary.tsv", "local_sensitivity_summary.tsv", "trios_summary.tsv",
    "stage3_small_deme_ne_calibration.tsv", "lead1_stage3_pair_summary.tsv", "lead2_stage3_pair_summary.tsv",
    "lead2_stage3_direct_diploid_king_ibs0.tsv",
)


def release_readme(inventories, paths, files):
    """Build a concise, current-state release index without append-only study logs."""
    lines = [
        "# Portable genetic networks",
        "",
        "Open [merged.jsonl](merged.jsonl) for supported historical links and modern starting "
        "observations. Use individual panels for pending proposals and measurement requests. "
        "A shared profile alone creates no connection.",
        "",
        "| Panel | Role | Historical people | Linked pairs | Segments | Proposals |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for item in inventories:
        link = paths[item["name"]].replace(" ", "%20")
        lines.append(
            f"| [{item['name']}]({link}) | {item['role']} | {item['historical']} | "
            f"{item['linked_pairs']} | {item['segments']} | {item['proposals']} |"
        )
    meta_links = [
        "[Full counts](counts.tsv)", "[Membership](membership.tsv)",
        "[Reviewed identities](identities.tsv)",
    ]
    if "maps.tsv" in files:
        meta_links.append("[Coordinate maps](maps.tsv)")
    meta_links.extend(["[Sources](manifest.tsv)", "[File checksums](checksums.tsv)"])
    union_note = (
        "This release uses `canonical-registry-v1` (`schema: 1`): `merged.jsonl` combines "
        "`main` panels and any same-map `evidence` layers, guarding on `map_id` (`maps.tsv`) "
        "rather than panel exclusivity, and `context/merged/lineages.jsonl` is standalone "
        "(no `--source` flags required). Historical counts include unlinked profiles."
        if "maps.tsv" in files else
        "The union includes only `main` panels. Each interval retains its source panel's map "
        "and evidence reference, and unreviewed cross-map overlaps halt publication. "
        "Historical counts include unlinked profiles."
    )
    lines.extend([
        "",
        union_note,
        "",
        " · ".join(meta_links),
        "",
        "## Merged companions",
        "",
    ])
    if MERGED_ROLES in files:
        lines.append(f"- **Pedigrees and holds:** [context/merged/pedigrees.jsonl]({MERGED_ROLES})")
    if pair_reviews.OUTPUT in files:
        lines.append(f"- [Pair validation and prior results]({pair_reviews.OUTPUT})")
    if regional_intervals.OUTPUT in files:
        summary = decode(files[regional_intervals.OUTPUT].split(b"\n", 1)[0])
        lines.append(f"- [Regional candidate intervals]({regional_intervals.OUTPUT}) for "
                     f"{summary['pairs']:,} linked pairs. The {summary['intervals']:,} candidate intervals "
                     "retain their source coordinates and add no graph links.")
    if jewish_review.SCREENS in files:
        lines.append(f"- [Jewish regional candidate spans for --screens]({jewish_review.SCREENS})"
                     " · [All regional tests](context/jewish/review/regional.tsv)"
                     " · [Pair decisions](context/jewish/review/decisions.tsv)"
                     " · [Norwich entry tests](context/jewish/review/entries.tsv)")
    if family_review.RELATIONSHIPS in files:
        lines.append(f"- [Parent–child pairs, full siblings and revised labels]({family_review.RELATIONSHIPS})"
                     f" · [Study 66 and 67 decisions, including unresolved comparisons]({pair_reviews.REVIEW})")
    if DATE_OVERRIDES in files:
        lines.append(f"- **Audited calendar overrides (`--dates`):** [context/merged/date_overrides.tsv]({DATE_OVERRIDES})")
    if HISTORICAL_PROFILES in files:
        lines.append(f"- **Unified historical profiles:** [context/merged/historical_profiles.tsv]({HISTORICAL_PROFILES})")
    lineage_links = []
    if combined.MAPPING in files:
        lineage_links.append(f"[combined]({combined.MAPPING})")
    if combined.COUNTS in files:
        lineage_links.append(f"[combined counts]({combined.COUNTS})")
    if lineages.MAPPING in files:
        lineage_links.append(f"[regional only]({lineages.MAPPING})")
    if lineages.COUNTS in files:
        lineage_links.append(f"[regional counts]({lineages.COUNTS})")
    if lineages.ARCHIVE in files:
        lineage_links.append(f"[AADR extract]({lineages.ARCHIVE})")
    if lineage_links:
        lines.append("- **Lineages:** " + " · ".join(lineage_links))
    if extensions.PROJECTION in files:
        proj_links = [f"[projection.jsonl]({extensions.PROJECTION})"]
        if extensions.TREES in files:
            proj_links.append(f"[trees.tsv]({extensions.TREES})")
        if extensions.Y_CROSSWALK in files:
            cw_rows = table(files[extensions.Y_CROSSWALK])
            n_mapped = sum(r["status"] == "mapped" for r in cw_rows)
            n_unmapped = sum(r["status"] == "unmapped" for r in cw_rows)
            proj_links.append(
                f"[y_crosswalk.tsv]({extensions.Y_CROSSWALK}) ({n_mapped} mapped, {n_unmapped} unmapped)"
            )
        lines.append("- **Optional tree projection:** " + " · ".join(proj_links))
    supp_files = supplemental.tables(files)
    if supp_files:
        slinks = " · ".join(f"[{Path(p).stem}]({p})" for p in supp_files)
        lines.append(f"- **Supplemental BAM lineages:** {slinks}")
    merged_audits = [
        p for p in ("context/merged/steppe_audits.tsv", "context/merged/hazor_placements.tsv",
                    "context/merged/external_runs.tsv")
        if p in files
    ]
    if merged_audits:
        alinks = " · ".join(f"[{Path(p).stem}]({p})" for p in merged_audits)
        lines.append(f"- **Review tables (outside the graph):** {alinks}")
    lines.extend([
        "",
        "## Companion files by panel",
        "",
        "| Panel | Pedigrees | Lineages | Key context and audits |",
        "|---|---|---|---|",
    ])
    for item in inventories:
        if item["role"] not in ("main", "alternative"):
            continue
        name = item["name"]
        if name == "jewish-exploratory":
            ped = EXPLORATORY_ROLES if EXPLORATORY_ROLES in files else None
            exp_lin = combined.BASE + "exploratory_lineages.jsonl"
            lin = exp_lin if exp_lin in files else None
            ctx_dir = "context/jewish/"
            extras = []
        else:
            ctx_dir = f"context/{name}/"
            ped = f"{ctx_dir}pedigrees.jsonl" if f"{ctx_dir}pedigrees.jsonl" in files else None
            lin = f"{ctx_dir}lineages.jsonl" if f"{ctx_dir}lineages.jsonl" in files else None
            extras = [f"{ctx_dir}{fn}" for fn in CURATED_CONTEXT if f"{ctx_dir}{fn}" in files]
            if name == "jewish":
                extras = [p for p in extras if not p.endswith("/relationships.tsv")]
                if f"{ctx_dir}relationships.tsv" in files:
                    extras.insert(0, f"{ctx_dir}relationships.tsv")
            else:
                extras = [p for p in extras if not p.endswith("/relationships.tsv")]
        ped_cell = f"[pedigrees]({ped})" if ped else "—"
        lin_cell = f"[lineages]({lin})" if lin else "—"
        ctx_items = [f"[{Path(p).stem}]({p})" for p in extras]
        if any(k.startswith(ctx_dir) for k in files):
            ctx_items.append(f"[all]({ctx_dir})")
        ctx_cell = " · ".join(ctx_items) if ctx_items else "—"
        lines.append(f"| `{name}` | {ped_cell} | {lin_cell} | {ctx_cell} |")
    lines.append("")
    return "\n".join(lines).encode()


def assemble(files, *, legacy_index=False):
    files = dict(files)
    require(digest((HERE / "schema_v1.py").read_bytes()) == SCHEMA_DIGEST, "schema reader changed")
    canonical = "maps.tsv" in files
    policy = manifest_policy(files["manifest.tsv"])
    require(not policy or canonical, "Pair validation requires canonical maps")
    inventories, main, evidence_raw, alternative, levant_modern_alt = [], {}, {}, None, None
    for meta in table(files["manifest.tsv"]):
        data = files[meta["file"]]
        require(digest(data) == meta["sha256"] and len(data) == int(meta["bytes"]), meta["file"])
        if meta["role"] == "context":
            continue
        name = meta["name"]
        if meta["role"] == "evidence":
            require(canonical, "Evidence layers require maps.tsv (canonical-registry-v1)")
            require(name not in evidence_raw and name not in main, name)
            evidence_raw[name] = (meta, data)
            continue
        rows, panel = parsed(data)
        inventories.append(counts(name, meta["role"], panel))
        if name == "jewish-exploratory" and meta["role"] == "alternative":
            alternative = panel
        if name == "levant_modern" and meta["role"] == "alternative":
            levant_modern_alt = panel
        if meta["role"] == "main":
            require(name not in main and name not in evidence_raw, name)
            main[name] = (meta, rows, panel)
    require({"pacific", "mediterranean", "jewish"} <= main.keys(), "missing primary panel")
    maps = load_maps(files, main.keys() | evidence_raw.keys()) if canonical else None
    evidence_layers = {}
    for name, (meta, data) in evidence_raw.items():
        layer = parse_evidence_layer(name, data, maps[name]["map_id"])
        evidence_layers[name] = (meta, layer)
        inventories.append(evidence_counts(name, layer))
    rules = table(files["identities.tsv"])
    approved = {r["id"]: r for r in rules}
    require(len(approved) == len(rules), "duplicate identity review")
    expanded = bool({"lake_sevan", "middle_east"} & main.keys() or
                    "original" in main["mediterranean"][1][0] or set(REGIONAL_ROLES.values()) & files.keys())
    silk_road = bool(set(SILK_ROAD) & main.keys())
    if silk_road:
        require(set(SILK_ROAD) <= main.keys(), "Incomplete Silk Road panel set")
    steppe = bool(set(STEPPE) & main.keys())
    if steppe:
        require(set(STEPPE) <= main.keys() and silk_road, "Incomplete Eurasian Steppe panel set")
    iberia = bool(set(IBERIA) & main.keys())
    if iberia:
        require(set(IBERIA) <= main.keys() and steppe, "Incomplete Roman Iberia panel set")
    italy = bool(set(ITALY) & main.keys())
    if italy:
        require(set(ITALY) <= main.keys() and iberia, "Incomplete Roman Italy panel set")
    balkans = bool(set(BALKANS) & main.keys())
    if balkans:
        require(set(BALKANS) <= main.keys() and italy, "Incomplete Roman Balkans panel set")
    anatolia = bool(set(ANATOLIA) & main.keys())
    if anatolia:
        require(set(ANATOLIA) <= main.keys() and balkans, "Incomplete Roman Anatolia panel set")
    punic_greek = bool(set(PUNIC_GREEK) & main.keys())
    if punic_greek:
        require(set(PUNIC_GREEK) <= main.keys() and anatolia, "Incomplete Punic-Greek Mediterranean panel set")
    carpathian = bool(set(CARPATHIAN) & main.keys())
    if carpathian:
        require(set(CARPATHIAN) <= main.keys() and punic_greek, "Incomplete Carpathian Migration panel set")
    aegean_ba = bool(set(AEGEAN_BA) & main.keys())
    if aegean_ba:
        require(set(AEGEAN_BA) <= main.keys() and carpathian, "Incomplete Aegean/Anatolia Bronze Age panel set")
    iron_age_nw = bool(set(IRON_AGE_NW) & main.keys())
    if iron_age_nw:
        require(set(IRON_AGE_NW) <= main.keys() and aegean_ba, "Incomplete Iron Age NW/Central Europe panel set")
    medieval_med = bool(set(MEDIEVAL_MED) & main.keys())
    if medieval_med:
        require(set(MEDIEVAL_MED) <= main.keys() and iron_age_nw, "Incomplete Medieval Mediterranean panel set")
    medieval_nw = bool(set(MEDIEVAL_NW) & main.keys())
    if medieval_nw:
        require(set(MEDIEVAL_NW) <= main.keys() and medieval_med, "Incomplete Medieval NW Europe panel set")
    maghreb_canaries = bool(set(MAGHREB_CANARIES) & main.keys())
    if maghreb_canaries:
        require(set(MAGHREB_CANARIES) <= main.keys() and medieval_nw, "Incomplete Maghreb/Canaries panel set")
    nubia_kulubnarti = bool(set(NUBIA_KULUBNARTI) & main.keys())
    if nubia_kulubnarti:
        require(set(NUBIA_KULUBNARTI) <= main.keys() and maghreb_canaries, "Incomplete Nubia/Kulubnarti panel set")
    steppe_altai = bool(set(STEPPE_ALTAI) & main.keys())
    if steppe_altai:
        require(set(STEPPE_ALTAI) <= main.keys() and nubia_kulubnarti, "Incomplete Steppe/Altai panel set")
    oceania_isea = bool(set(OCEANIA_ISEA) & main.keys())
    if oceania_isea:
        require(set(OCEANIA_ISEA) <= main.keys() and steppe_altai, "Incomplete Oceania/ISEA panel set")
    americas = bool(set(AMERICAS) & main.keys())
    if americas:
        require(set(AMERICAS) <= main.keys() and oceania_isea, "Incomplete Americas panel set")
    sarmatian_wielbark = bool(set(SARMATIAN_WIELBARK) & main.keys())
    if sarmatian_wielbark:
        require(set(SARMATIAN_WIELBARK) <= main.keys() and americas, "Incomplete Sarmatian/Wielbark panel set")
    kazakh_elite_nomads = bool(set(KAZAKH_ELITE_NOMADS) & main.keys())
    if kazakh_elite_nomads:
        require(set(KAZAKH_ELITE_NOMADS) <= main.keys() and sarmatian_wielbark, "Incomplete Kazakh Elite Nomads panel set")
    swahili_coast = bool(set(SWAHILI_COAST) & main.keys())
    if swahili_coast:
        require(set(SWAHILI_COAST) <= main.keys() and kazakh_elite_nomads, "Incomplete Swahili Coast panel set")
    slavic_period = bool(set(SLAVIC_PERIOD) & main.keys())
    if slavic_period:
        require(set(SLAVIC_PERIOD) <= main.keys() and swahili_coast, "Incomplete Slavic Period panel set")
    viking_scandinavia = bool(set(VIKING_SCANDINAVIA) & main.keys())
    if viking_scandinavia:
        require(set(VIKING_SCANDINAVIA) <= main.keys() and slavic_period, "Incomplete Viking Scandinavia panel set")
    europe_steppe_prehistoric = bool(set(EUROPE_STEPPE_PREHISTORIC) & main.keys())
    if europe_steppe_prehistoric:
        require(set(EUROPE_STEPPE_PREHISTORIC) <= main.keys() and viking_scandinavia,
                "Incomplete Central Europe / Pontic-Volga prehistoric panel set")
    global_expansion = bool(set(GLOBAL_EXPANSION) & main.keys())
    if global_expansion:
        require(set(GLOBAL_EXPANSION) <= main.keys() and europe_steppe_prehistoric,
                "Incomplete Study 64 global coverage expansion panel set")
    study66_track_b = bool(set(STUDY66_TRACK_B) & main.keys())
    if study66_track_b:
        require(set(STUDY66_TRACK_B) <= main.keys() and global_expansion,
                "Incomplete Study 66 Track B panel set")
    study71_roots = bool(set(STUDY71_WEST_EURASIAN_ROOTS) & main.keys())
    if study71_roots:
        require(set(STUDY71_WEST_EURASIAN_ROOTS) <= main.keys() and study66_track_b,
                "Incomplete Study 71 West Eurasian ancient roots panel set")
    regions = active_regions(main)
    reg_roles = {n: ALL_REGIONAL_ROLES[n] for n in regions}
    extended = "archive/lake-sevan-original.jsonl" in files
    require(extended == ("archive/mediterranean-bronze.jsonl" in files) ==
            (extensions.TREES in files) == ("baseline" in main.get("lake_sevan", (None, [{}]))[1][0]),
            "Incomplete extended panel set")
    norwich_jewish = "archive/jewish-erfurt-tarrega.jsonl" in files
    require(norwich_jewish == ("archive/jewish-exploratory-erfurt-tarrega.jsonl" in files) ==
            ("context/jewish/norwich_leads.tsv" in files),
            "Incomplete Norwich Jewish release archive or leads context")
    if norwich_jewish:
        old_j = Panel([decode(line) for line in files["archive/jewish-erfurt-tarrega.jsonl"].decode().splitlines()])
        old_je = Panel([decode(line) for line in files["archive/jewish-exploratory-erfurt-tarrega.jsonl"].decode().splitlines()])
        j_recs, j_panel = main["jewish"][1], main["jewish"][2]
        require(j_recs[0].get("previous") == old_j.digest and len(old_j.people) == 379 and len(old_j.links) == 139 and
                all(j_panel.people.get(k) == v for k, v in old_j.people.items()) and
                all(lk in j_panel.links for lk in old_j.links), "Jewish pre-Norwich primary baseline")
        require(alternative is not None and len(old_je.people) == 379 and len(old_je.links) == 144 and
                all(lk in alternative.links for lk in old_je.links), "Jewish pre-Norwich exploratory baseline")
        leads = {r["genetic_id"]: r["disposition"] for r in table(files["context/jewish/norwich_leads.tsv"])}
        sb604_admitted = "SB604.SG" in j_panel.people
        roq12_admitted = "ROQ12" in j_panel.people
        expected_sb604 = "admitted" if sb604_admitted else "outstanding_recovery"
        require(leads == {"SB605.SG": "admitted", "SB676.SG": "admitted",
                          "SB696.SG": "retained_research_lead", "SB604.SG": expected_sb604,
                          "SB606.SG": "excluded_archived_duplicate", "SB671.SG": "excluded_archived_duplicate"},
                "Review Norwich cohort leads")
    if extended:
        extensions.extend(files, main, table, tsv)
    rosters = None
    if expanded:
        require(JEWISH_ROLES in files and PACIFIC_ROLES in files and
                set(reg_roles.values()) <= files.keys(), "Incomplete regional family release")
        rosters = regional_rosters(files, main, approved, table)
        med = rosters["mediterranean"]
    else:
        med = {r["id"]: r for r in table(files["context/mediterranean/people.tsv"])}
    pac = {r["person"]: r for r in table(files["context/pacific/people.tsv"])}
    require(med.keys() == main["mediterranean"][2].people.keys(), "Mediterranean roster")
    require(pac.keys() == main["pacific"][2].people.keys(), "Pacific roster")
    require(not {r["master_id"] for r in pac.values()} & {r["master_id"] for r in med.values()},
            "Review duplicate master IDs across studies")
    evidence = {who:r for name in regions for who,r in rosters[name].items()} if expanded else med
    merged, people, panel = merge(main, approved, evidence, rosters, maps=maps, evidence_layers=evidence_layers)
    if levant_modern_alt is not None or LEVANT_MODERN_ROLES in files:
        require(levant_modern_alt is not None and LEVANT_MODERN_ROLES in files,
                "Incomplete Levant modern alternative release")
        levant_modern_context(files, levant_modern_alt, panel)
    if expanded:
        check_intervals(files, main, rosters, table)
    inventories.append(counts("merged", "union", panel))
    files["merged.jsonl"] = merged
    files["membership.tsv"] = tsv(people)
    files["counts.tsv"] = tsv(inventories)
    index = ["# Portable genetic networks", "",
             "Open [the combined graph](merged.jsonl) for supported historical links and the "
             "original modern starting observations. Use the separate panels for proposals and "
             "measurement requests. A shared profile alone creates no connection.", "",
             "| Panel | Use | Historical people | Linked pairs | Segments | Proposals |",
             "|---|---|---:|---:|---:|---:|"]
    paths = {r["name"]: r["file"] for r in table(files["manifest.tsv"]) if r["role"] != "context"}
    paths["merged"] = "merged.jsonl"
    for item in inventories:
        link = paths[item["name"]].replace(" ", "%20")
        index.append("| [{name}](".format(**item) + link +
                     ") | {role} | {historical} | {linked_pairs} | {segments} | {proposals} |".format(**item))
    index.extend(["", "The union includes only the main panels. Each link retains the "
                  "source method and interval through its panel name and reference. "
                  "The sources use different evidence rules and genetic maps. "
                  "The union keeps their original coordinates and blocks unreviewed "
                  "connections across maps. Historical profile counts include people without links.",
                  "", "[Full counts](counts.tsv) · [Membership](membership.tsv) · "
                  "[Reviewed identities](identities.tsv) · [Sources](manifest.tsv) · "
                  "[File checksums](checksums.tsv)", "",
                  "[Pacific map offsets](context/pacific/map.tsv) · "
                  "[Mediterranean leads at the handoff](context/mediterranean/pending.tsv) · "
                  "[Mediterranean family evidence](context/mediterranean/segments.tsv)", ""])
    if PACIFIC_ROLES in files:
        files[MERGED_ROLES] = rebind(files[PACIFIC_ROLES], main["pacific"][2], panel)
    if JEWISH_ROLES in files or EXPLORATORY_ROLES in files:
        require(alternative and PACIFIC_ROLES in files and JEWISH_ROLES in files
                and EXPLORATORY_ROLES in files, "Incomplete family release")
        deferred = {}
        if iberia:
            deferred[("R10499.SG", "R10501.SG")] = "roman_iberia"
        if balkans:
            deferred[("I33810.TW", "I33886.TW")] = "roman_balkans"
            deferred[("I33886.TW", "I33888.TW")] = "roman_balkans"
        files[MERGED_ROLES] += jewish_context(files, main["jewish"][2], alternative, panel,
                                              approved, pac, med, deferred=deferred)
        index.extend(["## Family searches", "",
                      "Choose the file for the panel you search. "
                      "[Jewish](context/jewish/pedigrees.jsonl) · "
                      "[Jewish exploratory](context/jewish/exploratory.jsonl) · "
                      "[Pacific](context/pacific/pedigrees.jsonl) · "
                      "[Merged](context/merged/pedigrees.jsonl)", "",
                      "Recorded roles and screened contacts can suggest whom to check. "
                      "Only measured intervals support placement. The merged file carries " +
                      ("records from all five panels. The original Mediterranean panel is archived."
                       if expanded else "the Jewish and Pacific records, including their comparison families."), "",
                      "[Jewish evidence by pair](context/jewish/relationships.tsv) · "
                      "[Eastern reviews](context/jewish/reviews.tsv) · "
                      "[Shared chromosome 3 test](context/jewish/intersection.tsv) · "
                      "[Study inputs](context/jewish/inputs.tsv)", ""])
    elif PACIFIC_ROLES in files:
        # Keep the original index byte-identical for offline verification of older releases.
        index.extend(["[Pacific family records](context/pacific/pedigrees.jsonl) · "
                      "[The same records for the merged panel](context/merged/pedigrees.jsonl)", "",
                      "Use the matching file with the pedigree search. It includes recorded roles, "
                      "birth ranges and separate screening leads for Pacific people only. "
                      "Each search uses its own panel digest. Inferred histories stay in the study.", ""])
    if expanded:
        for name, path in reg_roles.items():
            source = main[name][2]
            bound = rebind(files[path], source, panel, name, rosters[name])
            check_family(name, files, bound, rosters[name], table)
            files[MERGED_ROLES] += bound
        index.extend(["## Regional records", "",
                      "[Mediterranean families](context/mediterranean/pedigrees.jsonl) · "
                      "[Lake Sevan families](context/lake_sevan/pedigrees.jsonl) · "
                      "[Middle East families](context/middle_east/pedigrees.jsonl)", "",
                      "[Lake Sevan map offsets](context/lake_sevan/map.tsv) · "
                      "[Regional comparison](context/middle_east/mediterranean_summary.tsv) · "
                      "[Hajji Firuz follow-up](context/middle_east/hajji_firuz.tsv)", "",
                      "The Mediterranean and Middle East study rosters include reference samples. "
                      "Use membership.tsv for the people in the union. A shared person retains each "
                      "source membership. Each family record comes from one source.", "",
                      "The regional comparison and lower-coverage Hajji Firuz tables give "
                      "study results for review. Neither table adds links to the network.", ""])
    extra_holds = []
    maternal_flags = {}
    family_layer = evidence_layers.get(pair_reviews.FAMILY)
    if family_layer or any(path in files for path in (pair_reviews.REVIEW, family_review.INPUTS)):
        require(family_layer and policy and MERGED_ROLES in files
                and {pair_reviews.STUDY66, pair_reviews.STUDY67} <= evidence_layers.keys()
                and {pair_reviews.REVIEW, family_review.INPUTS, lineages.PACIFIC_INPUTS} <= files.keys(),
                "Incomplete family review")
    if any(path.startswith(jewish_review.PREFIX) for path in files):
        review_files = {path for path in files if path.startswith(jewish_review.PREFIX)}
        require(policy and MERGED_ROLES in files
                and review_files in (jewish_review.FILES, jewish_review.FILES | jewish_review.HISTORY)
                and review_files == {m["file"] for m in table(files["manifest.tsv"])
                    if m["file"].startswith(jewish_review.PREFIX) and m["name"] == "jewish"
                    and m["role"] == "context" and m["repository"] == "jewish-genetics"},
                "Incomplete Jewish review or invalid owner")
        files[jewish_review.SCREENS] = jewish_review.screens(
            panel, table(files[jewish_review.PREFIX+"regional.tsv"]))
    if canonical and MERGED_ROLES in files:
        reconcile = rebind_evidence_layers if policy else _legacy_rebind_evidence_layers
        layers = {n: v for n, v in evidence_layers.items() if n != pair_reviews.FAMILY}
        files[MERGED_ROLES], extra_holds = reconcile(layers, panel, files[MERGED_ROLES])
        if family_layer:
            files[MERGED_ROLES], maternal_flags = family_review.apply(
                panel, files[MERGED_ROLES], family_layer[1], files, table, tsv)
        if policy:
            files[pair_reviews.OUTPUT] = pair_reviews.build(
                panel, files[MERGED_ROLES], files, table(files["manifest.tsv"]), table,
                regions if expanded else ())
        if family_layer:
            family_review.check_inputs(files, table)
        if STUDY66_DATE_OVERRIDES in files:
            ov_rows = table(files[STUDY66_DATE_OVERRIDES])
            seen_ov = set()
            bound_ov = []
            for r in ov_rows:
                who = label(r["person"]).strip()
                kind = r["kind"].strip()
                early, late = int(r["early"]), int(r["late"])
                age_min, age_max = int(r["age_min"]), int(r["age_max"])
                src = label(r["source"]).strip()
                require(who in panel.people and who not in seen_ov and kind in {"burial", "birth", "hold"}
                        and early <= late and 0 <= age_min <= age_max
                        and (kind == "burial" or (age_min, age_max) == (0, 0)),
                        "Invalid Study 66 date override " + who)
                seen_ov.add(who)
                bound_ov.append(dict(release=panel.digest, person=who, kind=kind,
                                     early=early, late=late, age_min=age_min, age_max=age_max, source=src))
            require(bound_ov, "Empty Study 66 date overrides")
            files[DATE_OVERRIDES] = tsv(bound_ov)
        if HISTORICAL_PROFILES in files:
            prof_rows = table(files[HISTORICAL_PROFILES])
            prof_ids = {r["genetic_id"] for r in prof_rows}
            require(len(prof_rows) == len(prof_ids) and prof_ids == panel.people.keys(),
                    "Historical profiles roster mismatch")
    if regional_intervals.INPUTS & files.keys():
        require(policy and pair_reviews.OUTPUT in files, "Regional intervals require pair reviews")
        files[regional_intervals.OUTPUT] = regional_intervals.build(
            panel, files[pair_reviews.OUTPUT], files, table(files["manifest.tsv"]), table)
    # Earlier portable releases predate the fourth archive manifest and lineage extract.
    if lineages.PACIFIC_INPUTS in files or lineages.ARCHIVE in files:
        require(expanded and lineages.PACIFIC_INPUTS in files and lineages.ARCHIVE in files,
                "Incomplete regional lineage inputs")
        lineages.build(files, main, rosters, panel, table, tsv, standalone=canonical,
                       extra_holds=extra_holds, maternal_flags=maternal_flags)
        index.extend(["## Regional Y and mitochondrial searches", "",
                      "[Pacific](context/pacific/lineages.jsonl) · "
                      "[Mediterranean](context/mediterranean/lineages.jsonl) · "
                      "[Lake Sevan](context/lake_sevan/lineages.jsonl) · "
                      "[Middle East](context/middle_east/lineages.jsonl)", "",
                      "Use each file with its own panel in Discovery 0.8.0. For a combined search, "
                      "supply all four sources and the [regional mapping](context/merged/regional_lineages.jsonl) "
                      "with merged.jsonl. People present only in the Jewish panel and modern participants " +
                      ("are outside the four-source mapping." if combined.TABLES & files.keys() else
                       "have no lineage observations in this release."), "",
                      "[Coverage](context/lineage_counts.tsv) distinguishes reported and unflagged labels. "
                      "The [public archive extract](regional_annotations.tsv) preserves warnings and manual Y "
                      "annotations. Only unflagged, identical labels can match. A match alone cannot establish "
                      "a family relationship or a shared autosomal segment.", ""])
    if combined.TABLES & files.keys():
        require(lineages.MAPPING in files, "Missing regional lineage sources")
        all_panels = {n: main[n][2] for n in lineages.active_networks(main)}
        all_panels["jewish"] = main["jewish"][2]
        combined.build(files, main["jewish"][2], alternative, panel, rosters["jewish"], approved, table, tsv,
                       main_panels=all_panels, rosters=rosters, standalone=canonical, extra_holds=extra_holds)
        index.extend(["## Five-panel lineage searches", "",
                      "Use the [Jewish main file](context/jewish/lineages.jsonl) with jewish.jsonl "
                      "or its [exploratory counterpart](context/jewish/exploratory_lineages.jsonl) "
                      "with the alternative panel. For all historical people supply the four regional "
                      "sources and the Jewish main source with the [five-source mapping](context/merged/lineages.jsonl). "
                      "Repeated exports of one observation retain both origins and count once. "
                      "Modern participants have no lineage records.", "",
                      "[Combined coverage](context/merged/lineage_counts.tsv) · "
                      "[Source records](context/jewish/lineage_inputs.tsv) · "
                      "[Family comparisons](context/jewish/lineage_connections.tsv) · "
                      "[Erfurt archive and publication labels](context/jewish/erfurt_labels.tsv) · "
                      "[Reviewed intervals](context/jewish/erfurt_reviews.tsv) · "
                      "[Chromosome 5 overlap](context/jewish/erfurt_overlap.tsv)", ""])
    if extended:
        index = [line.replace("Only unflagged, identical labels can match.",
                              "The default search requires unflagged, identical labels.")
                     .replace("[Lake Sevan families]", "[Armenian families]")
                     .replace("[Lake Sevan](context/", "[Armenia](context/") for line in index]
        index.extend(["## Armenia and the Iron Age Levant", "",
            "The lake_sevan file now contains all 121 Armenian profiles. The earlier "
            "[Lake Sevan](archive/lake-sevan-original.jsonl) and [Bronze Age](archive/mediterranean-bronze.jsonl) "
            "releases overlap the primary panels. Keep them separate. Both Noratus–Beniamin "
            "comparisons remain on hold for date review.", "",
            "[Armenian decisions](context/lake_sevan/review.tsv) · "
            "[Additional Levantine people](context/mediterranean/additions.tsv) · "
            "[Provisional Iranian labels](context/middle_east/iran_lineages.tsv)", "",
            "The Iranian labels, [Hazor marker checks](context/merged/hazor_placements.tsv), "
            "[Armenian Y observations](context/lake_sevan/y_matrix.tsv), "
            "[Ashkelon and Noratus reads](context/mediterranean/mt_sites.tsv) and "
            "[external Chinese queries](context/merged/external_runs.tsv) are review material. "
            "They contribute no additional automatic calls or measured links.", ""])
        if combined.MAPPING in files:
            index.extend(["For branch-aware searches supply the [reviewed tree projection]"
                          "(context/merged/projection.jsonl) with the five-source mapping. "
                          "This optional comparison includes nested branches. The exact search "
                          "remains available without the projection.", ""])
    if silk_road:
        index = [line.replace("records from all five panels.", "records from all seven panels.")
                     .replace("all four sources", "all six regional sources")
                     .replace("four-source mapping", "six-source regional mapping")
                     .replace("## Five-panel lineage searches", "## Seven-panel lineage searches")
                     .replace("the four regional sources", "the six regional sources")
                     .replace("five-source mapping", "seven-source mapping") for line in index]
        index.extend(["## Silk Road additions (Dulan and Xinjiang)", "",
            "Two public Silk Road panels from Study 28 extend the merged collection to 1,000 "
            "distinct historical profiles: [Dulan](dulan.jsonl) (10 Tubo-period Qinghai burials, "
            "1 reproducible-segment pair) and [Xinjiang](xinjiang.jsonl) (153 Bronze Age through "
            "Historical burials across 38 sites, 13 reproducible-segment pairs and 14 reviewed "
            "family records). Neither panel overlaps earlier sources.", "",
            "[Dulan families](context/dulan/pedigrees.jsonl) · "
            "[Dulan lineages](context/dulan/lineages.jsonl) · "
            "[Xinjiang families](context/xinjiang/pedigrees.jsonl) · "
            "[Xinjiang lineages](context/xinjiang/lineages.jsonl) · "
            "[Xinjiang era/edge audit](context/xinjiang/targeted_audit.tsv)", ""])
    if steppe:
        index = [line.replace("records from all seven panels.", "records from all nine panels.")
                     .replace("all six regional sources", "all eight regional sources")
                     .replace("six-source regional mapping", "eight-source regional mapping")
                     .replace("## Seven-panel lineage searches", "## Nine-panel lineage searches")
                     .replace("the six regional sources", "the eight regional sources")
                     .replace("seven-source mapping", "nine-source mapping") for line in index]
        index.extend(["## Eurasian Steppe additions (Xiongnu Mongolia and Iron Age Kazakhstan)", "",
            "Two public Eurasian Steppe panels from Study 15 extend the merged collection to 1,160 "
            "distinct historical profiles: [Xiongnu-period Mongolia](xiongnu_mongolia.jsonl) (77 "
            "burials across 38 sites, 11 reproducible-segment pairs and 12 reviewed family records) "
            "and [Iron Age Kazakhstan](iron_age_kazakhstan.jsonl) (86 burials across 45 sites, 11 "
            "reproducible-segment pairs, 14 recorded pairs and 1 cross-study duplicate-skeleton "
            "identity hold on MJ-51.SG × TAL003.AG). Three Iron Age Kazakhstan Sarmatian profiles "
            "(SBL001.AG, SGZ001.AG, SGZ002.AG) overlap the Jewish comparison set and carry zero "
            "active intervals in either panel.", "",
            "[Xiongnu Mongolia families](context/xiongnu_mongolia/pedigrees.jsonl) · "
            "[Xiongnu Mongolia lineages](context/xiongnu_mongolia/lineages.jsonl) · "
            "[Iron Age Kazakhstan families](context/iron_age_kazakhstan/pedigrees.jsonl) · "
            "[Iron Age Kazakhstan lineages](context/iron_age_kazakhstan/lineages.jsonl) · "
            "[Nearest-ancestry audits](context/merged/steppe_audits.tsv)", ""])
    if iberia:
        index = [line.replace("records from all nine panels.", "records from all ten panels.")
                     .replace("all eight regional sources", "all nine regional sources")
                     .replace("eight-source regional mapping", "nine-source regional mapping")
                     .replace("## Nine-panel lineage searches", "## Ten-panel lineage searches")
                     .replace("the eight regional sources", "the nine regional sources")
                     .replace("nine-source mapping", "ten-source mapping") for line in index]
        index.extend(["## Roman and Visigothic Iberia addition", "",
            "Study 32 integrates the public Carrión et al. Cell 2026 release with Roman, Late Antique, "
            "and Early Medieval Iberian burials from AADR v66.p1 into [roman_iberia.jsonl](roman_iberia.jsonl) "
            "(296 focal burials, 36 measured 12 cM links including the 568.5 km Castelló–Mérida control "
            "I22103.AGTW × I23273.AG and unannotated-in-AADR Las Gobas link ldo040.SG × ldo257.SG, 172 "
            "reviewed family records, and 3 within-site 22-autosome identity holds: I3983.AG × I4054.AG, "
            "ldo048.SG × ldo249.SG, and ldo058.SG × ldo263.SG), extending the merged graph to 1,447 distinct "
            "historical profiles. Nine AADR Iberian profiles overlap the Jewish comparison set and carry zero "
            "active intervals in the Jewish panel.", "",
            "[Roman Iberia families](context/roman_iberia/pedigrees.jsonl) · "
            "[Roman Iberia lineages](context/roman_iberia/lineages.jsonl) · "
            "[Distant kinship review](context/roman_iberia/distant_leads.tsv) · "
            "[Lucena f4 benchmark](context/roman_iberia/lucena_f4_contrasts.tsv) · "
            "[Release coverage audit](context/roman_iberia/carrion_coverage_audit.tsv)", ""])
    if italy:
        index = [line.replace("records from all ten panels.", "records from all eleven panels.")
                     .replace("all nine regional sources", "all ten regional sources")
                     .replace("nine-source regional mapping", "ten-source regional mapping")
                     .replace("## Ten-panel lineage searches", "## Eleven-panel lineage searches")
                     .replace("the nine regional sources", "the ten regional sources")
                     .replace("ten-source mapping", "eleven-source mapping") for line in index]
        index.extend(["## Roman and Late Antique Italy addition", "",
            "Study 34 adds 187 focal Roman, Late Antique, and Early Medieval Italian burials "
            "(200 BCE–1000 CE, AADR v66.p1) in [roman_italy.jsonl](roman_italy.jsonl) (22 measured "
            "12 cM links, 25 reviewed family records, and 0 identity holds), extending the merged "
            "graph to 1,607 distinct historical profiles. Two Italian burials already assigned to the "
            "mediterranean panel (R68.SG and VEN015.AG) remain owned by mediterranean (0 links to "
            "roman_italy focal burials), while 27 AADR Italian profiles overlap the Jewish comparison "
            "set and carry zero active intervals in the Jewish panel.", "",
            "[Roman Italy families](context/roman_italy/pedigrees.jsonl) · "
            "[Roman Italy lineages](context/roman_italy/lineages.jsonl) · "
            "[Distant kinship review](context/roman_italy/distant_leads.tsv)", ""])
    if balkans:
        index = [line.replace("records from all eleven panels.", "records from all twelve panels.")
                     .replace("all ten regional sources", "all eleven regional sources")
                     .replace("ten-source regional mapping", "eleven-source regional mapping")
                     .replace("## Eleven-panel lineage searches", "## Twelve-panel lineage searches")
                     .replace("the ten regional sources", "the eleven regional sources")
                     .replace("eleven-source mapping", "twelve-source mapping") for line in index]
        index.extend(["## Roman and Late Antique Balkans addition", "",
            "Phase 2 (04_eastern_mediterranean/balkans/) adds 186 focal Roman and Late Antique "
            "Balkan/Adriatic burials (200 BCE–1000 CE, AADR v66.p1) in "
            "[roman_balkans.jsonl](roman_balkans.jsonl) (12 measured 12 cM links, 16 reviewed "
            "family records, and 0 identity holds), extending the merged graph to 1,765 distinct "
            "historical profiles. Two Balkan burials already owned by mediterranean (I26709.AG, "
            "I26753.AG) and three anchored in jewish (I33809.TW, I33893.TW, ASZK-1.SG) remain in "
            "their existing panels, while 28 AADR Balkan profiles overlap the Jewish comparison set "
            "(with the shared Hvar recorded arms I33810.TW × I33886.TW and I33886.TW × I33888.TW "
            "owned once by roman_balkans).", "",
            "[Roman Balkans families](context/roman_balkans/pedigrees.jsonl) · "
            "[Roman Balkans lineages](context/roman_balkans/lineages.jsonl) · "
            "[Distant kinship & Croatian benchmark audit](context/roman_balkans/distant_leads.tsv)", ""])
    if anatolia:
        index = [line.replace("records from all twelve panels.", "records from all thirteen panels.")
                     .replace("all eleven regional sources", "all twelve regional sources")
                     .replace("eleven-source regional mapping", "twelve-source regional mapping")
                     .replace("## Twelve-panel lineage searches", "## Thirteen-panel lineage searches")
                     .replace("the eleven regional sources", "the twelve regional sources")
                     .replace("twelve-source mapping", "thirteen-source mapping") for line in index]
        index.extend(["## Roman and Byzantine Anatolia, Levant, and North Africa addition", "",
            "Phase 3 (04_eastern_mediterranean/anatolia/) completes the contiguous Roman and Late "
            "Antique Mediterranean corridor by adding 79 focal burials (200 BCE–1000 CE, AADR v66.p1, "
            "across Turkey, Lebanon, Syria, and Algeria) in [roman_anatolia.jsonl](roman_anatolia.jsonl) "
            "(3 measured 12 cM links, 6 reviewed family records, and 0 identity holds), extending the "
            "merged graph to 1,832 distinct historical profiles. Three burials already owned by "
            "mediterranean (NEV021.AG, QED-2.SG, QED-7.SG) remain in mediterranean, while 12 AADR "
            "profiles overlap the Jewish comparison set with zero active intervals in the Jewish panel.", "",
            "[Roman Anatolia/EastMed families](context/roman_anatolia/pedigrees.jsonl) · "
            "[Roman Anatolia/EastMed lineages](context/roman_anatolia/lineages.jsonl) · "
            "[Distant kinship review](context/roman_anatolia/distant_leads.tsv)", ""])
    if punic_greek:
        index = [line.replace("records from all thirteen panels.", "records from all fourteen panels.")
                     .replace("all twelve regional sources", "all thirteen regional sources")
                     .replace("twelve-source regional mapping", "thirteen-source regional mapping")
                     .replace("## Thirteen-panel lineage searches", "## Fourteen-panel lineage searches")
                     .replace("the twelve regional sources", "the thirteen regional sources")
                     .replace("thirteen-source mapping", "fourteen-source mapping") for line in index]
        index.extend(["## Phoenician, Punic, Greek, and Etruscan Mediterranean addition", "",
            "Study 36 (36_punic_greek_med/) adds 396 focal Archaic and Classical Mediterranean burials "
            "(950–201 BCE, AADR v66.p1, across 92 sites and 24 publications) in "
            "[punic_greek_med.jsonl](punic_greek_med.jsonl) (26 measured 12 cM links, 44 reviewed "
            "family records, and 1 unannotated Monteriggioni duplicate hold on EV19.SG × EV7A.SG), "
            "extending the merged graph to 2,198 distinct historical profiles. Three earlier overlaps "
            "(I2201.AG, I35325.TW, I7221.SG) remain owned by mediterranean and 23 late-Punic/"
            "Hellenistic burials (-200..-140 BCE) remain owned by the Roman panels, while 30 AADR "
            "profiles overlap the Jewish comparison set with zero active intervals in the Jewish panel.", "",
            "[Punic-Greek Mediterranean families](context/punic_greek_med/pedigrees.jsonl) · "
            "[Punic-Greek Mediterranean lineages](context/punic_greek_med/lineages.jsonl) · "
            "[Distant kinship review](context/punic_greek_med/distant_leads.tsv)", ""])
    if carpathian:
        index = [line.replace("records from all fourteen panels.", "records from all fifteen panels.")
                     .replace("all thirteen regional sources", "all fourteen regional sources")
                     .replace("thirteen-source regional mapping", "fourteen-source regional mapping")
                     .replace("## Fourteen-panel lineage searches", "## Fifteen-panel lineage searches")
                     .replace("the thirteen regional sources", "the fourteen regional sources")
                     .replace("fourteen-source mapping", "fifteen-source mapping") for line in index]
        index.extend(["## Carpathian Basin, Danube, and Volga-Ural migration addition", "",
            "Study 37 (37_carpathian_migration/) adds 1,611 Early Medieval Central European, Danube, "
            "and Volga-Ural migration-horizon burials (400–1200 CE, AADR v66.p1, across 206 sites and "
            "26 publications) in [carpathian_migration.jsonl](carpathian_migration.jsonl) (1,532 measured "
            "12 cM links including the 118.77 km Tisza Avar pair SZOD1-829.SG × TMH-199.SG, 4,010 reviewed "
            "family records including two Stage 3 raw-BAM/GLIMPSE2 diploid-validated cross-site leads "
            "CGG_2_018927.SG × MGS231.AG and HMSZ-231.SG × SP-2.SG, and one cross-publication duplicate "
            "hold on KFP-7.SG × KUP004.AG), extending the merged graph to 3,721 distinct historical profiles. "
            "Twenty-nine burials carrying existing family arms in jewish remain owned solely by jewish, while "
            "88 arm-free AADR profiles overlap the Jewish comparison set with zero active intervals in the "
            "Jewish panel.", "",
            "[Carpathian migration families](context/carpathian_migration/pedigrees.jsonl) · "
            "[Carpathian migration lineages](context/carpathian_migration/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/carpathian_migration/stage3_validation_summary.tsv) · "
            "[Distant kinship review](context/carpathian_migration/distant_leads.tsv)", ""])
    if norwich_jewish:
        if roq12_admitted:
            index.extend(["## Medieval Norwich + ROQ12 Jewish network update", "",
                "Studies 14, 17, and 18, medieval_jewish_kinship, and network_registry/norwich_release "
                "promote the three-Norwich-root + ROQ12 12 cM panel with protocol-matched direct "
                "Norwich modern entries ([jewish.jsonl](jewish.jsonl): 383 profiles, 32 medieval roots "
                "including SB604.SG, SB605.SG, SB676.SG, and un-imputed ROQ12, 197 measured links "
                "across 94 pairs, 1,918 modern starting entries [1,566 Erfurt/Tàrrega + 352 direct "
                "Norwich]) to the primary Jewish panel and the expanded 8 cM panel "
                "([alternatives/jewish-exploratory.jsonl](alternatives/jewish-exploratory.jsonl): 367 "
                "measured links across 161 pairs) to its exploratory counterpart. ROQ12 (FS 164 UE 1213, "
                "0.0072x) enters with 0 imputed segment links and 0 modern entries alongside the "
                "raw-BAM-validated ROQ12 × ROQ2 screen_segment family arm and mtDNA K1a1b1a. Both "
                "Norwich males carry direct BAM YFull 12.03 supplemental marker records in "
                "[prjeb55223_norwich_y.tsv](context/supplemental/prjeb55223_norwich_y.tsv) (SB604.SG "
                "basal J-ZS4306*, SB676.SG basal E-FGC56002*) paired with an audited AADR v66.p1-pinned "
                "Libraries-token exemption clearing their pasted manual-Y library IDs so both auto-group "
                "on Y in Discovery. Direct Norwich entries apply the exact single-allele screening rule "
                "used on Erfurt/Tàrrega; in Study 15/18 3-way GP>=0.99 diploid audits, 175/320 Bray BB "
                "entries and 0/32 Behar AA entries showed positive single-copy LLR_1vs, so downstream "
                "diploid or dual-carrier verification remains required for cross-community inferences. "
                "Earlier 379-profile Jewish baselines remain preserved under "
                "[archive/jewish-erfurt-tarrega.jsonl](archive/jewish-erfurt-tarrega.jsonl) and "
                "[archive/jewish-exploratory-erfurt-tarrega.jsonl](archive/jewish-exploratory-erfurt-tarrega.jsonl); "
                "SB696.SG stays retained as a Questionable research lead and SB606.SG/SB671.SG remain "
                "excluded as archived duplicates of SB605.SG.", "",
                "[Norwich cohort leads](context/jewish/norwich_leads.tsv) · "
                "[Archived pre-Norwich primary](archive/jewish-erfurt-tarrega.jsonl) · "
                "[Archived pre-Norwich exploratory](archive/jewish-exploratory-erfurt-tarrega.jsonl)", ""])
        elif sb604_admitted:
            index.extend(["## Medieval Norwich Jewish network update (including SB604.SG)", "",
                "Studies 14 and 17 and network_registry/norwich_release promote the three-Norwich-root "
                "12 cM panel ([jewish.jsonl](jewish.jsonl): 382 profiles, 31 medieval roots adding "
                "SB604.SG alongside SB605.SG and SB676.SG, 197 measured links across 94 pairs) to the "
                "primary Jewish panel and the expanded three-Norwich-root 8 cM panel "
                "([alternatives/jewish-exploratory.jsonl](alternatives/jewish-exploratory.jsonl): 367 "
                "measured links across 161 pairs) to its exploratory counterpart, alongside SB604.SG's "
                "direct BAM YFull J-ZS4306* supplemental lineage record "
                "([prjeb55223_sb604_y.tsv](context/supplemental/prjeb55223_sb604_y.tsv)). The pre-Norwich "
                "379-profile primary ([archive/jewish-erfurt-tarrega.jsonl](archive/jewish-erfurt-tarrega.jsonl)) "
                "and exploratory ([archive/jewish-exploratory-erfurt-tarrega.jsonl](archive/jewish-exploratory-erfurt-tarrega.jsonl)) "
                "panels remain archived alongside earlier releases. In the Norwich cohort table, SB696.SG "
                "(Questionable AADR assessment) remains retained as a documented research lead pending "
                "separate investigation, and SB606.SG/SB671.SG remain excluded following Study 05's "
                "archived-genome duplication finding against SB605.SG.", "",
                "[Norwich cohort leads](context/jewish/norwich_leads.tsv) · "
                "[Archived pre-Norwich primary](archive/jewish-erfurt-tarrega.jsonl) · "
                "[Archived pre-Norwich exploratory](archive/jewish-exploratory-erfurt-tarrega.jsonl)", ""])
        else:
            index.extend(["## Medieval Norwich Jewish network update", "",
                "Study 14 and network_registry/norwich_release promote the Norwich-inclusive 12 cM panel "
                "([jewish.jsonl](jewish.jsonl): 381 profiles, 30 medieval roots, 164 measured links across "
                "84 pairs) to the primary Jewish panel and the expanded Norwich-inclusive 8 cM panel "
                "([alternatives/jewish-exploratory.jsonl](alternatives/jewish-exploratory.jsonl): 318 measured "
                "links across 149 pairs, combining Study 13's 110 calibrated 8-12 cM Erfurt/Tàrrega links "
                "with 64 Norwich links) to its exploratory counterpart, bringing the fifteen-panel union to "
                "3,723 distinct historical profiles, 3,330 historical starts, 1,893 linked pairs and 4,473 "
                "measured intervals. The pre-Norwich 379-profile primary "
                "([archive/jewish-erfurt-tarrega.jsonl](archive/jewish-erfurt-tarrega.jsonl)) and exploratory "
                "([archive/jewish-exploratory-erfurt-tarrega.jsonl](archive/jewish-exploratory-erfurt-tarrega.jsonl)) "
                "panels remain archived alongside earlier releases. In the Norwich cohort table, SB696.SG "
                "(Questionable AADR assessment) is retained as a documented research lead pending separate "
                "investigation, SB604.SG remains outstanding for recovery, and SB606.SG/SB671.SG remain "
                "excluded following Study 05's archived-genome duplication finding against SB605.SG.", "",
                "[Norwich cohort leads](context/jewish/norwich_leads.tsv) · "
                "[Archived pre-Norwich primary](archive/jewish-erfurt-tarrega.jsonl) · "
                "[Archived pre-Norwich exploratory](archive/jewish-exploratory-erfurt-tarrega.jsonl)", ""])
    if aegean_ba:
        index = [line.replace("records from all fifteen panels.", "records from all sixteen panels.")
                     .replace("all fourteen regional sources", "all fifteen regional sources")
                     .replace("fourteen-source regional mapping", "fifteen-source regional mapping")
                     .replace("## Fifteen-panel lineage searches", "## Sixteen-panel lineage searches")
                     .replace("the fourteen regional sources", "the fifteen regional sources")
                     .replace("fifteen-source mapping", "sixteen-source mapping") for line in index]
        index.extend(["## Bronze Age Aegean, Anatolia, and Eastern Mediterranean addition", "",
            "Study 41 (41_aegean_anatolia_ba/) adds 203 disjoint Bronze Age Aegean, Anatolian, and "
            "Eastern Mediterranean burials (3000–951 BCE, AADR v66.p1, across 12 publications) in "
            "[aegean_anatolia_ba.jsonl](aegean_anatolia_ba.jsonl) (30 measured 12 cM links, 42 reviewed "
            "family records including the Mycenaean Mygdalia bridge and a 15-person three-publication "
            "Minoan kindred at Lasithi, and 0 identity holds), with zero profile overlap against existing "
            "panels.", "",
            "[Bronze Age Aegean/Anatolia families](context/aegean_anatolia_ba/pedigrees.jsonl) · "
            "[Bronze Age Aegean/Anatolia lineages](context/aegean_anatolia_ba/lineages.jsonl) · "
            "[Distant kinship review](context/aegean_anatolia_ba/distant_leads.tsv)", ""])
    if iron_age_nw:
        index = [line.replace("records from all sixteen panels.", "records from all seventeen panels.")
                     .replace("all fifteen regional sources", "all sixteen regional sources")
                     .replace("fifteen-source regional mapping", "sixteen-source regional mapping")
                     .replace("## Sixteen-panel lineage searches", "## Seventeen-panel lineage searches")
                     .replace("the fifteen regional sources", "the sixteen regional sources")
                     .replace("sixteen-source mapping", "seventeen-source mapping") for line in index]
        index.extend(["## Iron Age and Roman-era Northwestern and Central Europe addition", "",
            "Study 42 (42_iron_age_nw_europe/) adds 1,188 Iron Age and Roman-era Northwestern and "
            "Central European burials (950 BCE–450 CE, AADR v66.p1, across 22 countries) in "
            "[iron_age_nw_europe.jsonl](iron_age_nw_europe.jsonl) (136 measured 12 cM links, 158 reviewed "
            "family records including nine unannotated duplicate/identical-twin identity holds across "
            "Radovesice, Alken Enge, Valkenburg Marktveld, and Bilsk Hillfort plus two Stage 3 raw-BAM/"
            "GLIMPSE2 diploid-validated southern-Scandinavian cross-site leads CGG_2_105934.SG × "
            "CGG_2_106749.SG and CGG_2_106718.SG × CGG_2_107501.SG), bringing the seventeen-panel union "
            "to 5,058 distinct historical profiles, 4,721 historical starts, 2,059 linked pairs and 4,639 "
            "measured intervals. Fifty-six arm-free AADR profiles overlap the Jewish comparison set with "
            "zero active intervals in the Jewish panel.", "",
            "[Iron Age NW/Central Europe families](context/iron_age_nw_europe/pedigrees.jsonl) · "
            "[Iron Age NW/Central Europe lineages](context/iron_age_nw_europe/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/iron_age_nw_europe/stage3_validation_summary.tsv) · "
            "[Distant kinship review](context/iron_age_nw_europe/distant_leads.tsv)", ""])
    if medieval_med:
        index = [line.replace("records from all seventeen panels.", "records from all eighteen panels.")
                     .replace("all sixteen regional sources", "all seventeen regional sources")
                     .replace("sixteen-source regional mapping", "seventeen-source regional mapping")
                     .replace("## Seventeen-panel lineage searches", "## Eighteen-panel lineage searches")
                     .replace("the sixteen regional sources", "the seventeen regional sources")
                     .replace("seventeen-source mapping", "eighteen-source mapping") for line in index]
        index.extend(["## High and Late Medieval Mediterranean addition", "",
            "Study 44 (44_medieval_mediterranean/) closes the post-1000 CE Mediterranean gap across "
            "170 High and Late Medieval/Early Modern burials (1001–1850 CE, AADR v66.p1, 13 countries) "
            "in [medieval_mediterranean.jsonl](medieval_mediterranean.jsonl) (11 measured 12 cM links "
            "including three unannotated-in-AADR Portuguese churchyard pairs resolving the São Miguel de "
            "Odrinhas trio to LP114_3:separate_1_3, 11 reviewed family records, and 0 identity holds; one "
            "arm-free profile I20571.AG overlaps the Jewish comparison set).", "",
            "[Medieval Mediterranean families](context/medieval_mediterranean/pedigrees.jsonl) · "
            "[Medieval Mediterranean lineages](context/medieval_mediterranean/lineages.jsonl) · "
            "[Distant kinship review](context/medieval_mediterranean/distant_leads.tsv)", ""])
    if medieval_nw:
        index = [line.replace("records from all eighteen panels.", "records from all nineteen panels.")
                     .replace("all seventeen regional sources", "all eighteen regional sources")
                     .replace("seventeen-source regional mapping", "eighteen-source regional mapping")
                     .replace("## Eighteen-panel lineage searches", "## Nineteen-panel lineage searches")
                     .replace("the seventeen regional sources", "the eighteen regional sources")
                     .replace("eighteen-source mapping", "nineteen-source mapping") for line in index]
        index.extend(["## Medieval and Early Modern Northwestern Europe addition", "",
            "Study 45 (45_medieval_nw_europe/) adds 879 Medieval and Early Modern Northwestern European "
            "burials (400–1850 CE, AADR v66.p1, across Belgium, United Kingdom, Netherlands, Ireland, and "
            "France; excluding Norwich Jewish well burials) in [medieval_nw_europe.jsonl](medieval_nw_europe.jsonl) "
            "(50 measured 12 cM links including seven unannotated-in-AADR links at Sint-Truiden, Eastry, "
            "Cambridgeshire, and Ely, 72 reviewed family records including 11 unannotated cross-publication "
            "duplicate-skeleton holds at Sint-Truiden pairing Sasso 2024 OLV* with Beneker 2025 ST*, and "
            "18 arm-free profiles overlapping the Jewish comparison set), bringing the nineteen-panel union "
            "to 6,088 distinct historical profiles, 5,770 historical starts, 2,120 linked pairs and 4,700 "
            "measured intervals.", "",
            "[Medieval NW Europe families](context/medieval_nw_europe/pedigrees.jsonl) · "
            "[Medieval NW Europe lineages](context/medieval_nw_europe/lineages.jsonl) · "
            "[Distant kinship review](context/medieval_nw_europe/distant_leads.tsv)", ""])
    if maghreb_canaries:
        index = [line.replace("records from all nineteen panels.", "records from all twenty panels.")
                     .replace("all eighteen regional sources", "all nineteen regional sources")
                     .replace("eighteen-source regional mapping", "nineteen-source regional mapping")
                     .replace("## Nineteen-panel lineage searches", "## Twenty-panel lineage searches")
                     .replace("the eighteen regional sources", "the nineteen regional sources")
                     .replace("nineteen-source mapping", "twenty-source mapping") for line in index]
        index.extend(["## Maghreb and Canary Islands Amazigh addition", "",
            "Study 47A (47_north_africa/maghreb_canaries/) adds 47 disjoint North African and pre-Hispanic "
            "Canary Islands Amazigh burials (AADR v66.p1: Canary Islands 21, Morocco 17, Tunisia 8, "
            "Algeria 1; 0 reproducible 12 cM panel links, 3 sparse <22-autosome identity holds with 0 "
            "duplicate skeletons, and 1 Stage 3 raw-BAM diploid-validated Gran Canaria founder/community "
            "lead gun005.SG × gun008.SG at 380.1 cM >=4 cM / 169.4 cM >=8 cM / 85.5 cM >=12 cM vs. "
            "36.5-69.4 cM inter-island Tenerife controls; one arm-free profile gun011.SG overlaps the "
            "Jewish comparison set).", "",
            "[Maghreb/Canaries families](context/maghreb_canaries/pedigrees.jsonl) · "
            "[Maghreb/Canaries lineages](context/maghreb_canaries/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/maghreb_canaries/stage3_pair_summary.tsv) · "
            "[Distant kinship review](context/maghreb_canaries/distant_leads.tsv)", ""])
    if nubia_kulubnarti:
        index = [line.replace("records from all twenty panels.", "records from all twenty-one panels.")
                     .replace("all nineteen regional sources", "all twenty regional sources")
                     .replace("nineteen-source regional mapping", "twenty-source regional mapping")
                     .replace("## Twenty-panel lineage searches", "## Twenty-one-panel lineage searches")
                     .replace("the nineteen regional sources", "the twenty regional sources")
                     .replace("twenty-source mapping", "twenty-one-source mapping") for line in index]
        index.extend(["## Medieval Christian Nubia (Kulubnarti) addition", "",
            "Study 47B (47_north_africa/nubia_kulubnarti/) adds 65 UDG-treated Medieval Christian Nubian "
            "burials from Kulubnarti (711-960 CE, Sudan, Sirak et al. Nat Commun 2021; 4 reproducible "
            "12 cM links, 18 reviewed family records including three Stage 3 raw-BAM diploid-validated "
            "21-S-46 leads I6324.AG × I6336.AG [390.2 cM >=8 cM], I18521.AG × I18522.AG [292.1 cM], and "
            "I18518.AG × I6336.AG [254.5 cM] exceeding all 22 cemetery background pairs [max 166.7 cM], "
            "and 0 identity holds; zero overlap with earlier panels).", "",
            "[Kulubnarti Nubia families](context/nubia_kulubnarti/pedigrees.jsonl) · "
            "[Kulubnarti Nubia lineages](context/nubia_kulubnarti/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/nubia_kulubnarti/stage3_pair_summary.tsv) · "
            "[Distant kinship review](context/nubia_kulubnarti/distant_leads.tsv)", ""])
    if steppe_altai:
        index = [line.replace("records from all twenty-one panels.", "records from all twenty-two panels.")
                     .replace("all twenty regional sources", "all twenty-one regional sources")
                     .replace("twenty-source regional mapping", "twenty-one-source regional mapping")
                     .replace("## Twenty-one-panel lineage searches", "## Twenty-two-panel lineage searches")
                     .replace("the twenty regional sources", "the twenty-one regional sources")
                     .replace("twenty-one-source mapping", "twenty-two-source mapping") for line in index]
        index.extend(["## Iron Age and Early Migration Eurasian Steppe, Altai, and Tian Shan addition", "",
            "Study 48 (48_steppe_altai/) adds 280 unowned Iron Age and Early Migration Steppe, Altai, "
            "and Tian Shan burials (1200 BCE-600 CE, AADR v66.p1, across 8 countries) in "
            "[steppe_altai.jsonl](steppe_altai.jsonl) (18 measured 12 cM links including the 5-person "
            "Boz-Barmak Saka kindred and two-publication Omsk Sargat link BGD001.AG × I30387.TW, 21 "
            "reviewed family records, 0 focal identity holds, and 17 arm-free profiles overlapping the "
            "Jewish comparison set). Stage 3 raw-BAM diploid validation resolves the 160.5 km cross-border "
            "Kazakhstan-Russia seam bridge BSB002.AG (iron_age_kazakhstan) × MJ-56.SG (steppe_altai) as a "
            "2nd-degree pair (1,622.5 cM >=8 cM, 43 tracts >=12 cM, max 105.2 cM) and classifies the "
            "385.3 km Yenisei pair RISE497.SG × RISE554_alt.SG as sub-12 cM Cisbaikal_LNBA founder IBD "
            "(112.3 cM >=4 cM, 19.5 cM >=8 cM, 0 >=12 cM), bringing the twenty-two-panel union to 6,463 "
            "distinct historical profiles, 6,163 historical starts, 2,152 linked pairs and 4,755 measured "
            "intervals.", "",
            "[Steppe/Altai families](context/steppe_altai/pedigrees.jsonl) · "
            "[Steppe/Altai lineages](context/steppe_altai/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/steppe_altai/stage3_pair_summary.tsv) · "
            "[Cross-panel Steppe seam bridges](context/steppe_altai/seam_bridges.tsv) · "
            "[Distant kinship review](context/steppe_altai/distant_leads.tsv)", ""])
    if oceania_isea:
        index = [line.replace("records from all twenty-two panels.", "records from all twenty-three panels.")
                     .replace("all twenty-one regional sources", "all twenty-two regional sources")
                     .replace("twenty-one-source regional mapping", "twenty-two-source regional mapping")
                     .replace("## Twenty-two-panel lineage searches", "## Twenty-three-panel lineage searches")
                     .replace("the twenty-one regional sources", "the twenty-two regional sources")
                     .replace("twenty-two-source mapping", "twenty-three-source mapping") for line in index]
        index.extend(["## Oceania and Island Southeast Asia addition", "",
            "Study 50 (50_oceania_americas_panels/oceania_isea/) packages all 182 primary Pacific and "
            "Island Southeast Asia burials from Studies 2 and 3 not already owned by pacific.jsonl "
            "(61 Poseidon 2026_Feldman_Oceania profiles from Fiji, Vanuatu, Tonga, and the Solomon "
            "Islands plus 121 AADR v66.p1 profiles across Papua New Guinea, Taiwan, Palau, Vanuatu, "
            "Micronesia/Pohnpei, Indonesia, Malaysia, French Polynesia, the Philippines, early Guam, "
            "and the Solomon Islands) into [oceania_isea.jsonl](oceania_isea.jsonl) (55 within-site "
            "measured 12 cM links, 62 reviewed family records including 19 AADR/Feldman S1Q controls, "
            "0 focal identity holds, and 0 profile overlaps with earlier panels). Multi-branch "
            "pathPhynder Y assignments from Feldman et al. Cell 2026 remain preserved as flagged "
            "uncertain records pending single-branch resolution.", "",
            "[Oceania/ISEA families](context/oceania_isea/pedigrees.jsonl) · "
            "[Oceania/ISEA lineages](context/oceania_isea/lineages.jsonl) · "
            "[Oceania/ISEA clusters](context/oceania_isea/clusters.tsv)", ""])
    if americas:
        index = [line.replace("records from all twenty-three panels.", "records from all twenty-four panels.")
                     .replace("all twenty-two regional sources", "all twenty-three regional sources")
                     .replace("twenty-two-source regional mapping", "twenty-three-source regional mapping")
                     .replace("## Twenty-three-panel lineage searches", "## Twenty-four-panel lineage searches")
                     .replace("the twenty-two regional sources", "the twenty-three regional sources")
                     .replace("twenty-three-source mapping", "twenty-four-source mapping") for line in index]
        index.extend(["## Continental Americas addition", "",
            "Study 50 (50_oceania_americas_panels/americas/) packages the complete identity-corrected "
            "1,223-profile continental Americas cohort from Study 5 (212 Poseidon 2026_Sirak_Colombia "
            "profiles from the Eastern Colombian Andes plus 1,011 AADR v66.p1 profiles across 25 "
            "countries/territories) into [americas.jsonl](americas.jsonl) (159 regionally-replicated "
            "measured 12 cM links across 99 recorded controls and 60 screen segments after excluding "
            "64 continental-only isolate-drift pairs, 257 reviewed family records including 196 "
            "controls and 1 audited Chincha Valley cross-assay hold on UC12_25_alt.SG × UC8_8173.SG, "
            "and 0 profile overlaps with earlier panels), bringing the twenty-four-panel union to "
            "7,869 distinct historical profiles, 7,569 historical starts, 2,366 linked pairs and "
            "4,969 measured intervals.", "",
            "[Americas families](context/americas/pedigrees.jsonl) · "
            "[Americas lineages](context/americas/lineages.jsonl) · "
            "[Americas clusters](context/americas/clusters.tsv)", ""])
    if sarmatian_wielbark:
        index = [line.replace("records from all twenty-four panels.", "records from all twenty-five panels.")
                     .replace("all twenty-three regional sources", "all twenty-four regional sources")
                     .replace("twenty-three-source regional mapping", "twenty-four-source regional mapping")
                     .replace("## Twenty-four-panel lineage searches", "## Twenty-five-panel lineage searches")
                     .replace("the twenty-three regional sources", "the twenty-four regional sources")
                     .replace("twenty-four-source mapping", "twenty-five-source mapping") for line in index]
        index.extend(["## Carpathian Basin Sarmatians and Polish Wielbark addition", "",
            "Study 51 (51_poseidon_steppe_danube/sarmatian_wielbark/) packages 192 unowned Poseidon "
            "profiles from 2025_Schuetz_Sarmatians (155 Hungary/Romania burials; excluding MDH-342_MNT, "
            "a cross-archive duplicate of CGG_2_021898.SG owned by iron_age_nw_europe) and "
            "2026_Golubinski_Maslomecz (37 Polish Wielbark burials, including PL085 whose duplicate "
            "PCA0113.SG is unowned in the union) into [sarmatian_wielbark.jsonl](sarmatian_wielbark.jsonl) "
            "(7 reproducible 12 cM links, 70 reviewed family records including 69 published controls and "
            "1 Stage-2 validated cross-cemetery lead AND-145_MNT × MIJ-4_MNT, 0 focal identity holds, and "
            "0 profile overlaps with earlier panels). Stage 3 raw-BAM diploid validation also resolves the "
            "unannotated 4th-degree cross-panel patrilineal seam bridge KDS-138_MNT (sarmatian_wielbark) × "
            "CGG_2_021922.SG (iron_age_nw_europe) at 275.1 cM >=4 cM / 213.8 cM >=12 cM (max 70.8 cM).", "",
            "[Sarmatian/Wielbark families](context/sarmatian_wielbark/pedigrees.jsonl) · "
            "[Sarmatian/Wielbark lineages](context/sarmatian_wielbark/lineages.jsonl) · "
            "[Cross-panel seam bridges](context/sarmatian_wielbark/seam_bridges.tsv) · "
            "[Stage 3 raw-BAM diploid validation](context/sarmatian_wielbark/stage3_pair_summary.tsv) · "
            "[Sarmatian/Wielbark clusters](context/sarmatian_wielbark/clusters.tsv)", ""])
    if kazakh_elite_nomads:
        index = [line.replace("records from all twenty-five panels.", "records from all twenty-six panels.")
                     .replace("all twenty-four regional sources", "all twenty-five regional sources")
                     .replace("twenty-four-source regional mapping", "twenty-five-source regional mapping")
                     .replace("## Twenty-five-panel lineage searches", "## Twenty-six-panel lineage searches")
                     .replace("the twenty-four regional sources", "the twenty-five regional sources")
                     .replace("twenty-five-source mapping", "twenty-six-source mapping") for line in index]
        index.extend(["## Iron Age Kazakhstan Elite Nomads addition", "",
            "Study 51 (51_poseidon_steppe_danube/kazakh_elite_nomads/) packages 43 unowned Poseidon "
            "profiles from 2026_Ghalichi_IAEliteNomads (excluding BIR003 = I3867.SG and BIR007 = DA17.SG, "
            "both already owned by iron_age_kazakhstan) into [kazakh_elite_nomads.jsonl](kazakh_elite_nomads.jsonl) "
            "(1 reproducible 12 cM link ESZ011 × ESZ012, 5 reviewed family records including 1 control and "
            "4 Stage-2/Stage-3 validated leads BKB002 × BKB003, BIR004 × BIR005, BIR004 × BIR006, and "
            "BRE016 × BRE027 while excluding structure-confounded .janno false-2nd pair BIR002 × SHI002, "
            "0 focal identity holds, and 0 profile overlaps with earlier panels), bringing the twenty-six-panel "
            "union to 8,104 distinct historical profiles, 7,804 historical starts, 2,374 linked pairs and "
            "4,977 measured intervals. Companion tables preserve 15 cross-panel seam bridges (including "
            "Stage-3 diploid Berel Pazyryk BRE027 × I0562.AG [308.0 cM >=4 cM], Berel × Karaganda/Shilikty "
            "distant bridges, and the localized chr1 SHI008 × C4255.AG.SG cross-border haplotype audit).", "",
            "[Kazakh Elite Nomads families](context/kazakh_elite_nomads/pedigrees.jsonl) · "
            "[Kazakh Elite Nomads lineages](context/kazakh_elite_nomads/lineages.jsonl) · "
            "[Cross-panel seam bridges](context/kazakh_elite_nomads/seam_bridges.tsv) · "
            "[Stage 3 raw-BAM diploid validation](context/kazakh_elite_nomads/stage3_pair_summary.tsv) · "
            "[SHI008 × C4255 chr1 audit](context/kazakh_elite_nomads/stage3_shi008_c4255_audit.tsv) · "
            "[Kazakh Elite Nomads clusters](context/kazakh_elite_nomads/clusters.tsv)", ""])
    if swahili_coast:
        index = [line.replace("records from all twenty-six panels.", "records from all twenty-seven panels.")
                     .replace("all twenty-five regional sources", "all twenty-six regional sources")
                     .replace("twenty-five-source regional mapping", "twenty-six-source regional mapping")
                     .replace("## Twenty-six-panel lineage searches", "## Twenty-seven-panel lineage searches")
                     .replace("the twenty-five regional sources", "the twenty-six regional sources")
                     .replace("twenty-six-source mapping", "twenty-seven-source mapping") for line in index]
        index.extend(["## Swahili Coast and Post-0 CE East Africa addition", "",
            "Study 17 (17_east_africa/swahili_coast/) adds 76 unowned post-0 CE Kenyan (62) and "
            "Tanzanian (14) burials from AADR v66.p1 into [swahili_coast.jsonl](swahili_coast.jsonl) "
            "(5 reproducible 12 cM within-site links, 21 reviewed family records including 20 archive "
            "controls and 1 sparse 21-autosome hold on I19393.AG × I24663.AG, and 0 profile overlaps "
            "with earlier panels), bringing the twenty-seven-panel union to 8,180 distinct historical "
            "profiles, 7,880 historical starts, 2,379 linked pairs and 4,982 measured intervals. Both "
            "the full cohort fit and the Mtwapa-balanced sensitivity fit (capping Mtwapa at 8 unrelated "
            "burials) produce 0 cross-town (>= 10 km) focal triggers, while four unannotated-in-AADR "
            "within-Mtwapa bridges preserved in distant_leads.tsv join three archive families into an "
            "8-person Swahili kindred spanning African, South Asian (M30d1), and Persian/Arabian "
            "(J-P58/J-Y15152/J-Z2331) uniparental lineages.", "",
            "[Swahili Coast families](context/swahili_coast/pedigrees.jsonl) · "
            "[Swahili Coast lineages](context/swahili_coast/lineages.jsonl) · "
            "[Mtwapa sensitivity audit](context/swahili_coast/mtwapa_sensitivity.tsv) · "
            "[Distant kinship review](context/swahili_coast/distant_leads.tsv) · "
            "[Swahili Coast clusters](context/swahili_coast/clusters.tsv)", ""])
    if slavic_period:
        index = [line.replace("records from all twenty-seven panels.", "records from all twenty-eight panels.")
                     .replace("all twenty-six regional sources", "all twenty-seven regional sources")
                     .replace("twenty-six-source regional mapping", "twenty-seven-source regional mapping")
                     .replace("## Twenty-seven-panel lineage searches", "## Twenty-eight-panel lineage searches")
                     .replace("the twenty-six regional sources", "the twenty-seven regional sources")
                     .replace("twenty-seven-source mapping", "twenty-eight-source mapping") for line in index]
        index.extend(["## Early Medieval Slavic Horizon and Migration Period Central/SE Europe addition", "",
            "Study 54 (54_slavic_period/) packages 492 deduplicated unique historical profiles from "
            "Poseidon community-archive 2025_Gretzinger_SlavicPeriod v1.0.0 (Gretzinger et al. Nature "
            "2025, 221-1553 CE across Germany, Croatia, Poland, Ukraine, and Latvia; 526 >=20k profiles "
            "collapsed across 27 confirmed 22-autosome duplicate clusters after refuting 4 .janno "
            "Relation_To=identical typos pointing to unrelated individuals OBM004, NDW039, and NDW118, "
            "flagging 4 mt-discordant duplicate clusters, and correcting PC2001's inverted date range) "
            "into [slavic_period.jsonl](slavic_period.jsonl) (335 TV-gated reproducible 12 cM links "
            "[295 main + 40 pure tv_only-rescued links inside Niederwünsch's R-Y2608 patrilineage], "
            "339 reviewed family records including 4 Stage-2 validated Niederwünsch-Steuden cross-site "
            "leads across SP_C008 and SP_C010, 0 cross-panel duplicates or biological kin vs. earlier "
            "panels, and 190 audited ISOGG v15.73 -> YFull 14 Y-DNA crosswalk placements), bringing the "
            "twenty-eight-panel union to 8,672 distinct historical profiles, 8,372 historical starts, "
            "2,714 linked pairs and 5,317 measured intervals.", "",
            "[Slavic Period families](context/slavic_period/pedigrees.jsonl) · "
            "[Slavic Period lineages](context/slavic_period/lineages.jsonl) · "
            "[Cross-panel & Stage-2 validation](context/slavic_period/cross_panel_and_stage2.tsv) · "
            "[Joint SP_C008/SP_C010 trios](context/slavic_period/sp_c008_c010_trios.tsv) · "
            "[ISOGG v15.73 Y crosswalk audit](context/slavic_period/y_crosswalk_isogg1573.tsv) · "
            "[Niederwünsch fold diagnostic](context/slavic_period/niederwuensch_fold_diagnostic.tsv) · "
            "[Slavic Period clusters](context/slavic_period/clusters.tsv)", ""])
    if levant_modern_alt is not None:
        index.extend(["## Post-0 CE Levant, Arabia, and Nubia modern-entry alternative panel (Study 52)", "",
            "Study 52 (52_levant_palestinian_mesoscale/) adds a standalone alternative panel "
            "[alternatives/levant_modern.jsonl](alternatives/levant_modern.jsonl) carrying 10 diploid "
            "GLIMPSE2-imputed post-0 CE burials owned across medieval_mediterranean (I11094.AG, "
            "I11095.AG, R3361.SG), roman_anatolia (R12229.SG, R3359.SG, R3473.SG, syr013.SG), "
            "middle_east (I20703.AG, I20705.AG), and nubia_kulubnarti (I6326.AG) alongside 159 "
            "deduplicated public HGDP/SGDP modern genomes (after removing two chr22-identical SGDP "
            "BedouinB technical replicates S_BedouinB-1.DG = HGDP00616.DG and S_BedouinB-2.DG = "
            "HGDP00650.DG), 60 audited >= 8 cM ancIBD links, and 25 audited >= 8 cM modern entries "
            "(0 entries on CEU, Sardinian, Mozabite, or Druze; 0 double-overlap entries at >= 12 cM, "
            "so no main-panel promotion is included in this release). Companion context tables preserve "
            "official imputation-free hapROH (including 484.67 cM >= 4 cM in 8th-century Tell Qarassa "
            "Umayyad burial syr013.SG), phased African tracts, GP99 opposing-homozygote and raw "
            "transversion tract audits (including the Soqotra island coalescence pair I20705.AG × "
            "I20703.AG and the chr15:39.8-47.1 Mb four-way transitive haplotype clique across "
            "syr013.SG, R3359.SG, I11095.AG, and HGDP00649.DG), Discovery placements (12/22 seeded "
            "participants extending across 11 intervals), and dual-carrier same-locus concordance "
            "(2 non-duplicate BedouinB chromosome-1 loci across 4 participants, matched-reassignment "
            "null mean 0.099 loci, upper-tail p = 0.0500 across 2,000 draws).", "",
            "[Levant modern pedigrees](context/levant_modern/pedigrees.jsonl) · "
            "[Stage 2 ancIBD pair summary](context/levant_modern/stage2_ancibd_pair_summary.tsv) · "
            "[Stage 2 official hapROH](context/levant_modern/stage2_official_haproh_summary.tsv) · "
            "[Stage 2 tract audit](context/levant_modern/stage2_tract_audit.tsv) · "
            "[Discovery concordance](context/levant_modern/concordance_summary.tsv) · "
            "[Discovery placements](context/levant_modern/placements_summary.tsv)", ""])
    supp_files = supplemental.tables(files)
    if supp_files:
        links = " · ".join(f"[{Path(p).stem}]({p})" for p in supp_files)
        index.extend(["## Supplemental BAM-recovered lineage standard", "",
            "Canonical supplemental lineage tables under `context/supplemental/*.tsv` attach "
            "BAM-derived `method=markers` assignments alongside untouched archive records, with "
            "SHA-256 provenance, marker call locators, and calibrated support tiers (`supported` "
            "for high-QC calls, `reported` for moderate-QC calls, and flagged `uncertain` for "
            "low-QC calls). In the optional tree projection (`context/merged/projection.jsonl`), "
            "multi-origin systems declare explicit `origins` so archive and BAM-recovered calls "
            "compare on a single reference tree without altering source provenance.", "",
            "Supplemental lineage tables in this release: " + links, ""])
    if extensions.Y_CROSSWALK in files:
        cw_rows = table(files[extensions.Y_CROSSWALK])
        n_mapped = sum(r["status"] == "mapped" for r in cw_rows)
        n_unmapped = sum(r["status"] == "unmapped" for r in cw_rows)
        index.extend(["## Audited non-AADR / Poseidon Y-DNA projection crosswalk", "",
            "In `context/merged/projection.jsonl`, exact-name non-AADR/Poseidon archive Y calls "
            "matching `Yleaf YFull 14` verbatim (`2026_Sirak_Colombia`, `Carrión 2026`, Tàrrega "
            "`ROQ2`/`ROQ7`, and `Ghalichi 2026` `SHI004`) project directly via `observations` under "
            "an explicit `(archive, reported, None, None)` origin, while marker-anchored non-identical "
            f"labels (`{n_mapped}` mapped, `{n_unmapped}` conservatively unmapped) project via the "
            "SHA-256-pinned crosswalk table without modifying raw published archive strings. "
            "Calls carrying `*(x...)` negative exclusions remain flagged in the crosswalk so "
            "downstream branch hits can be audited against the preserved raw exclusion list.", "",
            f"[Audited Y-DNA crosswalk]({extensions.Y_CROSSWALK})", ""])
    if slavic_period and not legacy_index:
        files["README.md"] = release_readme(inventories, paths, files)
    else:
        files["README.md"] = "\n".join(index).encode()
    files["checksums.tsv"] = tsv([dict(file=f, bytes=len(data), sha256=digest(data))
                                  for f, data in sorted(files.items())])
    return files


def verify(folder, files=None):
    """Validate a copied folder offline or compare byte-for-byte with the sources."""
    if files is None:
        raw = {"manifest.tsv": (folder / "manifest.tsv").read_bytes(),
               "identities.tsv": (folder / "identities.tsv").read_bytes()}
        for row in table(raw["manifest.tsv"]):
            path = Path(row["file"])
            require(not path.is_absolute() and ".." not in path.parts, path)
            raw[row["file"]] = (folder / path).read_bytes()
        if lineages.PACIFIC_INPUTS in raw:
            raw[lineages.ARCHIVE] = (folder / lineages.ARCHIVE).read_bytes()
        if (folder / "maps.tsv").exists():
            raw["maps.tsv"] = (folder / "maps.tsv").read_bytes()
        files = assemble(raw)
        if folder.name == LEGACY_28_PANEL_RELEASE and (folder / "README.md").read_bytes() != files["README.md"]:
            files = assemble(raw, legacy_index=True)
    for path, expected in files.items():
        require((folder / path).read_bytes() == expected, f"Changed or incomplete file {path}")
    return digest(files["checksums.tsv"])


def publish(root, files):
    """Install a complete immutable generation first, then swap a single relative pointer."""
    current = root / "current"
    require(current.is_symlink() or not current.exists(), "current must be a managed symlink")
    key = digest(files["checksums.tsv"])
    folder = root / "releases" / key
    folder.parent.mkdir(exist_ok=True)
    if not folder.exists():
        with tempfile.TemporaryDirectory(dir=folder.parent) as d:
            tmp = Path(d)
            for name, data in files.items():
                path = tmp / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            verify(tmp, files)
            tmp.rename(folder)
    verify(folder, files)
    if current.resolve() == folder.resolve():
        return False
    new = root / (".next-" + uuid.uuid4().hex)
    new.symlink_to(folder.relative_to(root), target_is_directory=True)
    new.replace(current)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, default=HERE.parent, help="directory of source repositories")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="compare current with committed sources")
    mode.add_argument("--verify", type=Path, help="verify a release without source repositories")
    args = parser.parse_args()
    if args.verify:
        print("Verified", verify(args.verify))
        return
    if args.check:
        current = (HERE / "current").resolve()
        policy = manifest_policy((current / "manifest.tsv").read_bytes())
        print("Current", verify(current, assemble(collect(args.parent, pair_policy=policy))))
        return
    with (HERE / ".refresh.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        files = assemble(collect(args.parent))
        if publish(HERE, files):
            print("Published local collection", digest(files["checksums.tsv"]))
            print(files["counts.tsv"].decode().strip())


if __name__ == "__main__":
    main()
