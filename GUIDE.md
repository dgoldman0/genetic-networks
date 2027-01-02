# Research guide

Search regional candidate intervals here with Python, or use [Genetic Network Discovery](https://github.com/dgoldman0/genetic-network-discovery) to trace pedigree paths and compare lineages.

## How the collection is organized

The current collection separates four kinds of evidence.

- **Measured DNA segments** (`merged.jsonl` or `<panel>.jsonl`) — published chromosome intervals linking pairs of individuals, plus modern starting entries where available.
- **Regional candidate intervals** (`context/merged/regional_intervals.jsonl`) — all stretches from the original screen behind each selected regional window, with separate repeatability results where available.
- **Family context and holds** (`context/.../pedigrees.jsonl`) — burial date bounds, recorded relationships, screened contacts, and pairs held back as duplicates, twins, sparse-coverage checks, or disputed dates.
- **Uniparental lineages** (`context/.../lineages.jsonl`, plus optional `context/merged/projection.jsonl`) — reported and BAM-recovered Y and mitochondrial haplogroups.

Keep three interpretive rules in mind before running any search:

1. **Shared study membership is not a genetic link.** When the same burial appears in multiple studies (for example, `I21116.AG` on Soqotra, included in both the Jewish comparison set and the Middle East panel), `merged.jsonl` deduplicates it after metadata review and `membership.tsv` traces every study record. Panel tags record study participation, not ancestry or relatedness.
2. **Panels do not share one genetic map or threshold.** Each segment carries its coordinate map (`map_id`), source bounds, and evidence reference; incompatible maps never join on a shared person. The `4 cM` path rule governs graph traversal, not acceptance of a new relative.
3. **Proposals, review tables, and lineage matches are not measured segments.** Only measured intervals carry modern placements. Proposals, review rows, and shared Y or mitochondrial labels—exact or tree-projected—supply investigative context rather than evidence of recent kinship or a shared autosomal segment.

## 1. Point your shell at a release

Every release sits in an immutable directory under `releases/<SHA>/`. Set `COLLECTION` once per analysis and verify the snapshot offline before querying it:

```sh
export COLLECTION="$PWD/releases/d20b8508e4cd7c275687addc163d3ffb5c54dc7c85ce0468b5ac94862fc35039"
python3 -B catalog.py --verify "$COLLECTION"
```

In a locally refreshed checkout, `COLLECTION="$(readlink -f current)"` resolves the active snapshot once so every command reads the same release. To work offline on another machine, copy the entire release directory.

## 2. Choose a panel

- **Use `merged.jsonl`** for cross-study exploration, intermediary searches, and whole-collection lineage lookups (`23,846` historical people across `46` primary panels and `16` same-map `role: evidence` layers). Pending proposals are stripped so the union stays read-only.
- **Use a single `<panel>.jsonl`** when working inside one study's original register or inspecting pending measurement proposals.
- **Use `alternatives/`** for sensitivity or specialized panels outside the union (the `8 cM` Jewish exploratory panel and the post-0 CE Levant/Arabia/Nubia modern-entry panel). Keep `archive/` baselines separate to avoid duplicating profiles.

Browse [PANELS.md](PANELS.md) or the [release index](releases/d20b8508e4cd7c275687addc163d3ffb5c54dc7c85ce0468b5ac94862fc35039/README.md) to pick a specific panel.

For an Akbari sample, look up `source_genetic_id` in
[`people.tsv`](releases/d20b8508e4cd7c275687addc163d3ffb5c54dc7c85ce0468b5ac94862fc35039/context/akbari/people.tsv)
and use the full `genetic_id`, including the `akbari4:` prefix, in searches.
The [capture measurements](releases/d20b8508e4cd7c275687addc163d3ffb5c54dc7c85ce0468b5ac94862fc35039/context/akbari/measurements.tsv)
and [imputed intervals](releases/d20b8508e4cd7c275687addc163d3ffb5c54dc7c85ce0468b5ac94862fc35039/context/akbari_se/intervals.tsv)
use different genetic maps. Check the action or role before treating
a row as a link. The published mean dates support a rough ordering.
Searches that require calendar bounds omit this cohort.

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

Find either ID in [relationships.tsv](releases/d20b8508e4cd7c275687addc163d3ffb5c54dc7c85ce0468b5ac94862fc35039/context/merged/relationships.tsv). A parent–child row with `parent=unknown` establishes the relationship while leaving the generations unresolved; each `full_sibling` row names a pair that passed family review, and earlier contacts, screens, and holds remain in `pedigrees.jsonl`. When comparing two releases, match unordered pairs first before comparing relationship labels and directions so newly oriented parent–child edges stay distinct from newly observed pairs.

To test which dated pedigree models also give each accepted full-sibling pair two shared parents, pass three IDs in order `A B C` to the read-only [trio check](verify_trio.py) from the registry checkout with Discovery installed or available in the neighboring checkout:

```sh
python3 -B verify_trio.py --folder "$COLLECTION" I5319.SG I5320.AG I5321.AG
```

For these three burials in Alaska, only the three-full-sibling model survives (`compatible_templates`). The check applies the release's [reviewed dates](https://github.com/dgoldman0/genetic-network-discovery/blob/main/PEDIGREES.md#which-years-can-fit-together) to pairs `A–B` and `B–C`, requires accepted full siblings on either pair to share both parents, reserves `A–C` for comparison, and respects identity holds across all three pairs. Comparing `feasible_before_sibling_check` against `compatible_count` isolates the sibling filter's effect; an empty template list means the supplied constraints match none of the 70 available templates.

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

### Follow a person into Genetic Pattern Atlas

When two comparisons overlap in one person, ask whether that person
could have shared the same chromosome copy with both partners. First
look up the exact assay in the source review. From the registry
checkout, select the chromosome 5 rows for one assay and
retrieve its biological identifier from the same release.

```sh
ASSAY=I13867.AG
awk -F '\t' -v id="$ASSAY" 'NR == 1 || (($1 == id || $2 == id) && $5 == 5)' \
  "$COLLECTION/context/jewish/erfurt_reviews.tsv"
MASTER=$(awk -F '\t' -v id="$ASSAY" '$1 == id {print $2}' \
  "$COLLECTION/context/merged/historical_profiles.tsv")
```

Check each original line, assay alias, interval and audit outcome.
Follow the evidence reference into the source panel and check
`merged.jsonl` separately. A `pair_review` can have a passing audit
without a measured link in the merged graph. An absent link leaves
sharing open. Before using a person in a test, resolve repeated assays
and apply the [identity screen](https://github.com/dgoldman0/genetic-network-discovery/blob/main/IDENTITY.md)
and the study's eligibility rules. Keep held comparisons out of the test.

Set `STORE` to the [verified descriptive catalog](https://github.com/dgoldman0/genetic-pattern-atlas/blob/main/GUIDE.md#2-verify-a-store-before-reading-it).
For this example, select the collection recorded in that store before
looking up the assay. An earlier store can still use its original release.
Match the first two digests below to `metadata.source_collection` and
`metadata.source_release` in the store manifest. Record the third
digest to identify the store. Stop if either input differs. Use the
`master_id` for the person query, and intersect with `find` at the
chromosome 5 interval because `person` output omits genomic coordinates.

```sh
sha256sum "$COLLECTION/checksums.tsv" "$COLLECTION/merged.jsonl" "$STORE/manifest.json"
pattern-atlas person "$STORE" --person-id "${MASTER:?unknown assay}" --include-unsupported --limit 0
LOCUS=$(pattern-atlas find "$STORE" --chrom 5 --start-cm 88 --end-cm 98 --builder ibd_clade --limit 0 |
  awk -F '\t' 'NR > 1 {print $1}')
CORE=$(pattern-atlas person "$STORE" --person-id "$MASTER" --limit 0 |
  awk -F '\t' -v ids="$LOCUS" 'BEGIN {n = split(ids, a, "\n"); for (i = 1; i <= n; i++) seen[a[i]] = 1}
    $4 == "ibd_clade" && ($3 in seen) {print $3; exit}')
pattern-atlas inspect "$STORE" --vertex "${CORE:?no supported core at locus}"
```

Check the core's source maps and exploratory status. Compare genetic
distances only on the same map. Across maps, align the physical interval
on a common build and check marker order and alleles on both grids.
Use the [verified genotype bundle](GENOTYPES.md#use-a-verified-copy)
that matches the store's merge manifest. Retain the source study's
own read and phase evidence.

At a site where the two partners are homozygous for opposite alleles,
one copy of the intermediary's chromosome cannot match both calls.
Check genotype uncertainty and independent reads before ruling out
continuity. Keep both pair assessments intact. Where either copy fits,
record which missing observations could distinguish them.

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

Read `groups.tsv` for grouped matches and `comparisons.tsv` for individual rows, and always compare burial date ranges across each group because a shared uniparental branch can span millennia: in the `I7003.AG` run above, two burials on Soqotra match the Yehud burial on `J-M205` even though their calendar ranges (`783–880 CE` and `850–1100 CE` vs. `2000–1550 BCE`) sit more than two millennia apart. To order matches by reviewed burial ranges rather than raw means, run `--backward --backward-by burial` with the [matching Discovery source](https://github.com/dgoldman0/genetic-network-discovery/blob/main/LINEAGE_SEARCH.md) and `--dates "$COLLECTION/context/merged/date_overrides.tsv"` (overlapping ranges permit either order).

Two built-in safeguards apply automatically. First, Discovery excludes calls flagged in the lineage file from automatic grouping. Also check the source panel’s `qc_flags` for provisional calls and replicate disagreements that appear only in the study table. Second, all reviewed duplicate, twin, sparse-coverage, and chronology holds apply even if `--evidence` is omitted.

## Where to go next

- **[PANELS.md](PANELS.md)** — browse the 46 primary panels, 16 evidence layers, cross-panel overlaps, regional coordinate conventions, upstream lineage archives, and sample-level exclusions.
- **[OPERATIONS.md](OPERATIONS.md)** — full release directory layout, 21-column supplemental BAM lineage schema, exact archive-flagging rules, and how to refresh, verify, or replay a collection.
- **[CONTRIBUTING.md](CONTRIBUTING.md)** — public-data policy, merge invariants, and PR checks for adding or updating panels.
