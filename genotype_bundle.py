"""Verify a registry collection and its optional packed genotype bundle.

Print the verified bundle directory for use as a panel input. No files are written.
"""
import argparse
import csv
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PINS = ROOT / "genotype_bundles.tsv"
FILES = ("merge_manifest.tsv", "panel.tsv", "markers.snp", "panel.npz")


def digest(path):
    result = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def check(folder, row):
    path = folder / row["file"]
    if path.stat().st_size != int(row["bytes"]) or digest(path) != row["sha256"]:
        raise ValueError(f"Size or SHA-256 mismatch for {path}")


def verify(release, bundle=None, *, bundle_id=None, pins=PINS):
    """Accept only a registered collection (and optional bundle_id), with all bytes intact."""
    manifest = release / "checksums.tsv"
    collection = digest(manifest)
    with pins.open(encoding="utf8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t", strict=True)
        fieldnames = set(reader.fieldnames or ())
        rows = [row for row in reader if row["collection_sha256"] == collection]
    if not rows:
        raise ValueError(f"No genotype bundle registered for collection {collection}")

    has_bundle_id = "bundle_id" in fieldnames
    if bundle_id is not None:
        if not has_bundle_id:
            manifest_rows = [r for r in rows if r["file"] == "merge_manifest.tsv"]
            if len(manifest_rows) != 1 or manifest_rows[0]["sha256"] != bundle_id:
                raise ValueError(f"No genotype bundle {bundle_id} registered for collection {collection}")
        else:
            rows = [row for row in rows if row["bundle_id"] == bundle_id]
            if not rows:
                raise ValueError(f"No genotype bundle {bundle_id} registered for collection {collection}")
    elif "role" in fieldnames:
        default_rows = [row for row in rows if row["role"] == "default"]
        if default_rows:
            rows = default_rows

    files = {row["file"]: row for row in rows}
    if len(rows) != len(FILES) or files.keys() != set(FILES):
        raise ValueError(f"Incomplete or ambiguous genotype bundle for {collection}")
    if bundle_id is not None and files["merge_manifest.tsv"]["sha256"] != bundle_id:
        raise ValueError(f"Bundle manifest digest does not match bundle_id {bundle_id}")

    # The registered collection digest authenticates the file list even if
    # the release directory has been renamed or copied to another machine.
    with manifest.open(encoding="utf8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t", strict=True):
            check(release, row)
    if bundle is None:
        bundle = ROOT / "genotype-bundles" / files["merge_manifest.tsv"]["sha256"]
    for name in FILES:
        check(bundle, files[name])
    return bundle.resolve()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help="Directory containing the registry checksums.tsv")
    parser.add_argument("--bundle", type=Path, help="Check a copy outside the registry's storage directory")
    parser.add_argument("--bundle-id", help="Select a registered bundle by merge_manifest.tsv SHA-256")
    args = parser.parse_args()
    try:
        print(verify(args.release, args.bundle, bundle_id=args.bundle_id))
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
