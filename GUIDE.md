# Research guide

Use this guide to run pedigree and lineage searches on the collection with [Genetic Network Discovery](https://github.com/dgoldman0/genetic-network-discovery) and read the results without overinterpreting them.

## How the collection is organized

Every published release contains three layers of data:

- **Measured DNA segments** (`merged.jsonl` or `<panel>.jsonl`) — published chromosome intervals linking pairs of individuals, plus modern starting entries where available.
- **Family context and holds** (`context/.../pedigrees.jsonl`) — burial date bounds, recorded relationships, screened contacts, and pairs held back as duplicates, twins, sparse-coverage checks, or disputed dates.
- **Uniparental lineages** (`context/.../lineages.jsonl`, plus optional `context/merged/projection.jsonl`) — reported and BAM-recovered Y and mitochondrial haplogroups.

Keep three interpretive rules in mind before running any search:

1. **Shared study membership is not a genetic link.** When the same burial appears in multiple studies (for example, `I21116.AG` on Soqotra, included in both the Jewish comparison set and the Middle East panel), `merged.jsonl` deduplicates it after metadata review. Panel tags record study participation, not ancestry or relatedness.
2. **Panels do not share one genetic map or threshold.** Each segment keeps its source panel's coordinates and evidence reference. The `4 cM` path rule governs graph traversal, not acceptance of a new relative.
3. **Proposals, review tables, and lineage matches are not measured segments.** Only measured intervals carry modern placements. A shared Y or mitochondrial label—exact or tree-projected—establishes neither recent kinship nor a shared autosomal segment.

## 1. Point your shell at a release

Every release sits in an immutable directory under `releases/<SHA>/`. Set `COLLECTION` once per analysis and verify the snapshot offline before querying it:

```sh
export COLLECTION="$PWD/releases/7348bc78c18b3d22ea4973e31ac9ca85fe36ea3d7542bf6155cc271c2b821c49"
python3 -B catalog.py --verify "$COLLECTION"
```

In a locally refreshed checkout, `COLLECTION="$(readlink -f current)"` resolves the active snapshot once so every command reads the same release. To work offline on another machine, copy the entire release directory.

## 2. Choose a panel

- **Use `merged.jsonl`** for cross-study exploration, intermediary searches, and whole-collection lineage lookups (`8,672` historical people across `28` primary panels). Pending proposals are stripped so the union stays read-only.
- **Use a single `<panel>.jsonl`** when working inside one study's original register or inspecting pending measurement proposals.
- **Use `alternatives/`** for sensitivity or specialized panels outside the union (the `8 cM` Jewish exploratory panel and the post-0 CE Levant/Arabia/Nubia modern-entry panel). Keep `archive/` baselines separate to avoid duplicating profiles.

Browse [PANELS.md](PANELS.md) or the [release index](releases/7348bc78c18b3d22ea4973e31ac9ca85fe36ea3d7542bf6155cc271c2b821c49/README.md) to pick a specific panel.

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

Build the `--source` list from `counts.tsv` so the command works across all primary panels without hardcoding panel names:

```sh
SOURCES=()
while IFS=$'\t' read -r panel role _; do
  [ "$role" = "main" ] && SOURCES+=(--source "$panel" "$COLLECTION/$panel.jsonl" "$COLLECTION/context/$panel/lineages.jsonl")
done < "$COLLECTION/counts.tsv"

python3 -B -m genetic_network.lineages "$COLLECTION/merged.jsonl" \
  "$COLLECTION/context/merged/lineages.jsonl" \
  "${SOURCES[@]}" \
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

- **[PANELS.md](PANELS.md)** — browse the 28 primary panels, cross-panel overlaps, regional coordinate conventions, upstream lineage archives, and sample-level exclusions.
- **[OPERATIONS.md](OPERATIONS.md)** — full release directory layout, 21-column supplemental BAM lineage schema, exact archive-flagging rules, and how to refresh, verify, or replay a collection.
- **[CONTRIBUTING.md](CONTRIBUTING.md)** — public-data policy, merge invariants, and PR checks for adding or updating panels.
