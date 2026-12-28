"""Reviewed exceptions to regional roster, burial and shared-identity checks."""

SEVAN_ROOTS = {"I15731", "I18166", "I18276", "I18483", "I19326"}
TWINS = ("IRN23", "IRN25")
MIDDLE_EAST_NOTES = {
    **dict.fromkeys(TWINS, "reported twin, mutual comparison held"),
    "BOE001": "BOE002 excluded for identity review",
}
STEPPE_NOTES = dict.fromkeys(("SBL001", "SGZ001", "SGZ002"), "mt_unknown")
STEPPE_QC = (("mt_discordant_across_replicates", "cross-site nuclear duplicate AITI_62B (mt/Y/C14 discordant)"),)
NEOLITHIC_QC = (("aadr_uncal_bp_mean_repaired", "AADR uncalibrated BP mean repaired to calBCE midpoint"),)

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
SOUTH_CAUCASUS_SHARED_LOTS = frozenset({
    ("klde (akhaltsikhe municipality)", "2748;grave no83 (iii)"),
    ("taribana (dedoplistkaro municipality, kakheti)", "mmvas8;kurgan 1"),
    ("tsaishi (tsatskhvi, zugdidi municipality, samegrelo)", "mmvas11;pit grave no2"),
})
# Wadian M21 (M21.TW M O-M1706 vs M21_Wd.TW M C-M407, unrelated autosomal p0 = 0.15381).
WADIAN_SHARED_LOTS = frozenset({
    ("wadian (henan, yuzhou)", "2021wd6t0824m21"),
})
# Audited Çatalhöyük excavation unit 11739 shared by opposite-sex non-duplicate burials in anatolia_levant_early_neolithic:
# cch477.SG (M, Y=J-PF5119, YüncüSomelScience2025) vs. cth739.SG (F, mt=K1b1, YakaSomelCurrBiol2021).
STUDY71_SHARED_LOTS = frozenset({
    ("çatalhöyük (konya, çumra)", "11739"),
})


def carpathian_member(row):
    return row["group"] in ("focal", "steppe_bridge") and row["genetic_id"] not in CARPATHIAN_JEWISH_ARMS
