"""Collect the Jewish handoff and map five primary sources into one historical search."""
from hashlib import sha256
import extensions
import regional_lineages as regional
import supplemental_lineages as supplemental
from schema_v1 import decode, require

BASE = "context/jewish/"
TABLES = {BASE + name + ".tsv" for name in (
    "lineage_annotations", "lineage_inputs", "lineage_observations", "lineage_bindings",
    "lineage_counts", "lineage_connections", "erfurt_reviews", "erfurt_labels", "erfurt_overlap")}
BINDINGS = {"jewish.jsonl": ("pedigrees.jsonl", "lineages.jsonl"),
            "alternatives/jewish-exploratory.jsonl": ("exploratory.jsonl", "exploratory_lineages.jsonl")}
MAPPING = "context/merged/lineages.jsonl"
COUNTS = "context/merged/lineage_counts.tsv"
SUPP = "pallares_2026_s1_zip"
SUPP_SOURCE = "PRJEB107193 doi:10.3390/genes17030358 supplement"
SUPP_HASH = "49cfcf5abde6aedeea2e628beef3883190995ae172f4ccea3438b3b11a8b3ff9"
EXTRACT = "6c82350ff253145fb790179aa76080df71665d3d4663898d61d34e9a10992298"
NORWICH_EXTRACT = "8233f1153de6845b0c4d6a64b023e9dc5af32e9863d1cc4fa9ea6648326251ac"
NORWICH_SB604_EXTRACT = "814fa683bef9b67b5e0cdf238856bf7199d9f67f2ffd3ff3ed6d625b7c43bc75"
NORWICH_SB604_ROQ12_EXTRACT = "5e1032b7baebd79320975a5d8fdc614f85e9eb24b143b05288b75ca407b515dd"
NORWICH_IDS = frozenset({"SB605.SG", "SB676.SG"})
NORWICH_SB604_IDS = frozenset({"SB604.SG", "SB605.SG", "SB676.SG"})


def digest(data):
    return sha256(data).hexdigest()


def source_calls(files, roster, table):
    norwich_sb604 = NORWICH_SB604_IDS <= roster.keys()
    norwich_roq12 = norwich_sb604 and "ROQ12" in roster
    norwich = NORWICH_IDS <= roster.keys()
    annotations = files[BASE + "lineage_annotations.tsv"]
    expected_extract = (
        NORWICH_SB604_ROQ12_EXTRACT if norwich_roq12 else
        (NORWICH_SB604_EXTRACT if norwich_sb604 else (NORWICH_EXTRACT if norwich else EXTRACT))
    )
    require(digest(annotations) == expected_extract, "Changed Jewish lineage extract")
    rows = table(annotations)
    archive = {r["genetic_id"]: r for r in rows}
    require(len(rows) == len(archive) and archive.keys() == roster.keys(), "Jewish lineage roster")
    refs = table(files[BASE + "lineage_inputs.tsv"])
    inputs = {r["input_id"]: r for r in refs}
    require(len(inputs) == len(refs), "Repeated lineage input")
    for key, source, checksum in [(regional.ANNOTATION, regional.ACCESSION, regional.SHA256),
                                  (SUPP, SUPP_SOURCE, SUPP_HASH)]:
        require(inputs[key]["public_source_accession"] == source and inputs[key]["sha256"] == checksum,
                "Jewish lineage provenance")
    fam_prefix = "network_registry/norwich_release/outputs/family/" if norwich else "modern_placement/13_family_evidence/outputs/"
    for name in ("people.tsv", "relationships.tsv", "pedigrees.jsonl", "exploratory.jsonl", "inputs.tsv"):
        ref = inputs[fam_prefix + name]
        require(ref["sha256"] == digest(files[BASE + name]), "Outdated Jewish lineage input " + name)
    expected = []
    for who, row in sorted(archive.items()):
        p = roster[who]
        supplement = p["source"] == "PRJEB107193"
        require(row["input_id"] == (SUPP if supplement else regional.ANNOTATION)
                and row["assessment"].lower() == "pass"
                and all(p[k] == row[k] for k in ("master_id", "assay"))
                and p["sex"] == {"U": "?", "F": "F", "M": "M"}.get(row["sex"])
                and p["warning"] == row["warnings"], "Jewish assay or quality " + who)
        if not supplement:
            expected.extend(regional.observations(who, row, ignore_library_y_manual=norwich_roq12))
            continue
        for system in ("mt", "Y"):
            y = system == "Y"
            if y and row["sex"] != "M":
                continue
            expected.append(dict(kind="observation", person=who, system=system, assay=row["assay"],
                source=SUPP_SOURCE + (" Table S10" if y else " Table S6"), source_sha256=SUPP_HASH,
                id=f"{who}/{system}", method="archive", branch=row[system.lower()],
                resolution="published Yleaf label" if y else "published mtDNA label",
                tree=None, version=None, support="reported", flags=[]))
    calls = table(files[BASE + "lineage_observations.tsv"])
    for row in calls:
        row["flags"] = decode(row["flags"])
        for key in ("branch", "tree", "version"):
            if row[key] == "..":
                row[key] = None
    require(calls == expected, "Jewish observations disagree with the reviewed sources")
    return calls


def check_context(files, table, calls, roster):
    lookup = {(r["person"], r["system"]): r for r in calls}
    def finding(a, b, system):
        x, y = lookup.get((a, system)), lookup.get((b, system))
        if not x or not y:
            return "missing"
        if x["flags"] or y["flags"] or not (x["branch"] and y["branch"]):
            return "unresolved"
        return "label_only" if x["branch"] == y["branch"] else "different_label"

    relationships = table(files[BASE + "relationships.tsv"])
    connections = table(files[BASE + "lineage_connections.tsv"])
    require(len(relationships) == len(connections), "Incomplete Jewish lineage connections")
    for r, pair in zip(relationships, connections):
        require(all(r[k] == pair[k] for k in ("a", "b", "family", "parent", "evidence", "genome",
                 "replicated", "main_segments", "exploratory_segments")) and
                all(pair[s] == finding(r["a"], r["b"], s) for s in ("Y", "mt")),
                "Jewish comparison disagreement")
        for mode in ("main", "exploratory"):
            contact = r["evidence"] not in ("measured_only", "time_review") or int(r[mode+"_segments"]) > 0
            require(pair[mode+"_contact"] == str(int(contact)), "Changed Jewish contact")
    labels = table(files[BASE + "erfurt_labels.tsv"])
    norwich_set = NORWICH_SB604_IDS if (NORWICH_SB604_IDS <= roster.keys()) else NORWICH_IDS
    erfurt = {who for who, r in roster.items()
              if r["root"] == "1" and r["source"] != "PRJEB107193" and who not in norwich_set}
    require(len(labels) == len(erfurt) and {r["person"] for r in labels} == erfurt,
            "Erfurt publication inventory")
    archive = {r["genetic_id"]: r for r in table(files[BASE + "lineage_annotations.tsv"])}
    for r in labels:
        a = archive[r["person"]]
        require((r["archive_mt"], r["archive_Y"], r["assay"]) == (a["mt"], a["y"], a["assay"]) and
                r["status"] == "publication_context_only", "Changed Erfurt archive labels")
    reviews = table(files[BASE + "erfurt_reviews.tsv"])
    overlap = table(files[BASE + "erfurt_overlap.tsv"])
    require(len(reviews) == 5 and all({r["a"], r["b"]} <= erfurt for r in reviews)
            and len(overlap) == 4 and all({r["a"], r["via"], r["b"]} <= erfurt
            and r["continuous"] == "0" and r["chrom"] == "5" for r in overlap), "Erfurt review changed")


def build(files, panel, alt, merged, roster, approved, table, tsv, main_panels=None, rosters=None,
          *, standalone=False, extra_holds=()):
    require(TABLES <= files.keys(), "Incomplete Jewish lineage handoff")
    calls = source_calls(files, roster, table)
    check_context(files, table, calls, roster)
    supp_jewish = []
    if main_panels is not None and supplemental.tables(files):
        supp_by_panel, _ = supplemental.load(files, main_panels, table, rosters=rosters)
        for obs in supp_by_panel.get("jewish", ()):
            require(obs["system"] != "Y" or roster[obs["person"]]["sex"] != "F",
                    "Supplemental Y call on female profile " + obs["person"])
            supp_jewish.append(obs)
    all_jewish_calls = calls + supp_jewish
    bindings = table(files[BASE + "lineage_bindings.tsv"])
    require(len(bindings) == len(BINDINGS) and {r["panel"] for r in bindings} == BINDINGS.keys(),
            "Missing lineage binding")
    for r in bindings:
        name = r["panel"]
        source = panel if name == "jewish.jsonl" else alt
        family, target = BINDINGS[name]
        require((r["family"], r["lineages"]) == (family, target)
                and source.digest == r["release"] == digest(files[name])
                and r["family_sha256"] == digest(files[BASE + family]), "Outdated lineage binding")
        arch_data = regional.jsonl(source, calls)
        require(digest(arch_data) == r["lineage_sha256"], "Changed Jewish companion")
        files[BASE + target] = regional.jsonl(source, all_jewish_calls) if supp_jewish else arch_data

    require(panel.people.keys() == {w for w, p in merged.people.items()
            if "jewish" in p.get("source_networks", p.get("networks", ()))}
            and not panel.reserved, "Jewish lineage membership")
    if not standalone:
        mapped = [decode(line) for line in files[regional.MAPPING].decode().splitlines()][1:]
        mapped.append(dict(kind="mapping", network="jewish", source_release=panel.digest,
                           target_release=merged.digest, people={w: w for w in roster},
                           source="membership.tsv", source_sha256=digest(files["membership.tsv"])))
        files[MAPPING] = regional.jsonl(merged, mapped)
    prior, holds = [], []
    for name in regional.active_networks(files):
        for r in map(decode, files[regional.path(name)].decode().splitlines()[1:]):
            (holds if r["kind"] == "hold" else prior).append(r)
    seen_holds = {tuple(sorted((h["a"], h["b"]))) for h in holds}
    for h in extra_holds:
        pair = tuple(sorted((h["a"], h["b"])))
        if pair not in seen_holds:
            seen_holds.add(pair)
            holds.append(h)
    def index_records(rows):
        by_key, archive = {}, {}
        for r in rows:
            key = (r["source_sha256"], r["id"])
            require(key not in by_key, "Repeated lineage observation key")
            by_key[key] = r
            if r["method"] == "archive":
                ps = (r["person"], r["system"])
                require(ps not in archive, "Repeated source person and system")
                archive[ps] = r
        return by_key, archive

    first_all, first_arch = index_records(prior)
    second_all, second_arch = index_records(all_jewish_calls)
    repeats = first_arch.keys() & second_arch.keys()
    require({who for who, _ in repeats} == approved.keys() and
            all(first_arch[k] == second_arch[k] for k in repeats), "Conflicting shared lineage observation")
    require(all(first_all[k] == second_all[k] for k in first_all.keys() & second_all.keys()),
            "Conflicting shared lineage observation")
    combined = list((first_all | second_all).values())
    require(len({(r["source_sha256"], r["id"]) for r in combined}) == len(combined) and
            {r["person"] for r in combined} == merged.people.keys(), "Ambiguous lineage identity")
    if standalone:
        sorted_combined = sorted(combined, key=lambda r: (r["person"], r["system"], r["id"]))
        sorted_holds = sorted(holds, key=lambda r: (min(r["a"], r["b"]), max(r["a"], r["b"]), r["source"]))
        files[MAPPING] = regional.jsonl(merged, sorted_combined + sorted_holds)
    summaries = []
    for name, group, held, exports in (("regional", prior, holds, len(prior)),
                                       ("jewish", all_jewish_calls, [], len(all_jewish_calls)),
                                       ("combined", combined, holds, len(prior) + len(all_jewish_calls))):
        row = regional.coverage(name, {r["person"] for r in group}, group, held)
        summaries.append(dict(row, distinct_records=len(group), exports=exports))
        if name == "jewish":
            arch_row = regional.coverage(name, {r["person"] for r in calls}, calls, [])
            groups = [arch_row]
            norwich_sb604 = NORWICH_SB604_IDS <= roster.keys()
            norwich = NORWICH_IDS <= roster.keys()
            norwich_set = NORWICH_SB604_IDS if norwich_sb604 else NORWICH_IDS
            parts = ("erfurt", "tarrega", "norwich", "comparison") if norwich else ("erfurt", "tarrega", "comparison")
            for part in parts:
                ids = {w for w, p in roster.items() if part == ("comparison" if p["root"] == "0" else
                       "norwich" if w in norwich_set else
                       "tarrega" if p["source"] == "PRJEB107193" else "erfurt")}
                groups.append(regional.coverage(part, ids, [r for r in calls if r["person"] in ids], []))
            require(tsv(groups) == files[BASE + "lineage_counts.tsv"], "Jewish lineage counts changed")
    files[COUNTS] = tsv(summaries)
    if extensions.TREES in files:
        extensions.projection(files, merged, combined, table)
