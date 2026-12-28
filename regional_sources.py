"""Validate the reviewed regional panels using only portable files in this release."""
from collections import defaultdict
from decimal import Decimal
from schema_v1 import Panel, decode, require

REGIONS = ("mediterranean", "lake_sevan", "middle_east")
SILK_ROAD = ("dulan", "xinjiang")
STEPPE = ("xiongnu_mongolia", "iron_age_kazakhstan")
IBERIA = ("roman_iberia",)
ITALY = ("roman_italy",)
BALKANS = ("roman_balkans",)
ANATOLIA = ("roman_anatolia",)
PUNIC_GREEK = ("punic_greek_med",)
CARPATHIAN = ("carpathian_migration",)
AEGEAN_BA = ("aegean_anatolia_ba",)
IRON_AGE_NW = ("iron_age_nw_europe",)
MEDIEVAL_MED = ("medieval_mediterranean",)
MEDIEVAL_NW = ("medieval_nw_europe",)
MAGHREB_CANARIES = ("maghreb_canaries",)
NUBIA_KULUBNARTI = ("nubia_kulubnarti",)
STEPPE_ALTAI = ("steppe_altai",)
OCEANIA_ISEA = ("oceania_isea",)
AMERICAS = ("americas",)
SARMATIAN_WIELBARK = ("sarmatian_wielbark",)
KAZAKH_ELITE_NOMADS = ("kazakh_elite_nomads",)
SWAHILI_COAST = ("swahili_coast",)
SLAVIC_PERIOD = ("slavic_period",)
VIKING_SCANDINAVIA = ("viking_scandinavia",)
EUROPE_STEPPE_PREHISTORIC = ("central_europe_steppe_ba", "central_europe_neolithic_ca", "pontic_volga_steppe_ba")
GLOBAL_EXPANSION = (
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
STUDY66_TRACK_B = (
    "late_medieval_early_modern_europe",
    "balkans_adriatic_ia",
)
STUDY71_WEST_EURASIAN_ROOTS = (
    "anatolia_levant_early_neolithic",
    "europe_paleo_meso",
)
SILK_ROAD_REGIONS = (*REGIONS, *SILK_ROAD)
STEPPE_REGIONS = (*SILK_ROAD_REGIONS, *STEPPE)
IBERIA_REGIONS = (*STEPPE_REGIONS, *IBERIA)
ITALY_REGIONS = (*IBERIA_REGIONS, *ITALY)
BALKANS_REGIONS = (*ITALY_REGIONS, *BALKANS)
ANATOLIA_REGIONS = (*BALKANS_REGIONS, *ANATOLIA)
PUNIC_GREEK_REGIONS = (*ANATOLIA_REGIONS, *PUNIC_GREEK)
CARPATHIAN_REGIONS = (*PUNIC_GREEK_REGIONS, *CARPATHIAN)
AEGEAN_BA_REGIONS = (*CARPATHIAN_REGIONS, *AEGEAN_BA)
IRON_AGE_NW_REGIONS = (*AEGEAN_BA_REGIONS, *IRON_AGE_NW)
MEDIEVAL_MED_REGIONS = (*IRON_AGE_NW_REGIONS, *MEDIEVAL_MED)
MEDIEVAL_NW_REGIONS = (*MEDIEVAL_MED_REGIONS, *MEDIEVAL_NW)
MAGHREB_CANARIES_REGIONS = (*MEDIEVAL_NW_REGIONS, *MAGHREB_CANARIES)
NUBIA_KULUBNARTI_REGIONS = (*MAGHREB_CANARIES_REGIONS, *NUBIA_KULUBNARTI)
STEPPE_ALTAI_REGIONS = (*NUBIA_KULUBNARTI_REGIONS, *STEPPE_ALTAI)
OCEANIA_ISEA_REGIONS = (*STEPPE_ALTAI_REGIONS, *OCEANIA_ISEA)
AMERICAS_REGIONS = (*OCEANIA_ISEA_REGIONS, *AMERICAS)
SARMATIAN_WIELBARK_REGIONS = (*AMERICAS_REGIONS, *SARMATIAN_WIELBARK)
KAZAKH_ELITE_NOMADS_REGIONS = (*SARMATIAN_WIELBARK_REGIONS, *KAZAKH_ELITE_NOMADS)
SWAHILI_COAST_REGIONS = (*KAZAKH_ELITE_NOMADS_REGIONS, *SWAHILI_COAST)
SLAVIC_PERIOD_REGIONS = (*SWAHILI_COAST_REGIONS, *SLAVIC_PERIOD)
VIKING_SCANDINAVIA_REGIONS = (*SLAVIC_PERIOD_REGIONS, *VIKING_SCANDINAVIA)
EUROPE_STEPPE_PREHISTORIC_REGIONS = (*VIKING_SCANDINAVIA_REGIONS, *EUROPE_STEPPE_PREHISTORIC)
GLOBAL_EXPANSION_REGIONS = (*EUROPE_STEPPE_PREHISTORIC_REGIONS, *GLOBAL_EXPANSION)
STUDY66_TRACK_B_REGIONS = (*GLOBAL_EXPANSION_REGIONS, *STUDY66_TRACK_B)
ALL_REGIONS = (*STUDY66_TRACK_B_REGIONS, *STUDY71_WEST_EURASIAN_ROOTS)
REGIONAL_ROLES = {name: f"context/{name}/pedigrees.jsonl" for name in REGIONS}
ALL_REGIONAL_ROLES = {name: f"context/{name}/pedigrees.jsonl" for name in ALL_REGIONS}
SEVAN_ROOTS = {"I15731", "I18166", "I18276", "I18483", "I19326"}
TWINS = ("IRN23", "IRN25")
STEPPE_MT_UNKNOWN = {"SBL001", "SGZ001", "SGZ002"}
IBERIA_JEWISH_REVIEW = {
    "I3320": "warning",
    "R10499": "mt_unknown,damage_unknown",
    "R10501": "mt_unknown,damage_unknown",
    "ldo054": "mt_unknown,damage_unknown",
    "ldo060": "mt_unknown,X_unknown,damage_unknown",
    "ldo254": "mt_unknown,damage_unknown",
}
ITALY_JEWISH_REVIEW = {
    "CL102": "mt_unknown",
    "CL121": "mt_unknown",
    "COR002": "none",
    "I12844": "warning",
    "I21850": "none",
    "I21964": "mt_unknown,damage_unknown",
    "I24554": "none",
    "R10341": "mt_unknown,damage_unknown",
    "R105": "mt_unknown,damage_unknown",
    "R110": "mt_unknown,damage_unknown",
    "R11118": "mt_unknown,damage_unknown",
    "R11833": "mt_unknown,damage_unknown",
    "R132": "mt_unknown,damage_unknown",
    "R1545": "mt_unknown,damage_unknown",
    "R1548": "mt_unknown,damage_unknown",
    "R1550": "mt_unknown,damage_unknown",
    "R32": "mt_unknown,damage_unknown",
    "R37": "mt_unknown,warning",
    "R38": "mt_unknown,damage_unknown",
    "R42": "mt_unknown,damage_unknown",
    "R436": "mt_unknown,damage_unknown",
    "R50": "mt_unknown,damage_unknown",
    "R51": "mt_unknown,damage_unknown",
    "R69": "mt_unknown,damage_unknown",
    "R81": "mt_unknown,damage_unknown",
    "TAQ002": "mt_unknown,damage_unknown",
    "VEN013": "mt_unknown,damage_unknown,warning",
}
BALKANS_JEWISH_REVIEW = {
    "I15520": "none",
    "I15552": "none",
    "I15742": "none",
    "I26707": "none",
    "I26752": "none",
    "I26762": "none",
    "I26763": "warning",
    "I26764": "none",
    "I26766": "warning",
    "I28392": "none",
    "I28397": "none",
    "I28447": "none",
    "I28448": "none",
    "I33810": "none",
    "I33812": "none",
    "I33886": "none",
    "I33888": "none",
    "I33889": "none",
    "I33890": "none",
    "I34292": "none",
    "I34294": "none",
    "I35081": "none",
    "I7833": "mt_unknown,damage_unknown",
    "R10477": "mt_unknown,damage_unknown",
    "R3745": "mt_unknown,damage_unknown",
    "R3746": "mt_unknown,damage_unknown",
    "R6701": "mt_unknown,damage_unknown",
    "R9673": "mt_unknown,damage_unknown",
}
ANATOLIA_JEWISH_REVIEW = {
    "I10430": "none",
    "I14824": "none",
    "I20000": "warning",
    "I4472": "none",
    "I4475": "none",
    "I4529": "mt_unknown,damage_unknown",
    "I4530": "none",
    "I4532": "mt_unknown,damage_unknown",
    "I4613": "none",
    "MA2198": "mt_unknown,damage_unknown",
    "R10766": "mt_unknown,damage_unknown",
    "SFI-15": "mt_unknown,damage_unknown",
}
PUNIC_GREEK_JEWISH_REVIEW = {
    "CSN013": "mt_unknown,damage_unknown",
    "I10944": "none",
    "I10947": "none",
    "I12848": "none",
    "I14688": "none",
    "I18193": "none",
    "I18830": "warning",
    "I22119": "none",
    "I22122": "none",
    "I24208": "none",
    "I24213": "none",
    "I24555": "none",
    "I26932": "none",
    "I28504": "warning",
    "I31735": "none",
    "I35285": "warning",
    "I35327": "none",
    "I35344": "none",
    "I3758": "mt_unknown,damage_unknown",
    "I3916": "damage_unknown",
    "I5726": "none",
    "I7218": "none",
    "I8208": "warning",
    "I8211": "warning",
    "I8341": "warning",
    "R10338": "mt_unknown,damage_unknown",
    "R437": "mt_unknown,damage_unknown",
    "SFI-50": "mt_unknown,damage_unknown",
    "TAQ004": "mt_unknown,damage_unknown",
    "TAQ018": "mt_unknown,damage_unknown",
}
CARPATHIAN_JEWISH_ARMS = frozenset({
    "ASZK-1.SG", "CSK025.AG", "KFJ033.AG", "KFJ036.AG", "KFJ043.AG", "KUP026.AG",
    "LEO020.AG", "LEO039.AG", "LEO067.AG", "LEO087.AG", "LEO098.AG", "LEO104.AG",
    "LEO139.AG", "LEO153.AG", "MGS039.AG", "MGS110.AG", "MGS115.AG", "MGS248.AG",
    "MGS292.AG", "MGS307.AG", "MGS315.AG", "MGS316.AG", "OBT-3.SG", "OBT-56.SG",
    "PTL013.AG", "TGB023.AG", "TGH015.AG", "TGH016.AG", "TGH058.AG",
})
CARPATHIAN_JEWISH_REVIEW = {
    "A1806": "mt_unknown", "A1810": "mt_unknown", "A181015": "mt_unknown",
    "A181024": "mt_unknown", "A181025": "mt_unknown", "A181029": "mt_unknown",
    "A1812": "mt_unknown", "A1814": "mt_unknown", "A1824": "mt_unknown",
    "ADN001": "mt_unknown", "AHPS206W": "mt_unknown,damage_unknown",
    "ALT-369": "mt_unknown,warning", "ALT-442": "mt_unknown,warning",
    "ALT-596": "mt_unknown", "ARK-38": "mt_unknown", "CSK009": "mt_unknown",
    "CSPF-182": "mt_unknown,warning", "HNJ003": "mt_unknown", "HNJ015": "mt_unknown",
    "I12991": "none", "I16744": "none", "I16751": "none", "I18743": "none",
    "I19104": "none", "I19110": "none",
    "I19265": "mt_unknown,X_unknown,damage_unknown",
    "I19266": "mt_unknown,X_unknown,damage_unknown",
    "I32376": "none", "IND009": "mt_unknown",
    "KBS14": "mt_unknown,damage_unknown", "KD-16": "mt_unknown,warning",
    "KD-29": "mt_unknown", "KFJ004": "mt_unknown", "KFP-7": "mt_unknown,warning",
    "KK1-252": "mt_unknown,warning", "KK2-429": "mt_unknown",
    "KUP011": "mt_unknown,X_unknown", "KUP016": "none", "LEO054": "mt_unknown",
    "MGS001": "mt_unknown", "MGS030": "mt_unknown,X_unknown", "MGS055": "mt_unknown",
    "MGS142": "mt_unknown,X_unknown", "MGS143": "mt_unknown,X_unknown",
    "MGS150": "mt_unknown", "MGS151": "mt_unknown,X_unknown", "MGS174": "mt_unknown",
    "MGS206": "mt_unknown,X_unknown", "MGS215": "mt_unknown",
    "MGS263": "mt_unknown,X_unknown", "MGS286": "mt_unknown,X_unknown",
    "MGS305": "mt_unknown", "MGS407": "mt_unknown,X_unknown",
    "MM-61": "mt_unknown,warning", "MT-74": "mt_unknown,warning",
    "R10665": "mt_unknown,damage_unknown", "RKC017": "none", "RKC029": "none",
    "RKF017": "mt_unknown", "RKF038": "mt_unknown,X_unknown",
    "RKF054": "mt_unknown,X_unknown", "RKF055": "mt_unknown",
    "RKF062": "mt_unknown,X_unknown", "RKF074": "mt_unknown,X_unknown",
    "RKF116": "mt_unknown", "RKF117": "X_unknown",
    "RKF124": "mt_unknown,X_unknown", "RKF134": "mt_unknown",
    "RKF189": "mt_unknown", "RKF222": "none", "RKF226": "mt_unknown,X_unknown",
    "RKF247": "mt_unknown,X_unknown", "RKO005": "mt_unknown,X_unknown",
    "RKO014": "mt_unknown", "RKO018": "mt_unknown,X_unknown",
    "SSD-35": "mt_unknown", "SZ15": "mt_unknown", "SZ2": "mt_unknown",
    "SZ23": "mt_unknown", "SZ43": "mt_unknown", "SZF-181": "mt_unknown",
    "SZF-371": "mt_unknown", "SZK-180": "mt_unknown,warning",
    "SZKT-311": "mt_unknown,warning", "SZRV-147": "mt_unknown,warning",
    "SZRV-67": "mt_unknown", "TGH068": "mt_unknown,damage_unknown",
    "TMH-509": "mt_unknown,warning",
}
# Reviewed McColl 2025 museum lot codes shared by distinct, non-duplicate individuals in iron_age_nw_europe.
IRON_AGE_NW_SHARED_LOTS = frozenset({
    ("bucy_le_long (aisne_haut_de_france)", "blh_82_02/03/18"),
    ("bøgebjerggård, røstofte (zealand/ bårse)", "smv7273"),
    ("parançot (bourgogne_franche_compt)", "parançot_tumulus_13_vieillard"),
    ("simonsborg (zealand/ alsted)", "nm586/66,"),
})
IRON_AGE_NW_JEWISH_REVIEW = {
    "I11153": "warning", "I11675": "mt_unknown,damage_unknown",
    "I11716": "warning", "I11991": "none", "I12778": "none",
    "I12793": "none", "I12927": "none", "I13685": "none",
    "I14106": "none", "I14347": "warning", "I14348": "warning",
    "I14986": "none", "I15049": "none", "I15951": "warning",
    "I16268": "none", "I16441": "none", "I17016": "none",
    "I17263": "none", "I18226": "none", "I19910": "none",
    "I20752": "none", "I20983": "none", "I20989": "none",
    "I21182": "none", "I21276": "none", "I21310": "none",
    "I22060": "warning", "I3014": "warning",
    "I5505": "mt_unknown,damage_unknown,warning", "I5506": "none",
    "MLE001": "mt_unknown", "PCA0059": "mt_unknown", "PCA0100": "mt_unknown",
    "R10631": "mt_unknown,damage_unknown", "R10658": "mt_unknown,damage_unknown",
    "R10660": "mt_unknown,damage_unknown", "R10667": "mt_unknown,damage_unknown",
    "R11550": "mt_unknown,damage_unknown", "R11554": "mt_unknown,damage_unknown",
    "R11557": "mt_unknown,damage_unknown", "R11559": "mt_unknown,damage_unknown",
    "R2200": "mt_unknown,damage_unknown", "R2204": "mt_unknown,damage_unknown",
    "UKR045": "mt_unknown,damage_unknown", "UKR051": "mt_unknown,damage_unknown",
    "UKR090-I": "mt_unknown,damage_unknown", "UKR132": "mt_unknown,damage_unknown",
    "UKR152": "mt_unknown,damage_unknown", "UKR174-I": "mt_unknown,damage_unknown",
    "UN129": "mt_unknown", "VK532": "mt_unknown,damage_unknown",
    "WBK05": "mt_unknown,X_unknown,damage_unknown",
    "WBK19": "mt_unknown,damage_unknown",
    "WBK20": "mt_unknown,X_unknown,damage_unknown",
    "WBK43": "mt_unknown,X_unknown,damage_unknown",
    "hvr009": "mt_unknown",
}
MEDIEVAL_MED_JEWISH_REVIEW = {
    "I20571": "none",
}
# Reviewed Koksijde grave S06 shared by two unrelated males with distinct Y haplogroups (R-Z19 vs I-A5493).
MEDIEVAL_NW_SHARED_LOTS = frozenset({
    ("koksijde (abbey of saint idesbald)", "s06"),
})
MEDIEVAL_NW_JEWISH_REVIEW = {
    "GRO021": "none", "HAD012": "mt_unknown", "I0773": "none",
    "I14534": "none", "I14542": "none", "I16508": "none",
    "I20661": "warning", "I20668": "none",
    "KOS006": "mt_unknown,X_unknown,damage_unknown",
    "KOS017": "mt_unknown,X_unknown,damage_unknown",
    "KOS028": "mt_unknown,X_unknown,damage_unknown",
    "KOS034": "mt_unknown,damage_unknown",
    "LAK002": "mt_unknown", "MDM002": "mt_unknown",
    "OAI013": "mt_unknown", "POH003": "mt_unknown",
    "ST3037": "mt_unknown,damage_unknown",
    "fra016_France": "mt_unknown,damage_unknown,warning",
}
MAGHREB_CANARIES_JEWISH_REVIEW = {
    "gun011": "mt_unknown,damage_unknown",
}
STEPPE_ALTAI_JEWISH_REVIEW = {
    "I0574": "none", "I16641": "none", "I16644": "none", "I16645": "none",
    "I27017": "none", "I27018": "none", "I27019": "none", "I27020": "none",
    "I27117": "none", "I32627": "warning", "I32629": "none",
    "KRY001": "mt_unknown", "MJ-43": "mt_unknown,damage_unknown",
    "MJ-44": "mt_unknown,damage_unknown", "SHD001": "mt_unknown",
    "SMV001": "mt_unknown", "SMV002": "mt_unknown",
}


# Reviewed Masłomęcz collective Grave 20 (triple female burial PL040/PL041/PL042 with distinct mtDNA U4a2/H11a/H6a1a).
SARMATIAN_WIELBARK_SHARED_LOTS = frozenset({
    ("masłomęcz", "masłomęcz stan. 15 gr. 20"),
})
# Reviewed Trelleborg pit/well 121 shared by two unrelated males with distinct Y haplogroups (R-L151 vs G-CTS4803; 0.1518 mismatch over 508k SNPs).
VIKING_SCANDINAVIA_SHARED_LOTS = frozenset({
    ("trelleborg (zealand)", "grube/brønd 121"),
})
# Audited collective graves / tomb lots shared by distinct, non-duplicate individuals in Study 64 panels:
# Klde Grave No83 (III) (KLD011_ss M X2i vs KLD016_ss F U5a1a2a),
# Taribana Kurgan 1 (TRB009_ss F HV2a, TRB010_ss M H13a1a2, TRB011_ss M W3b, TRB013_ss F R0a1a),
# Tsaishi Pit Grave No2 (TSH006_ss F T2i 1292-1395 calCE vs TSH007_ss F U5a1f 900-700 BCE),
# Wadian M21 (M21.TW M O-M1706 vs M21_Wd.TW M C-M407, unrelated autosomal p0 = 0.15381).
GLOBAL_EXPANSION_SHARED_LOTS = frozenset({
    ("klde (akhaltsikhe municipality)", "2748;grave no83 (iii)"),
    ("taribana (dedoplistkaro municipality, kakheti)", "mmvas8;kurgan 1"),
    ("tsaishi (tsatskhvi, zugdidi municipality, samegrelo)", "mmvas11;pit grave no2"),
    ("wadian (henan, yuzhou)", "2021wd6t0824m21"),
})
# Audited Çatalhöyük excavation unit 11739 shared by opposite-sex non-duplicate burials in anatolia_levant_early_neolithic:
# cch477.SG (M, Y=J-PF5119, YüncüSomelScience2025) vs. cth739.SG (F, mt=K1b1, YakaSomelCurrBiol2021).
STUDY71_SHARED_LOTS = frozenset({
    ("çatalhöyük (konya, çumra)", "11739"),
})


def active_regions(mapping):
    if any(n in mapping for n in STUDY71_WEST_EURASIAN_ROOTS) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in STUDY71_WEST_EURASIAN_ROOTS):
        return ALL_REGIONS
    if any(n in mapping for n in STUDY66_TRACK_B) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in STUDY66_TRACK_B):
        return STUDY66_TRACK_B_REGIONS
    if any(n in mapping for n in GLOBAL_EXPANSION) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in GLOBAL_EXPANSION):
        return GLOBAL_EXPANSION_REGIONS
    if any(n in mapping for n in EUROPE_STEPPE_PREHISTORIC) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in EUROPE_STEPPE_PREHISTORIC):
        return EUROPE_STEPPE_PREHISTORIC_REGIONS
    if any(n in mapping for n in VIKING_SCANDINAVIA) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in VIKING_SCANDINAVIA):
        return VIKING_SCANDINAVIA_REGIONS
    if any(n in mapping for n in SLAVIC_PERIOD) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in SLAVIC_PERIOD):
        return SLAVIC_PERIOD_REGIONS
    if any(n in mapping for n in SWAHILI_COAST) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in SWAHILI_COAST):
        return SWAHILI_COAST_REGIONS
    if any(n in mapping for n in KAZAKH_ELITE_NOMADS) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in KAZAKH_ELITE_NOMADS):
        return KAZAKH_ELITE_NOMADS_REGIONS
    if any(n in mapping for n in SARMATIAN_WIELBARK) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in SARMATIAN_WIELBARK):
        return SARMATIAN_WIELBARK_REGIONS
    if any(n in mapping for n in AMERICAS) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in AMERICAS):
        return AMERICAS_REGIONS
    if any(n in mapping for n in OCEANIA_ISEA) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in OCEANIA_ISEA):
        return OCEANIA_ISEA_REGIONS
    if any(n in mapping for n in STEPPE_ALTAI) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in STEPPE_ALTAI):
        return STEPPE_ALTAI_REGIONS
    if any(n in mapping for n in NUBIA_KULUBNARTI) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in NUBIA_KULUBNARTI):
        return NUBIA_KULUBNARTI_REGIONS
    if any(n in mapping for n in MAGHREB_CANARIES) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in MAGHREB_CANARIES):
        return MAGHREB_CANARIES_REGIONS
    if any(n in mapping for n in MEDIEVAL_NW) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in MEDIEVAL_NW):
        return MEDIEVAL_NW_REGIONS
    if any(n in mapping for n in MEDIEVAL_MED) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in MEDIEVAL_MED):
        return MEDIEVAL_MED_REGIONS
    if any(n in mapping for n in IRON_AGE_NW) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in IRON_AGE_NW):
        return IRON_AGE_NW_REGIONS
    if any(n in mapping for n in AEGEAN_BA) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in AEGEAN_BA):
        return AEGEAN_BA_REGIONS
    if any(n in mapping for n in CARPATHIAN) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in CARPATHIAN):
        return CARPATHIAN_REGIONS
    if any(n in mapping for n in PUNIC_GREEK) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in PUNIC_GREEK):
        return PUNIC_GREEK_REGIONS
    if any(n in mapping for n in ANATOLIA) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in ANATOLIA):
        return ANATOLIA_REGIONS
    if any(n in mapping for n in BALKANS) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in BALKANS):
        return BALKANS_REGIONS
    if any(n in mapping for n in ITALY) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in ITALY):
        return ITALY_REGIONS
    if any(n in mapping for n in IBERIA) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in IBERIA):
        return IBERIA_REGIONS
    if any(n in mapping for n in STEPPE) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in STEPPE):
        return STEPPE_REGIONS
    if any(n in mapping for n in SILK_ROAD) or any(f"context/{n}/pedigrees.jsonl" in mapping for n in SILK_ROAD):
        return SILK_ROAD_REGIONS
    return REGIONS


def primary(name, r):
    if name == "mediterranean":
        return r["region"] == "Bronze" or r["panel"] == "1"
    if name == "lake_sevan" and "group" in r:
        return r["group"] in ("sevan", "outside")
    if name in CARPATHIAN:
        return r["group"] in ("focal", "steppe_bridge") and r["genetic_id"] not in CARPATHIAN_JEWISH_ARMS
    if name == "dulan" or name in STEPPE or name in IBERIA or name in ITALY or name in BALKANS or name in ANATOLIA or name in PUNIC_GREEK or name in AEGEAN_BA or name in IRON_AGE_NW or name in MEDIEVAL_MED or name in MEDIEVAL_NW or name in MAGHREB_CANARIES or name in NUBIA_KULUBNARTI or name in STEPPE_ALTAI or name in OCEANIA_ISEA or name in AMERICAS or name in SARMATIAN_WIELBARK or name in KAZAKH_ELITE_NOMADS or name in SWAHILI_COAST or name in SLAVIC_PERIOD or name in VIKING_SCANDINAVIA or name in EUROPE_STEPPE_PREHISTORIC or name in GLOBAL_EXPANSION or name in STUDY66_TRACK_B or name in STUDY71_WEST_EURASIAN_ROOTS:
        return r["group"] == "focal"
    if name == "xinjiang":
        return True
    return name != "middle_east" or r["group"] == "core"


def silk_road_flags(r):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    return ", ".join(items) or "none"


def steppe_flags(name, r, held_people):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    if name == "iron_age_kazakhstan" and r["master_id"] in STEPPE_MT_UNKNOWN:
        items.append("mt_unknown")
    return ", ".join(items) or "none"


def iberia_flags(r, held_people):
    if r["master_id"] in IBERIA_JEWISH_REVIEW:
        return IBERIA_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning" if r["source_dataset"] == "AADR_v66p1" else r["warnings"])
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def italy_flags(r, held_people):
    if r["master_id"] in ITALY_JEWISH_REVIEW:
        return ITALY_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def balkans_flags(r, held_people):
    if r["master_id"] in BALKANS_JEWISH_REVIEW:
        return BALKANS_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def anatolia_flags(r, held_people):
    if r["master_id"] in ANATOLIA_JEWISH_REVIEW:
        return ANATOLIA_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def punic_greek_flags(r, held_people):
    if r["master_id"] in PUNIC_GREEK_JEWISH_REVIEW:
        return PUNIC_GREEK_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def carpathian_flags(r, held_people):
    if r["master_id"] in CARPATHIAN_JEWISH_REVIEW:
        return CARPATHIAN_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def aegean_ba_flags(r, held_people):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def iron_age_nw_flags(r, held_people):
    if r["master_id"] in IRON_AGE_NW_JEWISH_REVIEW:
        return IRON_AGE_NW_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def medieval_med_flags(r, held_people):
    if r["master_id"] in MEDIEVAL_MED_JEWISH_REVIEW:
        return MEDIEVAL_MED_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def medieval_nw_flags(r, held_people):
    if r["master_id"] in MEDIEVAL_NW_JEWISH_REVIEW:
        return MEDIEVAL_NW_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def maghreb_canaries_flags(r, held_people):
    if r["master_id"] in MAGHREB_CANARIES_JEWISH_REVIEW:
        return MAGHREB_CANARIES_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def nubia_kulubnarti_flags(r, held_people):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def steppe_altai_flags(r, held_people):
    if r["master_id"] in STEPPE_ALTAI_JEWISH_REVIEW:
        return STEPPE_ALTAI_JEWISH_REVIEW[r["master_id"]]
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def oceania_isea_flags(r, held_people):
    items = [] if r["assessment"] in ("Pass", "S1A included") else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def americas_flags(r, held_people):
    items = [] if r["assessment"] in ("Pass", "S1 yes") else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def poseidon_study51_flags(r, held_people):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def swahili_coast_flags(r, held_people):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def slavic_period_flags(r, held_people):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def viking_scandinavia_flags(r, held_people):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", "..", "n/a"):
        items.append("archive warning")
    if r["master_id"] in held_people:
        items.append("identity hold on pairwise check")
    return ", ".join(items) or "none"


def europe_steppe_prehistoric_flags(name, r):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", "..", "n/a"):
        items.append("archive warning")
    if name == "central_europe_steppe_ba" and "mt_discordant_across_replicates" in r["qc_flags"]:
        items.append("cross-site nuclear duplicate AITI_62B (mt/Y/C14 discordant)")
    elif name == "central_europe_neolithic_ca" and "aadr_uncal_bp_mean_repaired" in r["qc_flags"]:
        items.append("AADR uncalibrated BP mean repaired to calBCE midpoint")
    elif name == "pontic_volga_steppe_ba" and r["dup_cluster"]:
        items.append(f"collapsed within-cohort duplicate cluster {r['dup_cluster']}")
    return ", ".join(items) or "none"


def global_expansion_flags(r):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", "..", "n/a"):
        items.append("archive warning")
    if r["dup_cluster"]:
        items.append(f"collapsed within-cohort duplicate cluster {r['dup_cluster']}")
    if "mt_discordant" in r["qc_flags"]:
        items.append("mt-discordant duplicate cluster")
    return ", ".join(items) or "none"


def _is_damage_restricted(gid):
    return "_d." in gid or gid.endswith("_d") or "_d_" in gid


def study71_flags(r):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if _is_damage_restricted(r["genetic_id"]):
        items.append("damage-restricted fallback (tv-gated)")
    if r["warnings"] not in ("", "..", "n/a"):
        items.append("archive warning")
    if r["dup_cluster"]:
        items.append(f"collapsed within-cohort duplicate cluster {r['dup_cluster']}")
    if "mt_discordant" in r["qc_flags"]:
        items.append("mt-discordant duplicate cluster")
    return ", ".join(items) or "none"


def _global_expansion_links(name, files, roster, table, *, study71=False):
    """Reconstruct strict within-site Study 64 / 66B / 71 surface links (Tier 1 main + Tier 2 tv_only rescue)."""
    base = f"context/{name}/"
    focal_ids = set(roster)
    ml = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[base + "main_leads.tsv"])
          if r["a"] in focal_ids and r["b"] in focal_ids}
    mw = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[base + "main_windows.tsv"])
          if r["a"] in focal_ids and r["b"] in focal_ids}
    tl = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[base + "tv_only_leads.tsv"])
          if r["a"] in focal_ids and r["b"] in focal_ids}
    tw = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[base + "tv_only_windows.tsv"])
          if r["a"] in focal_ids and r["b"] in focal_ids}
    comp_main, comp_tv, med_main, med_tv = set(), set(), {}, {}
    for r in table(files[base + "within_site_baselines.tsv"]):
        sk = (r["country"], r["site"])
        if int(r["main_compressed_lt_099"]):
            comp_main.add(sk)
        if int(r["tv_compressed_lt_099"]):
            comp_tv.add(sk)
        if r["main_median_ratio_all"] not in ("", "NA"):
            med_main[sk] = float(r["main_median_ratio_all"])
        if r["tv_only_median_ratio"] not in ("", "NA"):
            med_tv[sk] = float(r["tv_only_median_ratio"])

    def votes_ok(r):
        vf, vr = r["priority_votes_fwd"], r["priority_votes_rev"]
        return (vf not in ("NA", "", "-") and vf == vr
                and r["priority_window_fwd"] == r["priority_window_rev"]
                and int(vf) >= 11)

    def tv_ok_12cm(pk):
        rt, wt = tl.get(pk), tw.get(pk)
        return (rt is not None and wt is not None and votes_ok(rt)
                and wt["both_alleles_excess"] == "1"
                and Decimal(wt["tv_observed"]) < Decimal(wt["tv_expected"]))

    cs_trig = {u for pk, r in ml.items() if r["geo"] == "cross_site" and r["trigger"] == "1" for u in pk}

    def is_deep_paleo(pk):
        return int(roster[pk[0]]["mean_ce"]) < -10050 or int(roster[pk[1]]["mean_ce"]) < -10050

    def pocket_trips(pk, rv, rtv):
        pa, pb = roster[pk[0]], roster[pk[1]]
        if not (int(pa["mean_ce"]) < -6000 or int(pb["mean_ce"]) < -6000 or pk[0] in cs_trig or pk[1] in cs_trig):
            return False
        return not (rv <= 0.85 and rtv <= 0.85)

    expect, linked = {}, set()
    for pk, r in sorted(ml.items()):
        w = mw.get(pk)
        if not (w and r["geo"] == "within_site" and r["trigger"] == "1" and r["joint"] == "1"
                and votes_ok(r) and int(r["date_gap_yr"]) <= 100 and w["both_alleles_excess"] == "1"
                and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
            continue
        pa = roster[pk[0]]
        sk = (pa["country"], pa["site"])
        both_near = (sk in comp_main and sk in comp_tv
                     and (float(r["ratio"]) > med_main.get(sk, 1.0) - 0.05
                          or float(r["ratio_tv"]) > med_tv.get(sk, 1.0) - 0.05))
        if study71 and is_deep_paleo(pk):
            continue
        if study71 and (_is_damage_restricted(pk[0]) or _is_damage_restricted(pk[1])) and not tv_ok_12cm(pk):
            continue
        if pocket_trips(pk, float(r["ratio"]), float(r["ratio_tv"])) or both_near:
            continue
        if sk in comp_main and not tv_ok_12cm(pk):
            continue
        require(roster[pk[0]]["site"] == roster[pk[1]]["site"], f"{name} surface link crosses site")
        c, x, y = w["window"].split(":")
        require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} window changed")
        expect[f"main_windows.tsv/{w['a']}/{w['b']}"] = (pk[0], pk[1], [int(c), int(w["start_bp"]), int(w["end_bp"]), x, y])
        linked.add(pk)
    for pk, rt in sorted(tl.items()):
        if pk in linked:
            continue
        rm, wt = ml.get(pk), tw.get(pk)
        pa = roster[pk[0]]
        sk = (pa["country"], pa["site"])
        main_q = (rm is None) or (rm["trigger"] == "1") or (rm["original"] == "quarantine")
        if not (wt and rt["geo"] == "within_site" and main_q and rt["trigger"] == "1"
                and rt["joint"] == "1" and rt["reproducible"] == "1" and votes_ok(rt)
                and int(rt["date_gap_yr"]) <= 100 and sk not in comp_tv
                and wt["both_alleles_excess"] == "1"
                and Decimal(wt["tv_observed"]) < Decimal(wt["tv_expected"])):
            continue
        if study71 and is_deep_paleo(pk):
            continue
        if pocket_trips(pk, float(rt["ratio"]), float(rt["ratio_tv"])):
            continue
        require(roster[pk[0]]["site"] == roster[pk[1]]["site"], f"{name} surface tv_only link crosses site")
        c, x, y = wt["window"].split(":")
        require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
        expect[f"tv_only_windows.tsv/{wt['a']}/{wt['b']}"] = (pk[0], pk[1], [int(c), int(wt["start_bp"]), int(wt["end_bp"]), x, y])
        linked.add(pk)
    return expect, linked, ml, tl


def flags(r):
    items = [] if r["assessment"] == "Pass" else [r["assessment"]]
    if r["warnings"] not in ("", ".."):
        items.append("archive warning")
    if r["master_id"] in TWINS:
        items.append("reported twin, mutual comparison held")
    if r["master_id"] == "BOE001":
        items.append("BOE002 excluded for identity review")
    return ", ".join(items) or "none"


def regional_rosters(files, main, approved, table):
    regions = active_regions(main)
    require(set(main) == {"jewish", "pacific", *regions}, "Review primary panel inventory")
    rosters, masters, specimens, shared = {}, {}, {}, defaultdict(dict)
    for name, (_, _, panel) in main.items():
        col = {"jewish":"id", "pacific":"person"}.get(name, "genetic_id")
        rows = [r for r in table(files[f"context/{name}/people.tsv"]) if primary(name, r)]
        roster = {r[col]:r for r in rows}
        require(len(rows) == len(roster) and roster.keys() == panel.people.keys(), name+" roster")
        rosters[name] = roster
        for who, r in roster.items():
            p = panel.people[who]
            key, code = r["master_id"], r["skeletal_code"]
            require(key not in {"", "..", "NA"} and masters.setdefault(key, who)==who,
                    "Repeated master ID "+key)
            site = r.get("locality", r.get("site"))
            if code not in ("", "..", "NA"):
                specimen = (site.casefold(), code.casefold())
                if not ((name in IRON_AGE_NW and specimen in IRON_AGE_NW_SHARED_LOTS)
                        or (name in MEDIEVAL_NW and specimen in MEDIEVAL_NW_SHARED_LOTS)
                        or (name in SARMATIAN_WIELBARK and specimen in SARMATIAN_WIELBARK_SHARED_LOTS)
                        or (name in VIKING_SCANDINAVIA and specimen in VIKING_SCANDINAVIA_SHARED_LOTS)
                        or (name in GLOBAL_EXPANSION and specimen in GLOBAL_EXPANSION_SHARED_LOTS)
                        or (name in STUDY71_WEST_EURASIAN_ROOTS and specimen in STUDY71_SHARED_LOTS)):
                    require(specimens.setdefault(specimen, who) == who, "Repeated specimen " + who)
            shared[who][name] = r
            if name not in regions:
                continue
            require((code not in ("", "..", "NA")
                     or (name in IBERIA and r["publication"] == "Rodríguez-VarelaGötherströmSciAdv2024")
                     or (name in IRON_AGE_NW and key == "CGG_2_106734")
                     or (name in MEDIEVAL_NW and key in ("KOS032", "KOS034", "KOS035A"))
                     or (name == "south_caucasus" and key in ("Zana", "TSV018_unresolved_origin")))
                    and p["master_id"] == key, "Regional identity " + who)
            require(p["site"]==site and p["date"]==r["date"] and p["mean_ce"]==r["mean_ce"],
                    "Regional site or date "+who)
            require(p["assay"]==(who if name=="lake_sevan" else r["assay"]), "Regional assay "+who)
            if name == "middle_east":
                require(p["archive_assessment"]==r["assessment"] and p["review"]==flags(r),
                        "Middle East review "+who)
                root = True
            elif name in SILK_ROAD:
                require(p["archive_assessment"]==r["assessment"] and p["review"]==silk_road_flags(r),
                        f"{name} review {who}")
                root = True
            elif name in STEPPE:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==steppe_flags(name, r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in IBERIA:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==iberia_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in ITALY:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==italy_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in BALKANS:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==balkans_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in ANATOLIA:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==anatolia_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in PUNIC_GREEK:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==punic_greek_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in CARPATHIAN:
                roster_mids = {rr["master_id"] for rr in roster.values()}
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["a"] in roster_mids and hr["b"] in roster_mids
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==carpathian_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in AEGEAN_BA:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==aegean_ba_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in IRON_AGE_NW:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==iron_age_nw_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in MEDIEVAL_MED:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==medieval_med_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in MEDIEVAL_NW:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==medieval_nw_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in MAGHREB_CANARIES:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==maghreb_canaries_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in NUBIA_KULUBNARTI:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==nubia_kulubnarti_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in STEPPE_ALTAI:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==steppe_altai_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in OCEANIA_ISEA:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==oceania_isea_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in AMERICAS:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==americas_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in SARMATIAN_WIELBARK or name in KAZAKH_ELITE_NOMADS:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==poseidon_study51_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in SWAHILI_COAST:
                held_people = {
                    u for hr in table(files[f"context/{name}/identity.tsv"])
                    if hr["status"] == "hold" and hr["group_a"] == "focal" and hr["group_b"] == "focal"
                    for u in (hr["a"], hr["b"])
                }
                require(p["archive_assessment"]==r["assessment"] and p["review"]==swahili_coast_flags(r, held_people),
                        f"{name} review {who}")
                root = True
            elif name in SLAVIC_PERIOD:
                require(p["archive_assessment"]==r["assessment"] and p["review"]==slavic_period_flags(r, set()),
                        f"{name} review {who}")
                root = True
            elif name in VIKING_SCANDINAVIA:
                require(p["archive_assessment"]==r["assessment"] and p["review"]==viking_scandinavia_flags(r, set()),
                        f"{name} review {who}")
                root = True
            elif name in EUROPE_STEPPE_PREHISTORIC:
                require(p["archive_assessment"]==r["assessment"] and p["review"]==europe_steppe_prehistoric_flags(name, r),
                        f"{name} review {who}")
                root = True
            elif name in GLOBAL_EXPANSION or name in STUDY66_TRACK_B:
                require(p["archive_assessment"]==r["assessment"] and p["review"]==global_expansion_flags(r),
                        f"{name} review {who}")
                root = True
            elif name in STUDY71_WEST_EURASIAN_ROOTS:
                require(p["archive_assessment"]==r["assessment"] and p["review"]==study71_flags(r),
                        f"{name} review {who}")
                root = True
            elif name == "lake_sevan":
                root = key in SEVAN_ROOTS or r.get("group") == "outside"
            else:
                root = r["root"]=="1"
            require(p["root"]==root and not p["reserved"], "Regional starting role "+who)
    for who, group in shared.items():
        if len(group)<2:
            continue
        require(who in approved and sorted(group)==approved[who]["networks"].split(","),
                "Unreviewed shared identifier "+who)
        require("jewish" in group and len(group)==2 and "pacific" not in group,
                "Review cross-panel family evidence "+who)
        for field in ("master_id", "skeletal_code"):
            require({r[field] for r in group.values()}=={approved[who][field]}, "Review "+field+" "+who)
        require(len({{"U": "?"}.get(r["sex"], r["sex"]) for r in group.values()})==1,"Review sex "+who)
    require(set(approved)=={k for k,v in shared.items() if len(v)>1}, "Stale identity approval")
    return rosters


def check_family(name, files, bound, roster, table):
    """Verify recorded pairs and parental directions against their source tables."""
    ids = {r["master_id"]:who for who,r in roster.items()}
    if name == "mediterranean":
        rows = table(files["context/mediterranean/controls.tsv"])
        expected = {(r["a"],r["b"]):"unknown" for r in rows}
        expected["QED-2","QED-7"] = "unknown"
    elif name == "dulan":
        expected = {}
        for r in table(files["context/dulan/main_pairs.tsv"]):
            if (r["pair_role"] == "focal" and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes"] != "NA" and int(r["priority_votes"]) >= 11):
                expected[tuple(sorted((r["a"], r["b"])))] = "screen_segment"
    elif name == "xinjiang":
        expected = {tuple(sorted((r["a"], r["b"]))): "unknown"
                    for r in table(files["context/xinjiang/relationships.tsv"])}
        wins = {tuple(sorted((r["a"], r["b"]))): r for r in table(files["context/xinjiang/main_windows.tsv"])}
        for r in table(files["context/xinjiang/main_leads.tsv"]):
            key = tuple(sorted((r["a"], r["b"])))
            w = wins.get(key)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and int(r["priority_votes_fwd"]) >= 11
                    and r["date_gap_yr"] == "0" and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(key, "screen_segment")
    elif name in CARPATHIAN or name in IRON_AGE_NW:
        held = {tuple(sorted((r["a"], r["b"]))) for r in table(files[f"context/{name}/identity.tsv"])
                if r["status"] == "hold" and r["a"] in ids and r["b"] in ids}
        expected = {tuple(sorted((r["a"], r["b"]))): "unknown"
                    for r in table(files[f"context/{name}/relationships.tsv"])
                    if r["a"] in ids and r["b"] in ids}
        wins = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/main_windows.tsv"])
                if r.get("pair_role", "focal") == "focal"}
        for r in table(files[f"context/{name}/main_leads.tsv"]):
            if r.get("pair_role") is not None and r["pair_role"] != "focal":
                continue
            if name in IRON_AGE_NW and (r["group_a"] != "focal" or r["group_b"] != "focal"):
                continue
            key = tuple(sorted((r["a"], r["b"])))
            if key in held:
                continue
            w = wins.get(key)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and int(r["priority_votes_fwd"]) >= 11
                    and r["date_gap_yr"] == "0" and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(key, "screen_segment")
        for key in held:
            expected[key] = "hold"
        for sr in table(files[f"context/{name}/stage3_validation_summary.tsv"]):
            if Decimal(sr["ancibd_sum_ge12_cm"]) >= 20:
                a, b = [x.strip() for x in sr["pair"].split(" x ")]
                if a in ids and b in ids:
                    expected.setdefault(tuple(sorted((a, b))), "lead")
    elif name in MEDIEVAL_MED or name in MEDIEVAL_NW or name in MAGHREB_CANARIES or name in NUBIA_KULUBNARTI or name in STEPPE_ALTAI or name in OCEANIA_ISEA or name in AMERICAS or name in SARMATIAN_WIELBARK or name in KAZAKH_ELITE_NOMADS or name in SWAHILI_COAST:
        held = {tuple(sorted((r["a"], r["b"]))) for r in table(files[f"context/{name}/identity.tsv"])
                if r["status"] == "hold" and r["group_a"] == "focal" and r["group_b"] == "focal"}
        expected = {tuple(sorted((r["a"], r["b"]))): "unknown"
                    for r in table(files[f"context/{name}/relationships.tsv"])
                    if r["group_a"] == "focal" and r["group_b"] == "focal"}
        wins = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/main_windows.tsv"])
                if r.get("pair_role", "focal") == "focal"}
        for r in table(files[f"context/{name}/main_leads.tsv"]):
            if r.get("pair_role") is not None and r["pair_role"] != "focal":
                continue
            if r.get("group_a", "focal") != "focal" or r.get("group_b", "focal") != "focal":
                continue
            if name in AMERICAS and r["regional_result"] != "stable":
                continue
            key = tuple(sorted((r["a"], r["b"])))
            if key in held:
                continue
            w = wins.get(key)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and int(r["priority_votes_fwd"]) >= 11
                    and int(r["date_gap_yr"]) <= 100 and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(key, "screen_segment")
        for key in held:
            expected[key] = "hold"
        if name in MAGHREB_CANARIES or name in NUBIA_KULUBNARTI:
            # Stage 3 diploid ancIBD leads for Holocene insular/cemetery panels (Pleistocene Taforalt excluded due to small-band endogamy).
            gid_to_mid = {who: rr["master_id"] for who, rr in roster.items()}
            for sr in table(files[f"context/{name}/stage3_pair_summary.tsv"]):
                if (sr["pair_label"].startswith(("focal_lead:canaries", "focal_lead:kulubnarti"))
                        and Decimal(sr["sum_ge12_cm"]) >= 20
                        and sr["id1"] in gid_to_mid and sr["id2"] in gid_to_mid):
                    expected.setdefault(tuple(sorted((gid_to_mid[sr["id1"]], gid_to_mid[sr["id2"]]))), "lead")
        if name in SARMATIAN_WIELBARK or name in KAZAKH_ELITE_NOMADS:
            gid_to_mid = {who: rr["master_id"] for who, rr in roster.items()}
            for sr in table(files[f"context/{name}/regional_stage2_audit.tsv"]):
                if (sr["screen"] == name and sr["a"] in gid_to_mid and sr["b"] in gid_to_mid
                        and sr["loco_tv"] not in ("", "NA") and int(sr["loco_tv"]) >= 20
                        and Decimal(sr["gk_all_llr"]) >= 20 and Decimal(sr["gk_tv_llr"]) >= 7):
                    expected.setdefault(tuple(sorted((gid_to_mid[sr["a"]], gid_to_mid[sr["b"]]))), "lead")
            for sr in table(files[f"context/{name}/stage3_pair_summary.tsv"]):
                if (Decimal(sr["sum_ge12_cm"]) >= 20
                        and sr["id1"] in gid_to_mid and sr["id2"] in gid_to_mid):
                    expected.setdefault(tuple(sorted((gid_to_mid[sr["id1"]], gid_to_mid[sr["id2"]]))), "lead")
    elif name in SLAVIC_PERIOD:
        expected = {}
        wins = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/main_windows.tsv"])}
        main_tr = set()
        for r in table(files[f"context/{name}/main_leads.tsv"]):
            key = tuple(sorted((r["a"], r["b"])))
            if r["trigger"] == "1":
                main_tr.add(key)
            w = wins.get(key)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                    and r["priority_window_fwd"] == r["priority_window_rev"]
                    and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100
                    and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(key, "screen_segment")
        tv_wins = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/tv_only_windows.tsv"])}
        for r in table(files[f"context/{name}/tv_only_leads.tsv"]):
            key = tuple(sorted((r["a"], r["b"])))
            if key in expected or key in main_tr:
                continue
            w = tv_wins.get(key)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                    and r["priority_window_fwd"] == r["priority_window_rev"]
                    and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100
                    and w["both_alleles_excess"] == "1"
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(key, "screen_segment")
        for sr in table(files[f"context/{name}/cross_panel_and_stage2.tsv"]):
            if sr["verdict"] == "validated_cross_site_kin" and sr["a"] in ids and sr["b"] in ids:
                expected.setdefault(tuple(sorted((sr["a"], sr["b"]))), "lead")
    elif name in VIKING_SCANDINAVIA:
        gid_to_mid = {who: rr["master_id"] for who, rr in roster.items()}
        expected = {}
        wins = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/main_windows.tsv"])
                if r["a"] in gid_to_mid and r["b"] in gid_to_mid}
        for r in table(files[f"context/{name}/main_leads.tsv"]):
            if r["a"] not in gid_to_mid or r["b"] not in gid_to_mid:
                continue
            gkey = tuple(sorted((r["a"], r["b"])))
            w = wins.get(gkey)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                    and r["priority_window_fwd"] == r["priority_window_rev"]
                    and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100
                    and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(tuple(sorted((gid_to_mid[gkey[0]], gid_to_mid[gkey[1]]))), "screen_segment")
        for sr in table(files[f"context/{name}/stage2_audit.tsv"]):
            if sr["scope"] != "within_cohort" or sr["a"] not in gid_to_mid or sr["b"] not in gid_to_mid:
                continue
            mkey = tuple(sorted((gid_to_mid[sr["a"]], gid_to_mid[sr["b"]])))
            if sr["verdict"] in ("validated_within_cohort_cross_site_link", "validated_within_cohort_4way_link"):
                expected.setdefault(mkey, "screen_segment")
            elif sr["verdict"] == "validated_within_cohort_recorded_low_ov":
                expected.setdefault(mkey, "unknown")
            elif sr["verdict"] == "validated_within_cohort_lead":
                expected.setdefault(mkey, "lead")
    elif name in EUROPE_STEPPE_PREHISTORIC:
        gid_to_mid = {who: rr["master_id"] for who, rr in roster.items()}
        focal_ids = set(gid_to_mid)
        rep_map = {r["genetic_id"]: r["primary_rep"] for r in table(files[f"context/{name}/people.tsv"])}
        ml = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/main_leads.tsv"])
              if r["a"] in focal_ids and r["b"] in focal_ids}
        mw = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/main_windows.tsv"])
              if r["a"] in focal_ids and r["b"] in focal_ids}
        tl = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/tv_only_leads.tsv"])
              if r["a"] in focal_ids and r["b"] in focal_ids}
        tw = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/tv_only_windows.tsv"])
              if r["a"] in focal_ids and r["b"] in focal_ids}
        s2_within = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/stage2_audit.tsv"])
                     if r["scope"] == "within_cohort" and r["a"] in focal_ids and r["b"] in focal_ids}
        expected = {}
        linked_g = set()
        for gkey, r in ml.items():
            w = mw.get(gkey)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] not in ("NA", "", "-")
                    and r["priority_votes_fwd"] == r["priority_votes_rev"]
                    and r["priority_window_fwd"] == r["priority_window_rev"]
                    and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100
                    and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                linked_g.add(gkey)
        for gkey, r in tl.items():
            if gkey in linked_g or gkey in ml:
                continue
            if name == "central_europe_steppe_ba" and (r["site_a"] != "Leubingen-1" or r["site_b"] != "Leubingen-1"):
                continue
            w = tw.get(gkey)
            if (w and r["reproducible"] == "1" and w["both_alleles_excess"] == "1"
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])
                    and int(r["date_gap_yr"]) <= 100):
                linked_g.add(gkey)
        for gkey, rt in tl.items():
            if gkey in linked_g or gkey not in ml:
                continue
            rm = ml[gkey]
            wt = tw.get(gkey)
            if (wt and rm["trigger"] == "1" and rm["reproducible"] == "1"
                    and rt["reproducible"] == "1" and wt["both_alleles_excess"] == "1"
                    and Decimal(wt["tv_observed"]) < Decimal(wt["tv_expected"])
                    and int(rt["date_gap_yr"]) <= 100):
                linked_g.add(gkey)
        for gkey, sr in s2_within.items():
            if sr["verdict"] in ("validated_within_site_link", "validated_cross_site_link"):
                linked_g.add(gkey)
        for gkey in linked_g:
            expected[tuple(sorted((gid_to_mid[gkey[0]], gid_to_mid[gkey[1]])))] = "screen_segment"
        fam_pairs = set()
        for r in table(files[f"context/{name}/aadr_family_edges.tsv"]):
            ra, rb = rep_map.get(r["a"], r["a"]), rep_map.get(r["b"], r["b"])
            if ra != rb and ra in focal_ids and rb in focal_ids:
                fam_pairs.add(tuple(sorted((ra, rb))))
        for gkey in fam_pairs:
            mkey = tuple(sorted((gid_to_mid[gkey[0]], gid_to_mid[gkey[1]])))
            if mkey in expected:
                continue
            rm, rt, sr = ml.get(gkey), tl.get(gkey), s2_within.get(gkey)
            if name == "central_europe_steppe_ba":
                is_rec = ((rm is not None and rm["trigger"] == "1")
                          or (rt is not None and rt["trigger"] == "1")
                          or (sr is not None and sr["verdict"] == "validated_cross_site_recorded_arm"))
            else:
                is_rec = ((rm is not None and (rm["trigger"] == "1" or rm["reproducible"] == "1"))
                          or (rt is not None and (rt["trigger"] == "1" or rt["reproducible"] == "1"))
                          or (sr is not None and sr["verdict"] == "validated_aadr_recorded_arm"))
            if is_rec:
                expected[mkey] = "unknown"
        for gkey, sr in s2_within.items():
            mkey = tuple(sorted((gid_to_mid[gkey[0]], gid_to_mid[gkey[1]])))
            if mkey in expected:
                continue
            if sr["verdict"] == "validated_cross_site_recorded_arm":
                expected[mkey] = "unknown"
            elif sr["verdict"] in ("validated_within_site_lead_arm", "validated_cross_site_lead_arm"):
                expected[mkey] = "lead"
    elif name in GLOBAL_EXPANSION or name in STUDY66_TRACK_B or name in STUDY71_WEST_EURASIAN_ROOTS:
        gid_to_mid = {who: rr["master_id"] for who, rr in roster.items()}
        focal_ids = set(gid_to_mid)
        rep_map = {r["genetic_id"]: r["primary_rep"] for r in table(files[f"context/{name}/people.tsv"])}
        _, linked_g, ml, tl = _global_expansion_links(
            name, files, roster, table, study71=(name in STUDY71_WEST_EURASIAN_ROOTS)
        )
        expected = {
            tuple(sorted((gid_to_mid[gkey[0]], gid_to_mid[gkey[1]]))): "screen_segment"
            for gkey in linked_g
        }
        fam_pairs = set()
        for r in table(files[f"context/{name}/aadr_family_edges.tsv"]):
            ra, rb = rep_map.get(r["a"], r["a"]), rep_map.get(r["b"], r["b"])
            if ra != rb and ra in focal_ids and rb in focal_ids:
                fam_pairs.add(tuple(sorted((ra, rb))))
        for gkey in fam_pairs:
            mkey = tuple(sorted((gid_to_mid[gkey[0]], gid_to_mid[gkey[1]])))
            if mkey in expected:
                continue
            rm, rt = ml.get(gkey), tl.get(gkey)
            if ((rm is not None and (rm["trigger"] == "1" or rm["reproducible"] == "1"))
                    or (rt is not None and (rt["trigger"] == "1" or rt["reproducible"] == "1"))):
                expected[mkey] = "unknown"
        for dr in table(files[f"context/{name}/distant_leads.tsv"]):
            gkey = tuple(sorted((dr["a"], dr["b"])))
            require(gkey[0] in focal_ids and gkey[1] in focal_ids and gkey not in linked_g,
                    f"{name} invalid distant_leads pair {gkey}")
            mkey = tuple(sorted((gid_to_mid[gkey[0]], gid_to_mid[gkey[1]])))
            expected.setdefault(mkey, "lead")
    elif name in STEPPE or name in IBERIA or name in ITALY or name in BALKANS or name in ANATOLIA or name in PUNIC_GREEK or name in AEGEAN_BA:
        held = {tuple(sorted((r["a"], r["b"]))) for r in table(files[f"context/{name}/identity.tsv"])
                if r["status"] == "hold" and r["group_a"] == "focal" and r["group_b"] == "focal"}
        expected = {tuple(sorted((r["a"], r["b"]))): "unknown"
                    for r in table(files[f"context/{name}/relationships.tsv"])
                    if r["group_a"] == "focal" and r["group_b"] == "focal"}
        wins = {tuple(sorted((r["a"], r["b"]))): r for r in table(files[f"context/{name}/main_windows.tsv"])
                if r["pair_role"] == "focal"}
        for r in table(files[f"context/{name}/main_leads.tsv"]):
            if r["pair_role"] != "focal":
                continue
            key = tuple(sorted((r["a"], r["b"])))
            if key in held:
                continue
            w = wins.get(key)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and int(r["priority_votes_fwd"]) >= 11
                    and r["date_gap_yr"] == "0" and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(key, "screen_segment")
        for key in held:
            expected[key] = "hold"
    else:
        rows = table(files[f"context/{name}/relationships.tsv"])
        expected = {(r["a"],r["b"]):r["parent"] for r in rows if r.get("group","core")=="core"}
        if name == "lake_sevan" and "archive/lake-sevan-original.jsonl" in files:
            expected = {(r["a"],r["b"]): r["parent"] for r in rows
                        if r["group"] in ("sevan","outside")}
            between = {(r["a"],r["b"]) for r in rows if r["group"]=="between"}
            require(between == {("I18467","R11536"),("I18470","R11675")}, "Armenian date holds")
            expected.update({k:"hold" for k in between})
        if name == "middle_east":
            expected[TWINS] = "hold"
    for row in map(decode, bound.decode().splitlines()):
        if row["kind"] != "arm":
            continue
        key = tuple(sorted(roster[row[k]]["master_id"] for k in ("a","b")))
        parent = expected.pop(key, None)
        require(parent is not None and (parent in ids or parent in ("hold","unknown","-","screen_segment","lead")),
                "Unexpected regional relationship")
        kind = ("hold" if parent=="hold" else "screen_segment" if parent=="screen_segment"
                else "lead" if parent=="lead"
                else "parent_child" if parent in ids else "recorded")
        require(row["evidence"]==kind and row["parent"]==ids.get(parent,"unknown"), "Family evidence changed")
    require(not expected, "Incomplete regional relationships")


def check_intervals(files, main, rosters, table):
    """Reconstruct regional links without converting between independent genetic maps."""
    old = [decode(r) for r in files["archive/mediterranean-original.jsonl"].decode().splitlines()]
    med = main["mediterranean"][1]
    if "archive/mediterranean-bronze.jsonl" in files:
        bronze = [decode(r) for r in files["archive/mediterranean-bronze.jsonl"].decode().splitlines()]
        require(med[0]["original"] == Panel(bronze).digest and med[1:len(bronze)] == bronze[1:],
                "Mediterranean Bronze Age baseline")
        med = bronze
    require(med[0]["original"]==Panel(old).digest and old[1:]==med[1:len(old)], "Mediterranean baseline")
    for name in active_regions(main):
        base = "context/"+name+"/"
        def rows(stem):
            return table(files[base+stem+".tsv"])
        ids = {r["master_id"]:who for who,r in rosters[name].items()}
        expect = {}
        if name == "dulan":
            qual = {(r["a"], r["b"]) for r in rows("main_pairs")
                    if r["pair_role"] == "focal" and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes"] != "NA" and int(r["priority_votes"]) >= 11}
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                if r["pair_role"] != "focal" or (a, b) not in qual:
                    continue
                c, x, y = r["window"].split(":")
                require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12
                        and Decimal(r["all_observed"]) < Decimal(r["all_expected"])
                        and Decimal(r["tv_observed"]) < Decimal(r["tv_expected"]), "Dulan window changed")
                expect[f"main_windows.tsv/{a}/{b}"] = (ids[a], ids[b], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
        elif name == "xinjiang":
            qual = {(r["a"], r["b"]) for r in rows("main_leads")
                    if r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and int(r["priority_votes_fwd"]) >= 11
                    and r["date_gap_yr"] == "0"}
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                if (a, b) not in qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or any(Decimal(r[m+"_observed"]) >= Decimal(r[m+"_expected"]) for m in ("all", "tv")):
                    continue
                require(Decimal(y) - Decimal(x) == 12, "Xinjiang window changed")
                expect[f"main_windows.tsv/{a}/{b}"] = (ids[a], ids[b], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
        elif name in STEPPE or name in IBERIA or name in ITALY or name in BALKANS or name in ANATOLIA or name in PUNIC_GREEK or name in CARPATHIAN or name in AEGEAN_BA or name in IRON_AGE_NW or name in MEDIEVAL_MED or name in MEDIEVAL_NW or name in MAGHREB_CANARIES or name in NUBIA_KULUBNARTI or name in STEPPE_ALTAI or name in OCEANIA_ISEA or name in AMERICAS or name in SARMATIAN_WIELBARK or name in KAZAKH_ELITE_NOMADS or name in SWAHILI_COAST:
            held = {tuple(sorted((r["a"], r["b"]))) for r in rows("identity")
                    if r["status"] == "hold" and (
                        (r["a"] in ids and r["b"] in ids) if name in CARPATHIAN
                        else (r["group_a"] == "focal" and r["group_b"] == "focal"))}
            max_gap = 100 if (name in MEDIEVAL_MED or name in MEDIEVAL_NW or name in MAGHREB_CANARIES or name in NUBIA_KULUBNARTI or name in STEPPE_ALTAI or name in OCEANIA_ISEA or name in AMERICAS or name in SARMATIAN_WIELBARK or name in KAZAKH_ELITE_NOMADS or name in SWAHILI_COAST) else 0
            qual = {tuple(sorted((r["a"], r["b"]))) for r in rows("main_leads")
                    if (r.get("pair_role", "focal") == "focal")
                    and (not (name in IRON_AGE_NW or name in MEDIEVAL_NW or name in MAGHREB_CANARIES or name in NUBIA_KULUBNARTI or name in STEPPE_ALTAI or name in OCEANIA_ISEA or name in AMERICAS or name in SARMATIAN_WIELBARK or name in KAZAKH_ELITE_NOMADS or name in SWAHILI_COAST) or (r["group_a"] == "focal" and r["group_b"] == "focal"))
                    and (name not in AMERICAS or r["regional_result"] == "stable")
                    and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and int(r["priority_votes_fwd"]) >= 11
                    and int(r["date_gap_yr"]) <= max_gap} - held
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                if r.get("pair_role", "focal") != "focal" or tuple(sorted((a, b))) not in qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or any(Decimal(r[m+"_observed"]) >= Decimal(r[m+"_expected"]) for m in ("all", "tv")):
                    continue
                require(Decimal(y) - Decimal(x) == 12, f"{name} window changed")
                expect[f"main_windows.tsv/{a}/{b}"] = (ids[a], ids[b], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
        elif name in SLAVIC_PERIOD:
            main_tr = set()
            qual = set()
            for r in rows("main_leads"):
                key = tuple(sorted((r["a"], r["b"])))
                if r["trigger"] == "1":
                    main_tr.add(key)
                if (r["trigger"] == "1" and r["joint"] == "1"
                        and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                        and r["priority_window_fwd"] == r["priority_window_rev"]
                        and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100):
                    qual.add(key)
            main_kept = set()
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                key = tuple(sorted((a, b)))
                if key not in qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or any(Decimal(r[m + "_observed"]) >= Decimal(r[m + "_expected"]) for m in ("all", "tv")):
                    continue
                require(Decimal(y) - Decimal(x) == 12, f"{name} window changed")
                p0, p1 = sorted((ids[a], ids[b]))
                expect[f"main_windows.tsv/{a}/{b}"] = (p0, p1, [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
                main_kept.add(key)
            tv_qual = set()
            for r in rows("tv_only_leads"):
                key = tuple(sorted((r["a"], r["b"])))
                if key in main_kept or key in main_tr:
                    continue
                if (r["trigger"] == "1" and r["joint"] == "1"
                        and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                        and r["priority_window_fwd"] == r["priority_window_rev"]
                        and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100):
                    tv_qual.add(key)
            for r in rows("tv_only_windows"):
                a, b = r["a"], r["b"]
                key = tuple(sorted((a, b)))
                if key not in tv_qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or Decimal(r["tv_observed"]) >= Decimal(r["tv_expected"]):
                    continue
                require(Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
                p0, p1 = sorted((ids[a], ids[b]))
                expect[f"tv_only_windows.tsv/{a}/{b}"] = (p0, p1, [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
        elif name in VIKING_SCANDINAVIA:
            focal_ids = set(rosters[name])
            qual = set()
            for r in rows("main_leads"):
                if r["a"] not in focal_ids or r["b"] not in focal_ids:
                    continue
                if (r["trigger"] == "1" and r["joint"] == "1"
                        and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                        and r["priority_window_fwd"] == r["priority_window_rev"]
                        and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100):
                    qual.add(tuple(sorted((r["a"], r["b"]))))
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                key = tuple(sorted((a, b)))
                if key not in qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or any(Decimal(r[m + "_observed"]) >= Decimal(r[m + "_expected"]) for m in ("all", "tv")):
                    continue
                require(Decimal(y) - Decimal(x) == 12, f"{name} window changed")
                expect[f"main_windows.tsv/{a}/{b}"] = (key[0], key[1], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
            s2_rows = rows("stage2_audit")
            cs_pairs = {tuple(sorted((r["a"], r["b"]))) for r in s2_rows
                        if r["scope"] == "within_cohort" and r["verdict"] == "validated_within_cohort_cross_site_link"}
            for r in rows("tv_only_windows"):
                a, b = r["a"], r["b"]
                key = tuple(sorted((a, b)))
                if key not in cs_pairs:
                    continue
                require(r["both_alleles_excess"] == "1" and Decimal(r["tv_observed"]) < Decimal(r["tv_expected"]),
                        f"{name} tv_only cross-site gate changed")
                c, x, y = r["window"].split(":")
                require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
                expect[f"tv_only_windows.tsv/{a}/{b}"] = (key[0], key[1], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
            w4_pairs = {tuple(sorted((r["a"], r["b"]))) for r in s2_rows
                        if r["scope"] == "within_cohort" and r["verdict"] == "validated_within_cohort_4way_link"}
            tracts = rows("stage2_tracts")
            best_tract = {}
            for pool in ("global_non_minus", "nordic_viking_bundle"):
                for tr in tracts:
                    if tr["peer_pool"] != pool or int(tr["null_le_pair_tv"]) != 0 or Decimal(tr["length_cm"]) < 12:
                        continue
                    key = tuple(sorted((tr["a"], tr["b"])))
                    if key not in w4_pairs:
                        continue
                    if pool == "nordic_viking_bundle" and key in best_tract:
                        continue
                    prev = best_tract.get(key)
                    if prev is None or Decimal(tr["length_cm"]) > Decimal(prev["length_cm"]):
                        best_tract[key] = tr
            for key in sorted(w4_pairs):
                tr = best_tract[key]
                expect[f"stage2_tracts.tsv/{key[0]}/{key[1]}/chr{tr['chrom']}"] = (
                    key[0], key[1], [int(tr["chrom"]), int(tr["start_bp"]), int(tr["end_bp"]), tr["start_cm"], tr["end_cm"]]
                )
        elif name in EUROPE_STEPPE_PREHISTORIC:
            focal_ids = set(rosters[name])
            ml = {tuple(sorted((r["a"], r["b"]))): r for r in rows("main_leads")
                  if r["a"] in focal_ids and r["b"] in focal_ids}
            mw = {tuple(sorted((r["a"], r["b"]))): r for r in rows("main_windows")
                  if r["a"] in focal_ids and r["b"] in focal_ids}
            tl = {tuple(sorted((r["a"], r["b"]))): r for r in rows("tv_only_leads")
                  if r["a"] in focal_ids and r["b"] in focal_ids}
            tw = {tuple(sorted((r["a"], r["b"]))): r for r in rows("tv_only_windows")
                  if r["a"] in focal_ids and r["b"] in focal_ids}
            linked = set()
            for key, r in ml.items():
                w = mw.get(key)
                if (w and r["trigger"] == "1" and r["joint"] == "1"
                        and r["priority_votes_fwd"] not in ("NA", "", "-")
                        and r["priority_votes_fwd"] == r["priority_votes_rev"]
                        and r["priority_window_fwd"] == r["priority_window_rev"]
                        and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100
                        and w["both_alleles_excess"] == "1"
                        and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                        and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                    c, x, y = w["window"].split(":")
                    require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} window changed")
                    expect[f"main_windows.tsv/{w['a']}/{w['b']}"] = (
                        key[0], key[1], [int(c), int(w["start_bp"]), int(w["end_bp"]), x, y]
                    )
                    linked.add(key)
            for key, r in tl.items():
                if key in linked or key in ml:
                    continue
                if name == "central_europe_steppe_ba" and (r["site_a"] != "Leubingen-1" or r["site_b"] != "Leubingen-1"):
                    continue
                w = tw.get(key)
                if (w and r["reproducible"] == "1" and w["both_alleles_excess"] == "1"
                        and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])
                        and int(r["date_gap_yr"]) <= 100):
                    c, x, y = w["window"].split(":")
                    require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
                    expect[f"tv_only_windows.tsv/{w['a']}/{w['b']}"] = (
                        key[0], key[1], [int(c), int(w["start_bp"]), int(w["end_bp"]), x, y]
                    )
                    linked.add(key)
            for key, rt in tl.items():
                if key in linked or key not in ml:
                    continue
                rm = ml[key]
                wt = tw.get(key)
                if (wt and rm["trigger"] == "1" and rm["reproducible"] == "1"
                        and rt["reproducible"] == "1" and wt["both_alleles_excess"] == "1"
                        and Decimal(wt["tv_observed"]) < Decimal(wt["tv_expected"])
                        and int(rt["date_gap_yr"]) <= 100):
                    c, x, y = wt["window"].split(":")
                    require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
                    expect[f"tv_only_windows.tsv/{wt['a']}/{wt['b']}"] = (
                        key[0], key[1], [int(c), int(wt["start_bp"]), int(wt["end_bp"]), x, y]
                    )
                    linked.add(key)
            t3_pairs = {
                tuple(sorted((r["a"], r["b"]))) for r in rows("stage2_audit")
                if r["scope"] == "within_cohort" and r["a"] in focal_ids and r["b"] in focal_ids
                and r["verdict"] in ("validated_within_site_link", "validated_cross_site_link")
            } - linked
            pools = (
                ("pure_neolithic_gac", "local_ce_steppe_ba", "global_non_minus")
                if name == "central_europe_steppe_ba" else
                ("local_ce_neo", "global_non_minus")
                if name == "central_europe_neolithic_ca" else
                ("local_pv", "global_non_minus")
            )
            tracts_by_pool = defaultdict(list)
            for tr in rows("stage2_tracts"):
                if int(tr["null_le_pair_tv"]) == 0 and Decimal(tr["length_cm"]) >= 12:
                    tracts_by_pool[(tr["peer_pool"], tuple(sorted((tr["a"], tr["b"]))))].append(tr)
            for key in sorted(t3_pairs):
                chosen = None
                for pool in pools:
                    cands = tracts_by_pool.get((pool, key), [])
                    if cands:
                        chosen = (pool, max(cands, key=lambda t: Decimal(t["length_cm"])))
                        break
                require(chosen is not None, f"{name} missing Stage-2 tract for {key}")
                pool, tr = chosen
                expect[f"stage2_tracts.tsv/{key[0]}/{key[1]}/{pool}/chr{tr['chrom']}"] = (
                    key[0], key[1], [int(tr["chrom"]), int(tr["start_bp"]), int(tr["end_bp"]), tr["start_cm"], tr["end_cm"]]
                )
        elif name in GLOBAL_EXPANSION or name in STUDY66_TRACK_B or name in STUDY71_WEST_EURASIAN_ROOTS:
            expect, _, _, _ = _global_expansion_links(
                name, files, rosters[name], table, study71=(name in STUDY71_WEST_EURASIAN_ROOTS)
            )
        elif name=="lake_sevan":
            shifts = {int(r["chrom"]):Decimal(r["offset_cm"]) for r in rows("map")}
            require(set(shifts)==set(range(1,23)), "Missing map shift")
            records = rows("relationships")
            sections = [("segments", {(r["a"], r["b"]) for r in records
                                      if r.get("group","sevan") == "sevan"})]
            if "archive/lake-sevan-original.jsonl" in files:
                require(rows("map") == rows("measurements/map"), "Regional interval map changed")
                added = {(r["a"], r["b"]) for r in records if r["group"] == "outside"}
                decisions = [r for r in rows("review") if r["fit"] == "main" and r["action"] == "add"]
                require(len(decisions) == len(added) == 5 and
                        {(r["a"], r["b"]) for r in decisions if r["stable_lead"] == "1"
                         and r["status"] == "scored" and r["group"] == "outside"} == added,
                        "Armenian interval decisions")
                sections.append(("measurements/segments", added))
            for stem, recorded in sections:
                for r in rows(stem):
                    a,b = r["a"],r["b"]
                    if r["mode"]!="all" or (a,b) not in recorded:
                        continue
                    c = int(r["chrom"])
                    x,y = (Decimal(r[k])+shifts[c] for k in ("start_cm","end_cm"))
                    if y-x>=8:
                        ref = f"{stem}.tsv/{a}/{b}/all/{r['segment']}"
                        require(ref not in expect, "Duplicate interval")
                        expect[ref] = (ids[a],ids[b],[c,int(r["first_bp"]),int(r["last_bp"]),str(x),str(y)])
        else:
            regional = name=="middle_east"
            stem = "main" if regional else "local"
            relations = rows("relationships" if regional else "controls")
            recorded = {(r["a"],r["b"]) for r in relations if r.get("group","core")=="core"}
            leads = {(r["a"],r["b"]) for r in rows("comparisons" if regional else "families")
                     if r[stem+"_stable_lead"]=="1"}
            for r in rows(stem+"_windows"):
                a,b = r["a"],r["b"]
                if (a,b) not in recorded or (a,b) not in leads:
                    continue
                c,x,y = r["window"].split(":")
                if Decimal(x)<0 or any(Decimal(r[m+"_observed"])>=Decimal(r[m+"_expected"]) for m in ("all","tv")):
                    continue
                require(Decimal(y)-Decimal(x)==12 and (regional or int(c)!=18), "Window or mask changed")
                ref = f"{stem}_windows.tsv/{a}/{b}"
                expect[ref] = (ids[a],ids[b],[int(c),int(r["start_bp"]),int(r["end_bp"]),x,y])
        data = main[name][1]
        if name=="mediterranean":
            data = data[len(old):]
        for r in data:
            if r["kind"]=="link":
                require(expect.pop(r["ref"],None)==(r["a"],r["b"],r["span"]), "Regional interval "+r["ref"])
        require(not expect, "Missing regional intervals")
