"""Portable archive observations for the reviewed regional panels."""
import csv
from hashlib import sha256
import io

from schema_v1 import decode, encode, require
import supplemental_lineages as supplemental

from lineage_sources import DEFAULT_FEMALE_Y_MISSING, DEFAULT_MISSING_LINEAGES, ExternalSource
from panel_registry import PANEL_EXTERNAL_SOURCES, active_networks
from union_metadata import ARCHIVE

PACIFIC_INPUTS = "context/pacific/inputs.tsv"
MAPPING = "context/merged/regional_lineages.jsonl"
COUNTS = "context/lineage_counts.tsv"
ANNOTATION = "v66.p1_1240K.aadr.PUB.anno"
ACCESSION = "AADR v66.p1 doi:10.7910/DVN/FFIDCW"
SHA256 = "4a8e15d0b8d5a8bd6c929ccab7ff83a17091dc91b5e0d8015d9896dd9a5f7f7a"
SEX_MAP = {"U": "?", "F": "F", "M": "M", "U (XXY)": "?", "M (XYY)": "?", "F (XXX)": "?", "U (X0)": "?"}
# Audited AADR v66.p1 clerical typos where col 36 (y_manual) repeats a verbatim token from col 45 (Libraries).
# Pinned strictly to SHA256; activated only for opted-in releases and checked against col 45 during --annotation verification.
AADR_V66P1_LIBRARY_Y_MANUAL = frozenset({
    ("SB604.SG", "SB604A2_S2_L002"),
    ("SB676.SG", "SB676_S1_L004"),
})
# Audited AADR v66.p1 auto-Y miscalls disproven by direct BAM YFull pileups in context/supplemental/.
# Pinned strictly to SHA256; activated only when the matching supplemental recovery table is present.
AADR_V66P1_BAM_REFUTED_Y = {
    ("LAK009.AG", "R-S16185"): (
        "context/supplemental/study66_lak009_y.tsv",
        "Audited AADR v66.p1 auto-Y miscall refuted by ERR10036376 BAM (I-Z58; 0/50 R1, 0/16 R1b, 0/2 R-S16185)",
    ),
}


# Zero-based columns in this specific public archive, independent of genotype row order.
COLUMNS = {"genetic_id": 0, "master_id": 2, "assay": 21, "sex": 30, "y": 34,
           "y_isogg": 35, "y_manual": 36, "mt": 38, "assessment": 47, "warnings": 48}


def extract(annotation, people):
    """Reproduce the reviewed subset from the public annotation file on explicit request."""
    data = annotation.read_bytes()
    require(sha256(data).hexdigest() == SHA256, "Different public annotation file")
    selected = {}
    for row in csv.reader(io.StringIO(data.decode(), newline=""), delimiter="\t", strict=True):
        if row and row[0].strip() in people:
            person = row[0].strip()
            require(person not in selected, "Duplicate archive assay " + person)
            selected[person] = {field: row[i].strip() for field, i in COLUMNS.items()}
    require(selected.keys() == people, "Missing archive assays")
    return [selected[key] for key in sorted(selected)]


def path(name):
    return f"context/{name}/lineages.jsonl"


def jsonl(panel, rows):
    header = dict(kind="lineages", schema=1, release=panel.digest)
    return "".join(encode(row) + "\n" for row in [header, *rows]).encode()


def observations(person, row, *, ignore_library_y_manual=False, active_supplemental=()):
    """Preserve archive resolution and uncertainty, with one record per system."""
    require(row["sex"] in SEX_MAP and row["assessment"] in ("Pass", "MERGE_PASS", "PROVISIONAL_PASS"),
            "Review archive status for " + person)
    require(row["sex"] != "F" or row["y"] in ("n/a (female)", ".."), "Review Y record " + person)
    for system in ("mt", "Y"):
        if system == "Y" and row["sex"] != "M":
            continue
        value = row[system.lower()]
        sex_y_anomaly = system == "Y" and value == "n/a (female)"
        rcrs_mt = system == "mt" and value == "rCRS"
        branch = None if (sex_y_anomaly or rcrs_mt or value in ("..", "NA", "n/a (<2x)")) else value
        require(branch is None or (branch.isprintable() and branch[:1].isupper()),
                "Unknown archive code for " + person)
        flags = []
        if row["assessment"] != "Pass":
            flags.append(row["assessment"])
        if row["warnings"] != "..":
            flags.append(row["warnings"])
        if row["sex"] not in ("M", "F", "U"):
            flags.append("Archive sex annotation " + row["sex"])
        if system == "Y" and row["y_manual"] != "..":
            is_exempt_lib = (
                ignore_library_y_manual
                and value == ".."
                and (person, row["y_manual"]) in AADR_V66P1_LIBRARY_Y_MANUAL
            )
            if not is_exempt_lib:
                flags.append("Review manual Y annotation " + row["y_manual"])
        if system == "Y" and (person, value) in AADR_V66P1_BAM_REFUTED_Y:
            supp_path, flag_msg = AADR_V66P1_BAM_REFUTED_Y[(person, value)]
            if supp_path in active_supplemental:
                flags.append(flag_msg)
        if sex_y_anomaly:
            flags.append("Archive Y column reports n/a (female) for M")
        if rcrs_mt:
            flags.append("Archive mtDNA label rCRS")
        yield dict(kind="observation", person=person, system=system, assay=row["assay"],
                   source=ACCESSION + " " + ANNOTATION, source_sha256=SHA256,
                   id=f"{person}/{system}", method="archive", branch=branch,
                   resolution="automatic terminal notation" if system == "Y" else "archive mtDNA label",
                   tree="YFull" if system == "Y" else None, version="12.03" if system == "Y" else None,
                   support="reported" if branch else "uncertain", flags=flags)


def is_provisional_lineage(value):
    low = value.lower()
    return (
        low.startswith("possibly ")
        or "likely" in low
        or "(?)" in value
        or value.endswith("?")
    )


def poseidon_observations(
    person,
    row,
    *,
    source,
    source_sha256,
    label="Poseidon",
    valid_assessments=("Pass",),
    y_resolution="published Y label",
    mt_resolution="published mtDNA label",
    tree=None,
    version=None,
    multi_y_flag_prefix="Multi-branch Y assignment",
    female_y_codes=DEFAULT_FEMALE_Y_MISSING,
    missing_codes=DEFAULT_MISSING_LINEAGES,
):
    """Preserve non-AADR / Poseidon lineage calls conservatively with uniform QC flags."""
    require(row["sex"] in ("M", "F", "U") and row["assessment"] in valid_assessments,
            f"Review {label} status for " + person)
    require(row["sex"] != "F" or row["y"].strip() in female_y_codes,
            f"Review {label} Y record " + person)
    for system in ("mt", "Y"):
        if system == "Y" and row["sex"] != "M":
            continue
        value = row[system.lower()].strip()
        multi_y = system == "Y" and ";" in value
        provisional = (not multi_y) and is_provisional_lineage(value)
        branch = None if (multi_y or provisional or value in missing_codes) else value
        require(branch is None or (branch.isprintable() and branch[:1].isupper()),
                f"Unknown {label} lineage code for " + person + ": " + value)
        flags = []
        if row.get("warnings", "") not in ("", ".."):
            flags.append(row["warnings"])
        if multi_y:
            flags.append(f"{multi_y_flag_prefix}: {value}")
        if provisional:
            flags.append(f"Provisional {system} assignment: {value}")
        yield dict(kind="observation", person=person, system=system, assay=row["assay"],
                   source=source, source_sha256=source_sha256,
                   id=f"{person}/{system}", method="archive", branch=branch,
                   resolution=y_resolution if system == "Y" else mt_resolution,
                   tree=tree if system == "Y" else None,
                   version=version if system == "Y" else None,
                   support="reported" if branch else "uncertain", flags=flags)


def external_observations(person, row, spec: ExternalSource):
    """Emit lineage observations using a registered ExternalSource specification."""
    return poseidon_observations(
        person,
        row,
        source=spec.source,
        source_sha256=spec.source_sha256,
        label=spec.label,
        valid_assessments=spec.valid_assessments,
        y_resolution=spec.y_resolution,
        mt_resolution=spec.mt_resolution,
        tree=spec.tree,
        version=spec.version,
        multi_y_flag_prefix=spec.multi_y_flag_prefix,
        female_y_codes=spec.female_y_codes,
        missing_codes=spec.missing_codes,
    )


def validate(name, roster, members, archive, records, non_aadr_people=()):
    births = {r["person"]: r["sex"] for r in records if r["kind"] == "birth"}
    if name == "akbari":
        require(not births and set(non_aadr_people) == members.keys() and
                all(r["sex"] in {"M", "F", "U"} and not r["early"] and not r["late"]
                    for r in roster.values()), "Akbari roster or calendar bounds")
        return
    require(births.keys() == members.keys(), name + " lineage birth records")
    for person, profile in members.items():
        source = roster[person]
        if person in non_aadr_people:
            require(births[person] == SEX_MAP.get(source["sex"], source["sex"]),
                    "Non-AADR sex mismatch " + person)
            continue
        row = archive[person]
        fields = {"master_id": "master_id", "sex": "sex", "assessment": "assessment"}
        if name == "pacific":
            fields.update(mt="mt_haplo", y="y_haplo")
            require(profile["assay"] == person and profile["review"] == row["assessment"],
                    "Pacific assay or review " + person)
        else:
            fields.update(mt="mt", y="y", assay="assay", warnings="warnings")
        require(births[person] == SEX_MAP.get(row["sex"], row["sex"]) and all(row[k] == source[v] for k, v in fields.items()),
                "Archive lineage mismatch " + person)


def coverage(name, people, calls, holds):
    reported = [r for r in calls if r["branch"]]
    clear = [r for r in reported if not r["flags"]]
    systems_present = {(r["person"], r["system"]) for r in calls}
    systems_reported = {(r["person"], r["system"]) for r in reported}
    return dict(panel=name, people=len(people), any_reported=len({r["person"] for r in reported}),
                y_reported=len({r["person"] for r in reported if r["system"] == "Y"}),
                mt_reported=len({r["person"] for r in reported if r["system"] == "mt"}),
                any_unflagged=len({r["person"] for r in clear}),
                y_unflagged=len({r["person"] for r in clear if r["system"] == "Y"}),
                mt_unflagged=len({r["person"] for r in clear if r["system"] == "mt"}),
                missing_calls=len(systems_present - systems_reported), held_pairs=len(holds))


def regional_view(merged, records):
    """Select regional people and holds from the standalone combined lineage file."""
    regional = {who for who, person in merged.people.items()
                if set(person["source_networks"]) - {"jewish"}}
    header, *rows = records
    require(header == dict(kind="lineages", schema=1, release=merged.digest),
            "Regional view requires combined lineages for this panel")
    require(all(r["kind"] in ("observation", "hold") for r in rows),
            "Regional view requires standalone observations")
    return [header, *(r for r in rows if (
        r["person"] in regional if r["kind"] == "observation"
        else r["a"] in regional and r["b"] in regional))]


def build(files, main, rosters, merged, table, tsv, *, standalone=False, extra_holds=(),
          maternal_flags=None, compact=False):
    """Use reviewed roster identities only. A shared profile gets one regional source."""
    pending_mt = dict(maternal_flags or {})
    raw = files[ARCHIVE]
    nets = active_networks(main)
    rows = table(raw)
    archive = {r["genetic_id"]: r for r in rows}
    seen, seen_aadr, mappings, summaries, all_calls, all_holds = set(), set(), [], [], [], []
    membership_hash = sha256(files["membership.tsv"]).hexdigest()
    all_panels = {n: main[n][2] for n in nets}
    if "jewish" in main:
        all_panels["jewish"] = main["jewish"][2]
    supp_by_panel, _ = supplemental.load(files, all_panels, table, rosters=rosters)
    active_supp = frozenset(supplemental.tables(files))
    for name in nets:
        inputs = table(files[f"context/{name}/inputs.tsv"])
        refs = [(r["public_source_accession"], r["sha256"]) for r in inputs if r["input_id"] == ANNOTATION]
        require(refs == [(ACCESSION, SHA256)], name + " annotation provenance")
        panel_specs = PANEL_EXTERNAL_SOURCES.get(name, ())
        for spec in panel_specs:
            for input_id, accession, digest_sha in spec.required_inputs:
                ext_refs = [(r["public_source_accession"], r["sha256"])
                            for r in inputs if r["input_id"] == input_id]
                require(ext_refs == [(accession, digest_sha)], f"{name} {spec.label} provenance")
        panel = main[name][2]
        people = panel.people
        spec_by_dataset = {spec.dataset: spec for spec in panel_specs}
        non_aadr = {w for w in people if rosters[name][w].get("source_dataset") in spec_by_dataset}
        aadr_people = people.keys() - non_aadr
        require(not panel.reserved and seen.isdisjoint(people) and aadr_people <= archive.keys()
                and non_aadr.isdisjoint(archive.keys()),
                "Review regional lineage membership " + name)
        seen.update(people)
        seen_aadr.update(aadr_people)
        records = [decode(line) for line in files[f"context/{name}/pedigrees.jsonl"].decode().splitlines()]
        validate(name, rosters[name], people, archive, records, non_aadr)
        births = {r["person"]: r["sex"] for r in records if r["kind"] == "birth"}
        if name == "akbari":
            births = {w: r["sex"] for w, r in rosters[name].items()}
        calls = [
            r for who in sorted(people)
            for r in (
                external_observations(
                    who, rosters[name][who], spec_by_dataset[rosters[name][who]["source_dataset"]]
                )
                if who in non_aadr
                else observations(who, archive[who], active_supplemental=active_supp)
            )
        ]
        # These warnings concern the original mitochondrial labels only.
        for obs in calls:
            who = obs["person"]
            if obs["system"] == "mt" and who in pending_mt:
                owner, branch, warning = pending_mt.pop(who)
                require(owner == name and obs["method"] == "archive" and obs["branch"] == branch,
                        f"Maternal review does not match archive {who}")
                obs["flags"].append(warning)
        for obs in supp_by_panel.get(name, ()):
            require(obs["system"] != "Y" or births[obs["person"]] != "F",
                    "Supplemental Y call on female profile " + obs["person"])
            calls.append(obs)
        holds = [dict(kind="hold", a=r["a"], b=r["b"], source=r["source"])
                 for r in records if r.get("evidence") == "hold"]
        files[path(name)] = jsonl(panel, calls + holds)
        summaries.append(coverage(name, people, calls, holds))
        if not standalone:
            mappings.append(dict(kind="mapping", network=name, source_release=panel.digest,
                                 target_release=merged.digest, people={who: who for who in people},
                                 source="membership.tsv", source_sha256=membership_hash))
        elif not compact:
            all_calls.extend(calls)
            all_holds.extend(holds)
    require(not pending_mt, "Missing maternal observations for review")
    require(len(rows) == len(archive) and seen_aadr == archive.keys(), "Unexpected regional annotation")
    files[COUNTS] = tsv(summaries)
    if compact:
        return
    if standalone:
        seen_holds = {tuple(sorted((h["a"], h["b"]))) for h in all_holds}
        for h in extra_holds:
            pair = tuple(sorted((h["a"], h["b"])))
            if h["a"] in seen and h["b"] in seen and pair not in seen_holds:
                seen_holds.add(pair)
                all_holds.append(h)
        sorted_calls = sorted(all_calls, key=lambda r: (r["person"], r["system"], r["id"]))
        sorted_holds = sorted(all_holds, key=lambda r: (min(r["a"], r["b"]), max(r["a"], r["b"]), r["source"]))
        files[MAPPING] = jsonl(merged, sorted_calls + sorted_holds)
    else:
        files[MAPPING] = jsonl(merged, mappings)
