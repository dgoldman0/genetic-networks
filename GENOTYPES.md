# Shared historical genotype bundle

Genetic Networks maintains the merged genotype bundle for studies that
need marker observations across panels. The portable collection still
works on its own. Its graph, pedigree and interval searches require no
genotype files.

The registry records which bundle matches each reviewed collection in
[genotype_bundles.tsv](genotype_bundles.tsv). Study repositories retain
the source data, their original merges and the inputs cited in their
results. Genetic Network Discovery supplies the packing, merging and
identity checks. Genetic Pattern Atlas reads the shared observations
and saves inferred allele profiles in its own `profiles.npz`.

## Use a verified copy

Set `REGISTRY` to this checkout. The collection identifier is the SHA-256
of `checksums.tsv` and the bundle identifier is the SHA-256 of
`merge_manifest.tsv`. The default location is
`$REGISTRY/genotype-bundles/<bundle identifier>/`, outside Git and the
portable release. To check a separately stored copy, add `--bundle DIR`.

```sh
set -eu
COLLECTION=d20b8508e4cd7c275687addc163d3ffb5c54dc7c85ce0468b5ac94862fc35039
RELEASE="$REGISTRY/releases/$COLLECTION"
PANEL=$(python3 -B "$REGISTRY/genotype_bundle.py" "$RELEASE")
```

The [verifier](genotype_bundle.py) prints the absolute panel directory
only after checking the registered collection digest and the sizes and
SHA-256 digests of the release files and four bundle files. It uses
Python 3.10 or later and streams the genotype archive. An unregistered
collection, missing file or changed digest stops the command. Supply
`"$RELEASE"` and `"$PANEL"` together to a consumer. Use
`catalog.py --verify` for the registry's independent reconstruction
of the portable release.

## Complete 46-panel bundle

The [46-panel collection](releases/d20b8508e4cd7c275687addc163d3ffb5c54dc7c85ce0468b5ac94862fc35039/README.md)
covers all 23,846 historical profiles. Its default bundle
`5f8bfa548075b5e17a92cc4aafa375a34389f81cca8d86093fbe05bff6039e3f`
occupies 7,501,494,337 bytes. The first 14,478 assay rows preserve the
complete 45-panel merge, including Tàrrega. The next 9,371 contain observed
Akbari capture calls in source order. The two panels share 711,580
autosomal positions on the 1,243,531-marker grid. Other positions in the
capture rows are missing. The imputed intervals in the graph do not
supply genotypes to this matrix.

Discovery’s `Registry.screen` excludes three retired assays and 89 people
on identity hold, leaving 23,757 people before study filters. Of the
9,426 Akbari assays, 55 possible repeats were omitted before merging and
13 of the included profiles remain on hold. The published means supply
no calendar bounds.

To rebuild this bundle, set `AKBARI` to the [capture study](https://github.com/dgoldman0/adna-cross-site-kinship/tree/a1da273c31ab989327a084131491d0260f97f793/akbari_1240k),
`CAPTURE` to its original packed panel, `DISCOVERY` to the [tested toolkit](https://github.com/dgoldman0/genetic-network-discovery/tree/c8ce6a219d297095e39413d5c6535008dccb0912)
and `OUT` to a fresh directory. Use the verified 46-panel release above
for `RELEASE`. Two builds with Python 3.13 and NumPy 2.5.5 reproduced all
four files byte for byte.

```sh
BASE_RELEASE="$REGISTRY/releases/5d425938e5e2fcfd1a4af90c77b7a8faa437fa19b6bc5e8adb6f177e433e0fd2"
BASE=$(python3 -B "$REGISTRY/genotype_bundle.py" "$BASE_RELEASE" \
  --bundle-id 8baa81f0ea69c0d42334b4ea3313f770f698499d59fae51043329f8eec9d2c33)
mkdir "$OUT"
python3 -B "$AKBARI/network/subset.py" "$CAPTURE" "$OUT/capture_9371"
python3 -B "$DISCOVERY/tools/merge_panels.py" \
  --bundle "$BASE" --bundle "$OUT/capture_9371" \
  --labels complete_45panel,akbari --out "$OUT/merged"
python3 -B "$AKBARI/network/subset.py" "$CAPTURE" "$OUT/merged" --verify-against "$BASE"
python3 -B "$REGISTRY/genotype_bundle.py" "$RELEASE" --bundle "$OUT/merged"
```

## Coverage of the first registered bundle

The earlier 45-panel collection
contains 14,475 historical people. Its companion is the exact merge used
by [Study 71](https://github.com/dgoldman0/adna-cross-site-kinship/tree/857cd8d07099dda0e2ae6b02161d1cec5148c429/71_west_eurasian_ancient_roots).
It occupies 4,582,375,967 bytes across four files.

| File | Contents |
|---|---|
| `panel.npz` | Two-bit calls, ordered assay identifiers and marker digest |
| `panel.tsv` | 14,471 assay rows in matrix order with master identifiers and provenance |
| `markers.snp` | 1,243,531 positions and alleles in column order on GRCh37, using the [AADR v66.p1](https://doi.org/10.7910/DVN/FFIDCW) 2M compatibility grid |
| `merge_manifest.tsv` | Ordered source bundles, row counts and input and output digests |

Of the 14,471 rows, 14,468 match registry profiles and three are retired
assays whose representatives already occur in the matrix. Seven Tàrrega
profiles in the registry have no row here. Among the matched rows, 76
are on identity hold. The identity screen leaves 14,392 rows before
study-specific quality filters. Reapply Discovery's
[`Registry.screen`](https://github.com/dgoldman0/genetic-network-discovery/blob/main/IDENTITY.md)
to the assay and master identifiers before selecting a sample.
Missing rows leave coverage unknown. Retain each interval's source map and
phase assumptions when selecting markers on the common grid.

## Complete 45-panel bundle (including Tàrrega)

A companion bundle registered under the same collection digest (`--bundle-id 8baa81f0ea69c0d42334b4ea3313f770f698499d59fae51043329f8eec9d2c33`, `4,584,555,478` bytes across four files) appends the seven registered public `ENA:PRJEB107193` Tàrrega profiles (`ROQ12`, `ROQ13`, `ROQ2`, `ROQ3`, `ROQ4`, `ROQ5`, `ROQ7`) after Study 71's exact 14,471 rows, covering all `14,475 / 14,475` canonical registry profiles (`0` uncovered; `14,478` matrix rows total, with the first 14,471 rows bit-identical to `c8691e68...`). Study 71's original `c8691e68...` bundle remains the `default` pin when `--bundle-id` is omitted so historical replays stay unchanged.

```sh
RELEASE="$REGISTRY/releases/5d425938e5e2fcfd1a4af90c77b7a8faa437fa19b6bc5e8adb6f177e433e0fd2"
PANEL=$(python3 -B "$REGISTRY/genotype_bundle.py" "$RELEASE" \
  --bundle-id 8baa81f0ea69c0d42334b4ea3313f770f698499d59fae51043329f8eec9d2c33)
```

To reconstruct `8baa81f0...` from source bundles, include `bundle_03_tarrega_7` (`7` rows, `panel.npz` SHA-256 `76282c5b72b0787b7c9c5213f591cf87c5280cd421937933436ca1460ea64bf2`) as a fourth `--bundle` argument (`--labels base_43panel,s71_01_anat_lev_en,s71_02_eu_paleo_meso,tarrega_7`) in `merge_panels.py`.

## Restore or rebuild

Keep a verified primary copy and a shadow on a separate device. To
restore either, copy the four files from the intact copy into a fresh
directory, verify it with `--bundle`, then install it under the merge
manifest digest and keep it read-only. Preserve existing copies until the new one
has passed verification. Keep raw reads, study-specific panels and
analysis caches in their source projects.

To rebuild the original Study 71 bundle, use the 45-panel release above
for `RELEASE` and the three public source bundles below in
order. Keep these directory names because the merge record includes them. Study 66 supplied the first
bundle and Study 71 supplied the last two. Each input directory contains
`panel.tsv`, `markers.snp` and `panel.npz`.

| Input directory | Rows | SHA-256 of input `panel.npz` |
|---|---:|---|
| `track_b_merged_43panel` | 13,948 | `b7cc0953ab5c97bc1aacbe3fd5a383a9549632a1a3c70de3e677f737b0c80559` |
| `bundle_01_anat_lev_en` | 185 | `8eb71e4bc26704c1819c1b07435d034431012ac3a300d01744cc2430143e386a` |
| `bundle_02_eu_paleo_meso` | 338 | `c848b24d5ae34d855956e4a19654f5f4cf5b63c4a3287e792e30200c22270dae` |

Set `DISCOVERY` to a checkout containing the [tested merger](https://github.com/dgoldman0/genetic-network-discovery/blob/e920368055adfccce80686a4b676c3f7ec6a97b5/tools/experimental/merge_panels.py),
`STUDY66` and `STUDY71` to the two studies' working directories, and
`OUT` to a fresh directory. The recovery check used Python 3.11.18 and
NumPy 2.4.6. It reproduced all four files byte for byte. The script's
SHA-256 was `816cde7c8d10e614ce107f88f0aea17154531d098c8a80c4538d3ace8afbb978`.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
nice -n 15 python3 -B "$DISCOVERY/tools/experimental/merge_panels.py" \
  --bundle "$STUDY66/track_b_merged_43panel" \
  --bundle "$STUDY71/bundle_01_anat_lev_en" \
  --bundle "$STUDY71/bundle_02_eu_paleo_meso" \
  --labels base_43panel,s71_01_anat_lev_en,s71_02_eu_paleo_meso --out "$OUT"
python3 -B "$REGISTRY/genotype_bundle.py" "$RELEASE" --bundle "$OUT"
```

## Register another collection

Review the source manifests, marker order and alleles, matrix dimensions,
assay order, duplicate representatives, holds and uncovered profiles.
Record the coverage differences. Check the merge record against the
outputs and reproduce the merge before adding the four reviewed file
pins under the new collection digest. Collections with identical
genotype inputs can share a bundle. Keep previous bindings and study
ledgers intact. A registry refresh alone never changes the bundle.
