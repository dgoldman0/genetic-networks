# Research guide

Search regional candidate intervals here with Python, or use [Genetic Network Discovery](https://github.com/dgoldman0/genetic-network-discovery) to trace pedigree paths and compare lineages.

## How the collection is organized

The current collection separates four kinds of evidence.

- **Measured DNA segments** (`merged.jsonl` or `<panel>.jsonl`) — published chromosome intervals linking pairs of individuals, plus modern starting entries where available.
- **Regional candidate intervals** (`context/merged/regional_intervals.jsonl`) — all stretches from the original screen behind each selected regional window, with separate repeatability results where available.
- **Family context and holds** (`context/.../pedigrees.jsonl`) — burial date bounds, recorded relationships, screened contacts, and pairs held back as duplicates, twins, sparse-coverage checks, or disputed dates.
- **Uniparental lineages** (`context/.../lineages.jsonl`, plus optional `context/merged/projection.jsonl`) — reported and BAM-recovered Y and mitochondrial haplogroups.

Keep three interpretive rules in mind before running any search:

1. **Shared study membership is not a genetic link.** When the same burial appears in multiple studies (for example, `I21116.AG` on Soqotra, included in both the Jewish comparison set and the Middle East panel), `merged.jsonl` deduplicates it after metadata review. Panel tags record study participation, not ancestry or relatedness.
2. **Panels do not share one genetic map or threshold.** Each segment carries its coordinate map (`map_id`), source coordinates, and evidence reference; incompatible maps never join on a shared person. The `4 cM` path rule governs graph traversal, not acceptance of a new relative.
3. **Proposals, review tables, and lineage matches are not measured segments.** Only measured intervals carry modern placements. A shared Y or mitochondrial label—exact or tree-projected—establishes neither recent kinship nor a shared autosomal segment.

## 1. Point your shell at a release

Every release sits in an immutable directory under `releases/<SHA>/`. Set `COLLECTION` once per analysis and verify the snapshot offline before querying it:

```sh
export COLLECTION="$PWD/releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b"
python3 -B catalog.py --verify "$COLLECTION"
```

In a locally refreshed checkout, `COLLECTION="$(readlink -f current)"` resolves the active snapshot once so every command reads the same release. To work offline on another machine, copy the entire release directory.

## 2. Choose a panel

- **Use `merged.jsonl`** for cross-study exploration, intermediary searches, and whole-collection lineage lookups (`14,475` historical people across `45` primary panels and `13` same-map `role: evidence` layers). Pending proposals are stripped so the union stays read-only.
- **Use a single `<panel>.jsonl`** when working inside one study's original register or inspecting pending measurement proposals.
- **Use `alternatives/`** for sensitivity or specialized panels outside the union (the `8 cM` Jewish exploratory panel and the post-0 CE Levant/Arabia/Nubia modern-entry panel). Keep `archive/` baselines separate to avoid duplicating profiles.

Browse [PANELS.md](PANELS.md) or the [release index](releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b/README.md) to pick a specific panel.

### Search regional candidate intervals

To find where else two people might share DNA, search their original
regional screen by the exact person IDs in `merged.jsonl`. Run the
[interval search](search_intervals.py) from the registry checkout.

```sh
python3 -B search_intervals.py "$COLLECTION" --pair A1821.AG KFP-6.SG
python3 -B search_intervals.py "$COLLECTION" --person I1946.AG --region 2 170 180 --min-overlap-cm 4 --jsonl
```

The first search returns six candidates. On chromosome 1, the study
selected 50.03–62.03 centimorgans (cM) within a candidate spanning
13.94–183.55 cM. All 20 marker selections covered the selected window.
How far the sharing extends on either side remains open.

The second search finds a chromosome 2 candidate for I1946.AG and
I1947.AG. Within it, 19 of 20 selections covered 162.71–174.71 cM.
The four-centimorgan filter applies to the broader candidate. Check
the narrower window separately. Omit the person to search everyone,
or use `--chrom 2` for a whole chromosome.

The [evidence labels](OPERATIONS.md#regional-candidate-intervals) distinguish
a repeated window, a failed repeatability test and missing repeat data.
Use these intervals for review. They supply no new paths through the network.

## 3. Find a family intermediary

Always pair a panel with its own digest-bound `pedigrees.jsonl` (`context/<panel>/pedigrees.jsonl`, or `context/merged/pedigrees.jsonl` for `merged.jsonl`). Each search writes into a fresh `--out` directory.

The first example hides a known Erfurt sibling comparison on `jewish.jsonl` to test whether other evidence recovers their mother. The second hides a Pacific grandmother–grandson comparison on `merged.jsonl`:

```sh
python3 -B -m genetic_network.pedigrees "$COLLECTION/jewish.jsonl" \
  --evidence "$COLLECTION/context/jewish/pedigrees.jsonl" \
  --between I14853.AG I14898.AG --hide I14853.AG I14898.AG --out work/erfurt

python3 -B -m genetic_network.pedigrees "$COLLECTION/merged.jsonl" \
  --evidence "$COLLECTION/context/merged/pedigrees.jsonl" \
  --between I24576.AG I24596.AG --hide I24576.AG I24596.AG --out work/indirect
```

Open `candidates.tsv` in each output folder. In the Erfurt run, `I14850.AG` ranks first through one measured segment and one recorded parent–child arm. In the Pacific run, `I24517.AG` ranks first through measured segments connecting to both endpoints on chromosome 3. Check whether a top candidate rests on measured overlap or only a recorded/screened arm before treating it as placement support.

### Check the relationship between two people

Find either ID in [relationships.tsv](releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b/context/merged/relationships.tsv). A parent–child row with `parent=unknown` establishes the relationship while leaving the generations unresolved. Each `full_sibling` row names a pair that passed family review. The table also includes five revised archive descriptions. Other relationships and holds remain in `pedigrees.jsonl`.

Discovery 0.8.3 follows full-sibling pairs as `recorded` contacts. Its trio search displays the source label but applies only the parent–child constraints. To test which of its dated models also give each verified sibling pair two shared parents, run the read-only [trio check](verify_trio.py) from the registry checkout with Discovery installed or in the neighboring checkout.

```sh
python3 -B verify_trio.py --folder "$COLLECTION" I5319.SG I5320.AG I5321.AG
```

For these three burials in Alaska, only the model with three full siblings survives. The check uses the first and second pairs in order (A–B and B–C). It leaves A–C out of the relationship constraints and respects identity holds on all three pairs. An empty result can reflect the limited set of 70 templates.

**Which finding changed?** In the [merged relationships](releases/5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b/context/merged/relationships.tsv), 670 parent–child pairs have a direction. The 15-panel collection (`da650205` at revision `250994d`) had 20. Of the 650 additions, 383 join two people already present. Their earlier pedigrees held 357 recorded contacts and five screening results. The remaining 21 pairs were absent. Check the earlier contact before describing a new relative. These counts measure the change in the record across all methods.

For a historical claim, check the dates of both people against the source and apply [reviewed amendments](https://github.com/dgoldman0/genetic-network-discovery/blob/main/PEDIGREES.md#which-years-can-fit-together) for the selected graph. At Xingyi the genetic evidence for M11 and M14 survives, but [the burial ranges](https://doi.org/10.1126/science.adq9792) put them at least 550 years apart. Withhold the direction inferred from those dates. Retain the pair for review.

### Look up prior tests and chromosome candidates

To examine two people in Erfurt, require each step of an indirect route to have a reproducible screen. The last column of `candidates.tsv` gives earlier tests of the endpoint pair. A candidate can appear even when a particular interval failed its audit.

```sh
python3 -B -m genetic_network.pedigrees "$COLLECTION/merged.jsonl" \
  --evidence "$COLLECTION/context/merged/pedigrees.jsonl" \
  --validation "$COLLECTION/context/merged/validation.jsonl" \
  --min-validation V1 --chains --endpoints I13863.AG.TW I14736.AG \
  --max-intermediaries 2 --out work/erfurt-review
```

To search the Jewish regional candidates with physical coordinates, include their screen file explicitly. In `intervals.tsv`, `basis=screen` identifies proposed spans. The inventory lists short calls even when they fall below the 4 cM minimum for grouping.

```sh
python3 -B -m genetic_network.loci "$COLLECTION/merged.jsonl" \
  --evidence "$COLLECTION/context/merged/pedigrees.jsonl" \
  --screens "$COLLECTION/context/merged/jewish_screens.jsonl" \
  --region 6 103486590 106350725 --out work/chr6-review
```

This query shows joined and unjoined calls under separate sources. The [review tables](PANELS.md#medieval-jewish-network) also cover assays that have no exact match in the merged panel.

## 4. Search Y and mitochondrial lineages

### Single-panel search

Name the panel, its lineage file, and its pedigree file directly:

```sh
python3 -B -m genetic_network.lineages "$COLLECTION/middle_east.jsonl" \
  "$COLLECTION/context/middle_east/lineages.jsonl" \
  --evidence "$COLLECTION/context/middle_east/pedigrees.jsonl" \
  --start I21116.AG --system mt --out work/regional-mt
```

### Whole-collection search

Search all panels with `context/merged/lineages.jsonl`. This standalone file includes the regional observations and holds. Discovery reads it without per-panel `--source` flags.

```sh
python3 -B -m genetic_network.lineages "$COLLECTION/merged.jsonl" \
  "$COLLECTION/context/merged/lineages.jsonl" \
  --evidence "$COLLECTION/context/merged/pedigrees.jsonl" \
  --start I7003.AG --system Y --out work/regional-y
```

Two useful flags extend this command:

- Add `--projection "$COLLECTION/context/merged/projection.jsonl"` to compare nested ancestor–descendant clades on common reference trees (`Yleaf YFull 14` and `PhyloTree RSRS 17.2`) instead of requiring verbatim label matches.
- Add `--backward` to restrict matches to people whose mean burial dates are equal to or earlier than the starting person's.

### Reading the output safely

Read `groups.tsv` for grouped matches and `comparisons.tsv` for individual rows. Always check burial dates: in the `I7003.AG` run above, two burials on Soqotra match the Yehud burial on `J-M205`, yet their calendar ranges (`783–880 CE` and `850–1100 CE` vs. `2000–1550 BCE`) sit more than two millennia apart.

Two built-in safeguards apply automatically. First, Discovery excludes flagged, provisional, and low-QC calls from automatic grouping (they remain in the files for manual review). Second, all reviewed duplicate, twin, sparse-coverage, and chronology holds apply even if `--evidence` is omitted.

## Where to go next

- **[PANELS.md](PANELS.md)** — browse the 45 primary panels, 13 evidence layers, cross-panel overlaps, regional coordinate conventions, upstream lineage archives, and sample-level exclusions.
- **[OPERATIONS.md](OPERATIONS.md)** — full release directory layout, 21-column supplemental BAM lineage schema, exact archive-flagging rules, and how to refresh, verify, or replay a collection.
- **[CONTRIBUTING.md](CONTRIBUTING.md)** — public-data policy, merge invariants, and PR checks for adding or updating panels.
