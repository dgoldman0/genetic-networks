"""Public non-AADR sources and the fields needed to interpret their lineage observations."""
from dataclasses import dataclass

DEFAULT_MISSING_LINEAGES = frozenset({
    "", "..", "n/a", "NA", "n/a (female)", "n/a (<2x)",
    "n/a (<2x coverage)", "n/a (sex unknown)", "inconclusive",
})
DEFAULT_FEMALE_Y_MISSING = frozenset({"", "..", "n/a", "NA", "n/a (female)"})


@dataclass(frozen=True)
class ExternalSource:
    """Declarative provenance and lineage-parsing rules for a non-AADR / Poseidon cohort."""
    dataset: str
    label: str
    source: str
    source_sha256: str
    required_inputs: tuple[tuple[str, str, str], ...]
    valid_assessments: tuple[str, ...] = ("Pass",)
    y_resolution: str = "published Y label"
    mt_resolution: str = "published mtDNA label"
    tree: str | None = None
    version: str | None = None
    multi_y_flag_prefix: str = "Multi-branch Y assignment"
    female_y_codes: frozenset[str] = DEFAULT_FEMALE_Y_MISSING
    missing_codes: frozenset[str] = DEFAULT_MISSING_LINEAGES


CARRION_FILE = "mmc3.xlsx"
CARRION_ACCESSION = "Carrión et al. Cell 2026 doi:10.1016/j.cell.2026.09.052"
CARRION_SHA256 = "b5e72b0450c1369665f8e90a4dcc806e32e27d2c2820fa0161d735e24f723511"
FELDMAN_XLSX_FILE = "FeldmanS1.xlsx"
FELDMAN_XLSX_ACCESSION = "Feldman et al. doi:10.1016/j.cell.2026.07.044 mmc4 Tables S1A and S1Q"
FELDMAN_XLSX_SHA256 = "60cfddd317b61bc723622183c281a4e01cd9bf1c9f2bf0aff685342038626dae"
FELDMAN_ZIP_FILE = "feldman.zip"
FELDMAN_ZIP_ACCESSION = "Poseidon community archive 2026_Feldman_Oceania 1.0.0 PRJEB102472"
FELDMAN_ZIP_SHA256 = "8b89ffa71d7b88aab146cc92bc2dfd29cca9158d05fbb3422d069e28e1768110"
SIRAK_ZIP_FILE = "colombia.zip"
SIRAK_ZIP_ACCESSION = "Poseidon 2026_Sirak_Colombia 1.0.0 PRJEB110479"
SIRAK_ZIP_SHA256 = "36cced09edc37a0a2d4342fcdecc0b389db5d31066ce19e5206079a366078e98"
SCHUETZ_ZIP_FILE = "schuetz_sarmatians.zip"
SCHUETZ_ZIP_ACCESSION = "Poseidon minotaur-archive 2025_Schuetz_Sarmatians 0.2.7 doi:10.1016/j.cell.2025.05.009"
SCHUETZ_ZIP_SHA256 = "7e06084e5c2f8902c8f564cb13bf38ccd9a5883be5fa0f1ab00ec5a1f8f7c881"
SCHUETZ_MMC2_FILE = "schuetz_mmc2.xlsx"
SCHUETZ_MMC2_ACCESSION = "Schuetz et al. Cell 2025 doi:10.1016/j.cell.2025.05.009 mmc2 Tables S1a-f"
SCHUETZ_MMC2_SHA256 = "ebdf7b8cad577f73b6b32a042767c2f205d2d4cbd322dbf93cb8c7ff1412a62a"
SCHUETZ_MMC7_FILE = "schuetz_mmc7.xlsx"
SCHUETZ_MMC7_ACCESSION = "Schuetz et al. Cell 2025 doi:10.1016/j.cell.2025.05.009 mmc7 Tables S6a-c"
SCHUETZ_MMC7_SHA256 = "3bdd0fa23481ff7a23437148019a456f16c212dca35b81a2810796ae5506cbcc"
GOLUBINSKI_ZIP_FILE = "golubinski_maslomecz.zip"
GOLUBINSKI_ZIP_ACCESSION = "Poseidon community-archive 2026_Golubinski_Maslomecz 1.0.2 doi:10.1186/s13059-026-03969-4"
GOLUBINSKI_ZIP_SHA256 = "1abd20c8a7fb5f1894f8030f3ecc4326ae8c694f2dad193780f8d4e8b2e01f76"
GHALICHI_ZIP_FILE = "ghalichi_nomads.zip"
GHALICHI_ZIP_ACCESSION = "Poseidon community-archive 2026_Ghalichi_IAEliteNomads 1.0.1 doi:10.1126/sciadv.aef0108"
GHALICHI_ZIP_SHA256 = "a49443b449c26e043d12df169383e3a484473f2133ffdbdddb545041b40b4add"
GRETZINGER_ZIP_FILE = "2025_Gretzinger_SlavicPeriod.zip"
GRETZINGER_ZIP_ACCESSION = "Poseidon community-archive 2025_Gretzinger_SlavicPeriod v1.0.0 (doi:10.1038/s41586-025-09437-6)"
GRETZINGER_ZIP_SHA256 = "15c4fd6f91e4c19a3d10573ea3ab6394a20fee3a083370dc3336ef2f84963749"
SKOURTANIOTI_JIA_ZIP_FILE = "2025_SkourtaniotiJia_SCaucasus.zip"
SKOURTANIOTI_JIA_ZIP_ACCESSION = "Poseidon community-archive 2025_SkourtaniotiJia_SCaucasus v1.0.1 PRJEB89747"
SKOURTANIOTI_JIA_ZIP_SHA256 = "d650c8ec03b1c21a8f3ad224a21a32ba867c7fd1acc93fdfff2bfa94f14cba2b"
PRJEB92396_FILE = "ERR15338521.bam"
PRJEB92396_ACCESSION = "ENA PRJEB92396 ERR15338521 (Bela, Duke of Macso; doi:10.1016/j.fsigen.2025.103381)"
PRJEB92396_SHA256 = "4a3e4a246ab530da2c1c31999aed609ac78e66dbc95af4d2e46273410590f947"
PRJEB43107_WIN1_FILE = "ERR5296632.sra"
PRJEB43107_WIN1_ACCESSION = "ENA PRJEB43107 ERR5296632 SRA Normalized (Bishop Peder Winstrup; doi:10.1016/j.jasrep.2021.102939)"
PRJEB43107_WIN1_SHA256 = "1267b8787ec58f95eac62fc1875b2c325c5a23c72aaa2b1aff72b42aea157881"
PRJEB43107_WIN2_FILE = "ERR5296633.sra"
PRJEB43107_WIN2_ACCESSION = "ENA PRJEB43107 ERR5296633 SRA Normalized (Winstrup maternal grandson; doi:10.1016/j.jasrep.2021.102939)"
PRJEB43107_WIN2_SHA256 = "52d60f48106af17c4a9ef6e2edf649c2fb6418f7d475e4b759cf2d15d8156d90"

CARRION_SOURCE = ExternalSource(
    dataset="CarrionCell2026",
    label="Carrión",
    source=CARRION_ACCESSION + " Table S1A",
    source_sha256=CARRION_SHA256,
    required_inputs=((CARRION_FILE, CARRION_ACCESSION, CARRION_SHA256),),
    valid_assessments=("Pass",),
    female_y_codes=frozenset({"n/a (female)", ".."}),
)
FELDMAN_SOURCE = ExternalSource(
    dataset="FeldmanCell2026",
    label="Feldman",
    source=FELDMAN_ZIP_ACCESSION,
    source_sha256=FELDMAN_ZIP_SHA256,
    required_inputs=(
        (FELDMAN_XLSX_FILE, FELDMAN_XLSX_ACCESSION, FELDMAN_XLSX_SHA256),
        (FELDMAN_ZIP_FILE, FELDMAN_ZIP_ACCESSION, FELDMAN_ZIP_SHA256),
    ),
    valid_assessments=("S1A included",),
    y_resolution="published pathPhynder Y label",
    multi_y_flag_prefix="Multi-branch pathPhynder Y edge",
    female_y_codes=frozenset({"n/a", "n/a (female)", ".."}),
)
SIRAK_SOURCE = ExternalSource(
    dataset="SirakCell2026",
    label="Sirak",
    source=SIRAK_ZIP_ACCESSION,
    source_sha256=SIRAK_ZIP_SHA256,
    required_inputs=((SIRAK_ZIP_FILE, SIRAK_ZIP_ACCESSION, SIRAK_ZIP_SHA256),),
    valid_assessments=("S1 yes",),
    female_y_codes=frozenset({"n/a (female)", ".."}),
)
SCHUETZ_SOURCE = ExternalSource(
    dataset="SchutzCell2025",
    label="Schütz",
    source=SCHUETZ_ZIP_ACCESSION,
    source_sha256=SCHUETZ_ZIP_SHA256,
    required_inputs=(
        (SCHUETZ_ZIP_FILE, SCHUETZ_ZIP_ACCESSION, SCHUETZ_ZIP_SHA256),
        (SCHUETZ_MMC2_FILE, SCHUETZ_MMC2_ACCESSION, SCHUETZ_MMC2_SHA256),
        (SCHUETZ_MMC7_FILE, SCHUETZ_MMC7_ACCESSION, SCHUETZ_MMC7_SHA256),
    ),
    valid_assessments=("Pass",),
    y_resolution="published Yleaf ISOGG label",
    female_y_codes=DEFAULT_FEMALE_Y_MISSING,
)
GOLUBINSKI_SOURCE = ExternalSource(
    dataset="GolubinskiGenomeBiol2026",
    label="Golubiński",
    source=GOLUBINSKI_ZIP_ACCESSION,
    source_sha256=GOLUBINSKI_ZIP_SHA256,
    required_inputs=((GOLUBINSKI_ZIP_FILE, GOLUBINSKI_ZIP_ACCESSION, GOLUBINSKI_ZIP_SHA256),),
    valid_assessments=("Pass",),
    female_y_codes=DEFAULT_FEMALE_Y_MISSING,
)
GHALICHI_SOURCE = ExternalSource(
    dataset="GhalichiSciAdv2026",
    label="Ghalichi",
    source=GHALICHI_ZIP_ACCESSION,
    source_sha256=GHALICHI_ZIP_SHA256,
    required_inputs=((GHALICHI_ZIP_FILE, GHALICHI_ZIP_ACCESSION, GHALICHI_ZIP_SHA256),),
    valid_assessments=("Pass",),
    female_y_codes=DEFAULT_FEMALE_Y_MISSING,
    missing_codes=DEFAULT_MISSING_LINEAGES | {"low.cov"},
)
GRETZINGER_SOURCE = ExternalSource(
    dataset="GretzingerNature2025",
    label="Gretzinger",
    source=GRETZINGER_ZIP_ACCESSION,
    source_sha256=GRETZINGER_ZIP_SHA256,
    required_inputs=((GRETZINGER_ZIP_FILE, GRETZINGER_ZIP_ACCESSION, GRETZINGER_ZIP_SHA256),),
    valid_assessments=("Pass", "Questionable"),
    y_resolution="published ISOGG v15.73 Y label",
    female_y_codes=DEFAULT_FEMALE_Y_MISSING,
)
SKOURTANIOTI_JIA_SOURCE = ExternalSource(
    dataset="2025_SkourtaniotiJia_SCaucasus",
    label="Skourtanioti/Jia",
    source=SKOURTANIOTI_JIA_ZIP_ACCESSION,
    source_sha256=SKOURTANIOTI_JIA_ZIP_SHA256,
    required_inputs=((SKOURTANIOTI_JIA_ZIP_FILE, SKOURTANIOTI_JIA_ZIP_ACCESSION, SKOURTANIOTI_JIA_ZIP_SHA256),),
    valid_assessments=("Pass",),
    y_resolution="published ISOGG Y label",
    female_y_codes=DEFAULT_FEMALE_Y_MISSING,
    missing_codes=DEFAULT_MISSING_LINEAGES | {"can't call", "unable to call"},
)
PRJEB92396_SOURCE = ExternalSource(
    dataset="PRJEB92396",
    label="Hajdu/Szécsényi-Nagy PRJEB92396",
    source=PRJEB92396_ACCESSION,
    source_sha256=PRJEB92396_SHA256,
    required_inputs=((PRJEB92396_FILE, PRJEB92396_ACCESSION, PRJEB92396_SHA256),),
    valid_assessments=("Pass",),
    y_resolution="YFull BAM pileup terminal notation",
    mt_resolution="HaploGrep 3 PhyloTree 17.2 mtDNA label",
    tree="YFull",
    version="12.03",
    female_y_codes=DEFAULT_FEMALE_Y_MISSING,
)
PRJEB43107_SOURCE = ExternalSource(
    dataset="PRJEB43107",
    label="Krzewińska PRJEB43107",
    source="ENA PRJEB43107 (Bishop Peder Winstrup & grandson; doi:10.1016/j.jasrep.2021.102939)",
    source_sha256=PRJEB43107_WIN1_SHA256,
    required_inputs=(
        (PRJEB43107_WIN1_FILE, PRJEB43107_WIN1_ACCESSION, PRJEB43107_WIN1_SHA256),
        (PRJEB43107_WIN2_FILE, PRJEB43107_WIN2_ACCESSION, PRJEB43107_WIN2_SHA256),
    ),
    valid_assessments=("Pass",),
    y_resolution="YFull BAM pileup terminal notation",
    mt_resolution="HaploGrep 3 PhyloTree 17.2 mtDNA label",
    tree="YFull",
    version="12.03",
    female_y_codes=DEFAULT_FEMALE_Y_MISSING,
)


AKBARI_SUPPLEMENT = "0f1ffa445752d37c2df5a2686b972a9d6092c6b8e1e3767c7132702819a1a0c1"
AKBARI_SOURCE = ExternalSource(
    dataset="DVN/7RVV9N", label="Akbari",
    source="Akbari et al. 2026 doi:10.1038/s41586-026-10358-1 MOESM3",
    source_sha256=AKBARI_SUPPLEMENT,
    required_inputs=(
        ("supplement", "doi:10.1038/s41586-026-10358-1 MOESM3", AKBARI_SUPPLEMENT),
        ("TGENO.geno", "doi:10.7910/DVN/7RVV9N v4.0 file 13596747",
         "d550e26d29b0dc5bcad7241d5bf9e6c6bfd46f7a987c2ed75b2ab7651d9ace13"),
    ),
    valid_assessments=("Capture",), mt_resolution="Concordant published library label",
    y_resolution="No published Y assignment in this extract",
)
