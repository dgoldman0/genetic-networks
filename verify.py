"""Verify the saved union against the original search implementation."""
import argparse
from pathlib import Path
import sys

from catalog import HERE, MERGED_ROLES, PACIFIC_ROLES, table, verify
from schema_v1 import require


def compare(folder, tool):
    sys.path.insert(0, str(tool.resolve()))
    from genetic_network.model import Panel
    from genetic_network.engine import routes

    verify(folder)
    merged = Panel.read(folder / "merged.jsonl")
    if (folder / PACIFIC_ROLES).exists():
        from genetic_network.model import decode
        from genetic_network.pedigrees.search import Layer
        source = Panel.read(folder / "pacific.jsonl")
        layers = []
        for panel, name in ((source,PACIFIC_ROLES), (merged,MERGED_ROLES)):
            rows = [decode(r) for r in (folder / name).read_text().splitlines()]
            layers.append(Layer(panel, rows))
        for person in source.people:
            require(layers[0].adj[person] == layers[1].adj[person], "Changed family contacts")
        print(f"Verified {len(layers[1].births)} Pacific ranges and "
              f"{len(layers[1].evidence)} separate comparisons in both releases.")
    observed = {(r.entry, r.people, r.span, r.references)
                for r in routes(merged, {}, all_entries=True)}
    expected, starts, registered, tested = set(), set(), set(), 0
    rows = table((folder / "manifest.tsv").read_bytes())
    for row in rows:
        if row["role"] == "context":
            continue
        panel = Panel.read(folder / row["file"])
        tested += 1
        if row["role"] != "main":
            continue
        prefix = row["name"] + "/"
        registered |= panel.modern
        for r in routes(panel, {}, all_entries=True):
            expected.add((r.entry, r.people, r.span, tuple(prefix + x for x in r.references)))
        for who in panel.roots:
            before = {(r.people, tuple(prefix + x for x in r.references))
                      for r in routes(panel, {}, root=who)}
            after = {(r.people, r.references) for r in routes(merged, {}, root=who)}
            require(before == after, f"Historical reach changed at {who}")
            starts.add(who)
    require(starts == merged.roots and registered == merged.modern, "Starting people changed")
    require(observed == expected, "Placement routes changed")
    print(f"Verified {tested} source panels, {len(starts)} historical starts, "
          f"{len(registered)} participants and {len(observed)} placement routes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", type=Path, default=HERE.parent / "genetic-network-discovery")
    parser.add_argument("--folder", type=Path, default=HERE / "current")
    args = parser.parse_args()
    compare(args.folder.resolve(), args.tool)
