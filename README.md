# Portable genetic networks

Explore published DNA matches across archaeological sites and periods.
The ten panels in this collection cover **1,447 historical people**.
Researchers reported 2,853 chromosome intervals linking 284 pairs.
Some people have family or lineage records without a measured segment.

[Browse the ten-panel release](releases/5baabc1682f1870c73314012cdc4ab30120ff16dcfc6704e9db0b835a8a817d9/README.md)
for the individual files, counts and sources. The release includes
Roman and Visigothic Iberia, medieval Jewish communities, the
Eastern Mediterranean, Armenia, the Middle East, the Eurasian Steppe,
Xinjiang, Dulan and the Pacific.

## Choose a starting point

| Question | File in the release |
|---|---|
| Who shares a measured chromosome segment? | `merged.jsonl` |
| What family relationships or unresolved leads were recorded? | `context/merged/pedigrees.jsonl` |
| Which Y or mitochondrial branches were reported? | `context/merged/lineages.jsonl` and the source files it identifies |
| Which studies included a person, and where did the evidence come from? | `membership.tsv` and `manifest.tsv` |

Each person has one record in the merged graph, even when several
studies included them. Membership in two studies creates no genetic link.
Each interval retains the source study’s map and evidence reference.
A path through several people can involve different chromosome copies.

## Try a search

From a checkout of this repository, verify the saved release with
Python 3.10 or later. Then use the separately installed
[Genetic Network Discovery toolkit](https://github.com/dgoldman0/genetic-network-discovery)
to look for an intermediary between two people in the Pacific panel.
The example hides their recorded comparison so the other evidence
can be examined on its own.

```sh
export COLLECTION="$PWD/releases/5baabc1682f1870c73314012cdc4ab30120ff16dcfc6704e9db0b835a8a817d9"
python3 -B catalog.py --verify "$COLLECTION"
genetic-network-pedigrees "$COLLECTION/merged.jsonl" \
  --evidence "$COLLECTION/context/merged/pedigrees.jsonl" \
  --between I24576.AG I24596.AG --hide I24576.AG I24596.AG \
  --out work/pacific
```

In `work/pacific/candidates.tsv`, I24517.AG ranks first. Measured segments
connect that person to both endpoints on chromosome 3.
Use a fresh output directory for each search. To work offline, copy
the entire release directory. The `current` shortcut exists only in
locally refreshed checkouts.

The [research guide](GUIDE.md) describes the individual panels,
evidence checks, further searches and how to refresh a collection.

Code is licensed under MIT. Derived data and documentation are licensed
under CC BY 4.0. The upstream archives retain their own terms.
