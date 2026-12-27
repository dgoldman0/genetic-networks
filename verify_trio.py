"""Check Discovery's two observed trio arms against reviewed full-sibling relationships."""
import argparse
from pathlib import Path
import sys

from catalog import DATE_OVERRIDES, HERE, MERGED_ROLES, table, verify
from family_review import RELATIONSHIPS
from schema_v1 import decode, encode, require


def share_both(parents, left, right):
    first, second = set(parents[left]), set(parents[right])
    return len(first) == 2 and first == second


def check_trio(folder, trio):
    from genetic_network.chronology import read_dates
    from genetic_network.model import Panel
    from genetic_network.pedigrees.chains import dated_trio
    from genetic_network.pedigrees.families import families
    from genetic_network.pedigrees.search import report

    panel = Panel.read(folder / "merged.jsonl")
    records = [decode(s) for s in (folder / MERGED_ROLES).read_text().splitlines()]
    relationships = table((folder / RELATIONSHIPS).read_bytes())
    require(all(r["release"] == panel.digest for r in relationships), "Different relationship release")
    siblings = {(r["a"], r["b"]) for r in relationships
                if r["relationship"] == "full_sibling" and r["decision"] == "accept"}
    tables = report(panel, records=records, trio=trio)
    dated_trio(panel, records, read_dates(folder / DATE_OVERRIDES), trio, tables)
    # Match Discovery's trio question. Never condition on the outer pair.
    constrained = [side for side, a, b in (("AB", *trio[:2]), ("BC", *trio[1:]))
                   if tuple(sorted((a, b))) in siblings]
    templates = {m.name: m for m in families()}
    feasible = [r["model"] for r in tables["chronology"][0] if r["feasible"]]
    matches = []
    for name in feasible:
        parents = templates[name].parents()
        if all(share_both(parents, *side) for side in constrained):
            matches.append(name)
    return dict(release=panel.digest, trio=trio, full_sibling_arms=constrained,
                feasible_before_sibling_check=len(feasible), compatible_count=len(matches),
                compatible_templates=matches)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trio", nargs=3, metavar="ID", help="three people in order A B C")
    parser.add_argument("--folder", type=Path, default=HERE / "current")
    parser.add_argument("--tool", type=Path, default=HERE.parent / "genetic-network-discovery")
    args = parser.parse_args()
    sys.path.insert(0, str(args.tool.resolve()))
    try:
        verify(args.folder)
        print(encode(check_trio(args.folder, args.trio)))
    except (OSError, ValueError, KeyError, ImportError) as error:
        parser.error(str(error))
