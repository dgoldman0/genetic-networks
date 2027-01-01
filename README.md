# Portable genetic networks

Explore published DNA matches across archaeological sites and periods.
The forty-five panels and thirteen `role: evidence` layers in this collection cover **14,475 historical people**.
Researchers reported 7,706 chromosome intervals linking 3,885 pairs.
For 3,385 of those pairs, you can also [search 41,309 candidate intervals](GUIDE.md#search-regional-candidate-intervals)
from the screens that selected the reported windows. These candidates stay outside the graph.
The family records identify 878 parent–child pairs, including 208 with
unknown direction. A review of first-degree relationships also identified
506 full-sibling pairs. Some relatives have no measured segment in the collection.

[Browse the forty-five-panel release](releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b/README.md)
for its files, counts and companion tables. Use the [panel catalog](PANELS.md)
to choose a region or period, check which studies cover the same people
and find the coordinate map for a segment. Each person has one record in
the merged graph. Additional evidence layers contribute observations
about people already in the collection. Alternative panels support
separate comparisons with different samples or selection criteria.

Studies that need individual marker observations can use the
[shared historical genotype bundle](GENOTYPES.md). Genetic Networks
maintains its release bindings and verification procedure. The four
large files live separately. All searches below work without them.

## Choose a starting point

| Question | File in the release |
|---|---|
| Who shares a measured chromosome segment? | `merged.jsonl` |
| Where else did the same screen find possible sharing? | [Regional candidate intervals](releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b/context/merged/regional_intervals.jsonl) |
| Which parent–child and reviewed sibling relationships can I look up? | [Relationship table](releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b/context/merged/relationships.tsv) |
| What family relationships or unresolved leads were recorded? | `context/merged/pedigrees.jsonl`, `context/merged/validation.jsonl`, and `context/merged/date_overrides.tsv` |
| Which Jewish comparisons passed the screen, including previous tests of missing pairs? | [Pair decisions](releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b/context/jewish/review/decisions.tsv), `context/merged/validation.jsonl` and [regional candidates](releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b/context/jewish/review/regional.tsv) |
| Which Y or mitochondrial branches were reported or recovered? | `context/merged/lineages.jsonl`, `context/supplemental/*.tsv` and the source files they identify |
| Which studies included a person, and where did the evidence come from? | `membership.tsv` and `manifest.tsv` |

Each interval retains the source study's map and evidence reference.
A path through several people can involve different chromosome copies.

## Try a search

From a checkout of this repository, verify the saved release with
Python 3.10 or later. Then use the separately installed
[Genetic Network Discovery toolkit](https://github.com/dgoldman0/genetic-network-discovery)
to look for an intermediary between two people in the Pacific panel.
The example hides their recorded comparison so the other evidence
can be examined on its own.

```sh
export COLLECTION="$PWD/releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b"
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

## Documentation

- [Research guide](GUIDE.md): mental model, panel selection, and step-by-step pedigree and lineage searches.
- [Panel catalog and audit reference](PANELS.md): per-panel directory, cross-panel overlaps, regional coordinate conventions, upstream lineage archives, and sample-level exclusions.
- [Technical specification and operations](OPERATIONS.md): release directory layout, 21-column supplemental lineage schema, flagging rules, and refresh/verification commands.
- [Contributing](CONTRIBUTING.md): public-data policy, merge invariants, and PR verification checks.

Code is licensed under MIT. Derived data and documentation are licensed
under CC BY 4.0. The upstream archives retain their own terms.
