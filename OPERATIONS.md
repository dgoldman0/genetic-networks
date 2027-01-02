# Technical specification and operations

This reference covers the release directory layout, merge invariants, lineage gating and supplemental-table schemas, and how to refresh, verify, or replay releases locally. For research workflows, see [GUIDE.md](GUIDE.md); for per-panel details and sample-level exceptions, see [PANELS.md](PANELS.md).

## Optional genotype storage

The registry owns the [shared genotype bundle](GENOTYPES.md) and records
compatible collections in [genotype_bundles.tsv](genotype_bundles.tsv).
Run [the bundle verifier](genotype_bundle.py) before passing a directory
to a numerical study. Its primary copy and separate shadow are durable
inputs. Neither the release builder nor the portable verifier requires
them. Original reads and study-specific panels remain with their sources.

## Release directory layout

Every release lives in an immutable folder under `releases/<SHA>/`, named by the SHA-256 digest of its `checksums.tsv`.

| Path inside a release | Role |
|---|---|
| `merged.jsonl` | Read-only `canonical-registry-v1` (`schema: 1`) union of all `main` panels and same-map `evidence` layers, with pending proposals stripped |
| `<panel>.jsonl` | Individual primary panels; retain pending nominations (`candidate` rows) for study-specific work |
| `evidence/<name>.jsonl` | Optional `role: evidence` cohort layers adding validated same-map links, pedigree arms, or holds over existing canonical people |
| `alternatives/<name>.jsonl` | Standalone sensitivity or specialized panels kept outside the union (`jewish-exploratory.jsonl`, `levant_modern.jsonl`) |
| `archive/<name>.jsonl` | Preserved earlier baselines and replays kept separate from primary panels |
| `context/<panel>/pedigrees.jsonl` | Digest-bound birth bounds, recorded family arms, screened contacts, and holds for one panel (`context/jewish/exploratory.jsonl` for the exploratory Jewish panel) |
| `context/merged/pedigrees.jsonl` | Combined family evidence, birth ranges for `14,475` people, `670` directed parent–child arms, and holds rebound to `merged.jsonl` |
| `context/merged/relationships.tsv` | All parent–child pairs, reviewed full siblings and five other archive revisions, bound to the panel digest |
| `context/study66_67_relationships/review.tsv` | Pair decisions with the original classification, marker count and any incompatible parent–child comparisons |
| `context/merged/validation.jsonl` | Release-bound `pair-support-v1` pair assessments, Study 66 & Study 67 relationship/direction checks, and prior results for Discovery `--validation` |
| `context/merged/regional_intervals.jsonl` | Candidate intervals behind selected 12 cM windows, with the original screen, window measurements and marker selection results |
| `context/merged/date_overrides.tsv` | Twenty reviewed burial ranges bound to the graph for Discovery `--dates`. The Study 71 source table also includes one sensitivity test excluded from this file. |
| `context/merged/historical_profiles.tsv` | Unified `23,846`-row historical, cultural, osteological, and site metadata table outside the measured graph |
| `context/<panel>/lineages.jsonl` | Reported and BAM-recovered Y and mitochondrial observations for one panel (`context/jewish/exploratory_lineages.jsonl` for the exploratory Jewish panel) |
| `context/merged/lineages.jsonl` | Standalone deduplicated lineage observations and holds for all historical people |
| `context/merged/projection.jsonl` | Optional release-bound tree projection (`Yleaf YFull 14` and `PhyloTree RSRS 17.2`) built from `trees.tsv` and `y_crosswalk.tsv` |
| `context/supplemental/*.tsv` | Canonical 21-column BAM-recovered marker lineage tables attached alongside archive records |
| `counts.tsv`, `membership.tsv`, `identities.tsv`, `maps.tsv`, `manifest.tsv`, `checksums.tsv` | Exact counts, panel participation and `map_id` ownership, reviewed shared identities, coordinate-map declarations, source tree revisions, and file digests |

Provenance stays separated by design. The network builder supplies measured intervals and modern starting observations, while study repositories supply family records, lineage exports, and review tables. Editing a study report leaves both inputs intact. Local SQLite work histories and raw genomes remain in their originating workspaces.

## Merge invariants and evidence boundaries

- **Explicit identity reconciliation:** Matching ID spelling never merges profiles automatically. Every individual appearing in more than one `main` panel must have an explicit row in [identities.tsv](identities.tsv) agreeing across sources on `master_id`, `skeletal_code`, `assay`, `site`, `date`, `mean_ce`, `review`, and `reserved`. Under `canonical-registry-v1`, each merged person carries `source_networks` and `root_in`, while `membership.tsv` records `panels`, `roots`, `segment_or_entry_source`, and `map_id` (allowing `select_cohort.py` to slice by panel membership unchanged).
- **Map-ID compatibility guard (`maps.tsv`):** Every `main` and `evidence` source declares a `map_id` in [maps.tsv](maps.tsv) (for example, `grch37_1240k_std` for standard GRCh37 AADR/Poseidon 1240K/2M screens vs. `grch37_pacific_offset`, `grch37_armenia_offset`, `grch37_mediterranean_legacy`, and `grch37_jewish_imputed`). Each segment keeps its original bounds, `map_id`, and source-prefixed reference. `min_cm: "4"` controls traversal overlap, not acceptance of new kin. Overlapping sources on the **same** `map_id` may contribute segments touching the same person; any endpoint carrying active intervals or entries from two different `map_id`s aborts publication.
- **Overlapping cohort layers (`role: evidence`):** Slices over already-registered canonical people register as `role: evidence` JSONL files (`kind: "evidence_layer"`, `schema: 1`, `build: "GRCh37"`, `min_cm: "4"`, matching `map_id`). Records may include optional `person_check` assertions (`id`, `master_id`, `assay`), `link` segments (deduplicated cleanly if identical to an existing `(pair, span)`), and pedigree `arm` records (including `hold` arms). No `link` in `merged.jsonl` may cross any held pair.
- **Pedigree rebinding, legacy compatibility, and review tables:** During refresh, [catalog.py](catalog.py) verifies source panel digests, reviewed identities, assays, and membership before rebinding `pedigrees.jsonl` records (`birth`, `recorded`, `parent_child`, `screen_segment`, `lead`, and `hold` arms) to the merged digest. Archived snapshots predating `maps.tsv` remain verifiable offline under the legacy `source-labelled-union-v1` protocol. Auxiliary review tables under `context/` stay outside the measured graph and never add edges on their own.

## Regional panels and union metadata

[The panel registry](panel_registry.py) orders the regional panels by admission group. Each release includes complete groups in order. A panel’s specification selects the screening protocol, roster exceptions and external annotation sources used to verify its people, pedigrees, measured intervals and lineage observations. The Pacific panel also contributes regional lineages. The Jewish panel supplies the remaining observations in the combined file.

[The union input table](union_pins.tsv) records the reviewed SHA-256 digests of `regional_annotations.tsv`, `trees.tsv`, `y_crosswalk.tsv` and `historical_profiles.tsv`. The `through` column names the last panel in the release’s regional inventory. For inventories with several versions, `when_present` names the file that identifies a later version. A dash selects the default version or marks an absent table in a digest column. [The verifier](union_metadata.py) requires one matching version and checks each profile’s identifier, master identifier, panel memberships and primary panel against the merged graph. The earliest family releases predate the annotation extract.

[The Akbari adapter](akbari.py) verifies the original Study 71 table
in `context/merged/study71_profiles.tsv` and adds the capture roster to
produce the current historical profiles. It derives measured-link flags
from all primary panels and evidence layers. The capture export supplies sex and
mean dates but leaves birth ranges unknown. The verifier checks sex
against the roster and rejects birth records for this panel.

## Compact screening tables

`context_policy=compact-v1` applies to every row of new manifests. The registry leaves `seam_leads.tsv` and bulk screening results in the study repository. [The screening checks](lead_replay.py) retain focal pairs that triggered either screen, met joint or reproducibility criteria, entered quarantine or qualified for the relaxed cross-site review. Window tables, relationship controls, family edges and distant leads also identify pairs needed for replay. The main and transversion-only screens share the selected pairs. New panel exports supply these rows directly.

For 36 earlier tables from 19 panels, [lead_extracts.tsv](lead_extracts.tsv) identifies the reviewed source and extract by path and SHA-256. Each retained row preserves the original fields and adds `source_line`, the study file’s one-based line number including the header. In `manifest.tsv`, `sha256` and `bytes` describe the packaged file. Only extracts carry a `source_sha256` value, which identifies the complete study file. The panel’s `measurements` digest continues to identify its original main screen.

Offline verification checks each extract against the registered digest pair, panel owner, source path and revision. A refresh or `--check` also reads the original committed tables, repeats the selection and checks the resulting bytes. The pair validation and interval headers identify the packaged tables. The interval header also records the original digest for each extract. Earlier releases without `context_policy` retain their original full tables and indexes.

## Pair reviews and archived pedigree merges

New collections carry `pair_policy=pair-support-v1` on every row of
`manifest.tsv`. Older releases omit the column and replay the original
merge exactly. The offline verifier and `--check` use the policy of the
release under test. The next refresh uses the new policy.

After the existing ownership checks, reconcile all observations for a pair
together. An identity hold blocks traversal and publication of any crossing
link. Conflicting parental directions stop assembly. Prefer an explicit
parent–child record, a documented relationship, a segment screen and then
a lead, in that order. Keep the chosen source's observation intact.
For equivalent claims prefer the owner, then lexical source ID.
The measured panel retains its coordinates and digest for identical inputs.

The generated `context/merged/validation.jsonl` records the panel and
pedigree digests, every contributing source row and the reviewed checks.
Source row numbers are one-based JSON Lines positions. Table references
use the unordered pair and, where needed, the comparison pool or study
sample names. Use the release manifest for the underlying source revision
and path. [The review adapter](pair_reviews.py) checks the archived
decision rules. Discovery derives tiers when reading the companion.

The first review covers the Study 64 Wave 5 decision table and Study 65
Tatarka-Hill evidence. It replays the global and regional four-way
thresholds from saved statistics, including the selected pool and accepted
tract count. The stricter robustness assessment requires complete
substitution-class coverage with positive all-marker and transversion
kinship calls, and an unchanged transversion call after each chromosome
omission. Regional pools already used to select a pair earn no additional
credit. The diploid check verifies identities, quality gates, tract counts,
the threefold comparison against the Chuiya control, the small-population
expectation and lower raw-read mismatch inside the tested regions. The
control falls below the imputation threshold, so the review checks its
qualifying tracts against the archived raw-read measurements. Run
accessions identify the source reads. Library identities remain unknown.
These replays do not regenerate
genotypes or establish independent sequencing. An earlier inconclusive
screen stays in the history when the diploid result supplies the first
positive decision. Other negative or withheld findings against existing
arms remain under review. Results without an arm or link are prior tests.
Unaudited pairs remain unassessed.

For regional screens, [the interval checks](regional_sources.py) first
reconstruct accepted links under each study's own identity and selection
rules. The review matches a unique lead to the measured window, requires
both decision flags and at least 11 forward votes, and checks the physical
and genetic coordinates. Both alleles must show excess sharing. Observed
mismatches must fall below expectation for the applicable marker sets.
The reverse schedule must recover the same vote count and window for V1.
An accepted forward call without a reverse schedule receives V0. A
disagreement requires review. Running the same schedule in reverse order
establishes reproducibility only. It earns no independent replication credit.

For Study 66 (`study66_directed_pedigrees`), the adapter verifies the 24
full-sibling controls, 3 unconfounded negative controls, autosomal
first-degree (`Adaptive Kinship 0.4.0` global / `hapROH --roh` / KFJ LOCO)
decisions, strict DAG integrity across all 384 promoted directed
`parent_child` arms, and opposite-sex/same-sex direction audits. It records
narrower `scope="relationship"` and `scope="direction"` checks (including
`fail` relationship checks on 2nd-degree pairs mislabeled in AADR as `1.0d`)
without modifying `V0`–`V3` `scope="pair"` tiers, and logs absent negative or
low-TV comparisons (including `KFJ017.AG × KFJ043.AG`) as `prior` records.

For Study 67 (`study67_unannotated_pedigrees`), the adapter verifies all 56
calibration controls (`24` PC + `24` SIB in `global41`; `4` PC + `4` SIB in
`trackb43`), all 9 official `hapROH --roh` masked rescues, strict DAG
integrity across all 281 newly promoted directed `parent_child` arms, and
autosomal classifications across `461` verified parent–child pairs, `510`
calibrated IBD2/LOCO full-sibling pairs, and `5` refuted upstream AADR `1.0d`
misannotations (recording `scope="relationship"` and `scope="direction"`
checks plus `67-aadr-audit` `fail` checks without altering `V0`–`V3` pair
tiers).

For Study 71 (`west_eurasian_roots_evidence`), the adapter replays all `121`
Stage-2 targets across the global 45-panel and five regional ancestry-matched
local-peer pools (`final_disposition.tsv`, `stage2_global_summary.tsv`,
`local_sensitivity_summary.tsv`, and `local_sensitivity_tracts.tsv`), verifying
all `99` zero-null `>= 12 cM` 4-way tracts across `13` promoted pairs (`71-screen`,
`71-replay`, `71-pool-*`, `71-markers`, `71-omit`), retaining unpromoted parked
arms under review, and logging `16` explicit Paleolithic and cross-panel seam
comparisons outside `pedigrees.jsonl` as `prior` records.

For the Akbari capture panel, `measurements.tsv` identifies each original
tract and pair test by line number including the header. The adapter
rechecks four-way intervals of at least 12 cM, the local comparisons on
all markers and transversions, and the chromosome omission results.
For imputed intervals it verifies the shared map positions and the
read comparisons in the corresponding study table. Both protocols
receive V1 for a successful replay of the same observations. Shorter
intervals and comparisons across incompatible maps remain in the
review tables. A test without a pair in the graph can appear as a
`prior` record.

### Jewish study results

The [Jewish review adapter](jewish_review.py) reads the 25 tables in `context/jewish/review/`. It also accepts the earlier 20-table review and releases predating the review. The window index covers 33 earlier marker tests on missing pairs. One chromosome 7 test already has an Erfurt recheck, leaving 32 additional prior results. A sparse window had too few markers for a decision. Study 21 copy assignments and their controls remain context for specific groups and intervals. The adapter recomputes both reserved-marker decisions from counts, matches every accepted reference and span to its merged map, and checks the study decision for each pair. The primary test requires at least 30 sites inside and 300 outside, including six and 60 transversions respectively. Inside mismatch rates must fall below 90% of the outside rate overall and below the outside rate on transversions. Both partitions must pass. Later density and region checks have interval scope. Repeated fits on the same reads provide no independent replication.

The validation file includes previous tests only for missing pairs whose exact assay identifiers are usable. Numeric references into review tables are one-based line numbers including the header. A pair of line numbers identifies the check and audit. The `regional.tsv` reference column points to the original study lines. The protocol names distinguish Study 22 Levant matches and medieval extensions, Study 23 Sidon calls, Study 24 Tell el-Hesi windows and the unjoined chromosome 6 sensitivity analysis. `context/merged/jewish_screens.jsonl` binds candidate intervals to the merged panel digest with separate sources for each protocol. The screen file has no effect on map ownership, measured links or family traversal.

### Reviewing family relationships together

[The family review](family_review.py) verifies the original nine-entry `study66_67_relationships/inputs.tsv` ledger by digest. Eight score and evidence files travel with the release and reproduce the Study 66 and 67 decisions offline. The ninth entry identifies the 13,955-person profile table used by Study 66. A refresh or `--check` verifies that table at the recorded source revision. Offline verification checks its original digest in the ledger. The live union has 23,846 profiles and its own reviewed digest.

The family review layer adds no intervals. Only this reviewed layer can replace an equally ranked `recorded` description. The original descriptions and failed checks remain in the source files and validation record. Identity holds, previously identified parents and the direction of every existing parent–child record remain protected.

The [trio check](verify_trio.py) uses the accepted `full_sibling` rows in the release alongside Discovery's parent–child constraints and audited dates. The two observed arms are evaluated separately. A shared sibling never creates another pair. A direct comparison inconsistent with the implied shared parent keeps the sibling classification under review. The review leaves the measured evidence and the pair validation tier intact.

A disagreement between a verified mother and child cannot identify the faulty mitochondrial call. The registry flags each of the two original observations before building regional and combined lineage files and tree projections. It checks the exact archive labels and owning panel and leaves Y observations, independent marker calls and earlier releases unchanged.

## Regional candidate intervals

[The interval builder](regional_intervals.py) follows each measured link
whose reference names `main_windows.tsv` or `tv_only_windows.tsv`.
It requires an exact match to the owning study, map, unordered assay
or master IDs, window coordinates in base pairs and centimorgans (cM),
and the original screen's chosen window. It rejects missing or ambiguous
matches and held pairs. The main and transversion-only runs can select
different windows for the same pair. Only the run that supplied the link
enters this collection. A missing pair gives no information about what
other searches found.

The `carpathian_calendar` evidence layer uses the original
`carpathian_migration` screen and window tables. Follow `sources` to
those rows. The builder verifies the layer digest, map, source revision
and assay membership. A measured contact without a pedigree arm must
have a retained pair review covering its exact link references.

The first JSON line names the `regional-intervals-v1` policy and schema 1.
`release` is the SHA-256 digest of `merged.jsonl`, and `validation_sha256`
binds the pair assessments. The header gives the build, counts, voting
rule and an `artifacts` index mapping release paths to the source
repository, revision, path and SHA-256 digest. Each subsequent line
describes one selected link and all the candidates in its source row.

| Field | Scope |
|---|---|
| `a`, `b`, `ref` | Sorted canonical assay IDs and the exact measured link reference, including the original study IDs |
| `network`, `map_id`, `protocol`, `pair_status` | Owning panel, genetic map, `regional-main` or `regional-tv-only`, and the existing assessment of the pair |
| `sources` | The screen and window each cite a release file and one-based line number including the header. In an extract, follow `source_line` to the original study row. When present, the draws file uses the canonical assay IDs, arm and draw number. |
| `screen` | Genome-wide marker counts (`overlap`, `tv`), mismatch ratios, standardized scores and original decisions. The `trigger` flag records entry through the genome-wide threshold. |
| `selected.span` | Chromosome, inclusive physical start and end in base pairs, then genetic start and end in cM, as in the measured link |
| `selected.markers` | Window-specific site counts, observed and expected mismatches, ratios and allele excess. In a transversion-only run, the two marker columns describe the same sites. |
| `outside_chromosome` | Study 20 counted observed and expected mismatches after omitting the selected chromosome. Its window-specific markers are null. Other panels leave this field null. |
| `selection` | Priority votes for the selected window, optional reverse schedule votes, counts passing anywhere, source reproducibility flag and the density control's own best vote total and window where reported |
| `intervals` | Original ordered `baseline` candidates. Each carries `chrom`, `start_cm`, `end_cm`, `relation`, `support` and `replay`. Genetic positions and decimal measurements use strings. |

The relation is `contains_selected`, `same_chromosome` for another
interval on the selected chromosome, or `other_chromosome`. Only the
selected window has measured physical bounds in this collection.
Preserve the signed genetic coordinates when comparing candidates.
Discovery's `--screens` requires physical bounds as well, so use
[the interval search](search_intervals.py) for these genetic coordinates.

### Reading the support for one candidate

For the Middle East and Dulan panels, each of 20 priority selections
can vote once for a full 12 cM window within a candidate. The replay
keeps the earliest window with the most votes and applies the same
procedure separately to the 20 density controls. The best result across
all candidates must reproduce the study's window and vote count in
each arm. Each candidate's `replay` gives both results. A window uses
`chrom:start_cm:end_cm` and is null at zero votes. A null `replay` means
the individual selections were unavailable.

| `support` | Evidence for a 12 cM window inside the candidate |
|---|---|
| `selected_window` | Contains the measured link. Read its votes from `selection.priority_votes`. |
| `recurrent_window` | A further window received at least 11 priority votes in the replay. |
| `below_threshold` | No window reached 11 priority votes in the replay. |
| `baseline_only` | The source lists this candidate without enough information to replay its votes. |

These votes measure sensitivity to marker selection. They do not
establish sharing across the entire candidate or transmission of a
particular chromosome copy. The screen and the measured link reuse
observations. In a blind evaluation, withhold the corresponding candidate
records from the search and report agreement with them separately from
recovery of the measured window.

The search returns one row per matching interval. `--region` requires
positive genetic overlap and `--min-overlap-cm` includes equality.
`--support` filters on the labels above. `--jsonl` emits the pair fields
with one `interval`, the build and `overlap_cm` (null without a region).
An empty search writes no rows.

For batch analysis, call `header, pairs = search_intervals.read(folder)`
once and index the records by `(a, b, ref)`. Both the returned header and
the JSON search results give the panel digest in `release` and the SHA-256
digest of `checksums.tsv` in `collection`. Record both because collections
can share the same graph and differ in their companion files. The reader
checks the panel, review and interval file digests. Use
`catalog.py --verify` for full offline regeneration.

Registration of the Middle East screen and both draw tables enables
this companion. Older releases lack all three and replay unchanged.

## Lineage gating, supplemental BAM standard, and tree projection

[The regional view](regional_lineages.py) selects observations for people with at least one regional membership in `merged.jsonl` and holds whose two endpoints qualify. A shared person therefore remains visible. `context/lineage_counts.tsv` reports counts by regional panel. For older releases the verifier still rebuilds `context/merged/regional_lineages.jsonl` in its original format, including source mappings where required.

### Automatic-grouping eligibility

When a shared person's observation appears in both the Jewish and regional exports, [combined_lineages.py](combined_lineages.py) verifies exact agreement across exports and emits the deduplicated observation once in standalone `context/merged/lineages.jsonl` (requiring zero `--source` arguments in Discovery). Modern participants have no lineage records here.

To enter automatic grouping in Discovery, an observation must carry a reported label, a passing archive assessment (`Pass`, or reviewed inclusion on Poseidon and Akbari capture panels), and zero archive warnings. The registry flags and withholds observations from automatic grouping when any of these conditions hold (even if a warning concerns a different measurement):

- Non-passing assessments (`MERGE_PASS`, `PROVISIONAL_PASS`, `Questionable`) or any archive warning.
- Manual Y annotations unless cleared by a SHA-256-pinned clerical library-token exemption in `regional_lineages.py`.
- Semicolon-delimited multi-branch `pathPhynder` Y assignments or provisional strings (`possibly`, `likely`, `(?)`, trailing `?`).
- Archive Y entries coded `n/a (female)` for a male, non-standard `rCRS` mtDNA labels, sex-chromosome aneuploidies (`XXY`, `XYY`), mt-discordant replicate clusters, or study-specific release-expansion flags.

Warnings in a panel’s `qc_flags` can be more specific than the lineage file’s flags. Check [the panel exclusions](PANELS.md#coverage-and-tree-projection) before interpreting a label. Flagged observations stay inspectable in the lineage files. Missing calls emit unresolved records, with Y records restricted to males. All reviewed holds apply to lineage searches even when `--evidence` is omitted.

### Supplemental BAM-recovered lineage standard

Canonical tables under `context/supplemental/*.tsv` attach BAM-derived `method="markers"` calls alongside untouched archive records rather than overwriting them. [supplemental_lineages.py](supplemental_lineages.py) enforces a fixed 21-column header and cross-checks `master_id`, `assay`, and sex against each owning panel:

```text
genetic_id  master_id  system  assay  method  branch  tree  version  resolution
support  flags  source_accession  source_run  source_sha256  build  orientation
supporting_ref  conflicting_ref  missing_ref  callable_ref  qc_tier
```

- `supported` (high QC) and `reported` (moderate QC) calls enter unflagged automatic searches.
- `uncertain` (low QC) calls remain flagged and excluded from automatic grouping.
- In Discovery, unflagged blank archive placeholders (`branch=null, support="uncertain", flags=[]`) coexist transparently with recovered marker calls, and multi-origin projections declare explicit `origins` on `project` rows.

For the capture cohort, the verifier checks concordant mitochondrial
labels against both the library and read sources. Disagreements remain
flagged. Two raw labels on different named tree versions cannot establish
a match by spelling alone.

### Tree projection and audited Y crosswalk

[extensions.py](extensions.py) builds `context/merged/projection.jsonl` from `context/merged/trees.tsv` (`Yleaf YFull 14` for Y; `PhyloTree RSRS 17.2` for mtDNA) and the SHA-256-pinned marker-anchored crosswalk in `context/merged/y_crosswalk.tsv`. Raw published archive strings remain untouched in `observations.tsv` and `matches.tsv` so downstream branch hits under crosswalked `*(x...)` labels can be audited directly against their preserved negative exclusions.

## Refreshing, verifying, and replaying releases

From the repository root, run `python3 -B catalog.py` to refresh the local collection from committed `main` branches in the three sibling workspaces (`genetic-network-discovery`, `adna-cross-site-kinship`, `jewish-genetics`). The refresh makes no network requests, submits no jobs, mutates no sibling repositories, executes no sibling code, and creates no Git commits.

[sources.tsv](sources.tsv) assigns each registered input one of six roles (`main`, `evidence`, `alternative`, `archive`, `replay`, `context`). Newly committed `*/outputs/panel.jsonl` files in sibling repositories (excluding baseline and work directories) are staged under `additional/` pending review; variants at other paths must be registered explicitly.

Each release is built in a temporary directory and verified byte-for-byte before the relative `current` symlink swaps atomically. Identical refreshes leave `current` unchanged, earlier directories under `releases/` remain verifiable, and any malformed panel, build mismatch, unreviewed duplicate, or cross-map active overlap aborts publication with the last valid snapshot intact.

Keep every published release under its original digest so that cited results remain reproducible. Refreshes never prune older snapshots. A portable copy needs just the chosen release and the registry code and verification tables for offline checking. The local `current` pointer is independent of the published links. The full archive test selects Git-tracked releases in a checkout and all release folders in an exported copy.

| Command | Verification scope |
|---|---|
| `python3 -B catalog.py --check` | Compare `current` byte-for-byte with a fresh assembly from committed sibling inputs |
| `python3 -B catalog.py --verify current` | Verify a release offline from its saved panel inputs and `checksums.tsv` |
| `python3 -B verify.py` | Replay lineage mappings, shared identities, holds, historical starts, and modern placement routes in Discovery |
| `python3 -B verify.py --all-lineages` | Replay every regional, Jewish, and combined lineage search and check pair counts |
| `python3 -B verify.py --annotation "$ANNOTATION"` | Reproduce `regional_annotations.tsv` from the public AADR v66.p1 annotation file after checking its SHA-256 |
| `python3 -B -m unittest -v` | Run unit tests covering source isolation, overlap guards, candidate exclusion, recovery, protocol-milestone archives, and documentation links (set `VERIFY_ALL_ARCHIVES=1` to also replay every frozen historical release) |

[schema_v1.py](schema_v1.py) tracks `genetic_network/model.py` at commit `d470ee36b59c4b7b9c0366ac9c1606432d56f385` of `dgoldman0/genetic-network-discovery`, verified via `SCHEMA_DIGEST` in `catalog.py`.

Explicit manual refresh (`python3 -B catalog.py`) is the standard workflow. An optional systemd user timer (`python3 -B refresh_timer.py`) can poll local sibling `main` branches on a Linux host; inspect or disable it with `systemctl --user status genetic-networks-refresh.service`, `journalctl --user -u genetic-networks-refresh.service`, and `systemctl --user disable --now genetic-networks-refresh.timer`. Copied releases require no background service.

## License

Code in this repository is licensed under the [MIT License](LICENSE). Derived portable panels, tables, manifests, and documentation are licensed under [CC BY 4.0](LICENSE-DATA). Upstream public genomic archives remain governed by their original terms and citation requirements.
