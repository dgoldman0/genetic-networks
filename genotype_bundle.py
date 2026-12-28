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


def verify(release, bundle=None, *, pins=PINS):
    """Accept only a registered collection, with all release and bundle bytes intact."""
    manifest = release / "checksums.tsv"
    collection = digest(manifest)
    with pins.open(encoding="utf8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream, delimiter="\t", strict=True)
                if row["collection_sha256"] == collection]
    if not rows:
        raise ValueError(f"No genotype bundle registered for collection {collection}")
    files = {row["file"]: row for row in rows}
    if len(rows) != len(FILES) or files.keys() != set(FILES):
        raise ValueError(f"Incomplete or ambiguous genotype bundle for {collection}")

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
    args = parser.parse_args()
    try:
        print(verify(args.release, args.bundle))
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
