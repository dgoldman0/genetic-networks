"""Build a portable, read-only union from committed genetic-network panels."""
import argparse
from collections import Counter, defaultdict
import csv
import fcntl
from hashlib import sha256
import io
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
import union_metadata
import akbari
import lead_replay
from panel_registry import PANELS, REGIONAL_ROLES, ALL_REGIONAL_ROLES, active_regions
from regional_sources import regional_rosters, check_family, check_intervals
from union_metadata import HISTORICAL_PROFILES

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


def person_networks(person):
    return person["source_networks"] if "source_networks" in person else person["networks"]


def rebind(data, source, merged, network="pacific", roster=None, deferred=None):
    """Carry reviewed historical context to identical profiles in this particular union."""
    require(network in {"pacific", "jewish"} or network in PANELS, "Unknown family context")
    regional = network in PANELS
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
    elif network == "akbari":
        require(not births and arms and not deferred, "Akbari reports means without birth bounds")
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


def check_context_hygiene(specs, files):
    lead_replay.check_hygiene(specs, files, table)


def compact_context(manifest):
    policies = {r.get("context_policy") for r in manifest}
    require(policies in ({None}, {lead_replay.POLICY}), "Unknown or mixed context policy")
    compact = policies == {lead_replay.POLICY}
    require(compact or not any(r.get("source_sha256") for r in manifest),
            "Source extracts require the compact context policy")
    return compact


def specifications():
    specs = table((HERE / "sources.tsv").read_bytes())
    require(len({r["file"] for r in specs}) == len(specs), "duplicate destination")
    require(regional_intervals.INPUTS <= {r["file"] for r in specs}, "Missing regional interval sources")
    contexts = {PACIFIC_ROLES, JEWISH_ROLES, EXPLORATORY_ROLES, LEVANT_MODERN_ROLES, *ALL_REGIONAL_ROLES.values()}
    for r in specs:
        require(r["role"] in {"main", "evidence", "alternative", "archive", "replay", "context"}, r)
        require(Path(r["repository"]).name == r["repository"], r)
        for k in ("path", "file"):
            p = Path(r[k])
            require(not p.is_absolute() and ".." not in p.parts and "work" not in p.parts, r)
            is_table = r["role"] == "context" and r["file"] not in contexts
            require(p.suffix == (".tsv" if is_table else ".jsonl"), r)
        if r["role"] == "context":
            lead_replay.check_name(r)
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
        # The study snapshot participates in source selection even though the release
        # ships only its digest and the separately reviewed current profile table.
        if any(r["repository"] == repo and r["file"] == family_review.INPUTS for r in specs):
            reg_paths.append(family_review.PROFILE_INPUT)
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
        row.update(source_sha256="", context_policy=lead_replay.POLICY)
        files[dest] = data
    lead_replay.compact(specs, files, table)
    files["manifest.tsv"] = tsv(specs)
    if family_review.INPUTS in files:
        snapshot = family_review.check_inputs(files, table)
        repository = "adna-cross-site-kinship"
        revision = pins[repository, False]
        raw = git(parent / repository, "show", revision + ":" + family_review.PROFILE_INPUT)
        require(digest(raw) == snapshot, "Changed frozen family profile input")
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
            for rname in group:
                if rname in PANELS and PANELS[rname].supplies_assessment:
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


def release_readme(inventories, paths, files, *, compact):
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
    if compact:
        lines.extend(["The combined lineage file includes all regional observations and holds. "
                      "For extracted screens, `source_line` identifies the original study row. "
                      "The [manifest](manifest.tsv) gives both the study and extract hashes.", ""])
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
    if "akbari.jsonl" in files:
        lines.append("- [Akbari capture measurements](context/akbari/measurements.tsv)"
                     " · [Identity exclusions](context/akbari/excluded.tsv)"
                     " · [Within-cohort holds](context/akbari/identity.tsv)"
                     " · [Imputed intervals and shorter comparisons](context/akbari_se/intervals.tsv)")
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
    manifest = table(files["manifest.tsv"])
    compact = compact_context(manifest)
    require(len({r["file"] for r in manifest}) == len(manifest), "Duplicate manifest destination")
    for meta in manifest:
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
    if compact:
        require(canonical and policy and lineages.PACIFIC_INPUTS in files and combined.TABLES <= files.keys(),
                "Compact context requires reviewed canonical lineages")
        lead_replay.check_sources(manifest, files, table)
        check_context_hygiene(manifest, files)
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
    regions = active_regions(main) if expanded else ()
    require(expanded or set(main) == {"pacific", "mediterranean", "jewish"}, "Review primary panel inventory")
    if "akbari" in main:
        files[HISTORICAL_PROFILES] = akbari.profiles(files, table, tsv)
    union_metadata.check(files, regions, table)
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
        measured = check_intervals(files, main, rosters, table)
    inventories.append(counts("merged", "union", panel))
    files["merged.jsonl"] = merged
    files["membership.tsv"] = tsv(people)
    files["counts.tsv"] = tsv(inventories)
    paths = {r["name"]: r["file"] for r in manifest if r["role"] != "context"}
    paths["merged"] = "merged.jsonl"
    if PACIFIC_ROLES in files:
        files[MERGED_ROLES] = rebind(files[PACIFIC_ROLES], main["pacific"][2], panel)
    if JEWISH_ROLES in files or EXPLORATORY_ROLES in files:
        require(alternative and PACIFIC_ROLES in files and JEWISH_ROLES in files
                and EXPLORATORY_ROLES in files, "Incomplete family release")
        deferred = {pair: name for name in regions for pair in PANELS[name].deferred_pairs}
        files[MERGED_ROLES] += jewish_context(files, main["jewish"][2], alternative, panel,
                                              approved, pac, med, deferred=deferred)
    if expanded:
        for name, path in reg_roles.items():
            source = main[name][2]
            bound = rebind(files[path], source, panel, name, rosters[name])
            check_family(name, files, bound, rosters[name], table, measured[name])
            files[MERGED_ROLES] += bound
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
                and review_files == {m["file"] for m in manifest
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
                panel, files[MERGED_ROLES], files, manifest, table,
                regions if expanded else ())
        if family_layer:
            family_review.check_inputs(files, table)
        if STUDY66_DATE_OVERRIDES in files:
            ov_rows = table(files[STUDY66_DATE_OVERRIDES])
            calendar = "context/study71_calendar/calendar.tsv"
            if calendar in files:
                # Only five dated corrections were reviewed for use in selection.
                # Keep the reservoir-offset sensitivity row as source context.
                require(digest(files[calendar]) ==
                        "abd99d34ad86d7837d2b157e98455d274f6c1cd61d1bcb755dfcfb097c96e442",
                        "Changed Study 71 calendar supplement")
                dated = {"XingyiM2.SG", "XingyiM3.AG", "XingyiM5.AG", "XingyiM19.SG", "QLSZ2.AG"}
                added = [row for row in table(files[calendar]) if row["person"] in dated]
                require(len(added) == len(dated), "Missing Study 71 calendar rows")
                ov_rows.extend(added)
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
            union_metadata.check_profiles(table(files[HISTORICAL_PROFILES]), panel.people)
    if regional_intervals.INPUTS & files.keys():
        require(policy and pair_reviews.OUTPUT in files, "Regional intervals require pair reviews")
        files[regional_intervals.OUTPUT] = regional_intervals.build(
            panel, files[pair_reviews.OUTPUT], files, manifest, table)
    # Earlier portable releases predate the fourth archive manifest and lineage extract.
    if lineages.PACIFIC_INPUTS in files or lineages.ARCHIVE in files:
        require(expanded and lineages.PACIFIC_INPUTS in files and lineages.ARCHIVE in files,
                "Incomplete regional lineage inputs")
        lineages.build(files, main, rosters, panel, table, tsv, standalone=canonical,
                       extra_holds=extra_holds, maternal_flags=maternal_flags, compact=compact)
    if combined.TABLES & files.keys():
        require(lineages.COUNTS in files and (compact or lineages.MAPPING in files),
                "Missing regional lineage sources")
        all_panels = {n: main[n][2] for n in lineages.active_networks(main)}
        all_panels["jewish"] = main["jewish"][2]
        combined.build(files, main["jewish"][2], alternative, panel, rosters["jewish"], approved, table, tsv,
                       main_panels=all_panels, rosters=rosters, standalone=canonical, extra_holds=extra_holds)
    if compact or ("slavic_period" in main and not legacy_index):
        files["README.md"] = release_readme(inventories, paths, files, compact=compact)
    else:
        from legacy_index import render
        files["README.md"] = render(inventories, paths, files, main, table)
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
        # A copied release can have any directory name. Its index format follows its content.
        legacy = digest((folder / "checksums.tsv").read_bytes()) == LEGACY_28_PANEL_RELEASE
        files = assemble(raw, legacy_index=legacy)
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
