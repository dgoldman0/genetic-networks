"""Validate the expanded five sources and derive a release-bound Discovery projection."""
from hashlib import sha256

from schema_v1 import Panel, decode, encode, require
import supplemental_lineages as supplemental

TREES = "context/merged/trees.tsv"
Y_CROSSWALK = "context/merged/y_crosswalk.tsv"
PROJECTION = "context/merged/projection.jsonl"
IRAN = "context/middle_east/iran_lineages.tsv"
INPUTS = "context/merged/review_inputs.tsv"
PINS = {
    TREES: "5067278d08354ee14e2817dbe72109ed01536d1da56d258801bde1fde5bc9d77",
    IRAN: "b95de3df80998d8fa8df5e426814a924fcdb994ba8618b0680df9324cb57f5bf",
    INPUTS: "c47ec4555ec0b89f2fc184e20b138c050e898818fdd7da24560470ea0c12e24a",
}
SILK_ROAD_TREES_PIN = "56609fce0b1a6bef775cda06d08701e57a15f040f1635f20e76344895f41e953"
STEPPE_TREES_PIN = "c90f7cc13653b0808bcddff67346aa1bb33b5110a73ee3f0c2ea58d1952de32f"
IBERIA_TREES_PIN = "8b91d517acf6dd4b15fcaf8e4e5603433011d1043b95e6bff55aaf91b41fa0c9"
ITALY_TREES_PIN = "3bb7d4f6e8f2620ff0257214de1f720f3f308abe16e5ae7e547ed1b9a0edc116"
BALKANS_TREES_PIN = "4eda9d984bbc9966194502936f98871a0a76a77d337bc650bca926031ad4bf91"
ANATOLIA_TREES_PIN = "7b7655e693d88911817c45da5aa9b9da62f1464da7b73df7ed83d1bb4bcf5a78"
PUNIC_GREEK_TREES_PIN = "e5a5fcc35dcda38f67528ea36d3bb78ad3d9103723c6f9b061e3cb3d27ab64dd"
CARPATHIAN_TREES_PIN = "776b399e7534fdeb833ffbbac69ce0a629ad91c7b4323b4c2bf8ce7b28f50a32"
NORWICH_TREES_PIN = "9bf2a14aef4806808bb24462e9271523e97ebeece5cd6a50ed59ec0a6bec3eb4"
IRON_AGE_NW_TREES_PIN = "3c8e85722440686f15b442d888d55103c937dd1efd4f1952d37d990f96177390"
STUDY43_MT_TREES_PIN = "a2f99e557c3a51fd51062c88ebaa9c25b5f5ae4474b90b14f3fa392363f66f4c"
MEDIEVAL_EUROPE_TREES_PIN = "dc350ee31547a1d970b93a0eed1030c2b56d6a32ffb36ac05bb800aa54ab1b0f"
STEPPE_ALTAI_TREES_PIN = "b1a94439fa048a2915456839caec728fc2e36146dd78e6ef28fd0c1b770e5028"
NORWICH_SB676_TREES_PIN = "f4dde9478f43be45f700dc915e719e478b9c08034961af78a78702f2a2ac6f97"
OCEANIA_AMERICAS_TREES_PIN = "a8ede178242238927f8bc8719f035ec2612c0cb354bc32da3d8f19d1d24705a1"
POSEIDON_STEPPE_DANUBE_TREES_PIN = "f70f44878771f3d22575f5a72eedfcab5b6890f608485acea2ccd2d722effce4"
POSEIDON_Y_CROSSWALK_TREES_PIN = "0421dda6b70bf2350122f17db26e18f88a3b0612ef46ff2b6edb6c228978a352"
POSEIDON_Y_CROSSWALK_PIN = "899f20eb979b9c25bf8f8cbbc66b20cd7ba5a91c28bc159c7f6b8725758ef727"
SWAHILI_COAST_TREES_PIN = "a0589bf82399176b6b7c9a78feded69343d3a0af3f2162da6fdbea0af47a0716"
SLAVIC_PERIOD_TREES_PIN = "3cdc0ece668af7fd21b027088241d0fbecf1b49cdb7d97a298c7ea906982f57d"
SLAVIC_PERIOD_Y_CROSSWALK_PIN = "541c00af03c95af41f42aa5cfe107dc651400a556de578d1777afa833b759f23"
VIKING_SCANDINAVIA_TREES_PIN = "3ac8526d9f22dbf76f41536f82651ed4bb8390c49e76f7de4de52dc54d00f61e"
EUROPE_STEPPE_PREHISTORIC_TREES_PIN = "f0666f43f9adf6ec7955162ba3a6ba46cca4297812489ee977b57165e6aa9d8f"
GLOBAL_EXPANSION_TREES_PIN = "cc9215076cbfe1a2563ad21fe1e73b86517f295ca9387be24bb125eaab92073b"
STUDY66_TRACK_B_TREES_PIN = "291873a3983b6c188b16bb70f49488b832b91b6b97ee98385af0ff101110aad1"
STUDY71_WEST_EURASIAN_ROOTS_TREES_PIN = "3dbc42a13e98d0d7f4e8ff8ece382689baf2fb2cf430fa693ca2c10f92040ac7"


def extend(files, main, table, tsv):
    med = main["mediterranean"][2]
    _, records, arm = main["lake_sevan"]
    if "europe_paleo_meso" in main and Y_CROSSWALK in files:
        pins = dict(PINS, **{TREES: STUDY71_WEST_EURASIAN_ROOTS_TREES_PIN, Y_CROSSWALK: SLAVIC_PERIOD_Y_CROSSWALK_PIN})
    elif "balkans_adriatic_ia" in main and Y_CROSSWALK in files:
        pins = dict(PINS, **{TREES: STUDY66_TRACK_B_TREES_PIN, Y_CROSSWALK: SLAVIC_PERIOD_Y_CROSSWALK_PIN})
    elif "central_asia_bmac_steppe" in main and Y_CROSSWALK in files:
        pins = dict(PINS, **{TREES: GLOBAL_EXPANSION_TREES_PIN, Y_CROSSWALK: SLAVIC_PERIOD_Y_CROSSWALK_PIN})
    elif "pontic_volga_steppe_ba" in main and Y_CROSSWALK in files:
        pins = dict(PINS, **{TREES: EUROPE_STEPPE_PREHISTORIC_TREES_PIN, Y_CROSSWALK: SLAVIC_PERIOD_Y_CROSSWALK_PIN})
    elif "viking_scandinavia" in main and Y_CROSSWALK in files:
        pins = dict(PINS, **{TREES: VIKING_SCANDINAVIA_TREES_PIN, Y_CROSSWALK: SLAVIC_PERIOD_Y_CROSSWALK_PIN})
    elif "slavic_period" in main and Y_CROSSWALK in files:
        pins = dict(PINS, **{TREES: SLAVIC_PERIOD_TREES_PIN, Y_CROSSWALK: SLAVIC_PERIOD_Y_CROSSWALK_PIN})
    elif "swahili_coast" in main and Y_CROSSWALK in files:
        pins = dict(PINS, **{TREES: SWAHILI_COAST_TREES_PIN, Y_CROSSWALK: POSEIDON_Y_CROSSWALK_PIN})
    elif Y_CROSSWALK in files:
        pins = dict(PINS, **{TREES: POSEIDON_Y_CROSSWALK_TREES_PIN, Y_CROSSWALK: POSEIDON_Y_CROSSWALK_PIN})
    elif "sarmatian_wielbark" in main or "kazakh_elite_nomads" in main:
        pins = dict(PINS, **{TREES: POSEIDON_STEPPE_DANUBE_TREES_PIN})
    elif "americas" in main or "oceania_isea" in main:
        pins = dict(PINS, **{TREES: OCEANIA_AMERICAS_TREES_PIN})
    elif "steppe_altai" in main and "context/supplemental/prjeb55223_norwich_y.tsv" in files:
        pins = dict(PINS, **{TREES: NORWICH_SB676_TREES_PIN})
    elif "steppe_altai" in main:
        pins = dict(PINS, **{TREES: STEPPE_ALTAI_TREES_PIN})
    elif "medieval_nw_europe" in main:
        pins = dict(PINS, **{TREES: MEDIEVAL_EUROPE_TREES_PIN})
    elif supplemental.tables(files):
        pins = dict(PINS, **{TREES: STUDY43_MT_TREES_PIN})
    elif "iron_age_nw_europe" in main:
        pins = dict(PINS, **{TREES: IRON_AGE_NW_TREES_PIN})
    elif "archive/jewish-erfurt-tarrega.jsonl" in files:
        pins = dict(PINS, **{TREES: NORWICH_TREES_PIN})
    elif "carpathian_migration" in main:
        pins = dict(PINS, **{TREES: CARPATHIAN_TREES_PIN})
    elif "punic_greek_med" in main:
        pins = dict(PINS, **{TREES: PUNIC_GREEK_TREES_PIN})
    elif "roman_anatolia" in main:
        pins = dict(PINS, **{TREES: ANATOLIA_TREES_PIN})
    elif "roman_balkans" in main:
        pins = dict(PINS, **{TREES: BALKANS_TREES_PIN})
    elif "roman_italy" in main:
        pins = dict(PINS, **{TREES: ITALY_TREES_PIN})
    elif "roman_iberia" in main:
        pins = dict(PINS, **{TREES: IBERIA_TREES_PIN})
    elif "xiongnu_mongolia" in main or "iron_age_kazakhstan" in main:
        pins = dict(PINS, **{TREES: STEPPE_TREES_PIN})
    elif "dulan" in main or "xinjiang" in main:
        pins = dict(PINS, **{TREES: SILK_ROAD_TREES_PIN})
    else:
        pins = PINS
    for name, pin in pins.items():
        require(name in files and sha256(files[name]).hexdigest() == pin, "Review input " + name)
    old = Panel([decode(line) for line in files["archive/lake-sevan-original.jsonl"].decode().splitlines()])
    require(records[0]["baseline"] == old.digest and len(old.people) == 52 and
            all(arm.people.get(k) == v for k, v in old.people.items()) and
            all(link in arm.links for link in old.links), "Armenian baseline")
    members = table(files["context/lake_sevan/membership.tsv"])
    primary = {r["genetic_id"]: r for r in members if r["panel"] == "1"}
    require(primary.keys() == arm.people.keys() and len(primary) == 121 and len(members) == 126,
            "Armenian membership")
    for r in table(files["context/lake_sevan/people.tsv"]):
        k = r["genetic_id"]
        if k not in primary:
            require(r["group"] == "lower", "Armenian comparison roster")
            continue
        p, m = arm.people[k], primary[k]
        require(r["master_id"] == m["master_id"] == p["master_id"], "Regional master ID")
        require(r["group"] == m["sample"] == ("sevan" if k in old.people else "outside") and
                p["root"] == (m["root"] == "1") and r["site"] == m["site"], "Armenian membership")
        if k not in old.people:
            flags = [r["assessment"]]
            if r["warnings"] not in ("", ".."):
                flags.append("archive warning")
            if r["master_id"] == "I11855":
                flags.append("two skeletal codes under review")
            require(p["review"] == ", ".join(flags) and p["archive_assessment"] == r["assessment"],
                    "Armenian review " + k)

    base = "context/mediterranean/"
    records = table(files[base + "bronze_people.tsv"])
    additions = table(files[base + "additions.tsv"])
    require(len(additions) == 5 and {r["master_id"] for r in additions} ==
            {"ASH008", "ASH087", "ASH135", "I4517", "I2201"}, "Iron Age roster")
    for r in additions:
        p = med.people[r["genetic_id"]]
        require(r["group"] == "iron" and p["review"] ==
                ("Pass" if r["warning"] == ".." else "Pass with warning"), "Iron Age review")
        # Only the five new rows enter here. The study's full roster also has external controls.
        clean = {k: r.get(k, "..") for k in records[0]}
        clean.update(region="Iron", panel="1", root="0", branch="-", site=r["locality"].split(" (")[0],
                     assessment=r["quality"], warnings=r["warning"], doi=r["source"],
                     direct=str(int(r["basis"].lower().startswith("direct"))),
                     method=r["basis"], family_labels=r["labels"])
        records.append(clean)
    files[base + "people.tsv"] = tsv(records)
    people = {r["genetic_id"]: r for r in table(files["context/middle_east/people.tsv"])}
    for row in table(files[IRAN]):
        p = people[row["person"]]
        require(row["status"] == "review_only" and p["mt"] == p["y"] == ".." and
                p["assessment"] == row["archive"] == "PROVISIONAL_PASS" and
                all(p[k] == row[k] for k in ("master_id", "site", "sex", "date")) and
                set(row["libraries"].split(",")) <= set(p["libraries"].split(",")),
                "Iranian published review")


def projection(files, merged, calls, table):
    """Use exact names, optional audited Y crosswalks, eligible assay labels and reviewed source versions only."""
    def digest(value):
        return sha256(encode(value).encode()).hexdigest()

    observations = {}
    for call in calls:
        key = digest([call["source_sha256"], call["id"]])
        obs = {k: v for k, v in call.items() if k not in ("assay", "source")}
        observations[key] = dict(obs, flags=sorted(obs["flags"]))
    require(len(observations) == len(calls), "Repeated projection input")
    result = [dict(kind="projection", schema=1, release=merged.digest,
                   observations_sha256=digest(observations))]
    sources = {r["input_id"]: r for r in table(files[INPUTS])}
    has_supp = bool(supplemental.tables(files))
    has_y_cw = Y_CROSSWALK in files
    y_cw_targets = {}
    if has_y_cw:
        seen_cw = set()
        for row in table(files[Y_CROSSWALK]):
            require(row["status"] in ("mapped", "unmapped"), "Invalid Y crosswalk status " + row["status"])
            key = digest([row["source_sha256"], row["observation_id"]])
            require(key not in seen_cw, "Repeated Y crosswalk observation " + row["observation_id"])
            seen_cw.add(key)
            require(key in observations, "Unknown Y crosswalk observation " + row["observation_id"])
            obs = observations[key]
            require(obs["system"] == "Y" and obs["person"] == row["person"]
                    and obs["branch"] == row["raw_branch"]
                    and not obs["flags"] and obs["support"] != "uncertain"
                    and obs["method"] == "archive" and (obs["tree"], obs["version"]) == (None, None),
                    "Ineligible or mismatched Y crosswalk observation " + row["observation_id"])
            if row["status"] == "mapped":
                target = row["target_branch"]
                require(target and target != ".." and target != obs["branch"],
                        "Invalid Y crosswalk target for " + row["observation_id"])
                y_cw_targets[key] = target
    for system, ref, tree, version, original in [
            ("Y", "y.json", "Yleaf YFull", "14", ("YFull", "12.03")),
            ("mt", "mt.xml", "PhyloTree RSRS", "17.2", (None, None))]:
        parents = {r["branch"]: r["parent"] or None for r in table(files[TREES]) if r["system"] == system}
        mapped, crosswalk, used, used_origins = {}, {}, {}, set()
        allowed_archive = {original, (None, None)} if (system == "Y" and has_y_cw) else {original}
        if system == "Y" and has_y_cw:
            for key, target in y_cw_targets.items():
                require(target in parents, "Missing Y crosswalk target in trees.tsv: " + target)
                require(observations[key]["branch"] not in parents,
                        "Exact Y branch must use observations, not crosswalk: " + observations[key]["branch"])
        for key, obs in sorted(observations.items()):
            branch = obs["branch"]
            if obs["system"] != system or obs["flags"] or branch is None or obs["support"] == "uncertain":
                continue
            is_archive = (obs["method"] == "archive" and obs["support"] == "reported"
                          and (obs["tree"], obs["version"]) in allowed_archive)
            is_supp_marker = (has_supp and obs["method"] == "markers"
                              and obs["support"] in ("reported", "supported")
                              and (obs["tree"], obs["version"]) != (tree, version))
            if not (is_archive or is_supp_marker):
                continue
            if system == "Y" and key in y_cw_targets:
                target = y_cw_targets[key]
                crosswalk[key] = target
                used_origins.add((obs["method"], obs["support"], obs["tree"], obs["version"]))
                cur = target
                while cur is not None and cur not in used:
                    used[cur] = parents[cur]
                    cur = parents[cur]
                continue
            if branch not in parents:
                continue
            mapped[key] = branch
            used_origins.add((obs["method"], obs["support"], obs["tree"], obs["version"]))
            while branch is not None and branch not in used:
                used[branch] = parents[branch]
                branch = parents[branch]
        source = sources[ref]
        result.append(dict(kind="tree", system=system, tree=tree, version=version, aliases={},
                           source=source["public_source_accession"], source_sha256=source["sha256"],
                           parents=used))
        project_row = dict(kind="project", system=system, tree=tree, version=version, observations=mapped)
        if crosswalk:
            project_row["crosswalk"] = crosswalk
            project_row["crosswalk_source"] = Y_CROSSWALK
            project_row["crosswalk_sha256"] = sha256(files[Y_CROSSWALK]).hexdigest()
        if used_origins != {("archive", "reported", original[0], original[1])}:
            project_row["origins"] = [
                dict(method=m, support=s, tree=t, version=v)
                for m, s, t, v in sorted(used_origins, key=lambda x: (x[0], x[1], x[2] or "", x[3] or ""))
            ]
        result.append(project_row)
    files[PROJECTION] = "".join(encode(r) + "\n" for r in result).encode()
