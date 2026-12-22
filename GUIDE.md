# Panel reference and research guide

The [release index](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/README.md) lists the twelve source panels, merged graph, family records and lineage files. Links below refer to this snapshot. Set `COLLECTION` to its absolute path before running the examples from a Discovery checkout.

```sh
export COLLECTION="$PWD/releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48"
```

A locally refreshed checkout can also use the managed `current` symlink. Resolve it once per analysis so that all inputs come from the same release. Copy the whole release directory to preserve the relative paths.

## Choosing a file

| File in the release | Use |
|---|---|
| [jewish.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/jewish.jsonl) | The primary historical network from Erfurt and Tàrrega, screened modern starts and independent proposals |
| [pacific.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/pacific.jsonl) | The Guam and Saipan family panel with measured intervals for recorded pairs |
| [mediterranean.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/mediterranean.jsonl) | The four starting burials, eight other historical profiles and 73 earlier people from the Levant |
| [lake_sevan.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/lake_sevan.jsonl) | 121 people at 21 Armenian sites, with 74 starting roles, 12 measured pairs and two date holds |
| [middle_east.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/middle_east.jsonl) | 137 people from Iran, Iraq, Bahrain and Soqotra, all available as starts |
| [dulan.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/dulan.jsonl) | 10 Tubo-period burials from Dulan Wayan Reservoir, Qinghai, with one reproducible-segment pair |
| [xinjiang.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/xinjiang.jsonl) | 153 Bronze Age through Historical burials across 38 Xinjiang sites, with 13 reproducible-segment pairs and 14 reviewed family records |
| [xiongnu_mongolia.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/xiongnu_mongolia.jsonl) | 77 Xiongnu-period burials across 38 Mongolian sites, with 11 reproducible-segment pairs and 12 reviewed family records |
| [iron_age_kazakhstan.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/iron_age_kazakhstan.jsonl) | 86 Iron Age burials across 45 Kazakhstan sites, with 11 reproducible-segment pairs, 14 recorded pairs and one duplicate-skeleton hold (`MJ-51.SG × TAL003.AG`) |
| [roman_iberia.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/roman_iberia.jsonl) | 296 Roman, Late Antique, and Early Medieval Iberian burials (`Carrión et al. Cell 2026` + `AADR v66.p1`), with 36 measured 12 cM links (including the 568.5 km Castelló–Mérida control `I22103.AGTW × I23273.AG`), 172 reviewed family records, and three within-site identity holds |
| [roman_italy.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/roman_italy.jsonl) | 187 Roman, Late Antique, and Early Medieval Italian burials (`AADR v66.p1`, `200 BCE–1000 CE`, `43` sites), with 22 measured 12 cM links, 25 reviewed family records, and zero identity holds |
| [roman_balkans.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/roman_balkans.jsonl) | 186 Roman and Late Antique Balkan/Adriatic burials (`AADR v66.p1`, `200 BCE–1000 CE`, `50` sites), with 12 measured 12 cM links, 16 reviewed family records, and zero identity holds |
| [merged.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/merged.jsonl) | The union of primary profiles, supported segments and modern entries for historical expansion and placement |
| [alternatives/jewish-exploratory.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/alternatives/jewish-exploratory.jsonl) | Shorter Jewish network segments for sensitivity analysis |
| [archive](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/archive/) | The original twelve-person Mediterranean panel, the earlier Jewish release and its separate withheld-link replay |

The [counts](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/counts.tsv) separate profiles, pairs, segments, modern entries and proposals. The [manifest](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/manifest.tsv) records each source tree revision, path, size and SHA-256. The network builder supplies measured Jewish intervals and modern starting observations. The Jewish studies repository supplies the family records and review tables. Changes to a study report leave both sources intact.

## What the merged graph means

The twelve panels contain 1,837 historical profiles for **1,765 distinct people**. The [identity register](identities.tsv) records four overlaps between the Jewish and Mediterranean panels at Dobrić, Osijek, Venosa and Qornet ed-Deir, one between the Jewish and Middle East panels at Jaher Di Aberho on Soqotra, three between the Jewish comparison set and Iron Age Kazakhstan at Sapibulak (`SBL001.AG`) and Segizsay (`SGZ001.AG`, `SGZ002.AG`), nine between the Jewish comparison set and Roman & Visigothic Iberia (`I12031.AG`, `I19991.AG.TW`, `I3320.AG`, `I8475.AG`, `R10499.SG`, `R10501.SG`, `ldo054.SG`, `ldo060.SG`, `ldo254.SG`), 27 between the Jewish comparison set and Roman & Late Antique Italy, and 28 between the Jewish comparison set and Roman & Late Antique Balkans (all with zero active intervals in the Jewish panel). Two Italian (`R68.SG`, `VEN015.AG`) and two Balkan (`I26709.AG`, `I26753.AG`) burials already assigned to `mediterranean`, plus three Balkan burials carrying active links or Hungarian family arms in `jewish` (`I33809.TW`, `I33893.TW`, `ASZK-1.SG`), remain owned by their existing panels. Neither Dulan, Xinjiang, nor Xiongnu Mongolia overlaps earlier panels. Each person has a single merged record with an assay ID, archive master ID, source memberships (`networks`) and starting roles (`root_in`). [Membership](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/membership.tsv) also lists which panel supplied active intervals. These labels describe study participation. They carry no ancestry assignment.

The two records of I21116.AG agree on specimen SHP375/SK7/2, male sex, assay, site and calibrated date of 645–759 CE. The archive quality assessment is `Pass` and the review flag is `none`. Only the Middle East study uses him as a starting person. He carries no active interval in either panel. Likewise, `SBL001.AG`, `SGZ001.AG`, and `SGZ002.AG` match across both studies on specimen code, female sex, assay, site, date, and `mt_unknown` review status, serve as starting profiles only in Iron Age Kazakhstan, and carry zero active intervals in either panel. The nine shared `AADR v66.p1` Iberian profiles match identically across `jewish` and `roman_iberia` on master ID, skeletal code, sex, assay, site, date, and review status, carry zero active segments in the Jewish panel, and serve as starting profiles only in Roman Iberia (with the shared recorded Miroiço comparison `R10499.SG × R10501.SG` owned once by `roman_iberia` in the merged pedigree file). As with the other shared people, appearance in two studies creates no genetic connection.

The earlier expansion from 507 to 763 people added 27 measured pairs. Four are in the Bronze Age Levant, seven around Lake Sevan and 16 in the Middle East. All 27 fall within the added groups. The [regional screen](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/middle_east/mediterranean_summary.tsv) scored 2,471 additional pairs between the Eastern Mediterranean and Middle East samples and rechecked 797. None qualified. Those tests use wider study rosters, including comparison people who are absent from the portable panels.

The subsequent Armenian and Iron Age Levant expansion added 69 people from Armenia and five from the Iron Age Levant, bringing the five-panel graph to 837 distinct people, 212 measured pairs and 2,781 intervals. The identifier `lake_sevan` covers the wider Armenian panel so existing source names remain stable. The [earlier Armenian](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/archive/lake-sevan-original.jsonl) and [Mediterranean](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/archive/mediterranean-bronze.jsonl) panels are archives. The two Beniamin–Noratus relationships remain on hold because the burial chronologies are disputed.

The Silk Road expansion added [Dulan](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/dulan.jsonl) (10 Tubo-period Qinghai burials, 1 measured pair: `BB2005.SG × BB2011.SG`) and [Xinjiang](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/xinjiang.jsonl) (153 Bronze Age through Historical burials across 38 sites, 13 measured pairs and 14 reviewed family records including the genome-only recorded pair `C390.AG × C402.AG`), bringing the seven-panel graph to 1,000 distinct people, 410 historical starts, 226 measured pairs and 2,795 intervals. The [Xinjiang targeted audit](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/xinjiang/targeted_audit.tsv) preserves era-stratified cross-site exclusions and third-edge trio checks outside the measured graph.

The Eurasian Steppe expansion added [Xiongnu-period Mongolia](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/xiongnu_mongolia.jsonl) (77 burials across 38 sites, 11 measured pairs and 12 reviewed family records, including the unrecorded cross-site clan edge `AST001.AG × SKT009.AG` and the cross-study Ulaangom Grave #48 pair `CHN016.AG × I6232.AG`) and [Iron Age Kazakhstan](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/iron_age_kazakhstan.jsonl) (86 burials across 45 sites, 11 measured pairs, 14 recorded pairs, and one cross-study duplicate-skeleton identity hold on `MJ-51.SG × TAL003.AG` at Taldy-2), reaching 1,160 distinct people, 573 historical starts, 248 measured pairs and 2,817 intervals. The [steppe nearest-ancestry audit](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/merged/steppe_audits.tsv) preserves boundary, cross-border, and distant-kinship evaluations outside the measured graph.

The Roman and Visigothic Iberia expansion added [roman_iberia.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/roman_iberia.jsonl) (296 focal burials from `200 BCE–1000 CE` merging `Carrión et al. Cell 2026` with `AADR v66.p1`, 36 measured 12 cM links including the 568.5 km Castelló–Mérida pair `I22103.AGTW × I23273.AG` and the unannotated-in-AADR Las Gobas pair `ldo040.SG × ldo257.SG`, 172 reviewed family records, and three within-site 22-autosome identity holds: `I3983.AG × I4054.AG`, `ldo048.SG × ldo249.SG`, and `ldo058.SG × ldo263.SG`), reaching 1,447 distinct people, 869 historical starts, 284 measured pairs and 2,853 intervals. The [Roman Iberia distant-kinship audit](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/roman_iberia/distant_leads.tsv), [Lucena *f*₄ benchmark](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/roman_iberia/lucena_f4_contrasts.tsv), and [Carrión release/BAM audits](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/roman_iberia/carrion_coverage_audit.tsv) preserve extended leads (`I37212`, `R10506/R10507`, `I3576 × I3583`) and release-coverage checks outside the measured graph.

The Roman and Late Antique Italy expansion added [roman_italy.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/roman_italy.jsonl) (187 focal Italian burials from `200 BCE–1000 CE` in `AADR v66.p1`, 22 measured 12 cM links, 25 reviewed family records, and 0 identity holds), reaching 1,607 distinct people, 1,056 historical starts, 306 measured pairs and 2,875 intervals. The [Roman Italy distant-kinship audit](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/roman_italy/distant_leads.tsv) preserves unannotated Sardinian (`R11833 × R11834`, 44.83 cM 4-way pHMM) and Collegno (`CL145 × CL84`, `CL145 × CL83`, `CL83 × CL93`) distant-kinship extensions outside the measured graph.

The Roman and Late Antique Balkans expansion added [roman_balkans.jsonl](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/roman_balkans.jsonl) (186 focal Balkan/Adriatic burials from `200 BCE–1000 CE` in `AADR v66.p1`, 12 measured 12 cM links including the cross-study Gardun pair `I26894.AG × R3543.SG`, 16 reviewed family records with the shared recorded Hvar arms `I33810.TW × I33886.TW` and `I33886.TW × I33888.TW` owned once by `roman_balkans`, and 0 identity holds), bringing the merged graph to **1,765 distinct people, 1,242 historical starts, 318 measured pairs and 2,887 intervals**. The [Roman Balkans distant-kinship and benchmark audit](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/roman_balkans/distant_leads.tsv) documents all 10/10 null pre-registered Croatian cross-settlement targets alongside the unannotated fourth-degree Sviloš-Kruševlje pair (`R6693.SG × R6701.SG`, 80.88 cM across three autosomes) and Hvar closure (`I33810.TW × I33888.TW`) outside the measured graph.

Each segment keeps its original bounds. A source prefix on its reference identifies which panel supplied the evidence. The source studies differ in interval selection, map conventions and quality checks. The 4-centimorgan path rule controls the overlap carried forward by the search. It supplies no common threshold for accepting a new family relationship. The current sources have no shared person with active intervals from multiple panels. A new overlap of that kind stops publication for map and method review. The Pacific study records its chromosome offsets in [map.tsv](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/pacific/map.tsv).

The individual source panels retain their own pending nominations. Use the source release and its own register for new work. The merged panel supports read-only navigation without reissuing the same requests. It has its own digest. Local SQLite histories and raw genomes stay in their originating workspaces.

### Evidence and coordinates at the regional boundaries

The [Mediterranean panel](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/mediterranean.jsonl) preserves all 17 original intervals and adds one repeated 12-centimorgan window per qualifying published pair, excluding chromosome 18. The [Middle East windows](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/middle_east/main_windows.tsv) use all 22 autosomes. Both studies check the residual signal after removing the window's chromosome. The [Lake Sevan intervals](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/lake_sevan/segments.tsv) include the original all-marker stretches of at least eight centimorgans for the seven reported pairs, with [chromosome offsets](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/lake_sevan/map.tsv) for nonnegative map positions. The source data distinguish a genetic assay identifier in the Lake Sevan panel from its laboratory method in the roster.

The [additional Armenian intervals](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/lake_sevan/measurements/segments.tsv) use the same offsets. Only the five published pairs passing the [regional review](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/lake_sevan/review.tsv) contribute new intervals. The [Bronze Age families](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/mediterranean/families.tsv), [Sevan cases](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/lake_sevan/cases.tsv), [Middle East comparisons](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/middle_east/comparisons.tsv) and [lower-coverage Hajji Firuz comparison](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/middle_east/hajji_firuz.tsv) preserve leads outside the measured graph. Those tables alone cannot support a search through a shared interval.

## Search Y and mitochondrial labels

The [twelve-panel search](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/merged/lineages.jsonl) covers all 1,765 historical people. Of these, 1,643 have at least one reported label and 1,423 have at least one unflagged label. There are 907 reported Y and 1,520 mitochondrial labels, of which 777 and 1,315 respectively qualify for automatic grouping. [Combined coverage](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/merged/lineage_counts.tsv) counts 2,692 distinct observations, including 265 missing calls. The 1,916 modern participants have no lineage observations here.

For the Jewish study use the [main file](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/lineages.jsonl) with jewish.jsonl or the [exploratory file](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/exploratory_lineages.jsonl) with alternatives/jewish-exploratory.jsonl. The [regional mapping](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/merged/regional_lineages.jsonl) remains available for searches with only the [eleven regional panels](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/lineage_counts.tsv). Seventy-two people belong to both the Jewish and regional studies. In the full search, 113 repeated observations each retain two origins and count once. Only the main Jewish panel enters that search.

The [regional](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/regional_annotations.tsv) and [Jewish](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/lineage_annotations.tsv) extracts preserve the automatic Y label, its alternate notation, manual Y entries and mitochondrial labels from the [Allen Ancient DNA Resource, version 66.p1](https://doi.org/10.7910/DVN/FFIDCW). The archive uses YFull 12.03 terminal notation. The six Tàrrega records use the [published supplement](https://doi.org/10.3390/genes17030358), including the authors’ downstream exclusions, and the 184 newly released Iberian records in `roman_iberia` use `Carrión et al. Cell 2026` Table S1A (`doi:10.1016/j.cell.2026.09.052`, pinned by SHA-256 of `mmc3.xlsx`). The sources give no common mitochondrial tree version. These files support exact label searches. Different labels can reflect differences in resolution. A match alone establishes neither a relationship degree nor a shared autosomal segment.

The [family comparisons](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/lineage_connections.tsv) retain the original evidence for each pair. The [published Erfurt labels](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/erfurt_labels.tsv), [interval reviews](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/erfurt_reviews.tsv) and [chromosome 5 overlap](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/erfurt_overlap.tsv) provide context. The two chromosome 5 comparisons remain separate. None of these reviews adds a measured link or a lineage call.

For automatic grouping the registry requires a reported label, a passing assessment (`Pass`) and no archive warnings. It also sets aside Y observations with a manual annotation, `MERGE_PASS` records (`C390.AG`, `CHN003.AG`, `CHN004.AG`, `UGU002.AG`), Dulan `BB2012.SG`'s archive Y-column anomaly (`n/a (female)` for a male entry), `Carrión 2026` `>= 1.5×` release-expanded libraries (`release_expanded_ge1.5x`), and provisional labels (`I29762.TW` `possibly X2`). This conservative rule applies even to warnings that concern other measurements. Flagged observations remain available for review. Missing calls appear as unresolved records, with Y records limited to people recorded as male. The Middle East twin hold, both Armenian chronology holds, the Iron Age Kazakhstan duplicate-skeleton hold (`MJ-51.SG × TAL003.AG`), and the three within-site Iberian identity holds (`I3983.AG × I4054.AG`, `ldo048.SG × ldo249.SG`, `ldo058.SG × ldo263.SG`) apply even if the family file is omitted. The [Iranian supplement](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/middle_east/iran_lineages.tsv) preserves three reported maternal labels and one paternal label for people with provisional archive assessments. These do not enter the automatic search. The [four external Chinese queries](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/merged/external_runs.tsv) remain outside the graph.

For optional branch-aware searches use [Discovery with tree projection](https://github.com/dgoldman0/genetic-network-discovery/tree/9918977b19a82bdccd97ec60a1e3246dcb81660a). Add `--projection "$COLLECTION/context/merged/projection.jsonl"` to the twelve-source command below. The [reviewed paths](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/merged/trees.tsv) place 1,899 observations by exact name on the Yleaf distribution of YFull 14 and PhyloTree RSRS 17.2. This search can match a branch to a more specific descendant. It cannot infer recent kinship or assign a finer lineage to either person.

Run these examples from Discovery with `COLLECTION` set to the absolute path of the copied release or the resolved `current` directory. Each command writes into a new directory.

```sh
python3 -B -m genetic_network.lineages "$COLLECTION/middle_east.jsonl" \
  "$COLLECTION/context/middle_east/lineages.jsonl" \
  --evidence "$COLLECTION/context/middle_east/pedigrees.jsonl" \
  --start I21116.AG --system mt --out work/regional-mt

python3 -B -m genetic_network.lineages "$COLLECTION/merged.jsonl" \
  "$COLLECTION/context/merged/lineages.jsonl" \
  --source jewish "$COLLECTION/jewish.jsonl" "$COLLECTION/context/jewish/lineages.jsonl" \
  --source pacific "$COLLECTION/pacific.jsonl" "$COLLECTION/context/pacific/lineages.jsonl" \
  --source mediterranean "$COLLECTION/mediterranean.jsonl" "$COLLECTION/context/mediterranean/lineages.jsonl" \
  --source lake_sevan "$COLLECTION/lake_sevan.jsonl" "$COLLECTION/context/lake_sevan/lineages.jsonl" \
  --source middle_east "$COLLECTION/middle_east.jsonl" "$COLLECTION/context/middle_east/lineages.jsonl" \
  --source dulan "$COLLECTION/dulan.jsonl" "$COLLECTION/context/dulan/lineages.jsonl" \
  --source xinjiang "$COLLECTION/xinjiang.jsonl" "$COLLECTION/context/xinjiang/lineages.jsonl" \
  --source xiongnu_mongolia "$COLLECTION/xiongnu_mongolia.jsonl" "$COLLECTION/context/xiongnu_mongolia/lineages.jsonl" \
  --source iron_age_kazakhstan "$COLLECTION/iron_age_kazakhstan.jsonl" "$COLLECTION/context/iron_age_kazakhstan/lineages.jsonl" \
  --source roman_iberia "$COLLECTION/roman_iberia.jsonl" "$COLLECTION/context/roman_iberia/lineages.jsonl" \
  --source roman_italy "$COLLECTION/roman_italy.jsonl" "$COLLECTION/context/roman_italy/lineages.jsonl" \
  --source roman_balkans "$COLLECTION/roman_balkans.jsonl" "$COLLECTION/context/roman_balkans/lineages.jsonl" \
  --evidence "$COLLECTION/context/merged/pedigrees.jsonl" \
  --start I7003.AG --system Y --out work/regional-y
```

Read `groups.tsv` for direct label matches and `comparisons.tsv` for individual results. Among the results of the second example are two people on Soqotra with the same reported Y label, `J-M205`, as the individual at Yehud. The Yehud burial dates to 2000–1550 BCE and the Soqotra burials to 783–880 CE and 850–1100 CE. The gap exceeds two millennia even between the closest ends of the ranges. Add `--backward` to restrict the search to people whose mean dates are equal to or earlier than the starting person's.

## Look for intermediaries

Use the companion file for the exact panel supplied to Genetic Network Discovery.

| Panel | Family evidence |
|---|---|
| Jewish | [Family records, screened comparisons and medieval birth ranges](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/pedigrees.jsonl) |
| Jewish exploratory | [The same records bound to the shorter-segment panel](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/exploratory.jsonl) |
| Pacific | [Family records, screened comparisons and birth ranges](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/pacific/pedigrees.jsonl) |
| Mediterranean | [Burial ranges and nine reported pairs](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/mediterranean/pedigrees.jsonl) |
| Armenia | [Birth bounds, 12 recorded relationships and two date holds](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/lake_sevan/pedigrees.jsonl) |
| Middle East | [Birth bounds, 44 reported pairs and the twin hold](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/middle_east/pedigrees.jsonl) |
| Dulan | [Birth bounds and one reproducible-segment pair](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/dulan/pedigrees.jsonl) |
| Xinjiang | [Birth bounds, two recorded controls and 12 additional reproducible-segment pairs](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/xinjiang/pedigrees.jsonl) |
| Xiongnu Mongolia | [Birth bounds, 10 recorded controls and two additional reproducible-segment pairs](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/xiongnu_mongolia/pedigrees.jsonl) |
| Iron Age Kazakhstan | [Birth bounds, 14 recorded controls and one duplicate-skeleton hold](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/iron_age_kazakhstan/pedigrees.jsonl) |
| Roman & Visigothic Iberia | [Birth bounds, 168 recorded controls, one unannotated-in-AADR reproducible-segment pair, and three within-site identity holds](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/roman_iberia/pedigrees.jsonl) |
| Roman & Late Antique Italy | [Birth bounds and 25 recorded controls across five Italian cemeteries](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/roman_italy/pedigrees.jsonl) |
| Roman & Late Antique Balkans | [Birth bounds and 16 recorded controls across six Balkan/Adriatic cemeteries](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/roman_balkans/pedigrees.jsonl) |
| Merged | [Records from all twelve primary panels](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/merged/pedigrees.jsonl) |

The [Jewish comparison table](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/relationships.tsv) separates records, genome-wide leads, read checks and segment counts. The [eastern review](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/reviews.tsv) reports the status of earlier nominations. Two proposals share [one chromosome 3 test](releases/a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48/context/jewish/intersection.tsv) for Qornet ed-Deir and Erfurt. That test remains open. A proposal alone creates no contact. Only measured intervals can carry a modern starting observation.

Run the following from the Genetic Network Discovery checkout with `COLLECTION` set to the portable `current` directory. The first example hides a documented Erfurt sibling comparison and finds the mother through her two recorded relationships. The second hides the Pacific comparison between a grandmother and grandson. Each command needs a fresh output directory.

```sh
python3 -B -m genetic_network.pedigrees "$COLLECTION/jewish.jsonl" \
  --evidence "$COLLECTION/context/jewish/pedigrees.jsonl" \
  --between I14853.AG I14898.AG --hide I14853.AG I14898.AG --out work/erfurt

python3 -B -m genetic_network.pedigrees "$COLLECTION/merged.jsonl" \
  --evidence "$COLLECTION/context/merged/pedigrees.jsonl" \
  --between I24576.AG I24596.AG --hide I24576.AG I24596.AG --out work/indirect
```

The refresh checks the source digest, reviewed identities, assay and panel membership before attaching records to the merged digest. A new panel requires matching family evidence. Older releases remain verifiable. The historical studies retain the model scores, simulations and underlying observations.

## Refresh and replay

From this directory, run `python3 -B catalog.py` to refresh immediately. The user timer checks the local `main` branches about every five minutes during a login session. It reads only committed files. It makes no network requests, submits no jobs, changes no source repositories and makes no Git commits. The timer needs the three sibling workspaces named in the collection code. The portable panels can be read independently.

The [source list](sources.tsv) distinguishes main panels from alternatives, replays and context. Newly committed files ending in `/outputs/panel.jsonl` in the three public repositories are copied under `additional/` pending review, excluding baseline and work directories. Register new variants at other paths explicitly. Before adding a panel to the union, review its identifiers, coordinate conventions, family definitions, roots and evidence. Add confirmed cross-panel identities to the register and update the checks if a new evidence source or map transformation is required.

A complete release is built in a temporary directory and verified before the current pointer moves. Identical refreshes keep the pointer fixed. Older versions remain available. A malformed panel, incompatible build, unreviewed duplicate or new cross-map connection leaves the last successful collection in place. Inspect `systemctl --user status genetic-networks-refresh.service` and `journalctl --user -u genetic-networks-refresh.service` for errors.

| Command | Check |
|---|---|
| `python3 -B catalog.py --check` | Compare the current files byte for byte with committed sources and the rebuilt union |
| `python3 -B catalog.py --verify current` | Check the release offline from the saved panel inputs |
| `python3 -B verify.py` | Use Discovery to check all lineage mappings, shared people, holds, historical starts and modern placement routes |
| `python3 -B verify.py --all-lineages` | Replay all 1,458 regional, 379 Jewish and 1,765 combined searches and report regional pair counts |
| `python3 -B verify.py --annotation "$ANNOTATION"` | Reproduce the archive extract from the original public annotation file after checking its SHA-256 |
| `python3 -B -m unittest -v` | Check source isolation, overlap safeguards, candidate exclusion, recovery after failed updates and new panel detection |

The source of [schema_v1.py](schema_v1.py) is `genetic_network/model.py` at `19d26cbef83d5f78c41d077c21509c993d71fb00` of `dgoldman0/genetic-network-discovery`. The collection checks its digest. The automatic refresh reads source data without executing code from those repositories. Run `python3 -B refresh_timer.py` once on the original Linux host to install the local user timer. To stop refreshing, run `systemctl --user disable --now genetic-networks-refresh.timer`. No background service is needed on a machine using a copied release.

## License

Code in this repository is licensed under the [MIT License](LICENSE). Derived portable panels, tables, manifests, and documentation are licensed under [CC BY 4.0](LICENSE-DATA). Upstream public genomic archives cited in each source manifest remain governed by their original terms and citation requirements.
