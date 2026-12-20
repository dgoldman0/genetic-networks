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
