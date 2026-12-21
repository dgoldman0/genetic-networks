"""Verify the saved union against the original search implementation."""
import argparse
from pathlib import Path
import sys

from catalog import (EXPLORATORY_ROLES, HERE, JEWISH_ROLES, MERGED_ROLES, PACIFIC_ROLES,
                     table, verify)
from schema_v1 import require
from regional_sources import REGIONAL_ROLES


def compare(folder, tool):
    sys.path.insert(0, str(tool.resolve()))
    from genetic_network.model import Panel
    from genetic_network.engine import routes

    verify(folder)
    merged = Panel.read(folder / "merged.jsonl")
    if (folder / PACIFIC_ROLES).exists():
        from genetic_network.model import decode
        from genetic_network.pedigrees.search import Layer
        def layer(panel, name):
            return Layer(panel, [decode(r) for r in (folder / name).read_text().splitlines()])

        combined = layer(merged, MERGED_ROLES)
        contexts = [("pacific", PACIFIC_ROLES)]
        if (folder / JEWISH_ROLES).exists():
            contexts.append(("jewish", JEWISH_ROLES))
            alt = Panel.read(folder / "alternatives/jewish-exploratory.jsonl")
            layer(alt, EXPLORATORY_ROLES)
        contexts.extend((network,path) for network,path in REGIONAL_ROLES.items() if (folder/path).exists())
        expected_births, expected_pairs = set(), set()
        for network, name in contexts:
            source = Panel.read(folder / (network+".jsonl"))
            original = layer(source, name)
            require(expected_births.isdisjoint(original.births) and expected_pairs.isdisjoint(original.evidence),
                    "Conflicting evidence owners")
            expected_births.update(original.births)
            expected_pairs.update(original.evidence)
            for person in source.people:
                # A reviewed shared person may also have contacts in a different source.
                contacts = combined.adj[person]
                if len(merged.people[person]["networks"]) > 1:
                    contacts = contacts & source.people.keys()
                require(original.adj[person] == contacts, "Changed family contacts")
            for before, after in ((original.births, combined.births),
                                  (original.evidence, combined.evidence)):
                for key, record in before.items():
                    require(after[key] == dict(record, release=merged.digest,
                            source=network + "/" + record["source"]), "Changed family record")
            print(f"Verified {len(original.births)} {network} birth ranges and "
                  f"{len(original.evidence)} comparisons in both releases.")
        require(expected_births == combined.births.keys() and expected_pairs == combined.evidence.keys(),
                "Unexpected evidence in union")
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
