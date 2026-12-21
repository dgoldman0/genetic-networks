# Contributing to Portable Genetic Networks

Maintenance is best-effort. Independent forks, mirrors, and standalone collections are welcome under the repository licenses.

## Scope and Data Policy

- **Public data only:** Include only strictly public ancient or modern genomic studies cited by published accession/DOI with SHA-256 provenance. Never submit personal or private genomes, raw sequencing intermediates, or local SQLite work histories.
- **Licensing:** Code contributions are accepted under the [MIT License](LICENSE). Derived panels, tables, manifests, and documentation are accepted under [CC BY 4.0](LICENSE-DATA). Upstream genomic archives retain their original terms.

## Submitting or Updating a Panel

1. **Schema and build:** Panels must validate cleanly under [`schema_v1.py`](schema_v1.py) (`schema: 1`, `build: "GRCh37"`, and `min_cm: "4"` to enter `merged.jsonl`). Keep pending work nominations (`candidate` rows) in the source panel; they are excluded from the union.
2. **Context files:** Supply companion roster metadata (`people.tsv` with `master_id` and `skeletal_code`), document any shifted genetic coordinates (`map.tsv`), and pin any optional `pedigrees.jsonl` context to the exact canonical panel SHA-256 digest.
3. **Registration:** Register approved inputs in [`sources.tsv`](sources.tsv) with role `main` (enters `merged.jsonl`), `alternative`, `archive`, `replay`, or `context`. Unreviewed panels stage under `additional/` outside the union.

## Identity and Map Safeguards

[`catalog.py`](catalog.py) rejects merges automatically unless these invariants hold:

- **Reviewed shared identities:** Matching ID spelling never merges profiles automatically. Every individual present in more than one `main` panel requires an explicit row in [`identities.tsv`](identities.tsv) with exact agreement across sources on `master_id`, `skeletal_code`, `assay`, `site`, `date`, `mean_ce`, `review`, and `reserved`.
- **Cross-map boundary:** No shared individual may carry active segments or modern entries from two different `main` panels until genetic-map compatibility and thresholds are explicitly reviewed.
- **Disjoint modern IDs:** Modern participant IDs and entry seed IDs must not collide across panels without review.
- **Schema pin:** `catalog.py` checks `schema_v1.py` against `SCHEMA_DIGEST`; coordinate schema changes with `genetic-network-discovery` (`genetic_network/model.py`) before updating the reader here.

For the five-panel collection, [regional_sources.py](regional_sources.py) selects panel members from the study rosters, checks identity across all five sources and reconstructs the regional intervals against their recorded bounds and map offsets. Duplicate master identifiers under different assay IDs require review, as does a repeated skeletal code at the same locality. These checks depend on the source metadata. The catalog has no raw genotypes with which to identify an unreported duplicate burial.

The regional file supplies birth bounds and family records for each reviewed shared person. The Jewish family file covers unshared profiles. Validate the evidence against its original panel digest and compare each retained record with the combined file after rebinding. Before incorporating another region, review the roster selection, recorded families, held pairs, starting roles, marker rules and genetic map. Preserve the verification of earlier releases.

## Regional lineage evidence

The four regional input manifests identify the same public AADR v66.p1 annotation file. The registry keeps a [reviewed extract](regional_annotations.tsv) of the panel members, including the Pacific quality warnings and manual Y annotations omitted from the source rosters. [The extractor](regional_lineages.py) selects people by genetic ID. Set `ANNOTATION` to the public `v66.p1_1240K.aadr.PUB.anno` and run `python3 -B verify.py --annotation "$ANNOTATION" --all-lineages` to reproduce the extract and replay the searches. The automatic refresh uses the pinned extract and never opens the full archive.

Before changing regional membership, regenerate the extract for the reviewed source IDs, check the archive digest, fields, assays, quality flags and holds, then update the extract digest with the reviewed bytes. An observation key combines the original file digest with `<genetic_id>/Y` or `<genetic_id>/mt`. Use that same key for a second export of the same observation. A separately measured result needs its own source and ID. Keep source and union digests distinct, and check the mappings with the original panels. A new lineage source needs an explicit review of its field meanings and identity rules.

## Five-panel lineage integration

[The five-panel builder](combined_lineages.py) checks the nine Jewish source tables against the historical roster, the public extract, both original panel digests and the two family files. The roster's `mt` field records quality. Only the separately sourced lineage table gives mitochondrial assignments. The exploratory panel has its own companion and stays outside the union.

Keep the four-source mapping independently usable. Verify repeated observations against both exports and the reviewed identities. Keep both origins in Discovery and count the observation once. When testing a replacement, check both companion hashes and rerun `python3 -B verify.py --all-lineages` to compare grouped results to direct label lookups for every historical person.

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

## Regional extensions and reference trees

Keep the established panel names when a regional roster replaces an earlier subset. Archive the earlier releases and validate the retained profiles and intervals against them. The Armenian roster includes lower-coverage comparisons outside the panel. Only the five Iron Age additions extend the earlier Eastern Mediterranean roster. Check the two Armenian date holds in both family and lineage searches.

The merged projection requires the reviewed reference paths and provenance table. Validate its binding with Discovery and reproduce the paths from the original references when changing them. Preserve the original version of every label and keep provisional published assignments in review tables.
