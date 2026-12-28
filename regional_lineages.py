"""Portable archive observations for the reviewed regional panels."""
import csv
from dataclasses import dataclass
from hashlib import sha256
import io

from schema_v1 import decode, encode, require
import supplemental_lineages as supplemental

NETWORKS = ("pacific", "mediterranean", "lake_sevan", "middle_east")
SILK_ROAD_NETWORKS = (*NETWORKS, "dulan", "xinjiang")
STEPPE_NETWORKS = (*SILK_ROAD_NETWORKS, "xiongnu_mongolia", "iron_age_kazakhstan")
IBERIA_NETWORKS = (*STEPPE_NETWORKS, "roman_iberia")
ITALY_NETWORKS = (*IBERIA_NETWORKS, "roman_italy")
BALKANS_NETWORKS = (*ITALY_NETWORKS, "roman_balkans")
ANATOLIA_NETWORKS = (*BALKANS_NETWORKS, "roman_anatolia")
PUNIC_GREEK_NETWORKS = (*ANATOLIA_NETWORKS, "punic_greek_med")
CARPATHIAN_NETWORKS = (*PUNIC_GREEK_NETWORKS, "carpathian_migration")
AEGEAN_BA_NETWORKS = (*CARPATHIAN_NETWORKS, "aegean_anatolia_ba")
IRON_AGE_NW_NETWORKS = (*AEGEAN_BA_NETWORKS, "iron_age_nw_europe")
MEDIEVAL_MED_NETWORKS = (*IRON_AGE_NW_NETWORKS, "medieval_mediterranean")
MEDIEVAL_NW_NETWORKS = (*MEDIEVAL_MED_NETWORKS, "medieval_nw_europe")
MAGHREB_CANARIES_NETWORKS = (*MEDIEVAL_NW_NETWORKS, "maghreb_canaries")
NUBIA_KULUBNARTI_NETWORKS = (*MAGHREB_CANARIES_NETWORKS, "nubia_kulubnarti")
STEPPE_ALTAI_NETWORKS = (*NUBIA_KULUBNARTI_NETWORKS, "steppe_altai")
OCEANIA_ISEA_NETWORKS = (*STEPPE_ALTAI_NETWORKS, "oceania_isea")
AMERICAS_NETWORKS = (*OCEANIA_ISEA_NETWORKS, "americas")
SARMATIAN_WIELBARK_NETWORKS = (*AMERICAS_NETWORKS, "sarmatian_wielbark")
KAZAKH_ELITE_NOMADS_NETWORKS = (*SARMATIAN_WIELBARK_NETWORKS, "kazakh_elite_nomads")
SWAHILI_COAST_NETWORKS = (*KAZAKH_ELITE_NOMADS_NETWORKS, "swahili_coast")
SLAVIC_PERIOD_NETWORKS = (*SWAHILI_COAST_NETWORKS, "slavic_period")
VIKING_SCANDINAVIA_NETWORKS = (*SLAVIC_PERIOD_NETWORKS, "viking_scandinavia")
EUROPE_STEPPE_PREHISTORIC_NETWORKS = (
    *VIKING_SCANDINAVIA_NETWORKS,
    "central_europe_steppe_ba",
    "central_europe_neolithic_ca",
    "pontic_volga_steppe_ba",
)
GLOBAL_EXPANSION_NETWORKS = (
    *EUROPE_STEPPE_PREHISTORIC_NETWORKS,
    "mainland_se_asia",
    "oceania_australia_ext",
    "sub_saharan_africa",
    "south_caucasus",
    "east_asia_tibet_sw",
    "east_asia_plains_ne_jp_kr",
    "south_asia_himalayas",
    "siberia_far_east",
    "central_asia_bmac_steppe",
)
STUDY66_TRACK_B_NETWORKS = (
    *GLOBAL_EXPANSION_NETWORKS,
    "late_medieval_early_modern_europe",
    "balkans_adriatic_ia",
)
STUDY71_WEST_EURASIAN_ROOTS_NETWORKS = (
    *STUDY66_TRACK_B_NETWORKS,
    "anatolia_levant_early_neolithic",
    "europe_paleo_meso",
)
PACIFIC_INPUTS = "context/pacific/inputs.tsv"
ARCHIVE = "regional_annotations.tsv"
MAPPING = "context/merged/regional_lineages.jsonl"
COUNTS = "context/lineage_counts.tsv"
ANNOTATION = "v66.p1_1240K.aadr.PUB.anno"
ACCESSION = "AADR v66.p1 doi:10.7910/DVN/FFIDCW"
SHA256 = "4a8e15d0b8d5a8bd6c929ccab7ff83a17091dc91b5e0d8015d9896dd9a5f7f7a"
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
STUDY71_WEST_EURASIAN_ROOTS_SHA256 = "0e8383d20e3ca3d057565cbae4b3bf6ae3e4b3c7bf408af03493b563d2e3cbfd"
STUDY66_TRACK_B_SHA256 = "45bf148d0ae3bf819b463c1720b6bbd3153980f288f69974d25841db765358fb"
GLOBAL_EXPANSION_SHA256 = "5e33518d155cbb77f42e392764200b3ab5ab1fdd5023f7c115734da22c56582e"
EUROPE_STEPPE_PREHISTORIC_SHA256 = "ffbaf8a544694dc442451d275d624b0285843b6e3479733438af3a609c531465"
VIKING_SCANDINAVIA_SHA256 = "32c0d667b0d77a10f252770622c629b44ea74254abcebbb42dfeb823ca821726"
SWAHILI_COAST_SHA256 = "a9aaea2248682b04f3f946ea5afc7a179ce532a7bfde5914a0d4b6eacfc1449d"
OCEANIA_AMERICAS_SHA256 = "c47daa0764fb3c6118ca5243fc0d2dc5bc4cda0674858fa17db6c2d05bd1e469"
STEPPE_ALTAI_SHA256 = "0f873bc281019e709e780dbe6b660a898f843f6f2623a81ec587f1a8b631d057"
MEDIEVAL_NW_SHA256 = "e5007611b0afe1192785ca88bbb991774b4f51593e9f84b033eabc38cb82feff"
IRON_AGE_NW_SHA256 = "fdfe12b043072aaba3ab63752f9664f0a5c1397bcc3adea5236b16cc07082536"
CARPATHIAN_SHA256 = "27ccd18c5a4386771b4eb2eae99d0114ead0c58775d4087460f7ca798c649052"
PUNIC_GREEK_SHA256 = "a36c10f261e462eb55a2084160e3e917b50c4664c61f997c0ff5571d36363124"
ANATOLIA_SHA256 = "e77c2ba558b99a1916916cc814837469689be5b3e5393bb94fbebd7c45ffdea6"
BALKANS_SHA256 = "1aeee3a30720e4a5c3aa71d379cddb8dbc5f5bc7db00fc8bf11dbc17a134d06c"
ITALY_SHA256 = "6a77865c769e356aca840a27a3739c945c6bf68b3b418c85551e43bfe4e2c2fe"
IBERIA_SHA256 = "4586564d0ac0b4b71aeac697efb18314660137146d3b0d238a3926d6abd30a61"
STEPPE_SHA256 = "0defd71afde14a5326838183e15218528b7ef25d1688c673bd9fda7ed9c9098f"
SILK_ROAD_SHA256 = "ed2c251bec3d86aefbf77493349f75f3360e3d4f36e6a9455b5102cd8ec84143"
EXTENDED_SHA256 = "054e3d845826ece608c0c538663f975b49336702f1dd64c202d8992fd6043269"
EXTRACT_SHA256 = "677b2731a5f5a5da49dc2b83ff17d5a08c950b992d084b918fdbe8222320339f"
SEX_MAP = {"U": "?", "F": "F", "M": "M", "U (XXY)": "?", "M (XYY)": "?", "F (XXX)": "?", "U (X0)": "?"}
# Audited AADR v66.p1 clerical typos where col 36 (y_manual) repeats a verbatim token from col 45 (Libraries).
# Pinned strictly to SHA256; activated only for opted-in releases and checked against col 45 during --annotation verification.
AADR_V66P1_LIBRARY_Y_MANUAL = frozenset({
    ("SB604.SG", "SB604A2_S2_L002"),
    ("SB676.SG", "SB676_S1_L004"),
})
# Audited AADR v66.p1 auto-Y miscalls disproven by direct BAM YFull pileups in context/supplemental/.
# Pinned strictly to SHA256; activated only when the matching supplemental recovery table is present.
AADR_V66P1_BAM_REFUTED_Y = {
    ("LAK009.AG", "R-S16185"): (
        "context/supplemental/study66_lak009_y.tsv",
        "Audited AADR v66.p1 auto-Y miscall refuted by ERR10036376 BAM (I-Z58; 0/50 R1, 0/16 R1b, 0/2 R-S16185)",
    ),
}


def active_networks(container):
    _s71_names = ("anatolia_levant_early_neolithic", "europe_paleo_meso")
    _tb_names = ("late_medieval_early_modern_europe", "balkans_adriatic_ia")
    _ge_names = (
        "mainland_se_asia", "oceania_australia_ext", "sub_saharan_africa",
        "south_caucasus", "east_asia_tibet_sw", "east_asia_plains_ne_jp_kr",
        "south_asia_himalayas", "siberia_far_east", "central_asia_bmac_steppe",
    )
    if hasattr(container, "__truediv__"):
        if any((container / f"{n}.jsonl").exists() for n in _s71_names):
            return STUDY71_WEST_EURASIAN_ROOTS_NETWORKS
        if any((container / f"{n}.jsonl").exists() for n in _tb_names):
            return STUDY66_TRACK_B_NETWORKS
        if any((container / f"{n}.jsonl").exists() for n in _ge_names):
            return GLOBAL_EXPANSION_NETWORKS
        if any((container / f"{n}.jsonl").exists() for n in ("central_europe_steppe_ba", "central_europe_neolithic_ca", "pontic_volga_steppe_ba")):
            return EUROPE_STEPPE_PREHISTORIC_NETWORKS
        if (container / "viking_scandinavia.jsonl").exists():
            return VIKING_SCANDINAVIA_NETWORKS
        if (container / "slavic_period.jsonl").exists():
            return SLAVIC_PERIOD_NETWORKS
        if (container / "swahili_coast.jsonl").exists():
            return SWAHILI_COAST_NETWORKS
        if (container / "kazakh_elite_nomads.jsonl").exists():
            return KAZAKH_ELITE_NOMADS_NETWORKS
        if (container / "sarmatian_wielbark.jsonl").exists():
            return SARMATIAN_WIELBARK_NETWORKS
        if (container / "americas.jsonl").exists():
            return AMERICAS_NETWORKS
        if (container / "oceania_isea.jsonl").exists():
            return OCEANIA_ISEA_NETWORKS
        if (container / "steppe_altai.jsonl").exists():
            return STEPPE_ALTAI_NETWORKS
        if (container / "nubia_kulubnarti.jsonl").exists():
            return NUBIA_KULUBNARTI_NETWORKS
        if (container / "maghreb_canaries.jsonl").exists():
            return MAGHREB_CANARIES_NETWORKS
        if (container / "medieval_nw_europe.jsonl").exists():
            return MEDIEVAL_NW_NETWORKS
        if (container / "medieval_mediterranean.jsonl").exists():
            return MEDIEVAL_MED_NETWORKS
        if (container / "iron_age_nw_europe.jsonl").exists():
            return IRON_AGE_NW_NETWORKS
        if (container / "aegean_anatolia_ba.jsonl").exists():
            return AEGEAN_BA_NETWORKS
        if (container / "carpathian_migration.jsonl").exists():
            return CARPATHIAN_NETWORKS
        if (container / "punic_greek_med.jsonl").exists():
            return PUNIC_GREEK_NETWORKS
        if (container / "roman_anatolia.jsonl").exists():
            return ANATOLIA_NETWORKS
        if (container / "roman_balkans.jsonl").exists():
            return BALKANS_NETWORKS
        if (container / "roman_italy.jsonl").exists():
            return ITALY_NETWORKS
        if (container / "roman_iberia.jsonl").exists():
            return IBERIA_NETWORKS
        if (container / "xiongnu_mongolia.jsonl").exists() or (container / "iron_age_kazakhstan.jsonl").exists():
            return STEPPE_NETWORKS
        if (container / "dulan.jsonl").exists() or (container / "xinjiang.jsonl").exists():
            return SILK_ROAD_NETWORKS
        return NETWORKS
    if any(k in container for n in _s71_names for k in (n, f"{n}.jsonl", f"context/{n}/lineages.jsonl")):
        return STUDY71_WEST_EURASIAN_ROOTS_NETWORKS
    if any(k in container for n in _tb_names for k in (n, f"{n}.jsonl", f"context/{n}/lineages.jsonl")):
        return STUDY66_TRACK_B_NETWORKS
    if any(k in container for n in _ge_names for k in (n, f"{n}.jsonl", f"context/{n}/lineages.jsonl")):
        return GLOBAL_EXPANSION_NETWORKS
    if any(k in container for k in (
        "central_europe_steppe_ba", "central_europe_steppe_ba.jsonl", "context/central_europe_steppe_ba/lineages.jsonl",
        "central_europe_neolithic_ca", "central_europe_neolithic_ca.jsonl", "context/central_europe_neolithic_ca/lineages.jsonl",
        "pontic_volga_steppe_ba", "pontic_volga_steppe_ba.jsonl", "context/pontic_volga_steppe_ba/lineages.jsonl",
    )):
        return EUROPE_STEPPE_PREHISTORIC_NETWORKS
    if any(k in container for k in ("viking_scandinavia", "viking_scandinavia.jsonl", "context/viking_scandinavia/lineages.jsonl")):
        return VIKING_SCANDINAVIA_NETWORKS
    if any(k in container for k in ("slavic_period", "slavic_period.jsonl", "context/slavic_period/lineages.jsonl")):
        return SLAVIC_PERIOD_NETWORKS
    if any(k in container for k in ("swahili_coast", "swahili_coast.jsonl", "context/swahili_coast/lineages.jsonl")):
        return SWAHILI_COAST_NETWORKS
    if any(k in container for k in ("kazakh_elite_nomads", "kazakh_elite_nomads.jsonl", "context/kazakh_elite_nomads/lineages.jsonl")):
        return KAZAKH_ELITE_NOMADS_NETWORKS
    if any(k in container for k in ("sarmatian_wielbark", "sarmatian_wielbark.jsonl", "context/sarmatian_wielbark/lineages.jsonl")):
        return SARMATIAN_WIELBARK_NETWORKS
    if any(k in container for k in ("americas", "americas.jsonl", "context/americas/lineages.jsonl")):
        return AMERICAS_NETWORKS
    if any(k in container for k in ("oceania_isea", "oceania_isea.jsonl", "context/oceania_isea/lineages.jsonl")):
        return OCEANIA_ISEA_NETWORKS
    if any(k in container for k in ("steppe_altai", "steppe_altai.jsonl", "context/steppe_altai/lineages.jsonl")):
        return STEPPE_ALTAI_NETWORKS
    if any(k in container for k in ("nubia_kulubnarti", "nubia_kulubnarti.jsonl", "context/nubia_kulubnarti/lineages.jsonl")):
        return NUBIA_KULUBNARTI_NETWORKS
    if any(k in container for k in ("maghreb_canaries", "maghreb_canaries.jsonl", "context/maghreb_canaries/lineages.jsonl")):
        return MAGHREB_CANARIES_NETWORKS
    if any(k in container for k in ("medieval_nw_europe", "medieval_nw_europe.jsonl", "context/medieval_nw_europe/lineages.jsonl")):
        return MEDIEVAL_NW_NETWORKS
    if any(k in container for k in ("medieval_mediterranean", "medieval_mediterranean.jsonl", "context/medieval_mediterranean/lineages.jsonl")):
        return MEDIEVAL_MED_NETWORKS
    if any(k in container for k in ("iron_age_nw_europe", "iron_age_nw_europe.jsonl", "context/iron_age_nw_europe/lineages.jsonl")):
        return IRON_AGE_NW_NETWORKS
    if any(k in container for k in ("aegean_anatolia_ba", "aegean_anatolia_ba.jsonl", "context/aegean_anatolia_ba/lineages.jsonl")):
        return AEGEAN_BA_NETWORKS
    if any(k in container for k in ("carpathian_migration", "carpathian_migration.jsonl", "context/carpathian_migration/lineages.jsonl")):
        return CARPATHIAN_NETWORKS
    if any(k in container for k in ("punic_greek_med", "punic_greek_med.jsonl", "context/punic_greek_med/lineages.jsonl")):
        return PUNIC_GREEK_NETWORKS
    if any(k in container for k in ("roman_anatolia", "roman_anatolia.jsonl", "context/roman_anatolia/lineages.jsonl")):
        return ANATOLIA_NETWORKS
    if any(k in container for k in ("roman_balkans", "roman_balkans.jsonl", "context/roman_balkans/lineages.jsonl")):
        return BALKANS_NETWORKS
    if any(k in container for k in ("roman_italy", "roman_italy.jsonl", "context/roman_italy/lineages.jsonl")):
        return ITALY_NETWORKS
    if any(k in container for k in ("roman_iberia", "roman_iberia.jsonl", "context/roman_iberia/lineages.jsonl")):
        return IBERIA_NETWORKS
    if any(k in container for k in ("xiongnu_mongolia", "iron_age_kazakhstan",
                                     "xiongnu_mongolia.jsonl", "iron_age_kazakhstan.jsonl",
                                     "context/xiongnu_mongolia/lineages.jsonl",
                                     "context/iron_age_kazakhstan/lineages.jsonl")):
        return STEPPE_NETWORKS
    if any(k in container for k in ("dulan", "xinjiang", "dulan.jsonl", "xinjiang.jsonl",
                                     "context/dulan/lineages.jsonl", "context/xinjiang/lineages.jsonl")):
        return SILK_ROAD_NETWORKS
    return NETWORKS
# Zero-based columns in this specific public archive, independent of genotype row order.
COLUMNS = {"genetic_id": 0, "master_id": 2, "assay": 21, "sex": 30, "y": 34,
           "y_isogg": 35, "y_manual": 36, "mt": 38, "assessment": 47, "warnings": 48}


def extract(annotation, people):
    """Reproduce the reviewed subset from the public annotation file on explicit request."""
    data = annotation.read_bytes()
    require(sha256(data).hexdigest() == SHA256, "Different public annotation file")
    selected = {}
    for row in csv.reader(io.StringIO(data.decode(), newline=""), delimiter="\t", strict=True):
        if row and row[0].strip() in people:
            person = row[0].strip()
            require(person not in selected, "Duplicate archive assay " + person)
            selected[person] = {field: row[i].strip() for field, i in COLUMNS.items()}
    require(selected.keys() == people, "Missing archive assays")
    return [selected[key] for key in sorted(selected)]


def path(name):
    return f"context/{name}/lineages.jsonl"


def jsonl(panel, rows):
    header = dict(kind="lineages", schema=1, release=panel.digest)
    return "".join(encode(row) + "\n" for row in [header, *rows]).encode()


def observations(person, row, *, ignore_library_y_manual=False, active_supplemental=()):
    """Preserve archive resolution and uncertainty, with one record per system."""
    require(row["sex"] in SEX_MAP and row["assessment"] in ("Pass", "MERGE_PASS", "PROVISIONAL_PASS"),
            "Review archive status for " + person)
    require(row["sex"] != "F" or row["y"] in ("n/a (female)", ".."), "Review Y record " + person)
    for system in ("mt", "Y"):
        if system == "Y" and row["sex"] != "M":
            continue
        value = row[system.lower()]
        sex_y_anomaly = system == "Y" and value == "n/a (female)"
        rcrs_mt = system == "mt" and value == "rCRS"
        branch = None if (sex_y_anomaly or rcrs_mt or value in ("..", "NA", "n/a (<2x)")) else value
        require(branch is None or (branch.isprintable() and branch[:1].isupper()),
                "Unknown archive code for " + person)
        flags = []
        if row["assessment"] != "Pass":
            flags.append(row["assessment"])
        if row["warnings"] != "..":
            flags.append(row["warnings"])
        if row["sex"] not in ("M", "F", "U"):
            flags.append("Archive sex annotation " + row["sex"])
        if system == "Y" and row["y_manual"] != "..":
            is_exempt_lib = (
                ignore_library_y_manual
                and value == ".."
                and (person, row["y_manual"]) in AADR_V66P1_LIBRARY_Y_MANUAL
            )
            if not is_exempt_lib:
                flags.append("Review manual Y annotation " + row["y_manual"])
        if system == "Y" and (person, value) in AADR_V66P1_BAM_REFUTED_Y:
            supp_path, flag_msg = AADR_V66P1_BAM_REFUTED_Y[(person, value)]
            if supp_path in active_supplemental:
                flags.append(flag_msg)
        if sex_y_anomaly:
            flags.append("Archive Y column reports n/a (female) for M")
        if rcrs_mt:
            flags.append("Archive mtDNA label rCRS")
        yield dict(kind="observation", person=person, system=system, assay=row["assay"],
                   source=ACCESSION + " " + ANNOTATION, source_sha256=SHA256,
                   id=f"{person}/{system}", method="archive", branch=branch,
                   resolution="automatic terminal notation" if system == "Y" else "archive mtDNA label",
                   tree="YFull" if system == "Y" else None, version="12.03" if system == "Y" else None,
                   support="reported" if branch else "uncertain", flags=flags)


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


def is_provisional_lineage(value):
    low = value.lower()
    return (
        low.startswith("possibly ")
        or "likely" in low
        or "(?)" in value
        or value.endswith("?")
    )


def poseidon_observations(
    person,
    row,
    *,
    source,
    source_sha256,
    label="Poseidon",
    valid_assessments=("Pass",),
    y_resolution="published Y label",
    mt_resolution="published mtDNA label",
    tree=None,
    version=None,
    multi_y_flag_prefix="Multi-branch Y assignment",
    female_y_codes=DEFAULT_FEMALE_Y_MISSING,
    missing_codes=DEFAULT_MISSING_LINEAGES,
):
    """Preserve non-AADR / Poseidon lineage calls conservatively with uniform QC flags."""
    require(row["sex"] in ("M", "F", "U") and row["assessment"] in valid_assessments,
            f"Review {label} status for " + person)
    require(row["sex"] != "F" or row["y"].strip() in female_y_codes,
            f"Review {label} Y record " + person)
    for system in ("mt", "Y"):
        if system == "Y" and row["sex"] != "M":
            continue
        value = row[system.lower()].strip()
        multi_y = system == "Y" and ";" in value
        provisional = (not multi_y) and is_provisional_lineage(value)
        branch = None if (multi_y or provisional or value in missing_codes) else value
        require(branch is None or (branch.isprintable() and branch[:1].isupper()),
                f"Unknown {label} lineage code for " + person + ": " + value)
        flags = []
        if row.get("warnings", "") not in ("", ".."):
            flags.append(row["warnings"])
        if multi_y:
            flags.append(f"{multi_y_flag_prefix}: {value}")
        if provisional:
            flags.append(f"Provisional {system} assignment: {value}")
        yield dict(kind="observation", person=person, system=system, assay=row["assay"],
                   source=source, source_sha256=source_sha256,
                   id=f"{person}/{system}", method="archive", branch=branch,
                   resolution=y_resolution if system == "Y" else mt_resolution,
                   tree=tree if system == "Y" else None,
                   version=version if system == "Y" else None,
                   support="reported" if branch else "uncertain", flags=flags)


def external_observations(person, row, spec):
    """Emit lineage observations using a registered ExternalSource specification."""
    return poseidon_observations(
        person,
        row,
        source=spec.source,
        source_sha256=spec.source_sha256,
        label=spec.label,
        valid_assessments=spec.valid_assessments,
        y_resolution=spec.y_resolution,
        mt_resolution=spec.mt_resolution,
        tree=spec.tree,
        version=spec.version,
        multi_y_flag_prefix=spec.multi_y_flag_prefix,
        female_y_codes=spec.female_y_codes,
        missing_codes=spec.missing_codes,
    )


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
PANEL_EXTERNAL_SOURCES = {
    "roman_iberia": (CARRION_SOURCE,),
    "oceania_isea": (FELDMAN_SOURCE,),
    "americas": (SIRAK_SOURCE,),
    "sarmatian_wielbark": (SCHUETZ_SOURCE, GOLUBINSKI_SOURCE),
    "kazakh_elite_nomads": (GHALICHI_SOURCE,),
    "slavic_period": (GRETZINGER_SOURCE,),
    "south_caucasus": (SKOURTANIOTI_JIA_SOURCE,),
    "late_medieval_early_modern_europe": (PRJEB92396_SOURCE, PRJEB43107_SOURCE),
}


def carrion_observations(person, row):
    """Preserve Carrión et al. Cell 2026 Table S1A lineage calls conservatively."""
    return external_observations(person, row, CARRION_SOURCE)


def feldman_observations(person, row):
    """Preserve Feldman et al. Cell 2026 (2026_Feldman_Oceania) lineage calls conservatively."""
    return external_observations(person, row, FELDMAN_SOURCE)


def sirak_observations(person, row):
    """Preserve Sirak et al. Cell 2026 (2026_Sirak_Colombia) lineage calls conservatively."""
    return external_observations(person, row, SIRAK_SOURCE)


def validate(name, roster, members, archive, records, non_aadr_people=()):
    births = {r["person"]: r["sex"] for r in records if r["kind"] == "birth"}
    require(births.keys() == members.keys(), name + " lineage birth records")
    for person, profile in members.items():
        source = roster[person]
        if person in non_aadr_people:
            require(births[person] == SEX_MAP.get(source["sex"], source["sex"]),
                    "Non-AADR sex mismatch " + person)
            continue
        row = archive[person]
        fields = {"master_id": "master_id", "sex": "sex", "assessment": "assessment"}
        if name == "pacific":
            fields.update(mt="mt_haplo", y="y_haplo")
            require(profile["assay"] == person and profile["review"] == row["assessment"],
                    "Pacific assay or review " + person)
        else:
            fields.update(mt="mt", y="y", assay="assay", warnings="warnings")
        require(births[person] == SEX_MAP.get(row["sex"], row["sex"]) and all(row[k] == source[v] for k, v in fields.items()),
                "Archive lineage mismatch " + person)


def coverage(name, people, calls, holds):
    reported = [r for r in calls if r["branch"]]
    clear = [r for r in reported if not r["flags"]]
    systems_present = {(r["person"], r["system"]) for r in calls}
    systems_reported = {(r["person"], r["system"]) for r in reported}
    return dict(panel=name, people=len(people), any_reported=len({r["person"] for r in reported}),
                y_reported=len({r["person"] for r in reported if r["system"] == "Y"}),
                mt_reported=len({r["person"] for r in reported if r["system"] == "mt"}),
                any_unflagged=len({r["person"] for r in clear}),
                y_unflagged=len({r["person"] for r in clear if r["system"] == "Y"}),
                mt_unflagged=len({r["person"] for r in clear if r["system"] == "mt"}),
                missing_calls=len(systems_present - systems_reported), held_pairs=len(holds))


def build(files, main, rosters, merged, table, tsv, *, standalone=False, extra_holds=(), maternal_flags=None):
    """Use reviewed roster identities only. A shared profile gets one regional source."""
    pending_mt = dict(maternal_flags or {})
    raw = files[ARCHIVE]
    nets = active_networks(main)
    if nets == STUDY71_WEST_EURASIAN_ROOTS_NETWORKS:
        pin = STUDY71_WEST_EURASIAN_ROOTS_SHA256
    elif nets == STUDY66_TRACK_B_NETWORKS:
        pin = STUDY66_TRACK_B_SHA256
    elif nets == GLOBAL_EXPANSION_NETWORKS:
        pin = GLOBAL_EXPANSION_SHA256
    elif nets == EUROPE_STEPPE_PREHISTORIC_NETWORKS:
        pin = EUROPE_STEPPE_PREHISTORIC_SHA256
    elif nets == VIKING_SCANDINAVIA_NETWORKS:
        pin = VIKING_SCANDINAVIA_SHA256
    elif nets in (SWAHILI_COAST_NETWORKS, SLAVIC_PERIOD_NETWORKS):
        pin = SWAHILI_COAST_SHA256
    elif nets in (OCEANIA_ISEA_NETWORKS, AMERICAS_NETWORKS, SARMATIAN_WIELBARK_NETWORKS, KAZAKH_ELITE_NOMADS_NETWORKS):
        pin = OCEANIA_AMERICAS_SHA256
    elif nets == STEPPE_ALTAI_NETWORKS:
        pin = STEPPE_ALTAI_SHA256
    elif nets == MEDIEVAL_NW_NETWORKS:
        pin = MEDIEVAL_NW_SHA256
    elif nets == IRON_AGE_NW_NETWORKS:
        pin = IRON_AGE_NW_SHA256
    elif nets == CARPATHIAN_NETWORKS:
        pin = CARPATHIAN_SHA256
    elif nets == PUNIC_GREEK_NETWORKS:
        pin = PUNIC_GREEK_SHA256
    elif nets == ANATOLIA_NETWORKS:
        pin = ANATOLIA_SHA256
    elif nets == BALKANS_NETWORKS:
        pin = BALKANS_SHA256
    elif nets == ITALY_NETWORKS:
        pin = ITALY_SHA256
    elif nets == IBERIA_NETWORKS:
        pin = IBERIA_SHA256
    elif nets == STEPPE_NETWORKS:
        pin = STEPPE_SHA256
    elif nets == SILK_ROAD_NETWORKS:
        pin = SILK_ROAD_SHA256
    elif "archive/lake-sevan-original.jsonl" in files:
        pin = EXTENDED_SHA256
    else:
        pin = EXTRACT_SHA256
    require(sha256(raw).hexdigest() == pin, "Changed regional annotation extract")
    rows = table(raw)
    archive = {r["genetic_id"]: r for r in rows}
    seen, seen_aadr, mappings, summaries, all_calls, all_holds = set(), set(), [], [], [], []
    membership_hash = sha256(files["membership.tsv"]).hexdigest()
    all_panels = {n: main[n][2] for n in nets}
    if "jewish" in main:
        all_panels["jewish"] = main["jewish"][2]
    supp_by_panel, _ = supplemental.load(files, all_panels, table, rosters=rosters)
    active_supp = frozenset(supplemental.tables(files))
    for name in nets:
        inputs = table(files[f"context/{name}/inputs.tsv"])
        refs = [(r["public_source_accession"], r["sha256"]) for r in inputs if r["input_id"] == ANNOTATION]
        require(refs == [(ACCESSION, SHA256)], name + " annotation provenance")
        panel_specs = PANEL_EXTERNAL_SOURCES.get(name, ())
        for spec in panel_specs:
            for input_id, accession, digest_sha in spec.required_inputs:
                ext_refs = [(r["public_source_accession"], r["sha256"])
                            for r in inputs if r["input_id"] == input_id]
                require(ext_refs == [(accession, digest_sha)], f"{name} {spec.label} provenance")
        panel = main[name][2]
        people = panel.people
        spec_by_dataset = {spec.dataset: spec for spec in panel_specs}
        non_aadr = {w for w in people if rosters[name][w].get("source_dataset") in spec_by_dataset}
        aadr_people = people.keys() - non_aadr
        require(not panel.reserved and seen.isdisjoint(people) and aadr_people <= archive.keys()
                and non_aadr.isdisjoint(archive.keys()),
                "Review regional lineage membership " + name)
        seen.update(people)
        seen_aadr.update(aadr_people)
        records = [decode(line) for line in files[f"context/{name}/pedigrees.jsonl"].decode().splitlines()]
        validate(name, rosters[name], people, archive, records, non_aadr)
        births = {r["person"]: r["sex"] for r in records if r["kind"] == "birth"}
        calls = [
            r for who in sorted(people)
            for r in (
                external_observations(
                    who, rosters[name][who], spec_by_dataset[rosters[name][who]["source_dataset"]]
                )
                if who in non_aadr
                else observations(who, archive[who], active_supplemental=active_supp)
            )
        ]
        # These warnings concern the original mitochondrial labels only.
        for obs in calls:
            who = obs["person"]
            if obs["system"] == "mt" and who in pending_mt:
                owner, branch, warning = pending_mt.pop(who)
                require(owner == name and obs["method"] == "archive" and obs["branch"] == branch,
                        f"Maternal review does not match archive {who}")
                obs["flags"].append(warning)
        for obs in supp_by_panel.get(name, ()):
            require(obs["system"] != "Y" or births[obs["person"]] != "F",
                    "Supplemental Y call on female profile " + obs["person"])
            calls.append(obs)
        holds = [dict(kind="hold", a=r["a"], b=r["b"], source=r["source"])
                 for r in records if r.get("evidence") == "hold"]
        files[path(name)] = jsonl(panel, calls + holds)
        summaries.append(coverage(name, people, calls, holds))
        all_calls.extend(calls)
        all_holds.extend(holds)
        mappings.append(dict(kind="mapping", network=name, source_release=panel.digest,
                             target_release=merged.digest, people={who: who for who in people},
                             source="membership.tsv", source_sha256=membership_hash))
    require(not pending_mt, "Missing maternal observations for review")
    require(len(rows) == len(archive) and seen_aadr == archive.keys(), "Unexpected regional annotation")
    if standalone:
        seen_holds = {tuple(sorted((h["a"], h["b"]))) for h in all_holds}
        for h in extra_holds:
            pair = tuple(sorted((h["a"], h["b"])))
            if h["a"] in seen and h["b"] in seen and pair not in seen_holds:
                seen_holds.add(pair)
                all_holds.append(h)
        sorted_calls = sorted(all_calls, key=lambda r: (r["person"], r["system"], r["id"]))
        sorted_holds = sorted(all_holds, key=lambda r: (min(r["a"], r["b"]), max(r["a"], r["b"]), r["source"]))
        files[MAPPING] = jsonl(merged, sorted_calls + sorted_holds)
    else:
        files[MAPPING] = jsonl(merged, mappings)
    files[COUNTS] = tsv(summaries)
