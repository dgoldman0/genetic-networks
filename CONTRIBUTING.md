# Contributing to Portable Genetic Networks

Maintenance is best-effort. Independent forks, mirrors, and standalone collections are welcome under the repository licenses.

## Shared genotype inputs

Follow the [genotype bundle procedure](GENOTYPES.md) when changing
the registered population or its merged marker observations. Commit
only the reviewed file sizes, digests, coverage and recovery instructions.
Keep the bundle and its shadow outside Git. Verify both before use and
preserve all prior bindings and original study inputs.

## Scope and Data Policy

- **Public data only:** Include only strictly public ancient or modern genomic studies cited by published accession/DOI with SHA-256 provenance. Never submit personal or private genomes, raw sequencing intermediates, or local SQLite work histories.
- **Licensing:** Code contributions are accepted under the [MIT License](LICENSE). Derived panels, tables, manifests, and documentation are accepted under [CC BY 4.0](LICENSE-DATA). Upstream genomic archives retain their original terms.

## Submitting or Updating a Panel

1. **Schema and build:** Panels must validate cleanly under [`schema_v1.py`](schema_v1.py) (`schema: 1`, `build: "GRCh37"`, and `min_cm: "4"` to enter `merged.jsonl`). Keep pending work nominations (`candidate` rows) in the source panel; they are excluded from the union.
2. **Context files and screening-exhaust boundary:** Supply only the compact companion tables required to reproduce roster membership, identity checks, measured links, candidate intervals, pedigrees, holds, and pair-support validation (`people.tsv` with `master_id` and `skeletal_code`, `inputs.tsv`, `identity.tsv`, `pedigrees.jsonl` pinned to the exact canonical panel SHA-256 digest, `within_site_baselines.tsv`, `aadr_family_edges.tsv` / `relationships.tsv`, `distant_leads.tsv`, `main_windows.tsv`, `tv_only_windows.tsv`, `map.tsv` where coordinates are shifted, and **compact** `main_leads.tsv` / `tv_only_leads.tsv`).
   - **Filter lead tables before registration:** `main_leads.tsv` and `tv_only_leads.tsv` registered in `sources.tsv` must contain only focal replay rows (`trigger = 1`, `joint = 1`, `reproducible = 1`, `original = quarantine`, windowed pairs, control pairs, or cross-site relaxed leads), never bulk `trigger = 0, joint = 0` or `scope = cross_panel` screening exhaust.
   - **Keep raw screening exhaust in the study repository:** Do not register `seam_leads.tsv`, unfiltered all-pairs lead dumps, or study-internal diagnostics not read by `catalog.py`, `regional_sources.py`, `regional_intervals.py`, or `pair_reviews.py`. Those tables remain permanently reproducible in the originating study repository via the commit pinned in `manifest.tsv` without being copied into every immutable `releases/<SHA>/` snapshot. [The screen checks](lead_replay.py) apply to every live panel. Reserve `source_line` for the registry’s verified extracts of historical screens. New exports should already contain the rows needed for replay.
3. **Registration:** Register approved inputs in [`sources.tsv`](sources.tsv) with role `main` (adds canonical people and evidence to `merged.jsonl`), `evidence` (adds validated same-map links, pedigree arms, or holds over existing canonical people without duplicating profiles), `alternative`, `archive`, `replay`, or `context`, and declare each `main` or `evidence` source's `map_id` in [`maps.tsv`](maps.tsv). Unreviewed panels stage under `additional/` outside the union.
4. **Regional panels** enter [the panel registry](panel_registry.py) as `PanelSpec` entries. Append one group for the panels admitted together. Pick the screen protocol that reproduces the study’s family and interval rules. Attach any reviewed [identity exceptions](roster_reviews.py) and [external sources](lineage_sources.py) to the relevant entry. Existing groups retain their order because earlier releases depend on it.
5. **Union metadata** changes with the people covered by the release. Register the reviewed digests for the annotation extract, reference trees, Y crosswalk and historical profiles together in [union_pins.tsv](union_pins.tsv). Keep the original study input ledgers intact. [Operations](OPERATIONS.md#regional-panels-and-union-metadata) describes how the verifier selects a version.

## Identity and Map Safeguards

[`catalog.py`](catalog.py) rejects merges automatically unless these invariants hold:

- **Reviewed shared identities:** Matching ID spelling never merges profiles automatically. Every individual present in more than one `main` panel requires an explicit row in [`identities.tsv`](identities.tsv) with exact agreement across sources on `master_id`, `skeletal_code`, `assay`, `site`, `date`, `mean_ce`, `review`, and `reserved`.
- **Cross-map boundary (`maps.tsv`):** Every `main` and `evidence` source carries an explicit `map_id` in [`maps.tsv`](maps.tsv). Overlapping cohorts on the same verified `map_id` may contribute segments touching the same canonical person; no shared individual may carry active segments or modern entries from two different `map_id`s, and no measured link may cross a reviewed `hold` pair.
- **Disjoint modern IDs:** Modern participant IDs and entry seed IDs must not collide across panels without review.
- **Schema pin:** `catalog.py` checks `schema_v1.py` against `SCHEMA_DIGEST`; coordinate schema changes with `genetic-network-discovery` (`genetic_network/model.py`) before updating the reader here.

For regional cohorts, [regional_sources.py](regional_sources.py) checks panel members against study rosters, verifies identity across sources, and validates regional intervals against their recorded bounds and map offsets. Duplicate master identifiers under different assay IDs require review, as does a repeated skeletal code at the same locality. These checks depend on source metadata; the catalog holds no raw genotypes with which to detect an unreported duplicate burial.

Regional pedigree files supply birth bounds and family records for reviewed shared individuals, while the Jewish family file covers unshared Jewish-panel profiles. Validate each companion against its original panel digest and compare retained records with the combined file after rebinding. Before incorporating another region, review roster selection, recorded families, held pairs, starting roles, marker rules, and genetic maps, and preserve verification of earlier releases.

## Lineage evidence and external cohorts

AADR-backed panels share the public AADR v66.p1 annotation file. The registry keeps a [reviewed extract](regional_annotations.tsv) of AADR panel members, preserving archive quality warnings and manual Y annotations that study rosters omit. [regional_lineages.py](regional_lineages.py) selects AADR individuals by genetic ID; set `ANNOTATION` to the public `v66.p1_1240K.aadr.PUB.anno` and run `python3 -B verify.py --annotation "$ANNOTATION" --all-lineages` to reproduce the extract and replay searches. Local refreshes use the pinned extract and never open the full archive.

Define each non-AADR or Poseidon cohort as an `ExternalSource` in [lineage_sources.py](lineage_sources.py) and include it in the panel’s `external` tuple. The registry derives `PANEL_EXTERNAL_SOURCES` for the shared `poseidon_observations()` parser in [regional_lineages.py](regional_lineages.py). Pin upstream archives and supplementary tables by SHA-256 and document their field meanings and exclusion rules in [PANELS.md](PANELS.md).

Before changing AADR-backed membership, regenerate `regional_annotations.tsv` for the reviewed source IDs, inspect archive digests, assays, quality flags, and holds, and update the pinned extract digest with the reviewed bytes. An observation key combines the original file digest with `<genetic_id>/Y` or `<genetic_id>/mt`. Reuse that key for a second export of the same observation; separately measured results require their own source and observation ID.

## Combined, supplemental, and projected lineages

[combined_lineages.py](combined_lineages.py) checks the Jewish lineage tables against the historical roster, the public extract, both Jewish panel digests, and the family files. The Jewish roster's `mt` column records quality; only the separately sourced lineage table supplies mitochondrial calls. The exploratory Jewish panel keeps its own companion outside the union. New releases store the deduplicated observations and holds once in `context/merged/lineages.jsonl`. Run `python3 -B verify.py --all-lineages` to compare the combined file and its regional subset with the panel exports. Preserve the original mapping files when verifying earlier releases.

[supplemental_lineages.py](supplemental_lineages.py) validates canonical 21-column BAM-recovered marker tables under `context/supplemental/*.tsv`, cross-checking `master_id`, `assay`, and sex against owning panels and attaching `method="markers"` calls without altering archive records.

[extensions.py](extensions.py) builds the optional release-bound tree projection (`context/merged/projection.jsonl`) from pinned reference paths (`context/merged/trees.tsv`) and optional marker-anchored Y crosswalks (`context/merged/y_crosswalk.tsv`). Reproduce paths from original references when updating trees, keep raw published labels intact so `*(x...)` negative exclusions remain auditable, and leave provisional published assignments in review-only tables.

## Regional extensions and documentation hygiene

Keep established panel names when a regional roster replaces an earlier subset, archive the earlier release, and verify retained profiles and intervals against it. When publishing a new release, update the release snapshot pointer in [README.md](README.md), [GUIDE.md](GUIDE.md), and [PANELS.md](PANELS.md), record per-panel catalog, overlap, boundary, and exception details in [PANELS.md](PANELS.md), document schema or pipeline changes in [OPERATIONS.md](OPERATIONS.md), and keep [GUIDE.md](GUIDE.md) focused on short, task-first research workflows.

## Verification Before Opening a PR

Run from the repository root with Python 3.10+:

```sh
python3 -B -m unittest -v
python3 -B catalog.py --verify current
```

When sibling source checkouts are present, also verify full source agreement and network replay:

```sh
python3 -B catalog.py --check
python3 -B verify.py
```
