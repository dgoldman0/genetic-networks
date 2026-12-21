"""Verify the saved union against the original search implementation."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import regional_lineages as lineages
from catalog import (EXPLORATORY_ROLES, HERE, JEWISH_ROLES, MERGED_ROLES, PACIFIC_ROLES,
                     table, tsv, verify)
from schema_v1 import require
from regional_sources import REGIONAL_ROLES


def check_lineages(folder, merged, annotation, exhaustive):
    from genetic_network.lineages import read, report
    from genetic_network.lineages.evidence import Evidence
    from genetic_network.model import Panel

    mappings = read(folder / lineages.MAPPING)
    sources, expected, holds = {}, {}, set()
    for name in lineages.NETWORKS:
        panel = Panel.read(folder / (name + ".jsonl"))
        records = read(folder / lineages.path(name))
        original = Evidence(panel, records)
        families = read(folder / f"context/{name}/pedigrees.jsonl")
        blocked = {tuple(sorted((r["a"], r["b"]))) for r in families if r.get("evidence") == "hold"}
        require(original.holds == blocked, "Source lineage holds changed")
        require(expected.keys().isdisjoint(original.observations), "Repeated regional observation")
        sources[name] = panel, records
        expected.update(original.observations)
        holds.update(blocked)
    combined = Evidence(merged, mappings, sources)
    owners = {who: name for name, (panel, _) in sources.items() for who in panel.people}
    people = set(owners)
    require(combined.observations == expected and combined.holds == holds and
            {who for who, _ in combined.calls} == people and
            all(len(keys) == 1 for keys in combined.calls.values()), "Changed regional lineage evidence")
    if annotation is not None:
        raw = tsv(lineages.extract(annotation, people))
        require(raw == (folder / lineages.ARCHIVE).read_bytes(), "Archive extract mismatch")
        print(f"Reproduced {len(people)} records from the public annotation file.")
    # Search without the optional family file as well. Holds must still apply.
    for a, b in holds:
        results = report(merged, mappings, sources=sources, start=a)
        require(b not in {r["b"] for r in results["comparisons"][0]}, "Held comparison returned")
    # Check direct grouping in both systems against the source labels, including shared profiles.
    families = read(folder / MERGED_ROLES)
    pairs = Counter()
    for person in sorted(people):
        if not exhaustive and len(merged.people[person]["networks"]) == 1:
            continue
        result = report(merged, mappings, sources=sources, start=person, records=families)
        labels = {(r["system"], r["branch"]) for r in expected.values()
                  if r["person"] == person and r["branch"] and not r["flags"]}
        matches = {(r["person"], r["system"]) for r in expected.values()
                   if (r["system"], r["branch"]) in labels and not r["flags"] and
                   r["person"] != person and tuple(sorted((person, r["person"]))) not in holds}
        actual = {(r["b"], r["system"]) for r in result["comparisons"][0] if r["finding"] == "label_only"}
        grouped = {(other, r["system"]) for r in result["groups"][0] for other in json.loads(r["members"])}
        require(grouped == actual == matches and not result["replicates"][0],
                "Changed lineage search for " + person)
        if exhaustive:
            for other, system in actual:
                if person < other and owners[person] != owners[other]:
                    pairs[(*sorted((owners[person], owners[other])), system)] += 1
    if exhaustive:
        print(f"Replayed all {len(people)} regional lineage searches. Cross-panel label matches by system")
        for (a, b, system), count in sorted(pairs.items()):
            print(f"  {a} / {b}   {system}   {count}")
    print(f"Verified {len(expected)} regional lineage records for {len(people)} people "
          f"including {len(holds)} held {'pair' if len(holds) == 1 else 'pairs'}.")


def compare(folder, tool, annotation=None, exhaustive=False):
    sys.path.insert(0, str(tool.resolve()))
    from genetic_network.model import Panel
    from genetic_network.engine import routes

    verify(folder)
    merged = Panel.read(folder / "merged.jsonl")
    if (folder / lineages.PACIFIC_INPUTS).exists():
        check_lineages(folder, merged, annotation, exhaustive)
    else:
        require(annotation is None and not exhaustive, "Release predates the regional lineage records")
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
    parser.add_argument("--annotation", type=Path, help="also reproduce the regional AADR v66.p1 extract")
    parser.add_argument("--all-lineages", action="store_true", help="replay each regional lineage search")
    args = parser.parse_args()
    compare(args.folder.resolve(), args.tool, args.annotation, args.all_lineages)
