"""Portable supplemental-lineage standard for BAM-recovered Y and mtDNA calls."""
from hashlib import sha256
import re

from schema_v1 import decode, require

PREFIX = "context/supplemental/"
COLUMNS = (
    "genetic_id", "master_id", "system", "assay", "method", "branch",
    "tree", "version", "resolution", "support", "flags",
    "source_accession", "source_run", "source_sha256",
    "build", "orientation", "supporting_ref", "conflicting_ref",
    "missing_ref", "callable_ref", "qc_tier",
)
SHA_RE = re.compile(r"[0-9a-f]{64}")


def tables(files):
    """Return sorted supplemental lineage TSV paths present in a release or file map."""
    return sorted(k for k in files if k.startswith(PREFIX) and k.endswith(".tsv"))


def _text(value, label):
    require(isinstance(value, str) and value.strip() and value.isprintable(), label)
    return value.strip()


def load(files, panels, table, rosters=None):
    """Validate canonical supplemental lineage TSVs and bind matching rows to owning panels."""
    paths = tables(files)
    if not paths:
        return {}, []
    owners = {}
    for name, panel in panels.items():
        for who, profile in panel.people.items():
            if name == "jewish" and who in owners:
                continue
            require(who not in owners, "Repeated regional profile " + who)
            owners[who] = (name, profile)

    by_panel = {name: [] for name in panels}
    seen_ps = set()
    summaries = []
    for path in paths:
        raw = files[path]
        file_sha = sha256(raw).hexdigest()
        rows = table(raw)
        require(rows and tuple(rows[0].keys()) == COLUMNS, "Invalid supplemental lineage header " + path)
        attached = supported = reported = uncertain = flagged = 0
        seen_in_file = set()
        for row in rows:
            gid = _text(row["genetic_id"], "Invalid supplemental genetic_id")
            mid = _text(row["master_id"], "Invalid supplemental master_id")
            system = row["system"]
            require(system in ("Y", "mt"), "Invalid supplemental lineage system " + gid)
            require((gid, system) not in seen_in_file, "Duplicate supplemental row " + gid)
            seen_in_file.add((gid, system))
            assay = _text(row["assay"], "Invalid supplemental assay " + gid)
            method = row["method"]
            require(method in ("archive", "markers"), "Invalid supplemental method " + gid)
            support = row["support"]
            require(support in ("reported", "supported", "uncertain"), "Invalid supplemental support " + gid)
            raw_branch = row["branch"].strip()
            if raw_branch == "..":
                branch = None
                require(support == "uncertain", "Missing supplemental branch must be uncertain " + gid)
            else:
                low = raw_branch.lower()
                require(raw_branch.isprintable() and raw_branch[:1].isupper()
                        and low not in {"..", ".", "na", "unknown", "?", "-"}
                        and not low.startswith("n/a"), "Invalid supplemental branch " + gid)
                branch = raw_branch
            raw_tree, raw_ver = row["tree"].strip(), row["version"].strip()
            if raw_tree == ".." and raw_ver == "..":
                tree, version = None, None
            else:
                tree = _text(raw_tree, "Invalid supplemental tree " + gid)
                version = _text(raw_ver, "Invalid supplemental version " + gid)
            resolution = _text(row["resolution"], "Invalid supplemental resolution " + gid)
            flags = decode(row["flags"])
            require(isinstance(flags, list) and all(isinstance(f, str) and f.strip() for f in flags)
                    and len(set(flags)) == len(flags), "Invalid supplemental flags " + gid)
            source_acc = _text(row["source_accession"], "Invalid supplemental source_accession " + gid)
            source_run = _text(row["source_run"], "Invalid supplemental source_run " + gid)
            source_sha = row["source_sha256"].strip()
            require(SHA_RE.fullmatch(source_sha), "Invalid supplemental source_sha256 " + gid)
            _text(row["qc_tier"], "Invalid supplemental qc_tier " + gid)

            marker_fields = ("build", "orientation", "supporting_ref", "conflicting_ref",
                             "missing_ref", "callable_ref")
            if row["build"].strip() == "..":
                require(all(row[k].strip() == ".." for k in marker_fields),
                        "Incomplete supplemental marker fields " + gid)
                markers = None
            else:
                require(all(row[k].strip() not in ("", "..") for k in marker_fields),
                        "Missing supplemental marker provenance " + gid)
                markers = dict(
                    source=source_acc,
                    source_sha256=source_sha,
                    build=_text(row["build"], "Invalid marker build " + gid),
                    orientation=_text(row["orientation"], "Invalid marker orientation " + gid),
                    supporting=_text(row["supporting_ref"], "Invalid supporting_ref " + gid),
                    conflicting=_text(row["conflicting_ref"], "Invalid conflicting_ref " + gid),
                    missing=_text(row["missing_ref"], "Invalid missing_ref " + gid),
                    callable=_text(row["callable_ref"], "Invalid callable_ref " + gid),
                )

            if gid not in owners:
                continue
            require((gid, system) not in seen_ps, "Conflicting supplemental recovery " + gid)
            seen_ps.add((gid, system))
            owner, profile = owners[gid]
            owner_mid = profile.get("master_id")
            if owner_mid is None and rosters and owner in rosters and gid in rosters[owner]:
                owner_mid = rosters[owner][gid]["master_id"]
            require(owner_mid == mid and profile.get("assay") == assay,
                    "Supplemental identity or assay mismatch " + gid)
            obs = dict(
                kind="observation",
                person=gid,
                system=system,
                assay=assay,
                source=f"{source_acc} ({source_run})",
                source_sha256=file_sha,
                id=f"{gid}/{system}/{source_run}",
                method=method,
                branch=branch,
                resolution=resolution,
                tree=tree,
                version=version,
                support=support,
                flags=flags,
            )
            if markers is not None:
                obs["markers"] = markers
            by_panel[owner].append(obs)
            attached += 1
            if flags:
                flagged += 1
            if support == "supported":
                supported += 1
            elif support == "reported":
                reported += 1
            else:
                uncertain += 1

        require(attached > 0, "Supplemental table matched no active regional profiles " + path)
        summaries.append(dict(
            file=path, rows=len(rows), attached=attached,
            supported=supported, reported=reported, uncertain=uncertain, flagged=flagged,
        ))
    for name in by_panel:
        by_panel[name].sort(key=lambda r: (r["person"], r["system"], r["id"]))
    return by_panel, summaries
