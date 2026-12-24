# Technical specification and operations

This reference covers the release directory layout, merge invariants, lineage gating and supplemental-table schemas, and how to refresh, verify, or replay releases locally. For research workflows, see [GUIDE.md](GUIDE.md); for per-panel details and sample-level exceptions, see [PANELS.md](PANELS.md).

## Release directory layout

Every release lives in an immutable folder under `releases/<SHA>/`, named by the SHA-256 digest of its `checksums.tsv`.

| Path inside a release | Role |
|---|---|
| `merged.jsonl` | Read-only union of all primary (`main`) panels: supported historical segments and modern starting observations, with pending proposals stripped |
| `<panel>.jsonl` | Individual primary panels; retain pending nominations (`candidate` rows) for study-specific work |
| `alternatives/<name>.jsonl` | Standalone sensitivity or specialized panels kept outside the union (`jewish-exploratory.jsonl`, `levant_modern.jsonl`) |
| `archive/<name>.jsonl` | Preserved earlier baselines and replays kept separate from primary panels |
| `context/<panel>/pedigrees.jsonl` | Digest-bound birth bounds, recorded family arms, screened contacts, and holds for one panel (`context/jewish/exploratory.jsonl` for the exploratory Jewish panel) |
| `context/merged/pedigrees.jsonl` | Combined family evidence and holds rebound to `merged.jsonl` |
| `context/<panel>/lineages.jsonl` | Reported and BAM-recovered Y and mitochondrial observations for one panel (`context/jewish/exploratory_lineages.jsonl` for the exploratory Jewish panel) |
| `context/merged/lineages.jsonl` | Combined lineage mapping across all historical people (`regional_lineages.jsonl` excludes Jewish-only profiles) |
| `context/merged/projection.jsonl` | Optional release-bound tree projection (`Yleaf YFull 14` and `PhyloTree RSRS 17.2`) built from `trees.tsv` and `y_crosswalk.tsv` |
| `context/supplemental/*.tsv` | Canonical 21-column BAM-recovered marker lineage tables attached alongside archive records |
| `counts.tsv`, `membership.tsv`, `identities.tsv`, `manifest.tsv`, `checksums.tsv` | Exact counts, panel participation and active-interval ownership, reviewed shared identities, source tree revisions, and file digests |

Provenance stays separated by design. The network builder supplies measured intervals and modern starting observations, while study repositories supply family records, lineage exports, and review tables. Editing a study report leaves both inputs intact. Local SQLite work histories and raw genomes remain in their originating workspaces.

## Merge invariants and evidence boundaries

- **Explicit identity reconciliation:** Matching ID spelling never merges profiles automatically. Every individual appearing in more than one `main` panel must have an explicit row in [identities.tsv](identities.tsv) agreeing across sources on `master_id`, `skeletal_code`, `assay`, `site`, `date`, `mean_ce`, `review`, and `reserved`. In `merged.jsonl`, each merged person receives one record listing source memberships (`networks`) and starting roles (`root_in`), while `membership.tsv` records which panel supplied active intervals.
- **Coordinate preservation and cross-map guards:** Each measured segment retains its original bounds and a source-prefixed evidence reference. `min_cm: "4"` controls the minimum overlap propagated during graph traversal; it is not a universal threshold for accepting new kin. No shared person may carry active intervals or modern entries from two different `main` panels; any new cross-map overlap aborts publication until map compatibility and thresholds are reviewed.
- **Pedigree rebinding and review tables:** During refresh, [catalog.py](catalog.py) verifies source panel digests, reviewed identities, assays, and membership before rebinding `pedigrees.jsonl` records (`birth`, `recorded`, `parent_child`, `screen_segment`, `lead`, and `hold` arms) to the merged digest. Auxiliary review tables under `context/` (distant-kinship audits, sensitivity fits, Stage 2/Stage 3 validation summaries, and external queries) stay outside the measured graph and never add edges or support interval placement on their own.

## Lineage gating, supplemental BAM standard, and tree projection

### Automatic-grouping eligibility

When a shared person's observation appears in both the Jewish and regional exports, `context/merged/lineages.jsonl` preserves both origins and counts the observation once. Modern participants have no lineage records here.

To enter automatic grouping in Discovery, an observation must carry a reported label, a passing archive assessment (`Pass`, or curated inclusion on Poseidon panels), and zero archive warnings. The registry flags and withholds observations from automatic grouping when any of these conditions hold (even if a warning concerns a different measurement):

- Non-passing assessments (`MERGE_PASS`, `PROVISIONAL_PASS`, `Questionable`) or any archive warning.
- Manual Y annotations unless cleared by a SHA-256-pinned clerical library-token exemption in `regional_lineages.py`.
- Semicolon-delimited multi-branch `pathPhynder` Y assignments or provisional strings (`possibly`, `likely`, `(?)`, trailing `?`).
- Archive Y entries coded `n/a (female)` for a male, non-standard `rCRS` mtDNA labels, sex-chromosome aneuploidies (`XXY`, `XYY`), mt-discordant replicate clusters, or study-specific release-expansion flags.

Flagged observations stay inspectable in the lineage files. Missing calls emit unresolved records, with Y records restricted to males. All reviewed holds apply to lineage searches even when `--evidence` is omitted.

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

### Tree projection and audited Y crosswalk

[extensions.py](extensions.py) builds `context/merged/projection.jsonl` from `context/merged/trees.tsv` (`Yleaf YFull 14` for Y; `PhyloTree RSRS 17.2` for mtDNA) and the SHA-256-pinned marker-anchored crosswalk in `context/merged/y_crosswalk.tsv`. Raw published archive strings remain untouched in `observations.tsv` and `matches.tsv` so downstream branch hits under crosswalked `*(x...)` labels can be audited directly against their preserved negative exclusions.

## Refreshing, verifying, and replaying releases

From the repository root, run `python3 -B catalog.py` to refresh the local collection from committed `main` branches in the three sibling workspaces (`genetic-network-discovery`, `adna-cross-site-kinship`, `jewish-genetics`). The refresh makes no network requests, submits no jobs, mutates no sibling repositories, executes no sibling code, and creates no Git commits.

[sources.tsv](sources.tsv) assigns each registered input one of five roles (`main`, `alternative`, `archive`, `replay`, `context`). Newly committed `*/outputs/panel.jsonl` files in sibling repositories (excluding baseline and work directories) are staged under `additional/` pending review; variants at other paths must be registered explicitly.

Each release is built in a temporary directory and verified byte-for-byte before the relative `current` symlink swaps atomically. Identical refreshes leave `current` unchanged, earlier directories under `releases/` remain verifiable, and any malformed panel, build mismatch, unreviewed duplicate, or cross-map active overlap aborts publication with the last valid snapshot intact.

| Command | Verification scope |
|---|---|
| `python3 -B catalog.py --check` | Compare `current` byte-for-byte with committed sibling sources and the rebuilt union |
| `python3 -B catalog.py --verify current` | Verify a release offline from its saved panel inputs and `checksums.tsv` |
| `python3 -B verify.py` | Replay lineage mappings, shared identities, holds, historical starts, and modern placement routes in Discovery |
| `python3 -B verify.py --all-lineages` | Replay every regional, Jewish, and combined lineage search and check pair counts |
| `python3 -B verify.py --annotation "$ANNOTATION"` | Reproduce `regional_annotations.tsv` from the public AADR v66.p1 annotation file after checking its SHA-256 |
| `python3 -B -m unittest -v` | Run unit tests covering source isolation, overlap guards, candidate exclusion, recovery, and documentation links |

[schema_v1.py](schema_v1.py) tracks `genetic_network/model.py` at commit `19d26cbef83d5f78c41d077c21509c993d71fb00` of `dgoldman0/genetic-network-discovery`, verified via `SCHEMA_DIGEST` in `catalog.py`.

Explicit manual refresh (`python3 -B catalog.py`) is the standard workflow. An optional systemd user timer (`python3 -B refresh_timer.py`) can poll local sibling `main` branches on a Linux host; inspect or disable it with `systemctl --user status genetic-networks-refresh.service`, `journalctl --user -u genetic-networks-refresh.service`, and `systemctl --user disable --now genetic-networks-refresh.timer`. Copied releases require no background service.

## License

Code in this repository is licensed under the [MIT License](LICENSE). Derived portable panels, tables, manifests, and documentation are licensed under [CC BY 4.0](LICENSE-DATA). Upstream public genomic archives remain governed by their original terms and citation requirements.
