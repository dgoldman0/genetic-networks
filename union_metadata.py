"""Reviewed versions of union-wide inputs, independent of individual study ledgers."""
from hashlib import sha256
from pathlib import Path

from schema_v1 import require

ARCHIVE = "regional_annotations.tsv"
TREES = "context/merged/trees.tsv"
Y_CROSSWALK = "context/merged/y_crosswalk.tsv"
HISTORICAL_PROFILES = "context/merged/historical_profiles.tsv"
PINS = Path(__file__).with_name("union_pins.tsv")


def check(files, regions, table):
    """Resolve a complete inventory and its optional historical addenda to one reviewed row."""
    if not regions:
        return
    versions = [r for r in table(PINS.read_bytes()) if r["through"] == regions[-1]]
    markers = {r["when_present"] for r in versions} & files.keys()
    selected = [r for r in versions if r["when_present"] in (markers or {"-"})]
    require(len(selected) == 1, f"Unreviewed or ambiguous union inputs through {regions[-1]}")
    pins = selected[0]
    # The earliest family-only releases have no annotation handoff.
    if ARCHIVE in files:
        require(sha256(files[ARCHIVE]).hexdigest() == pins["annotations_sha256"],
                "Changed regional annotation extract")
    for path, field in ((TREES, "trees_sha256"), (Y_CROSSWALK, "crosswalk_sha256"),
                        (HISTORICAL_PROFILES, "profiles_sha256")):
        actual = sha256(files[path]).hexdigest() if path in files else "-"
        require(actual == pins[field], "Review input " + path)


def check_profiles(rows, people):
    """Check current coverage and ownership against canonical identities, including shared people."""
    profiles = {r["genetic_id"]: r for r in rows}
    require(len(rows) == len(profiles) and profiles.keys() == people.keys(),
            "Historical profiles roster mismatch")
    for who, row in profiles.items():
        person = people[who]
        require(row["master_id"] == person["master_id"]
                and row["source_networks"].split(",") == person["source_networks"]
                and row["primary_panel"] in person["source_networks"],
                f"Historical profile identity or membership mismatch {who}")
