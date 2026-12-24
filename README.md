# Portable genetic networks

Explore published DNA matches across archaeological sites and periods.
The twenty-eight panels in this collection cover **8,672 historical people**.
Researchers reported 5,317 chromosome intervals linking 2,714 pairs.
Some people have family or lineage records without a measured segment.

[Browse the twenty-eight-panel release](releases/dc80a7b6bedb8db195b3ad3a0367a9960c2357a7b09e26de7481b296d172ae5a/README.md)
for the individual files, counts and sources. The release includes
Early Medieval Slavic-period Central and Eastern Europe (`slavic_period`,
`2025_Gretzinger_SlavicPeriod`), Swahili Coast and post-0 CE East Africa
(`swahili_coast`, `AADR v66.p1`),
Carpathian Basin Sarmatians and Polish Wielbark (`2025_Schuetz_Sarmatians` +
`2026_Golubinski_Maslomecz`), Iron Age Kazakhstan Elite Nomads
(`2026_Ghalichi_IAEliteNomads`), continental Americas (`2026_Sirak_Colombia` +
`AADR v66.p1`), Remote Oceania/Micronesia/PNG/Island Southeast Asia (`2026_Feldman_Oceania` +
`AADR v66.p1`), Iron Age and Early Migration Eurasian Steppe/Altai/Tian Shan,
Medieval Christian Nubia (Kulubnarti), Maghreb and pre-Hispanic Canary Islands
Amazigh, Medieval and Early Modern Northwestern Europe, High and Late Medieval
Mediterranean, Iron Age and Roman-era Northwestern/Central Europe, Bronze Age
Aegean/Anatolia/Eastern Mediterranean, Early Medieval Carpathian
Basin/Danube/Volga-Ural migration horizons, Phoenician/Punic/Greek/Etruscan
Mediterranean, Roman and Byzantine Anatolia/Levant/North Africa, Roman and
Late Antique Balkans, Roman and Late Antique Italy, Roman and Visigothic
Iberia, medieval Jewish communities (including Norwich burials
`SB604.SG`/`SB605.SG`/`SB676.SG`, Tàrrega burial `ROQ12` with the
raw-BAM-validated `ROQ12 × ROQ2` kinship arm, and protocol-matched direct
Norwich modern entries), the Eastern Mediterranean, Armenia, the Middle East,
Xinjiang, Dulan and the Mariana Islands (`pacific`), alongside a standalone
post-0 CE Levant/Arabia/Nubia modern-entry alternative panel
(`alternatives/levant_modern.jsonl`, `10` diploid `GLIMPSE2`-imputed burials
and `159` deduplicated public HGDP/SGDP modern genomes) and the portable
supplemental BAM-recovered lineage standard (`context/supplemental/*.tsv`,
attaching 117 recovered `PRJEB53564` mitochondrial calls across nine regional
panels and direct BAM `YFull` calls for Norwich males `SB604.SG` `J-ZS4306*`
and `SB676.SG` `E-FGC56002*`).

## Choose a starting point

| Question | File in the release |
|---|---|
| Who shares a measured chromosome segment? | `merged.jsonl` |
| What family relationships or unresolved leads were recorded? | `context/merged/pedigrees.jsonl` |
| Which Y or mitochondrial branches were reported or recovered? | `context/merged/lineages.jsonl`, `context/supplemental/*.tsv` and the source files they identify |
| Which studies included a person, and where did the evidence come from? | `membership.tsv` and `manifest.tsv` |

Each person has one record in the merged graph, even when several
studies included them. Membership in two studies creates no genetic link.
Each interval retains the source study’s map and evidence reference.
A path through several people can involve different chromosome copies.

## Try a search

From a checkout of this repository, verify the saved release with
Python 3.10 or later. Then use the separately installed
[Genetic Network Discovery toolkit](https://github.com/dgoldman0/genetic-network-discovery)
to look for an intermediary between two people in the Pacific panel.
The example hides their recorded comparison so the other evidence
can be examined on its own.

```sh
export COLLECTION="$PWD/releases/dc80a7b6bedb8db195b3ad3a0367a9960c2357a7b09e26de7481b296d172ae5a"
python3 -B catalog.py --verify "$COLLECTION"
genetic-network-pedigrees "$COLLECTION/merged.jsonl" \
  --evidence "$COLLECTION/context/merged/pedigrees.jsonl" \
  --between I24576.AG I24596.AG --hide I24576.AG I24596.AG \
  --out work/pacific
```

In `work/pacific/candidates.tsv`, I24517.AG ranks first. Measured segments
connect that person to both endpoints on chromosome 3.
Use a fresh output directory for each search. To work offline, copy
the entire release directory. The `current` shortcut exists only in
locally refreshed checkouts.

The [research guide](GUIDE.md) describes the individual panels,
evidence checks, further searches and how to refresh a collection.

Code is licensed under MIT. Derived data and documentation are licensed
under CC BY 4.0. The upstream archives retain their own terms.
