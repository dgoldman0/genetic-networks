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
for the individual files, counts, and companion links. The primary
panels span Upper Paleolithic and Mesolithic through Early Modern Europe (including Initial/Upper Paleolithic, Late Glacial, and Mesolithic Europe, Neolithic/Copper
Age and Steppe–Bronze Age Central Europe, Balkans/Adriatic Iron Age, Viking-Age
Scandinavia and the Baltic, and Late Medieval/Early Modern Northern and Eastern
Europe with named ENA historical genomes) and the Mediterranean, medieval Jewish communities (Erfurt, Tàrrega,
and Norwich), Epipaleolithic/Early Neolithic Anatolia and the Levant, the Near East and South Caucasus, Central Asia, Siberia, and the
Eurasian Steppe (including the Mesolithic through Bronze Age Pontic–Volga Steppe
and BMAC/Oxus corridor), East, South, and Mainland Southeast Asia, North, East,
and Sub-Saharan Africa, Oceania, Australia, and Island Southeast Asia, and the
continental Americas, bridged by same-map `role: evidence` layers
(`pan_mediterranean`, `steppe_danube`, `viking_seams`,
`isolated_connected_sweeps`, `network_sweep_32panel`, `ostorf_tangermunde_diploid`, `global_expansion_evidence`, `seima_turbino_kotias_diploid`, `study66_directed_pedigrees`, `study66_track_b_evidence`, `study67_unannotated_pedigrees`, `study66_67_relationships`, and `west_eurasian_roots_evidence`). The release publishes `pair-support-v1` pair assessments (`context/merged/validation.jsonl`), audited calendar overrides (`context/merged/date_overrides.tsv`), unified historical profiles (`context/merged/historical_profiles.tsv`), standalone alternative
panels (the `8 cM` Jewish exploratory network and a post-0 CE
Levant/Arabia/Nubia modern-entry panel), and portable BAM-recovered
supplemental lineage tables (`context/supplemental/*.tsv`).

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

Each person has one record in the merged graph, even when several
studies included them. Membership in two studies creates no genetic link.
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
