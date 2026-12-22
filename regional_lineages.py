"""Portable archive observations for the four reviewed regional panels."""
import csv
from hashlib import sha256
import io

from schema_v1 import decode, encode, require

NETWORKS = ("pacific", "mediterranean", "lake_sevan", "middle_east")
SILK_ROAD_NETWORKS = (*NETWORKS, "dulan", "xinjiang")
STEPPE_NETWORKS = (*SILK_ROAD_NETWORKS, "xiongnu_mongolia", "iron_age_kazakhstan")
PACIFIC_INPUTS = "context/pacific/inputs.tsv"
ARCHIVE = "regional_annotations.tsv"
MAPPING = "context/merged/regional_lineages.jsonl"
COUNTS = "context/lineage_counts.tsv"
ANNOTATION = "v66.p1_1240K.aadr.PUB.anno"
ACCESSION = "AADR v66.p1 doi:10.7910/DVN/FFIDCW"
SHA256 = "4a8e15d0b8d5a8bd6c929ccab7ff83a17091dc91b5e0d8015d9896dd9a5f7f7a"
STEPPE_SHA256 = "0defd71afde14a5326838183e15218528b7ef25d1688c673bd9fda7ed9c9098f"
SILK_ROAD_SHA256 = "ed2c251bec3d86aefbf77493349f75f3360e3d4f36e6a9455b5102cd8ec84143"
EXTENDED_SHA256 = "054e3d845826ece608c0c538663f975b49336702f1dd64c202d8992fd6043269"
EXTRACT_SHA256 = "677b2731a5f5a5da49dc2b83ff17d5a08c950b992d084b918fdbe8222320339f"
SEX_MAP = {"U": "?", "F": "F", "M": "M"}


def active_networks(container):
    if hasattr(container, "__truediv__"):
        if (container / "xiongnu_mongolia.jsonl").exists() or (container / "iron_age_kazakhstan.jsonl").exists():
            return STEPPE_NETWORKS
        if (container / "dulan.jsonl").exists() or (container / "xinjiang.jsonl").exists():
            return SILK_ROAD_NETWORKS
        return NETWORKS
    if any(k in container for k in ("xiongnu_mongolia", "iron_age_kazakhstan",
                                     "xiongnu_mongolia.jsonl", "iron_age_kazakhstan.jsonl",
                                     "context/xiongnu_mongolia/lineages.jsonl",
                                     "context/iron_age_kazakhstan/lineages.jsonl")):
        return STEPPE_NETWORKS
    if any(k in container for k in ("dulan", "xinjiang", "dulan.jsonl", "xinjiang.jsonl",
                                     "context/dulan/lineages.jsonl", "context/xinjiang/lineages.jsonl")):
        return SILK_ROAD_NETWORKS
    return NETWORKS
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


def observations(person, row):
    """Preserve archive resolution and uncertainty, with one record per system."""
    require(row["sex"] in ("M", "F", "U") and row["assessment"] in ("Pass", "MERGE_PASS", "PROVISIONAL_PASS"),
            "Review archive status for " + person)
    require(row["sex"] != "F" or row["y"] in ("n/a (female)", ".."), "Review Y record " + person)
    for system in ("mt", "Y"):
        if system == "Y" and row["sex"] != "M":
            continue
        value = row[system.lower()]
        sex_y_anomaly = system == "Y" and value == "n/a (female)"
        branch = None if (sex_y_anomaly or value in ("..", "n/a (<2x)")) else value
        require(branch is None or (branch.isprintable() and branch[:1].isupper()),
                "Unknown archive code for " + person)
        flags = []
        if row["assessment"] != "Pass":
            flags.append(row["assessment"])
        if row["warnings"] != "..":
            flags.append(row["warnings"])
        if system == "Y" and row["y_manual"] != "..":
            flags.append("Review manual Y annotation " + row["y_manual"])
        if sex_y_anomaly:
            flags.append("Archive Y column reports n/a (female) for M")
        yield dict(kind="observation", person=person, system=system, assay=row["assay"],
                   source=ACCESSION + " " + ANNOTATION, source_sha256=SHA256,
                   id=f"{person}/{system}", method="archive", branch=branch,
                   resolution="automatic terminal notation" if system == "Y" else "archive mtDNA label",
                   tree="YFull" if system == "Y" else None, version="12.03" if system == "Y" else None,
                   support="reported" if branch else "uncertain", flags=flags)


def validate(name, roster, members, archive, records):
    births = {r["person"]: r["sex"] for r in records if r["kind"] == "birth"}
    require(births.keys() == members.keys(), name + " lineage birth records")
    for person, profile in members.items():
        row, source = archive[person], roster[person]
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
    return dict(panel=name, people=len(people), any_reported=len({r["person"] for r in reported}),
                y_reported=sum(r["system"] == "Y" for r in reported),
                mt_reported=sum(r["system"] == "mt" for r in reported),
                any_unflagged=len({r["person"] for r in clear}),
                y_unflagged=sum(r["system"] == "Y" for r in clear),
                mt_unflagged=sum(r["system"] == "mt" for r in clear),
                missing_calls=len(calls)-len(reported), held_pairs=len(holds))


def build(files, main, rosters, merged, table, tsv):
    """Use reviewed roster identities only. A shared profile gets one regional source."""
    raw = files[ARCHIVE]
    nets = active_networks(main)
    if nets == STEPPE_NETWORKS:
        pin = STEPPE_SHA256
    elif nets == SILK_ROAD_NETWORKS:
        pin = SILK_ROAD_SHA256
    elif "archive/lake-sevan-original.jsonl" in files:
        pin = EXTENDED_SHA256
    else:
        pin = EXTRACT_SHA256
    require(sha256(raw).hexdigest() == pin, "Changed regional annotation extract")
    rows = table(raw)
    archive = {r["genetic_id"]: r for r in rows}
    seen, mappings, summaries = set(), [], []
    membership_hash = sha256(files["membership.tsv"]).hexdigest()
    for name in nets:
        inputs = table(files[f"context/{name}/inputs.tsv"])
        refs = [(r["public_source_accession"], r["sha256"]) for r in inputs if r["input_id"] == ANNOTATION]
        require(refs == [(ACCESSION, SHA256)], name + " annotation provenance")
        panel = main[name][2]
        people = panel.people
        require(not panel.reserved and seen.isdisjoint(people) and people.keys() <= archive.keys(),
                "Review regional lineage membership " + name)
        seen.update(people)
        records = [decode(line) for line in files[f"context/{name}/pedigrees.jsonl"].decode().splitlines()]
        validate(name, rosters[name], people, archive, records)
        calls = [r for who in sorted(people) for r in observations(who, archive[who])]
        holds = [dict(kind="hold", a=r["a"], b=r["b"], source=r["source"])
                 for r in records if r.get("evidence") == "hold"]
        files[path(name)] = jsonl(panel, calls + holds)
        summaries.append(coverage(name, people, calls, holds))
        mappings.append(dict(kind="mapping", network=name, source_release=panel.digest,
                             target_release=merged.digest, people={who: who for who in people},
                             source="membership.tsv", source_sha256=membership_hash))
    require(len(rows) == len(archive) and seen == archive.keys(), "Unexpected regional annotation")
    files[MAPPING] = jsonl(merged, mappings)
    files[COUNTS] = tsv(summaries)
