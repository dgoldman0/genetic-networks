"""Search regional candidate intervals in a local release. All search distances are in cM."""
import argparse
import csv
from hashlib import sha256
import io
from itertools import chain
from pathlib import Path
import re
import sys

from regional_intervals import MAP, OUTPUT, POLICY
from schema_v1 import decode, encode, number, require


def read(folder, people=()):
    """Pin the directory before reading. Check the companion against both of its inputs."""
    folder = Path(folder).resolve()
    sums = (folder / "checksums.tsv").read_bytes()
    collection = sha256(sums).hexdigest()
    if re.fullmatch("[a-f0-9]{64}", folder.name):
        require(collection == folder.name, "Release directory and checksums disagree")
    hashes = {r["file"]: r["sha256"] for r in csv.DictReader(io.StringIO(sums.decode()), delimiter="\t")}
    require(OUTPUT in hashes, "This release has no regional interval collection")

    def checked(path):
        data = (folder / path).read_bytes()
        require(sha256(data).hexdigest() == hashes[path], f"Changed release file {path}")
        return data

    lines = io.BytesIO(checked(OUTPUT))
    header = decode(next(lines))
    require(header["kind"] == "regional_intervals" and header["schema"] == 1
            and header["policy"] == POLICY and header["build"] == "GRCh37", "Unknown interval format")
    merged = checked("merged.jsonl")
    checked("context/merged/validation.jsonl")
    require(header["release"] == hashes["merged.jsonl"] and
            header["validation_sha256"] == hashes["context/merged/validation.jsonl"],
            "Intervals belong to a different panel or review")
    if people:
        unknown = set(people) - {row["id"] for row in map(decode, merged.splitlines()) if row["kind"] == "person"}
        require(not unknown, f"Unknown historical ID {sorted(unknown)}")
    return dict(header, collection=collection), map(decode, lines)


def search(folder, *, people=(), chrom=None, region=None, minimum=None, support=None):
    """Yield a single candidate with its original measured window and provenance per match."""
    require(len(people) <= 2 and len(set(people)) == len(people), "Use one person or two distinct people")
    if region:
        require(chrom is None, "Use either a chromosome or a region")
        chrom, left, right = int(region[0]), number(region[1]), number(region[2])
        require(left < right, "Region end must follow its start")
    require(chrom is None or 1 <= chrom <= 22, "Expected an autosome from 1 to 22")
    if minimum is not None:
        minimum = number(minimum)
        require(region and minimum > 0, "A positive minimum overlap requires a region")
    wanted = set(people)
    header, rows = read(folder, wanted)
    for row in rows:
        require(row["kind"] == "pair" and row["map_id"] == MAP and row["pair_status"] != "held",
                "Invalid regional pair")
        if not wanted <= {row["a"], row["b"]}:
            continue
        for candidate in row.pop("intervals"):
            if chrom is not None and candidate["chrom"] != chrom:
                continue
            if support and candidate["support"] != support:
                continue
            overlap = None
            if region:
                length = min(right, number(candidate["end_cm"])) - max(left, number(candidate["start_cm"]))
                if length <= 0 or (minimum is not None and length < minimum):
                    continue
                overlap = str(length)
            yield dict(row, kind="regional_candidate", collection=header["collection"],
                       release=header["release"], build=header["build"], interval=candidate, overlap_cm=overlap)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help="Release directory containing merged.jsonl")
    who = parser.add_mutually_exclusive_group()
    who.add_argument("--person", metavar="ID", help="Exact historical ID")
    who.add_argument("--pair", nargs=2, metavar=("A", "B"), help="Exact historical IDs in either order")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--chrom", type=int, help="Whole autosome")
    where.add_argument("--region", nargs=3, metavar=("CHROM", "START_CM", "END_CM"),
                       help="Require positive overlap with a candidate interval")
    parser.add_argument("--min-overlap-cm", help="Minimum shared length within --region, inclusive")
    parser.add_argument("--support", choices=["selected_window", "recurrent_window",
                                              "below_threshold", "baseline_only"])
    parser.add_argument("--jsonl", action="store_true", help="Include pair statistics and source references")
    args = parser.parse_args()
    ids = args.pair or ([args.person] if args.person else [])
    matches = search(args.release, people=ids, chrom=args.chrom, region=args.region,
                     minimum=args.min_overlap_cm, support=args.support)
    try:
        first = next(matches, None)
        if first is None:
            print("No matching candidate intervals in this collection.", file=sys.stderr)
            return
        writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
        if not args.jsonl:
            writer.writerow(["a", "b", "chrom", "start_cm", "end_cm", "overlap_cm", "relation", "support",
                             "replayed_window", "replayed_votes", "selected_window", "selected_votes", "ref"])
        for row in chain([first], matches):
            if args.jsonl:
                print(encode(row))
                continue
            i = row["interval"]
            priority = i["replay"]["priority"] if i["replay"] else {}
            c, _, _, a, b = row["selected"]["span"]
            writer.writerow([row["a"], row["b"], i["chrom"], i["start_cm"], i["end_cm"], row["overlap_cm"],
                             i["relation"], i["support"], priority.get("window"), priority.get("votes"),
                             f"{c}:{a}:{b}", row["selection"]["priority_votes"], row["ref"]])
    except (OSError, ValueError, KeyError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
