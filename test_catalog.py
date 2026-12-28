"""Check source isolation, union policy, failure handling and atomic publication."""
from collections import Counter
import json
import family_review
import pair_reviews
import jewish_review
import regional_intervals
import catalog
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import combined_lineages as full
import regional_lineages as lineages
from schema_v1 import Span
import supplemental_lineages as supplemental
from catalog import (EXPLORATORY_ROLES, HERE, JEWISH_ROLES, LEVANT_MODERN_ROLES, MERGED_ROLES, PACIFIC_ROLES,
                     assemble, collect, digest, parsed, person_networks, publish, table, tsv, verify)

# Protocol-milestone snapshots verified on every default run:
# 3-panel legacy (e4fd8a02 in test_pacific_only_release), 5-panel extended fixture (d59993f6),
# pre-maps.tsv 28-panel legacy (dc80a7b6), and the last release before family reconciliation (fefae2d7).
CORE_5_PANEL = "d59993f6d77ef741a91fb700c0747d34860d5278f9ede1f77550eba7f4d290c5"
LEGACY_28_V0 = "dc80a7b6bedb8db195b3ad3a0367a9960c2357a7b09e26de7481b296d172ae5a"
PREV_CANONICAL = "fefae2d7bd6f2e565c8e517b74bc5ad549d04cba6f22e1f48071a6184967c15d"
# Full historical archive inventory; opt in with VERIFY_ALL_ARCHIVES=1 when refactoring legacy compatibility.
ARCHIVED_RELEASES = (
    "d161a081d1996c69996ca11a00ab9d09109cf79f7b9546dd69ac3633483f0ad3",
    "c78b7e05cd8e84aa61dad7eb6591f0961ae1ea94de771eab0873a9910d9382c1",
    "393ff1c403a9613b0b9c4381fd9216e3447b06d8bf5b285e8a927c086eada34c",
    "d374a4414fffaf5727cf1d20e6e4c4803a7b03154c4d4bbd06e7ce6e61c167a5",
    "ac3643e7e47b3d867428e1a0465212121fae27806141b762c2bf128841db6175",
    "dcf30796a3b723b9e0aa716a14a69ad2887b56ec6455d699bf11bcc13b4b2a11",
    "cdffac3fd021b5902c1ca759ecfd76219d65ad5d9ccf82fa38d01224a31ca209",
    "5baabc1682f1870c73314012cdc4ab30120ff16dcfc6704e9db0b835a8a817d9",
    "6791e2640deff360457838324ca529c883266cdd8353c32513e763f5e04b9ca3",
    "a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48",
    "325e517e1ce0620f4acaba827fe92c54e71c53f08be578119a81a0eb05704c78",
    "6236c6ae1db4b901d7b431d449b22142774d71c3da9a832d16ef00428b5da4a5",
    "da650205be64876c2617607b723ded141bec20ee7fe5d45eb8b24d343116dc5f",
    "aeec015625d356661ea6e0454a48e4efd84e174e8534ebc90382f0bab9b8d80b",
    "a12da9f71af1af11616c1c21410806f6240eab2b613e8077a56ba2de474f4525",
    "073ec56aba7e41b30f4d0c8e9205b6fba10ceae189a7aa36d4cde8ab5125864b",
    "cd1cc150202b1515f8860c976a29541755f3b283436b996a08c0a5ac684f043a",
    "d9ddd37cd2a9c5d9e5466706c9f0d8bbc1c789629c45fbaa80bf65ef146f8d9c",
    "95803805d819495fb9b2b20cf2f14bcf6b26a6fd69c2927fcb917a8bf6d028f1",
    "d677899aeffd7e57a05ae9912dbf13b41a747791e225982a9c20bbf8ea033fdf",
    "2fa6aa3bc88d68ed3d8f78e5aea589dd3af0fe35351a0dc4332681c3cabb61bf",
    "d149e9c352d16064bcd1be39a5c7b49091a1bb405d7d447d692cfa22ad037003",
    "7a520ab9a9f1c345d311d385ad904527ffd23996985d00abd31d7f679e9ccb1e",
    "7348bc78c18b3d22ea4973e31ac9ca85fe36ea3d7542bf6155cc271c2b821c49",
    "1702f433214e1fbc43bfd3131b117a3152ba4c738ca63ac293a4001c9c935037",
    "0da4119fa5f4ff4be87548b70d832cfb356538c760dfa833c5f0f41da7e56ebd",
    "aeae696a32e0949b0f52783f68877e0758d1001d1138f9ce80976d8256605947",
    "ca634257abef6cd5e86aad45b3ee1530655a66a6a6e558ba88ae4988dbc09c35",
)


def sources(folder):
    files = {k: (folder / k).read_bytes() for k in ("manifest.tsv", "identities.tsv")}
    for item in table(files["manifest.tsv"]):
        files[item["file"]] = (folder / item["file"]).read_bytes()
    if lineages.PACIFIC_INPUTS in files:
        files[lineages.ARCHIVE] = (folder / lineages.ARCHIVE).read_bytes()
    if (folder / "maps.tsv").exists():
        files["maps.tsv"] = (folder / "maps.tsv").read_bytes()
    return files


def change(files, name, edit):
    rows = [json.loads(line) for line in files[name].splitlines()]
    edit(rows)
    files[name] = "".join(json.dumps(r) + "\n" for r in rows).encode()
    manifest = table(files["manifest.tsv"])
    for row in manifest:
        if row["file"] == name:
            row.update(bytes=len(files[name]), sha256=digest(files[name]))
    files["manifest.tsv"] = tsv(manifest)


JEWISH_BASE = "a3e4119d8f9a3b45fa038078666fffda24a2fa8be057bdf8be8577c805382657"


class Collection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_files = sources(HERE / "current")
        cls.base_result = assemble(cls.base_files)
        cls.base_merged_rows, cls.base_merged = parsed(cls.base_result["merged.jsonl"])
        cls.base_merged_peds = [json.loads(line) for line in cls.base_result[MERGED_ROLES].splitlines()]
        # Lightweight 5-panel extended fixture (jewish, pacific, mediterranean, lake_sevan, middle_east)
        # keeps core guardrail & tamper tests O(1) as the main collection grows.
        cls.core_base = sources(HERE / "releases" / CORE_5_PANEL)
        cls.core_result = assemble(cls.core_base)
        core_maps = tsv([r for r in table(cls.base_files["maps.tsv"])
                         if r["source"] in {"jewish", "pacific", "mediterranean", "lake_sevan", "middle_east"}])
        cls.core_canonical_base = dict(cls.core_base, **{"maps.tsv": core_maps})
        cls.core_canonical_result = assemble(cls.core_canonical_base)

    def setUp(self):
        self.files = dict(self.base_files)
        self.core_files = dict(self.core_base)

    def test_current(self):
        merged = self.base_merged
        self.assertFalse(merged.candidates)
        rows = table(self.files["manifest.tsv"])
        links, seen = [], set()
        for row in rows:
            if row["role"] == "main":
                panel = parsed(self.files[row["file"]])[1]
                for s in panel.links:
                    seen.add((tuple(sorted((s.a, s.b))), s.span))
                    links.append((s.a, s.b, s.span, row["name"] + "/" + s.ref))
        for row in rows:
            if row["role"] == "evidence":
                for rec in map(json.loads, self.files[row["file"]].splitlines()):
                    if rec["kind"] != "link":
                        continue
                    a, b = sorted((rec["a"], rec["b"]))
                    span = Span.parse(rec["span"])
                    if ((a, b), span) in seen:
                        continue
                    seen.add(((a, b), span))
                    links.append((a, b, span, row["name"] + "/" + rec["ref"]))
        self.assertCountEqual(links, [(s.a, s.b, s.span, s.ref) for s in merged.links])

    def test_family_context(self):
        result = self.base_result
        source = parsed(result["pacific.jsonl"])[1]
        merged = self.base_merged
        for name,panel in [("pacific",source),("merged",merged)]:
            records = [json.loads(line) for line in result[f"context/{name}/pedigrees.jsonl"].splitlines()]
            self.assertEqual({r["release"] for r in records},{panel.digest})
            self.assertEqual({r["person"] for r in records if r["kind"]=="birth"
                              and r["person"] in source.people},source.people.keys())
        change(self.core_files, "pacific.jsonl", lambda rows: rows[0].update(name="Changed"))
        with self.assertRaisesRegex(ValueError, "Outdated"):
            assemble(self.core_files)

    def test_jewish_context(self):
        result = self.base_result
        source = parsed(result["jewish.jsonl"])[1]
        merged = self.base_merged
        rows = [json.loads(line) for line in result[JEWISH_ROLES].splitlines()]
        deferred = {("R10499.SG", "R10501.SG"), ("I33810.TW", "I33886.TW"), ("I33886.TW", "I33888.TW")}
        merged_arms = {tuple(sorted((r["a"], r["b"]))): r for r in self.base_merged_peds if r["kind"] == "arm"}
        ev_names = {r["name"] for r in table(result["manifest.tsv"]) if r["role"] == "evidence"}
        expected = [dict(r, release=merged.digest, source="jewish/"+r["source"]) for r in rows
                    if not (r["kind"] == "arm" and (
                        tuple(sorted((r["a"], r["b"]))) in deferred
                        or merged_arms[tuple(sorted((r["a"], r["b"])))]["source"].split("/", 1)[0] in ev_names
                    ))]
        actual = self.base_merged_peds
        self.assertEqual(expected,[r for r in actual if r["source"].startswith("jewish/")])
        unshared_jewish = {w for w in source.people if person_networks(merged.people[w]) == ["jewish"]}
        self.assertEqual(unshared_jewish,{r["person"] for r in rows if r["kind"]=="birth"})
        self.assertEqual(len(unshared_jewish), 88)
        pairs = {(r["a"],r["b"]) for r in rows if r["kind"]=="arm"}
        self.assertIn(("I14850.AG","I14898.AG"),pairs)
        self.assertNotIn(("I14741.AG.TW","QED-7.SG"),pairs)
        self.assertNotIn(("I14850.AG","I14898.AG"),{(l.a,l.b) for l in merged.links})

    def test_outdated_jewish_release(self):
        change(self.core_files,"jewish.jsonl",lambda rows: rows[0].update(name="Revised"))
        with self.assertRaisesRegex(ValueError,"Outdated"):
            assemble(self.core_files)

    def test_distinct_alternative(self):
        change(self.core_files,EXPLORATORY_ROLES,lambda rows: rows[0].update(early=0))
        with self.assertRaisesRegex(ValueError,"Exploratory"):
            assemble(self.core_files)

    def test_cross_panel_contact(self):
        def bad(rows):
            next(r for r in rows if r.get("evidence")=="lead")["a"]="QED-7.SG"
        for key in (JEWISH_ROLES, EXPLORATORY_ROLES):
            change(self.core_files,key,bad)
        with self.assertRaisesRegex(ValueError,"Invalid pedigree comparison"):
            assemble(self.core_files)

    def test_pending_and_retired(self):
        self.change_table("context/jewish/reviews.tsv",
                          lambda rows: next(r for r in rows if r["window"]=="W0147").update(proposal="retired"),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError,"Review proposal"):
            assemble(self.core_files)

    def test_pacific_only_release(self):
        # Compare the two original context formats on the same three-panel generation.
        original = sources(HERE / "releases" /
                           "e4fd8a025aab71c722ca1e58b4da6250d72f65a3494a14ef84dd7a6750ca1045")
        before = assemble(original)
        manifest = table(original["manifest.tsv"])
        old = {path:data for path,data in original.items()
               if not path.startswith("context/jewish/")}
        old["manifest.tsv"] = tsv([r for r in manifest if r["file"] in old])
        after = assemble(old)
        self.assertEqual(before["merged.jsonl"],after["merged.jsonl"])
        self.assertEqual(len(after[MERGED_ROLES].splitlines()),len(old[PACIFIC_ROLES].splitlines()))

    def test_regional_membership(self):
        result = self.base_result
        panel = self.base_merged
        self.assertEqual(len(panel.people),len({r["master_id"] for r in panel.people.values()}))
        self.assertEqual({"mediterranean","jewish","pacific","lake_sevan","middle_east",
                          "dulan","xinjiang","xiongnu_mongolia","iron_age_kazakhstan","roman_iberia","roman_italy","roman_balkans","roman_anatolia","punic_greek_med","carpathian_migration","aegean_anatolia_ba","iron_age_nw_europe","medieval_mediterranean","medieval_nw_europe","maghreb_canaries","nubia_kulubnarti","steppe_altai","oceania_isea","americas","sarmatian_wielbark","kazakh_elite_nomads","swahili_coast","slavic_period","viking_scandinavia","central_europe_steppe_ba","central_europe_neolithic_ca","pontic_volga_steppe_ba",
                          "mainland_se_asia","oceania_australia_ext","sub_saharan_africa","south_caucasus","east_asia_tibet_sw","east_asia_plains_ne_jp_kr","south_asia_himalayas","siberia_far_east","central_asia_bmac_steppe",
                          "late_medieval_early_modern_europe","balkans_adriatic_ia",
                          "anatolia_levant_early_neolithic","europe_paleo_meso"},
                         {r["name"] for r in table(result["manifest.tsv"]) if r["role"]=="main"})
        self.assertEqual({"pan_mediterranean", "steppe_danube", "viking_seams", "isolated_connected_sweeps", "network_sweep_32panel", "ostorf_tangermunde_diploid", "global_expansion_evidence", "seima_turbino_kotias_diploid", "study66_directed_pedigrees", "study66_track_b_evidence", "study67_unannotated_pedigrees", pair_reviews.FAMILY, "west_eurasian_roots_evidence"},
                         {r["name"] for r in table(result["manifest.tsv"]) if r["role"]=="evidence"})
        by_id = {r["id"]:r for r in table(result["membership.tsv"])}
        self.assertEqual(by_id["I21116.AG"], dict(id="I21116.AG", panels="jewish,middle_east",
                         roots="middle_east", segment_or_entry_source="", map_id=""))
        self.assertEqual(by_id["QED-7.SG"]["segment_or_entry_source"], "mediterranean")
        self.assertEqual(by_id["QED-7.SG"]["map_id"], "grch37_mediterranean_legacy")
        self.assertEqual(panel.people["I21116.AG"]["root_in"],["middle_east"])
        self.assertEqual(panel.people["I21116.AG"]["archive_assessment"],"Pass")
        self.assertEqual(panel.people["I21116.AG"]["review"],"none")
        records = self.base_merged_peds
        ev_names = {r["name"] for r in table(result["manifest.tsv"]) if r["role"] == "evidence"}
        merged_arms_by_pair = {
            tuple(sorted((r["a"], r["b"]))): r
            for r in records if r["kind"] == "arm"
        }
        for name in ("mediterranean","lake_sevan","middle_east","dulan","xinjiang","xiongnu_mongolia","iron_age_kazakhstan","roman_iberia","roman_italy","roman_balkans","roman_anatolia","punic_greek_med","carpathian_migration","aegean_anatolia_ba","iron_age_nw_europe","medieval_mediterranean","medieval_nw_europe","maghreb_canaries","nubia_kulubnarti","steppe_altai","oceania_isea","americas","sarmatian_wielbark","kazakh_elite_nomads","swahili_coast","slavic_period","viking_scandinavia","central_europe_steppe_ba","central_europe_neolithic_ca","pontic_volga_steppe_ba",
                     "mainland_se_asia","oceania_australia_ext","sub_saharan_africa","south_caucasus","east_asia_tibet_sw","east_asia_plains_ne_jp_kr","south_asia_himalayas","siberia_far_east","central_asia_bmac_steppe",
                     "late_medieval_early_modern_europe","balkans_adriatic_ia",
                     "anatolia_levant_early_neolithic","europe_paleo_meso"):
            source = self.files[f"context/{name}/pedigrees.jsonl"]
            expected = []
            for r in map(json.loads, source.splitlines()):
                if r["kind"] == "arm" and r["evidence"] in {"lead", "recorded", "screen_segment"}:
                    pk = tuple(sorted((r["a"], r["b"])))
                    cur = merged_arms_by_pair[pk]
                    if cur["source"].split("/", 1)[0] in ev_names:
                        if cur["source"].startswith(pair_reviews.FAMILY + "/"):
                            self.assertIn(cur["evidence"], {"recorded", "parent_child"})
                        else:
                            self.assertIn(cur["evidence"], {"screen_segment", "hold", "parent_child"})
                        continue
                expected.append(dict(r, release=panel.digest, source=name + "/" + r["source"]))
            self.assertEqual(expected, [r for r in records if r["source"].startswith(name + "/")])
        self.assertEqual(sum(r.get("person")=="I21116.AG" for r in records),1)
        self.assertTrue(any(r.get("evidence")=="hold" and r["source"].startswith("middle_east/")
                            for r in records))

    def change_table(self, name, edit, *, files=None):
        target = self.files if files is None else files
        rows = table(target[name])
        edit(rows)
        target[name] = tsv(rows)
        manifest = table(target["manifest.tsv"])
        next(r for r in manifest if r["file"]==name).update(
            bytes=len(target[name]),sha256=digest(target[name]))
        target["manifest.tsv"] = tsv(manifest)

    def test_shared_specimen_conflict(self):
        self.change_table("context/middle_east/people.tsv",
                          lambda rows: next(r for r in rows if r["master_id"]=="I21116").update(skeletal_code="other"),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError,"skeletal_code"):
            assemble(self.core_files)

    def test_master_alias(self):
        self.change_table("context/lake_sevan/people.tsv", lambda rows: rows[0].update(master_id="I21116"),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError,"master ID"):
            assemble(self.core_files)

    def test_shared_review_conflict(self):
        change(self.core_files,"middle_east.jsonl",
               lambda rows: next(r for r in rows if r.get("id")=="I21116.AG").update(review="Pass"))
        with self.assertRaisesRegex(ValueError,"review"):
            assemble(self.core_files)

    def test_changed_sevan_map(self):
        self.change_table("context/lake_sevan/map.tsv", lambda rows: rows[0].update(offset_cm="123"),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError,"Regional interval"):
            assemble(self.core_files)

    def test_unbound_regional_evidence(self):
        change(self.core_files,"context/mediterranean/pedigrees.jsonl",
               lambda rows: rows[0].update(release="different"))
        with self.assertRaisesRegex(ValueError,"Outdated"):
            assemble(self.core_files)

    def test_changed_regional_parent(self):
        change(self.core_files,"context/lake_sevan/pedigrees.jsonl",
               lambda rows: next(r for r in rows if r.get("evidence")=="parent_child").update(
                   parent="unknown",evidence="recorded"))
        with self.assertRaisesRegex(ValueError,"Family evidence"):
            assemble(self.core_files)

    def test_missing_regional_family_context(self):
        key = "context/middle_east/pedigrees.jsonl"
        del self.core_files[key]
        self.core_files["manifest.tsv"]=tsv([r for r in table(self.core_files["manifest.tsv"]) if r["file"]!=key])
        with self.assertRaisesRegex(ValueError,"Incomplete regional family"):
            assemble(self.core_files)

    def test_inferred_roles_excluded(self):
        def bad(rows):
            next(r for r in rows if r["kind"]=="arm")["evidence"]="inferred"
        change(self.core_files,"context/pacific/pedigrees.jsonl",bad)
        with self.assertRaisesRegex(ValueError,"Unknown pedigree evidence"):
            assemble(self.core_files)

    def test_identity(self):
        self.core_files["identities.tsv"] = tsv(table(self.core_files["identities.tsv"])[1:])
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            assemble(self.core_files)

    def test_conflict(self):
        def disagreement(rows):
            next(r for r in rows if r.get("id") == "QED-7.SG")["assay"] = "conflict"
        change(self.core_files, "mediterranean.jsonl", disagreement)
        with self.assertRaisesRegex(ValueError, "assay"):
            assemble(self.core_files)

    def test_incompatible_build(self):
        change(self.core_files, "pacific.jsonl", lambda rows: rows[0].update(build="other"))
        with self.assertRaisesRegex(ValueError, "incompatible"):
            assemble(self.core_files)

    def test_new_bridge(self):
        def bridge(rows):
            rows.append(dict(kind="link", a="QED-7.SG", b="I14741.AG.TW",
                             span=[3, 38401677, 53217413, "61", "69"], ref="artificial test only"))
        change(self.core_files, "jewish.jsonl", bridge)
        with self.assertRaisesRegex(ValueError, "genetic maps"):
            assemble(self.core_files)

    def test_regional_lineage_scope(self):
        result = self.base_result
        merged = self.base_merged
        header, *reg_rows = map(json.loads, result[lineages.MAPPING].splitlines())
        self.assertEqual(header, dict(kind="lineages", schema=1, release=merged.digest))
        self.assertFalse([r for r in reg_rows if r["kind"] == "mapping"])
        seen, keys, blocked = set(), set(), set()
        for name in lineages.STUDY71_WEST_EURASIAN_ROOTS_NETWORKS:
            panel = parsed(result[name+".jsonl"])[1]
            head, *rows = map(json.loads, result[lineages.path(name)].splitlines())
            self.assertEqual(head["release"], panel.digest)
            self.assertTrue(seen.isdisjoint(panel.people))
            seen.update(panel.people)
            allowed_sha = ({lineages.SHA256, lineages.CARRION_SHA256} if name == "roman_iberia"
                           else {lineages.SHA256, lineages.FELDMAN_ZIP_SHA256} if name == "oceania_isea"
                           else {lineages.SHA256, lineages.SIRAK_ZIP_SHA256} if name == "americas"
                           else {lineages.SCHUETZ_ZIP_SHA256, lineages.GOLUBINSKI_ZIP_SHA256} if name == "sarmatian_wielbark"
                           else {lineages.GHALICHI_ZIP_SHA256} if name == "kazakh_elite_nomads"
                           else {lineages.GRETZINGER_ZIP_SHA256} if name == "slavic_period"
                           else {lineages.SHA256, lineages.SKOURTANIOTI_JIA_ZIP_SHA256} if name == "south_caucasus"
                           else {lineages.SHA256, lineages.PRJEB92396_SHA256, lineages.PRJEB43107_WIN1_SHA256} if name == "late_medieval_early_modern_europe"
                           else {lineages.SHA256})
            supp_shas = {digest(result[p]) for p in supplemental.tables(result)}
            for r in rows:
                if r["kind"] == "hold":
                    blocked.add((r["a"], r["b"]))
                    continue
                self.assertIn(r["person"], panel.people)
                if r["method"] == "archive":
                    self.assertIn(r["source_sha256"], allowed_sha)
                    self.assertEqual(r["support"], "reported" if r["branch"] else "uncertain")
                else:
                    self.assertEqual(r["method"], "markers")
                    self.assertIn(r["source_sha256"], supp_shas)
                    self.assertIn(r["support"], ("supported", "reported", "uncertain"))
                self.assertNotIn((r["source_sha256"], r["id"]), keys)
                keys.add((r["source_sha256"], r["id"]))
        self.assertEqual(blocked, {("IRN23.TW", "IRN25.TW"),
                                   ("I18467.AG", "R11536.SG"), ("I18470.AG", "R11675.SG"),
                                   ("MJ-51.SG", "TAL003.AG"),
                                   ("I3983.AG", "I4054.AG"), ("ldo048.SG", "ldo249.SG"),
                                   ("ldo058.SG", "ldo263.SG"), ("EV19.SG", "EV7A.SG"),
                                   ("KFP-7.SG", "KUP004.AG"),
                                   ("CGG_2_019201.SG", "VK582.SG"),
                                   ("CGG_2_021735.SG", "I14987.AG"), ("CGG_2_021736.SG", "I14984.AG"),
                                   ("CGG_2_021737.SG", "I14985.AG"), ("CGG_2_021738.SG", "I17143.AG"),
                                   ("CGG_2_107735.SG", "CGG_2_107745.SG"),
                                   ("CGG_2_107738.SG", "CGG_2_107750.SG"),
                                   ("CGG_2_107741.SG", "CGG_2_107748.SG"),
                                   ("UKR089.SG", "UKR091.SG"),
                                   ("OLV021.SG", "ST0162.SG"), ("OLV038.SG", "ST1054.SG"),
                                   ("OLV050.SG", "ST2954.SG"), ("OLV054.SG", "ST2889.SG"),
                                   ("OLV055.SG", "ST3000.SG"), ("OLV056.SG", "ST3017.SG"),
                                   ("OLV058.SG", "ST2363.SG"), ("OLV065.SG", "ST2076.SG"),
                                   ("OLV067.SG", "ST2364.SG"), ("OLV071.SG", "ST2043.SG"),
                                   ("OLV072.SG", "ST2354.SG"),
                                   ("CAN.012.SG", "ktg001.SG"), ("CAN.030.SG", "CAN.034.SG"),
                                   ("CAN.030.SG", "ktg001.SG"),
                                   ("UC12_25_alt.SG", "UC8_8173.SG"),
                                   ("I19393.AG", "I24663.AG")})
        self.assertEqual(seen, {k for k, v in merged.people.items() if person_networks(v) != ["jewish"]})
        self.assertTrue(seen.isdisjoint(merged.modern))
        self.assertEqual(len(seen), 14387)
        self.assertEqual(len(keys), 21906)
        self.assertEqual(len([r for r in reg_rows if r["kind"] == "observation"]), 21906)
        self.assertEqual({(r["a"], r["b"]) for r in reg_rows if r["kind"] == "hold"},
                         blocked | {
                             ("PCA0333.SG", "PCA0386.SG"),
                             ("BSB004.AG", "KLK002.AG"),
                             ("BQ4623.AG", "BQ4625.AG"),
                             ("M21.TW", "M24_Wd.TW"),
                             ("NAG012.AG.SG", "NAG038.AG.SG"),
                         })
        self.assertEqual({who for who in seen if "jewish" in person_networks(merged.people[who])},
                         {r["id"] for r in table(result["identities.tsv"])})

    def test_lineage_calls_and_limits(self):
        result = self.base_result
        counts = table(result[lineages.COUNTS])
        totals = [sum(int(r[k]) for r in counts) for k in
                  ("people","any_reported","y_reported","mt_reported","any_unflagged",
                   "y_unflagged","mt_unflagged","missing_calls","held_pairs")]
        self.assertEqual(totals, [14387,12609,7172,11468,10503,5592,10016,3146,34])
        calls = {(r["person"],r["system"]): r for name in lineages.STUDY71_WEST_EURASIAN_ROOTS_NETWORKS
                 for r in map(json.loads, result[lineages.path(name)].splitlines())
                 if r["kind"] == "observation" and r["method"] == "archive"}
        self.assertNotIn(("QED-7.SG","Y"), calls)
        self.assertIsNone(calls["IRN23.TW","mt"]["branch"])
        self.assertEqual(calls["IRN23.TW","Y"]["support"], "uncertain")
        self.assertEqual(calls["I21116.AG","Y"]["version"], "12.03")
        self.assertEqual(calls["I21116.AG","mt"]["branch"], "R0a2")
        self.assertIsNone(calls["I21116.AG","mt"]["tree"])
        self.assertEqual(calls["I21116.AG","mt"]["flags"], [])
        self.assertIn("PROVISIONAL_PASS", calls["I1293.AG","Y"]["flags"])
        self.assertTrue(calls["I24237.AG","mt"]["flags"])
        self.assertEqual(calls["BOE003.AG","Y"]["branch"], "J")
        self.assertIn("J1b*", calls["BOE003.AG","Y"]["flags"][0])
        self.assertFalse(calls["BOE003.AG","mt"]["flags"])

    def test_changed_lineage_label(self):
        self.change_table("context/pacific/people.tsv", lambda rows: rows[0].update(mt_haplo="H"),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError, "Archive lineage mismatch"):
            assemble(self.core_files)

    def test_changed_public_archive(self):
        self.change_table(lineages.PACIFIC_INPUTS, lambda rows: rows[0].update(sha256="0"*64),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError, "annotation provenance"):
            assemble(self.core_files)

    def test_changed_lineage_extract(self):
        self.core_files[lineages.ARCHIVE] += b"altered"
        with self.assertRaisesRegex(ValueError, "annotation extract"):
            assemble(self.core_files)
        del self.core_files[lineages.ARCHIVE]
        with self.assertRaisesRegex(ValueError, "Incomplete regional lineage inputs"):
            assemble(self.core_files)

    def test_earlier_regional_release_and_offline_integrity(self):
        result = self.core_result
        prior = dict(self.core_files)
        for name in full.TABLES:
            del prior[name]
        del prior[lineages.ARCHIVE], prior[lineages.PACIFIC_INPUTS]
        prior["manifest.tsv"] = tsv([r for r in table(prior["manifest.tsv"]) if r["file"] in prior])
        for name, data in assemble(prior).items():
            if name not in ("checksums.tsv","README.md","manifest.tsv"):
                self.assertEqual(result[name],data,name)
        with TemporaryDirectory() as d:
            root = Path(d)
            publish(root, result)
            target = root / "current" / lineages.MAPPING
            target.write_bytes(target.read_bytes().replace(b"IRN23.TW", b"unreviewed"))
            with self.assertRaisesRegex(ValueError, "regional_lineages"):
                verify(root / "current")

    def test_five_panel_mapping_and_earlier_release(self):
        result = self.base_result
        # Stripped-Jewish-handoff and legacy-union checks run on the fast 5-panel core fixture
        core_prior = {k: v for k, v in self.core_files.items() if k not in full.TABLES}
        core_prior["manifest.tsv"] = tsv([r for r in table(core_prior["manifest.tsv"]) if r["file"] in core_prior])
        for name, data in assemble(core_prior).items():
            if name not in {"README.md", "checksums.tsv", "manifest.tsv"}:
                self.assertEqual(self.core_result[name], data, name)
        # Canonical mode on current 32-panel release emits standalone deduplicated merged lineages with zero mapping rows
        c_head, *c_rows = map(json.loads, result[full.MAPPING].splitlines())
        target = self.base_merged
        self.assertEqual(c_head, dict(kind="lineages", schema=1, release=target.digest))
        self.assertFalse([r for r in c_rows if r["kind"] == "mapping"])
        self.assertEqual(len([r for r in c_rows if r["kind"] == "observation"]), 22040)
        self.assertEqual(len([r for r in c_rows if r["kind"] == "hold"]), 39)
        # Legacy mode (without maps.tsv) rejects pair_policy and evidence layers, and without them preserves union mapping rows
        no_maps = {k: v for k, v in self.files.items() if k != "maps.tsv"}
        with self.assertRaisesRegex(ValueError, "Pair validation requires canonical maps"):
            assemble(no_maps)
        no_maps_legacy = dict(no_maps)
        no_maps_legacy["manifest.tsv"] = tsv([
            {k: v for k, v in r.items() if k != "pair_policy"}
            for r in table(no_maps["manifest.tsv"])
        ])
        with self.assertRaisesRegex(ValueError, "Evidence layers require maps.tsv"):
            assemble(no_maps_legacy)
        legacy_res = self.core_result
        self.assertTrue(legacy_res[full.MAPPING].startswith(legacy_res[lineages.MAPPING]))
        mapping = json.loads(legacy_res[full.MAPPING].splitlines()[-1])
        source, ltarget = (parsed(legacy_res[n+".jsonl"])[1] for n in ("jewish", "merged"))
        self.assertEqual(mapping["network"], "jewish")
        self.assertEqual(mapping["source_release"], source.digest)
        self.assertEqual(mapping["target_release"], ltarget.digest)
        self.assertEqual(mapping["people"], {w: w for w in source.people})
        self.assertEqual(mapping["source_sha256"], digest(legacy_res["membership.tsv"]))
        reports = table(result[full.COUNTS])
        self.assertEqual([int(reports[-1][k]) for k in
            ("people","any_reported","any_unflagged","distinct_records","exports","held_pairs")],
            [14475,12689,10573,22040,22492,39])

    def test_jewish_companions(self):
        result = self.base_result
        records = []
        for panel, (_, path) in full.BINDINGS.items():
            header, *calls = map(json.loads, result[full.BASE + path].splitlines())
            self.assertEqual(header["release"], parsed(result[panel])[1].digest)
            self.assertEqual(len(calls), 586)
            records.append(calls)
        self.assertEqual(*records)
        people = {r["id"]: r for r in table(result[full.BASE + "people.tsv"])}
        for r in records[0]:
            if r["system"] == "Y":
                self.assertEqual(people[r["person"]]["sex"], "M")
            self.assertNotIn(r["branch"], ("..","n/a (<2x)"))
        archive = {(r["person"], r["system"]): r for r in records[0] if r["method"] == "archive"}
        supp = {(r["person"], r["system"]): r for r in records[0] if r["method"] == "markers"}
        self.assertEqual(supp["SB604.SG", "Y"]["branch"], "J-ZS4306")
        self.assertEqual(supp["SB604.SG", "Y"]["support"], "supported")
        self.assertEqual(supp["SB676.SG", "Y"]["branch"], "E-FGC56002")
        self.assertEqual(supp["SB676.SG", "Y"]["support"], "supported")
        self.assertTrue(archive["I14853.AG","mt"]["flags"])
        self.assertEqual(archive["I13867.AG","mt"]["branch"], "K1a1b1a")
        self.assertEqual(archive["ROQ12","mt"]["branch"], "K1a1b1a")
        self.assertEqual(archive["ROQ12","mt"]["flags"], [])
        self.assertNotIn(("ROQ12","Y"), archive)
        self.assertEqual(archive["ROQ4","Y"]["branch"], "G-PH1944*(xG-Y286694,G-Y107250)")
        self.assertIsNone(archive["ROQ4","Y"]["tree"])
        self.assertEqual(archive["SB605.SG","mt"]["branch"], "H5c2")
        self.assertEqual(archive["SB605.SG","mt"]["flags"], [])
        self.assertNotIn(("SB605.SG","Y"), archive)
        self.assertEqual(archive["SB676.SG","mt"]["branch"], "H3w")
        self.assertEqual(archive["SB676.SG","mt"]["flags"], [])
        self.assertIsNone(archive["SB604.SG","Y"]["branch"])
        self.assertEqual(archive["SB604.SG","Y"]["flags"], [])
        self.assertIsNone(archive["SB676.SG","Y"]["branch"])
        self.assertEqual(archive["SB676.SG","Y"]["flags"], [])
        # 64 unresolved archive (person, system) calls + 2 archive-blank Y placeholders on SB604.SG/SB676.SG (resolved by supplemental markers)
        self.assertEqual(sum(r["branch"] is None for r in records[0]), 66)

    def test_changed_shared_call(self):
        self.change_table(full.BASE+"lineage_observations.tsv", lambda rows:
                          next(r for r in rows if r["person"]=="I21116.AG").update(branch="Other"),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError, "Jewish observations"):
            assemble(self.core_files)

    def test_changed_companion_binding(self):
        self.change_table(full.BASE+"lineage_bindings.tsv",
                          lambda rows: rows[1].update(family="pedigrees.jsonl"),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError, "Outdated lineage binding"):
            assemble(self.core_files)

    def test_changed_family_lineage_claim(self):
        self.change_table(full.BASE+"lineage_connections.tsv", lambda rows:
                          rows[0].update(mt="label_only"),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError, "Jewish comparison disagreement"):
            assemble(self.core_files)

    def test_incomplete_lineage_handoff(self):
        del self.core_files[full.BASE+"erfurt_labels.tsv"]
        self.core_files["manifest.tsv"] = tsv([r for r in table(self.core_files["manifest.tsv"]) if r["file"] in self.core_files])
        with self.assertRaisesRegex(ValueError, "Incomplete Jewish lineage handoff"):
            assemble(self.core_files)

    def test_extended_release(self):
        # Verify the 5-panel core fixture, pre-maps.tsv legacy milestone, and immediately preceding canonical release;
        # set VERIFY_ALL_ARCHIVES=1 to replay all frozen historical release directories.
        for sha in (CORE_5_PANEL, LEGACY_28_V0, PREV_CANONICAL):
            folder = HERE / "releases" / sha
            self.assertEqual(verify(folder), folder.name)
        if os.environ.get("VERIFY_ALL_ARCHIVES") == "1":
            for sha in ARCHIVED_RELEASES:
                folder = HERE / "releases" / sha
                self.assertEqual(verify(folder), folder.name)
        prev29_s57 = HERE / "releases" / PREV_CANONICAL
        result = self.base_result
        index_text = result["README.md"].decode()
        self.assertNotIn(" addition\n", index_text)
        self.assertIn("## Companion files by panel", index_text)
        self.assertIn("canonical-registry-v1", index_text)
        merged = self.base_merged
        before = parsed((prev29_s57 / "merged.jsonl").read_bytes())[1]
        self.assertTrue(all(merged.people[k]["master_id"] == r["master_id"] for k, r in before.people.items()))
        self.assertEqual((len(merged.people), len(merged.links), len(merged.roots), len(merged.entries)), (14475, 7706, 14175, 1918))
        self.assertTrue(set(before.links) <= set(merged.links))
        header, *records = map(json.loads, result["context/merged/projection.jsonl"].splitlines())
        self.assertEqual(header["release"], merged.digest)
        self.assertEqual(sum(len(r.get("observations", {})) + len(r.get("crosswalk", {})) for r in records), 14549)
        # Verify preserved pre-Norwich archives, ROQ12 + ROQ12xROQ2 arm, direct Norwich entries, and Norwich cohort leads
        old_main = parsed(result["archive/jewish-erfurt-tarrega.jsonl"])[1]
        old_exp = parsed(result["archive/jewish-exploratory-erfurt-tarrega.jsonl"])[1]
        cur_main = parsed(result["jewish.jsonl"])[1]
        cur_exp = parsed(result["alternatives/jewish-exploratory.jsonl"])[1]
        self.assertEqual((len(old_main.people), len(old_main.links)), (379, 139))
        self.assertEqual((len(old_exp.people), len(old_exp.links)), (379, 144))
        self.assertEqual((len(cur_main.people), len(cur_main.links), len(cur_main.entries)), (383, 197, 1918))
        self.assertEqual((len(cur_exp.people), len(cur_exp.links), len(cur_exp.entries)), (383, 367, 1918))
        merged_peds = self.base_merged_peds
        roq12_arms = [r for r in merged_peds if r["kind"] == "arm" and {r["a"], r["b"]} == {"ROQ12", "ROQ2"}]
        self.assertEqual(len(roq12_arms), 1)
        self.assertEqual(roq12_arms[0]["evidence"], "screen_segment")
        leads = {r["genetic_id"]: r["disposition"] for r in table(result["context/jewish/norwich_leads.tsv"])}
        self.assertEqual(leads["SB696.SG"], "retained_research_lead")
        self.assertEqual(leads["SB604.SG"], "admitted")
        self.assertEqual(leads["SB606.SG"], "excluded_archived_duplicate")
        self.assertEqual(leads["SB671.SG"], "excluded_archived_duplicate")
        for r in table(result["context/middle_east/iran_lineages.tsv"]):
            self.assertEqual(r["status"], "review_only")
            calls = list(map(json.loads, result[lineages.path("middle_east")].splitlines()))
            self.assertTrue(all(c["branch"] is None and c["flags"] for c in calls
                                if c.get("person") == r["person"]))

    def test_carpathian_migration_panel_and_safeguards(self):
        result = self.base_result
        cm_rows = list(map(json.loads, result[lineages.path("carpathian_migration")].splitlines()))
        cm_calls = {(r["person"], r["system"]): r for r in cm_rows if r["kind"] == "observation"}
        cm_holds = {(r["a"], r["b"]) for r in cm_rows if r["kind"] == "hold"}
        # Cross-publication Kunpeszér duplicate hold preserved in lineages and pedigrees
        self.assertEqual(cm_holds, {("KFP-7.SG", "KUP004.AG")})
        merged = self.base_merged
        # 29 Jewish-arm profiles remain owned solely by jewish
        for who in ("MGS110.AG", "MGS115.AG", "TGH058.AG", "OBT-56.SG"):
            self.assertEqual(person_networks(merged.people[who]), ["jewish"])
        # Shared arm-free profile KFP-7.SG carries both panel memberships
        self.assertEqual(person_networks(merged.people["KFP-7.SG"]), ["carpathian_migration", "jewish"])
        # Unannotated Tisza Avar pair SZOD1-829.SG x TMH-199.SG is present in merged links
        self.assertIn(("SZOD1-829.SG", "TMH-199.SG"), {tuple(sorted((l.a, l.b))) for l in merged.links})
        # Stage 3 diploid-validated cross-site leads are preserved in merged pedigrees
        merged_peds = self.base_merged_peds
        for pair in ({"CGG_2_018927.SG", "MGS231.AG"}, {"HMSZ-231.SG", "SP-2.SG"}):
            hits = [r for r in merged_peds if r["kind"] == "arm" and {r["a"], r["b"]} == pair]
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["evidence"], "lead")
            self.assertTrue(hits[0]["source"].startswith("carpathian_migration/"))
        # Sex-unknown profile AGY-75.SG carries no Y call and sex="?" in pedigrees
        self.assertNotIn(("AGY-75.SG", "Y"), cm_calls)
        cm_peds = [json.loads(l) for l in result["context/carpathian_migration/pedigrees.jsonl"].splitlines()]
        self.assertEqual(next(r for r in cm_peds if r.get("person") == "AGY-75.SG")["sex"], "?")
        # PROVISIONAL_PASS burial A1821.AG carries conservative lineage flag
        self.assertIn("PROVISIONAL_PASS", cm_calls["A1821.AG", "mt"]["flags"])
        # Archive literal "NA" mtDNA label on A1825.AG is conservatively normalized to uncertain null branch
        self.assertIsNone(cm_calls["A1825.AG", "mt"]["branch"])
        self.assertEqual(cm_calls["A1825.AG", "mt"]["support"], "uncertain")
        # Representative tamper check for the shared standard Adaptive Kinship main_windows validator branch
        self.change_table("context/carpathian_migration/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["pair_role"] == "focal").update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "carpathian_migration window"):
            assemble(self.files)

    def test_aegean_ba_and_iron_age_nw_panels_and_safeguards(self):
        result = self.base_result
        merged = self.base_merged
        # Study 41 Bronze Age Aegean/Anatolia: 203 people, 30 links, 0 holds, 0 overlaps
        ab_panel = parsed(result["aegean_anatolia_ba.jsonl"])[1]
        self.assertEqual((len(ab_panel.people), len(ab_panel.links)), (203, 30))
        ab_rows = list(map(json.loads, result[lineages.path("aegean_anatolia_ba")].splitlines()))
        self.assertEqual({(r["a"], r["b"]) for r in ab_rows if r["kind"] == "hold"}, set())
        self.assertIn(("MYG003.AG", "MYG005.AG"), {tuple(sorted((l.a, l.b))) for l in merged.links})
        # Study 42 Iron Age NW/Central Europe: 1,188 people, 136 links, 9 holds, 2 Stage 3 leads
        nw_panel = parsed(result["iron_age_nw_europe.jsonl"])[1]
        self.assertEqual((len(nw_panel.people), len(nw_panel.links)), (1188, 136))
        nw_rows = list(map(json.loads, result[lineages.path("iron_age_nw_europe")].splitlines()))
        nw_calls = {(r["person"], r["system"]): r for r in nw_rows if r["kind"] == "observation"}
        nw_holds = {(r["a"], r["b"]) for r in nw_rows if r["kind"] == "hold"}
        self.assertEqual(len(nw_holds), 9)
        self.assertIn(("CGG_2_019201.SG", "VK582.SG"), nw_holds)
        self.assertIn(("UKR089.SG", "UKR091.SG"), nw_holds)
        # Shared arm-free profile R11550.SG carries both iron_age_nw_europe and jewish memberships
        self.assertEqual(person_networks(merged.people["R11550.SG"]), ["iron_age_nw_europe", "jewish"])
        # Stage 3 diploid-validated Scandinavian cross-site leads are preserved in merged pedigrees
        merged_peds = self.base_merged_peds
        for pair in ({"CGG_2_105934.SG", "CGG_2_106749.SG"}, {"CGG_2_106718.SG", "CGG_2_107501.SG"}):
            hits = [r for r in merged_peds if r["kind"] == "arm" and {r["a"], r["b"]} == pair]
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["evidence"], "lead")
            self.assertTrue(hits[0]["source"].startswith("iron_age_nw_europe/"))
        # Aneuploid karyotypes and rCRS mtDNA label are conservatively flagged without automatic grouping
        self.assertNotIn(("CGG_2_023676.SG", "Y"), nw_calls)
        self.assertNotIn(("CGG_2_107480.SG", "Y"), nw_calls)
        self.assertTrue(any("XXY" in fl for fl in nw_calls["CGG_2_023676.SG", "mt"]["flags"]))
        self.assertTrue(any("XYY" in fl for fl in nw_calls["CGG_2_107480.SG", "mt"]["flags"]))
        self.assertIsNone(nw_calls["PCA0472.SG", "mt"]["branch"])
        self.assertEqual(nw_calls["PCA0472.SG", "mt"]["support"], "uncertain")
        self.assertIn("Archive mtDNA label rCRS", nw_calls["PCA0472.SG", "mt"]["flags"])

    def test_supplemental_lineage_standard_and_safeguards(self):
        result = self.base_result
        supp_path = "context/supplemental/prjeb53564_mt.tsv"
        supp_sha = digest(result[supp_path])
        all_obs = [
            r for name in lineages.MEDIEVAL_NW_NETWORKS
            for r in map(json.loads, result[lineages.path(name)].splitlines())
            if r["kind"] == "observation"
        ]
        supp_obs = {r["person"]: r for r in all_obs if r["method"] == "markers" and r["system"] == "mt"}
        supp_y_obs = {r["person"]: r for r in all_obs if r["method"] == "markers" and r["system"] == "Y"}
        arch_obs = {(r["person"], r["system"]): r for r in all_obs if r["method"] == "archive"}
        # 117 PRJEB53564 mt recoveries + 1 Study 66 LAK009.AG Y recovery in MEDIEVAL_NW_NETWORKS
        self.assertEqual(len(supp_obs), 117)
        self.assertEqual(set(supp_y_obs), {"LAK009.AG"})
        self.assertEqual((supp_y_obs["LAK009.AG"]["branch"], supp_y_obs["LAK009.AG"]["support"]), ("I-Z58", "supported"))
        self.assertEqual(sum(r["support"] == "supported" and not r["flags"] for r in supp_obs.values()), 103)
        self.assertEqual(sum(r["support"] == "reported" and not r["flags"] for r in supp_obs.values()), 12)
        self.assertEqual(sum(r["support"] == "uncertain" and r["flags"] == ["LOW_QC"] for r in supp_obs.values()), 2)
        # Raw blank AADR archive records remain untouched alongside supplemental marker records
        for who, expected_branch, expected_support, expected_flags in (
            ("R11109.SG", "X2m'n", "supported", []),
            ("R9919.SG", "U4a2", "supported", []),
            ("R10668.SG", "H20", "reported", []),
            ("R10474.SG", "H3ak", "uncertain", ["LOW_QC"]),
        ):
            self.assertIsNone(arch_obs[who, "mt"]["branch"])
            self.assertEqual(arch_obs[who, "mt"]["support"], "uncertain")
            rec = supp_obs[who]
            self.assertEqual((rec["branch"], rec["support"], rec["flags"]),
                             (expected_branch, expected_support, expected_flags))
            self.assertEqual((rec["source_sha256"], rec["tree"], rec["version"]),
                             (supp_sha, "PhyloTree", "17.3"))
            self.assertEqual(rec["markers"]["build"], "rCRS")
        # Multi-origin mt and Y projections declare explicit origins (including audited Y crosswalk)
        proj_rows = [json.loads(l) for l in result["context/merged/projection.jsonl"].splitlines()[1:]
                     if json.loads(l)["kind"] == "project"]
        by_sys = {r["system"]: r for r in proj_rows}
        self.assertEqual(len(by_sys["Y"]["observations"]), 5173)
        self.assertEqual(len(by_sys["Y"]["crosswalk"]), 270)
        self.assertEqual(len(by_sys["Y"]["origins"]), 3)
        self.assertEqual(len(by_sys["mt"]["observations"]), 9106)
        self.assertEqual(len(by_sys["mt"]["origins"]), 3)
        # Both Norwich BAM-derived Y calls (SB604.SG J-ZS4306, SB676.SG E-FGC56002) enter Y projection
        self.assertIn("J-ZS4306", by_sys["Y"]["observations"].values())
        self.assertIn("E-FGC56002", by_sys["Y"]["observations"].values())
        # Fail-closed guard: unlisted manual-Y values still trigger the review flag even with ignore_library_y_manual=True
        fake_row = dict(genetic_id="SB676.SG", master_id="SB676", assay="Shotgun", sex="M",
                        y="..", y_isogg="..", y_manual="UNLISTED_MANUAL_Y", mt="H3w",
                        assessment="Pass", warnings="..")
        fake_y = next(r for r in lineages.observations("SB676.SG", fake_row, ignore_library_y_manual=True)
                      if r["system"] == "Y")
        self.assertEqual(fake_y["flags"], ["Review manual Y annotation UNLISTED_MANUAL_Y"])
        # Tampering with supplemental identity, assay, digest, or marker provenance fails verification
        main_panels = {n: parsed(result[f"{n}.jsonl"])[1]
                       for n in (*lineages.STUDY71_WEST_EURASIAN_ROOTS_NETWORKS, "jewish")}
        for i, (mutate, pattern) in enumerate((
            (lambda rows: next(r for r in rows if r["genetic_id"] == "R11109.SG").update(master_id="WRONG"),
             "Supplemental identity or assay mismatch"),
            (lambda rows: next(r for r in rows if r["genetic_id"] == "R11109.SG").update(assay="1240k"),
             "Supplemental identity or assay mismatch"),
            (lambda rows: next(r for r in rows if r["genetic_id"] == "R11109.SG").update(source_sha256="bad"),
             "Invalid supplemental source_sha256"),
            (lambda rows: next(r for r in rows if r["genetic_id"] == "R11109.SG").update(callable_ref=".."),
             "Missing supplemental marker provenance"),
        )):
            saved = dict(self.files)
            self.change_table(supp_path, mutate)
            with self.assertRaisesRegex(ValueError, pattern):
                if i == 0:
                    assemble(self.files)
                else:
                    supplemental.load(self.files, main_panels, table)
            self.files = saved

    def test_medieval_med_and_medieval_nw_panels_and_safeguards(self):
        result = self.base_result
        merged = self.base_merged
        # Study 44 High/Late Medieval Mediterranean: 170 people, 11 links, 0 holds, 1 shared jewish profile
        mm_panel = parsed(result["medieval_mediterranean.jsonl"])[1]
        self.assertEqual((len(mm_panel.people), len(mm_panel.links)), (170, 11))
        mm_rows = list(map(json.loads, result[lineages.path("medieval_mediterranean")].splitlines()))
        self.assertEqual({(r["a"], r["b"]) for r in mm_rows if r["kind"] == "hold"}, set())
        self.assertEqual(person_networks(merged.people["I20571.AG"]), ["jewish", "medieval_mediterranean"])
        self.assertIn(("LP114_3.TW", "LP114_4.TW"), {tuple(sorted((l.a, l.b))) for l in merged.links})
        self.assertIn(("I13835.AG", "I13837.AG"), {tuple(sorted((l.a, l.b))) for l in merged.links})
        # Study 45 Medieval/Early Modern NW Europe: 879 people, 50 links, 11 Sint-Truiden cross-pub holds
        mnw_panel = parsed(result["medieval_nw_europe.jsonl"])[1]
        self.assertEqual((len(mnw_panel.people), len(mnw_panel.links)), (879, 50))
        mnw_rows = list(map(json.loads, result[lineages.path("medieval_nw_europe")].splitlines()))
        mnw_holds = {(r["a"], r["b"]) for r in mnw_rows if r["kind"] == "hold"}
        self.assertEqual(len(mnw_holds), 11)
        self.assertIn(("OLV021.SG", "ST0162.SG"), mnw_holds)
        self.assertIn(("OLV058.SG", "ST2363.SG"), mnw_holds)
        self.assertIn(("ST0027.SG", "ST2101.SG"), {tuple(sorted((l.a, l.b))) for l in merged.links})
        # Norwich Jewish well burials remain outside medieval_nw_europe ownership
        self.assertEqual(person_networks(merged.people["SB605.SG"]), ["jewish"])
        self.assertEqual(person_networks(merged.people["SB604.SG"]), ["jewish"])
        # Shared arm-free profile KOS006.SG carries both jewish and medieval_nw_europe memberships
        self.assertEqual(person_networks(merged.people["KOS006.SG"]), ["jewish", "medieval_nw_europe"])

    def test_north_africa_and_steppe_altai_panels_and_safeguards(self):
        result = self.base_result
        merged = self.base_merged
        # Study 47A Maghreb/Canaries: 47 people, 0 links, 3 sparse <22-chr holds, 1 Stage 3 lead (gun005 x gun008)
        mc_panel = parsed(result["maghreb_canaries.jsonl"])[1]
        self.assertEqual((len(mc_panel.people), len(mc_panel.links)), (47, 0))
        mc_peds = [json.loads(l) for l in result["context/maghreb_canaries/pedigrees.jsonl"].splitlines()]
        mc_leads = {(r["a"], r["b"]) for r in mc_peds if r.get("evidence") == "lead"}
        self.assertEqual(mc_leads, {("gun005.SG", "gun008.SG")})
        self.assertEqual(person_networks(merged.people["gun011.SG"]), ["jewish", "maghreb_canaries"])
        # Study 47B Kulubnarti Nubia: 65 people, 4 links, 0 holds, 3 Stage 3 leads
        nk_panel = parsed(result["nubia_kulubnarti.jsonl"])[1]
        self.assertEqual((len(nk_panel.people), len(nk_panel.links)), (65, 4))
        nk_peds = [json.loads(l) for l in result["context/nubia_kulubnarti/pedigrees.jsonl"].splitlines()]
        nk_leads = {tuple(sorted((r["a"], r["b"]))) for r in nk_peds if r.get("evidence") == "lead"}
        self.assertEqual(nk_leads, {("I18518.AG", "I6336.AG"), ("I18521.AG", "I18522.AG"), ("I6324.AG", "I6336.AG")})
        # Study 48 Steppe/Altai: 280 people, 18 links, 0 focal holds, 17 shared jewish profiles
        sa_panel = parsed(result["steppe_altai.jsonl"])[1]
        self.assertEqual((len(sa_panel.people), len(sa_panel.links)), (280, 18))
        self.assertEqual(person_networks(merged.people["MJ-56.SG"]), ["steppe_altai"])
        self.assertEqual(person_networks(merged.people["BSB002.AG"]), ["iron_age_kazakhstan"])
        self.assertIn(("BGD001.AG", "I30387.TW"), {tuple(sorted((l.a, l.b))) for l in merged.links})
        self.assertEqual(person_networks(merged.people["SMV001.AG"]), ["jewish", "steppe_altai"])

    def test_oceania_isea_and_americas_panels_and_safeguards(self):
        result = self.base_result
        merged = self.base_merged
        pac_panel = parsed(result["pacific.jsonl"])[1]
        # Study 50 oceania_isea: 182 profiles disjoint from pacific.jsonl, 55 links, 0 holds
        oc_panel = parsed(result["oceania_isea.jsonl"])[1]
        self.assertEqual((len(oc_panel.people), len(oc_panel.links)), (182, 55))
        self.assertTrue(oc_panel.people.keys().isdisjoint(pac_panel.people.keys()))
        oc_rows = list(map(json.loads, result[lineages.path("oceania_isea")].splitlines()[1:]))
        oc_calls = {(r["person"], r["system"]): r for r in oc_rows if r["kind"] == "observation"}
        self.assertEqual({(r["a"], r["b"]) for r in oc_rows if r["kind"] == "hold"}, set())
        # Feldman multi-branch pathPhynder Y edge is conservatively flagged uncertain; single Y and clean mt are reported
        self.assertIsNone(oc_calls["APN001.A0101.TF1.1", "Y"]["branch"])
        self.assertEqual(oc_calls["APN001.A0101.TF1.1", "Y"]["support"], "uncertain")
        self.assertTrue(any("Multi-branch pathPhynder Y edge" in fl for fl in oc_calls["APN001.A0101.TF1.1", "Y"]["flags"]))
        self.assertEqual(oc_calls["SIG002.A_merged", "Y"]["branch"], "O2a2b2a")
        self.assertEqual(oc_calls["SIG002.A_merged", "Y"]["flags"], [])
        self.assertEqual(oc_calls["APN001.A0101.TF1.1", "mt"]["branch"], "B4a1a1")
        self.assertEqual(oc_calls["APN001.A0101.TF1.1", "mt"]["flags"], [])
        # Study 50 americas: 1,223 profiles, 159 regionally-stable links, 1 audited Chincha hold
        am_panel = parsed(result["americas.jsonl"])[1]
        self.assertEqual((len(am_panel.people), len(am_panel.links)), (1223, 159))
        am_rows = list(map(json.loads, result[lineages.path("americas")].splitlines()[1:]))
        am_calls = {(r["person"], r["system"]): r for r in am_rows if r["kind"] == "observation"}
        am_holds = {(r["a"], r["b"]) for r in am_rows if r["kind"] == "hold"}
        self.assertEqual(am_holds, {("UC12_25_alt.SG", "UC8_8173.SG")})
        self.assertNotIn(("UC12_25_alt.SG", "UC8_8173.SG"), {tuple(sorted((l.a, l.b))) for l in merged.links})
        # Sirak sex-unknown profile I22456.AG.TW carries no Y call and flags provisional mt label 'C (likely C1)'
        self.assertNotIn(("I22456.AG.TW", "Y"), am_calls)
        self.assertIsNone(am_calls["I22456.AG.TW", "mt"]["branch"])
        self.assertEqual(am_calls["I22456.AG.TW", "mt"]["support"], "uncertain")
        self.assertTrue(any("Provisional mt assignment" in fl for fl in am_calls["I22456.AG.TW", "mt"]["flags"]))
        self.assertEqual(am_calls["I11217.AG", "mt"]["flags"], ["damage.ds.half=0.028"])

    def test_study51_sarmatian_wielbark_and_kazakh_elite_nomads_safeguards(self):
        result = self.base_result
        merged = self.base_merged
        # Study 51 sarmatian_wielbark: 192 unowned profiles (MDH-342_MNT excluded as duplicate of CGG_2_021898.SG), 7 links, 70 arms
        sw_panel = parsed(result["sarmatian_wielbark.jsonl"])[1]
        self.assertEqual((len(sw_panel.people), len(sw_panel.links)), (192, 7))
        self.assertNotIn("MDH-342_MNT", merged.people)
        self.assertIn("CGG_2_021898.SG", merged.people)
        self.assertIn("PL085", sw_panel.people)
        # Collective Grave 20 (PL040/PL041/PL042) distinct females with distinct mtDNA
        sw_rows = list(map(json.loads, result[lineages.path("sarmatian_wielbark")].splitlines()[1:]))
        sw_calls = {(r["person"], r["system"]): r for r in sw_rows if r["kind"] == "observation"}
        self.assertEqual({sw_calls[g, "mt"]["branch"] for g in ("PL040", "PL041", "PL042")}, {"U4a2", "H11a", "H6a1a"})
        # Provisional mt '(?)' (PL065/PL085), Schmutzi warning (PL048), and inconclusive Y (MDH-405_MNT) are conservatively flagged
        self.assertEqual(sw_calls["PL048", "mt"]["branch"], "J1c8a")
        self.assertIn("Schmutzi=0.08", sw_calls["PL048", "mt"]["flags"])
        self.assertIsNone(sw_calls["PL065", "mt"]["branch"])
        self.assertEqual(sw_calls["PL065", "mt"]["support"], "uncertain")
        self.assertTrue(any("H2a5 (?)" in fl for fl in sw_calls["PL065", "mt"]["flags"]))
        self.assertIsNone(sw_calls["PL085", "mt"]["branch"])
        self.assertEqual(sw_calls["PL085", "mt"]["support"], "uncertain")
        self.assertIsNone(sw_calls["MDH-405_MNT", "Y"]["branch"])
        self.assertEqual(sw_calls["MDH-405_MNT", "Y"]["support"], "uncertain")
        # Stage-2 validated cross-cemetery lead AND-145_MNT x MIJ-4_MNT present in merged pedigrees
        merged_peds = self.base_merged_peds
        and_mij = [r for r in merged_peds if r["kind"] == "arm" and {r["a"], r["b"]} == {"AND-145_MNT", "MIJ-4_MNT"}]
        self.assertEqual(len(and_mij), 1)
        self.assertEqual(and_mij[0]["evidence"], "lead")
        self.assertTrue(and_mij[0]["source"].startswith("sarmatian_wielbark/"))
        # Study 51 kazakh_elite_nomads: 43 unowned profiles (BIR003/BIR007 excluded), 1 link, 5 arms, BIR002 x SHI002 excluded
        ke_panel = parsed(result["kazakh_elite_nomads.jsonl"])[1]
        self.assertEqual((len(ke_panel.people), len(ke_panel.links)), (43, 1))
        self.assertNotIn("BIR003", merged.people)
        self.assertNotIn("BIR007", merged.people)
        self.assertIn("I3867.SG", merged.people)
        self.assertIn("DA17.SG", merged.people)
        ke_rows = list(map(json.loads, result[lineages.path("kazakh_elite_nomads")].splitlines()[1:]))
        ke_calls = {(r["person"], r["system"]): r for r in ke_rows if r["kind"] == "observation"}
        self.assertIsNone(ke_calls["ESZ009", "mt"]["branch"])
        self.assertEqual(ke_calls["ESZ009", "mt"]["support"], "uncertain")
        ke_arms = {pair_reviews.pair(r): r["evidence"] for r in map(json.loads,
                   result["context/kazakh_elite_nomads/pedigrees.jsonl"].splitlines()) if r["kind"] == "arm"}
        self.assertEqual(ke_arms, {
            ("BIR004", "BIR005"): "lead",
            ("BIR004", "BIR006"): "lead",
            ("BKB002", "BKB003"): "lead",
            ("BRE016", "BRE027"): "lead",
            ("ESZ011", "ESZ012"): "recorded",
        })
        current = {pair_reviews.pair(r): r for r in merged_peds if r["kind"] == "arm"}
        self.assertNotIn(("BIR002", "SHI002"), current)
        for k in ke_arms:
            if k == ("ESZ011", "ESZ012"):
                self.assertEqual((current[k]["evidence"], current[k]["parent"]), ("parent_child", "unknown"))
                self.assertTrue(current[k]["source"].startswith(pair_reviews.FAMILY + "/"))
            else:
                self.assertEqual(current[k]["evidence"], ke_arms[k])
                self.assertTrue(current[k]["source"].startswith("kazakh_elite_nomads/"))

    def test_study17_swahili_coast_and_study52_levant_modern_safeguards(self):
        result = self.base_result
        merged = self.base_merged
        # Study 17 swahili_coast: 76 unowned profiles, 5 links, 21 arms including sparse hold I19393.AG x I24663.AG
        sc_panel = parsed(result["swahili_coast.jsonl"])[1]
        self.assertEqual((len(sc_panel.people), len(sc_panel.links)), (76, 5))
        sc_rows = list(map(json.loads, result[lineages.path("swahili_coast")].splitlines()[1:]))
        sc_calls = {(r["person"], r["system"]): r for r in sc_rows if r["kind"] == "observation"}
        sc_holds = {(r["a"], r["b"]) for r in sc_rows if r["kind"] == "hold"}
        self.assertEqual(sc_holds, {("I19393.AG", "I24663.AG")})
        self.assertIn("PROVISIONAL_PASS", sc_calls["I8932.AG", "mt"]["flags"])
        self.assertIn("PROVISIONAL_PASS", sc_calls["I8932.AG", "Y"]["flags"])
        # Study 52 levant_modern alternative panel stays outside merged.jsonl while binding to 10 merged burials
        lm_panel = parsed(result["alternatives/levant_modern.jsonl"])[1]
        self.assertEqual((len(lm_panel.people), len(lm_panel.modern), len(lm_panel.entries), len(lm_panel.links)),
                         (10, 159, 25, 60))
        self.assertTrue(lm_panel.people.keys() <= merged.people.keys())
        self.assertTrue(lm_panel.modern.isdisjoint(merged.modern))
        self.assertNotIn("S_BedouinB-1.DG", lm_panel.modern)
        self.assertNotIn("S_BedouinB-2.DG", lm_panel.modern)
        # Removing levant_modern alternative leaves merged.jsonl identical
        without_lm = {k: v for k, v in self.files.items()
                      if k != "alternatives/levant_modern.jsonl" and not k.startswith("context/levant_modern/")}
        without_lm["manifest.tsv"] = tsv([r for r in table(self.files["manifest.tsv"]) if r["file"] in without_lm])
        self.assertEqual(assemble(without_lm)["merged.jsonl"], result["merged.jsonl"])
        # Tampering with levant_modern pedigree release fails verification
        change(self.files, LEVANT_MODERN_ROLES, lambda rows: rows[0].update(release="different"))
        with self.assertRaisesRegex(ValueError, "Outdated Levant modern"):
            assemble(self.files)

    def test_study54_slavic_period_safeguards(self):
        result = self.base_result
        merged = self.base_merged
        # Study 54 slavic_period: 492 deduplicated profiles, 335 links (295 main + 40 tv_only), 339 arms (4 Stage-2 leads)
        sp_panel = parsed(result["slavic_period.jsonl"])[1]
        self.assertEqual((len(sp_panel.people), len(sp_panel.links)), (492, 335))
        # Refuted .janno Relation_To=identical typos retain distinct individuals OBM004, NDW039, NDW118
        for pid in ("OBM004", "NDW039", "NDW118"):
            self.assertIn(pid, sp_panel.people)
        # Corrected inverted calendar bounds on PC2001 (634-776 CE)
        self.assertEqual(merged.people["PC2001"]["date"], "634-776 CE")
        sp_rows = list(map(json.loads, result[lineages.path("slavic_period")].splitlines()[1:]))
        sp_calls = {(r["person"], r["system"]): r for r in sp_rows if r["kind"] == "observation"}
        self.assertEqual({(r["a"], r["b"]) for r in sp_rows if r["kind"] == "hold"}, set())
        # Archive Questionable rows and mt-discordant replicate clusters carry conservative lineage flags
        self.assertTrue(any("QUESTIONABLE" in fl for fl in sp_calls["BBC035", "mt"]["flags"]))
        self.assertEqual(sp_calls["NDW157", "mt"]["flags"], ["mt_discordant_across_replicates"])
        self.assertEqual(sp_calls["PC1005", "Y"]["flags"], ["mt_discordant_across_replicates"])
        # Account for all 339 original pairs, including the two family layers.
        original = {pair_reviews.pair(r) for r in map(json.loads,
                    result["context/slavic_period/pedigrees.jsonl"].splitlines()) if r["kind"] == "arm"}
        self.assertEqual(len(original), 339)
        sp_arms = [r for r in self.base_merged_peds if r["kind"] == "arm" and pair_reviews.pair(r) in original]
        self.assertEqual(Counter((r["source"].split("/")[0], r["evidence"]) for r in sp_arms), {
            ("slavic_period", "screen_segment"): 219, ("slavic_period", "lead"): 4,
            (pair_reviews.STUDY67, "parent_child"): 67, (pair_reviews.FAMILY, "recorded"): 33,
            (pair_reviews.FAMILY, "parent_child"): 16,
        })
        sp_leads = {tuple(sorted((r["a"], r["b"]))) for r in sp_arms if r["evidence"] == "lead"}
        self.assertEqual(sp_leads, {
            ("NDW061", "SDN022"), ("NDW159", "SDN007"),
            ("NDW159", "SDN008"), ("NDW159", "SDN009"),
        })
        # Representative tamper check for the tv_only_windows validator branch
        self.change_table("context/slavic_period/tv_only_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "NDW008" and r["b"] == "NDW183").update(window="12:101.63:111.63"))
        with self.assertRaisesRegex(ValueError, "slavic_period tv_only window"):
            assemble(self.files)

    def test_punic_greek_med_panel_and_safeguards(self):
        result = self.base_result
        pg_rows = list(map(json.loads, result[lineages.path("punic_greek_med")].splitlines()))
        pg_holds = {(r["a"], r["b"]) for r in pg_rows if r["kind"] == "hold"}
        # Unannotated Etruscan Monteriggioni duplicate hold preserved in lineages and pedigrees
        self.assertEqual(pg_holds, {("EV19.SG", "EV7A.SG")})
        # Anchor profiles remain owned by mediterranean and Roman panels without regional duplication
        merged = self.base_merged
        self.assertEqual(person_networks(merged.people["I2201.AG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["I35325.TW"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["I7221.SG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["TAQ015.AG"]), ["roman_italy"])
        # Sex-unknown Monteriggioni profiles carry sex="?" in pedigrees
        pg_peds = [json.loads(l) for l in result["context/punic_greek_med/pedigrees.jsonl"].splitlines()]
        self.assertEqual(next(r for r in pg_peds if r.get("person") == "EV19.SG")["sex"], "?")

    def test_roman_anatolia_panel_and_safeguards(self):
        result = self.base_result
        an_rows = list(map(json.loads, result[lineages.path("roman_anatolia")].splitlines()))
        an_calls = {(r["person"], r["system"]): r for r in an_rows if r["kind"] == "observation"}
        an_holds = {(r["a"], r["b"]) for r in an_rows if r["kind"] == "hold"}
        self.assertEqual(an_holds, set())
        # Anchor profiles remain owned by mediterranean without regional duplication or cross-map bridges
        merged = self.base_merged
        self.assertEqual(person_networks(merged.people["NEV021.AG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["QED-2.SG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["QED-7.SG"]), ["jewish", "mediterranean"])
        # Normalized ASCII date on EphesosOctagonI.SG is preserved and printable
        self.assertTrue(merged.people["EphesosOctagonI.SG"]["date"].isprintable())
        self.assertIn("2180 ± 15 BP", merged.people["EphesosOctagonI.SG"]["date"])
        # Archive warning flag on I10429.AG is preserved conservatively
        self.assertTrue(any("mtcontam" in fl for fl in an_calls["I10429.AG", "mt"]["flags"]))

    def test_roman_balkans_panel_and_safeguards(self):
        result = self.base_result
        bk_rows = list(map(json.loads, result[lineages.path("roman_balkans")].splitlines()))
        bk_calls = {(r["person"], r["system"]): r for r in bk_rows if r["kind"] == "observation"}
        bk_holds = {(r["a"], r["b"]) for r in bk_rows if r["kind"] == "hold"}
        self.assertEqual(bk_holds, set())
        # Anchor profiles remain in their existing panels without regional duplication or cross-map bridges
        merged = self.base_merged
        self.assertEqual(person_networks(merged.people["I26709.AG"]), ["jewish", "mediterranean"])
        self.assertEqual(person_networks(merged.people["I26753.AG"]), ["jewish", "mediterranean"])
        self.assertEqual(person_networks(merged.people["I33809.TW"]), ["jewish"])
        self.assertEqual(person_networks(merged.people["I33893.TW"]), ["jewish"])
        self.assertEqual(person_networks(merged.people["ASZK-1.SG"]), ["jewish"])
        # PROVISIONAL_PASS Bulgaria burial CGG_2_018087.SG carries conservative lineage flag
        self.assertIn("PROVISIONAL_PASS", bk_calls["CGG_2_018087.SG", "mt"]["flags"])
        # Shared recorded Hvar arms owned once by roman_balkans in merged pedigrees
        merged_peds = self.base_merged_peds
        for pair in ({"I33810.TW", "I33886.TW"}, {"I33886.TW", "I33888.TW"}):
            hits = [r for r in merged_peds if r["kind"] == "arm" and {r["a"], r["b"]} == pair]
            self.assertEqual(len(hits), 1)
            self.assertTrue(hits[0]["source"].startswith("roman_balkans/"))

    def test_roman_italy_panel_and_safeguards(self):
        result = self.base_result
        it_rows = list(map(json.loads, result[lineages.path("roman_italy")].splitlines()))
        it_calls = {(r["person"], r["system"]): r for r in it_rows if r["kind"] == "observation"}
        it_holds = {(r["a"], r["b"]) for r in it_rows if r["kind"] == "hold"}
        self.assertEqual(it_holds, set())
        # R68.SG and VEN015.AG remain owned by mediterranean (not duplicated in roman_italy)
        merged = self.base_merged
        self.assertEqual(person_networks(merged.people["R68.SG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["VEN015.AG"]), ["jewish", "mediterranean"])
        # Sex-unknown Pesaro burial PF1.SG has no Y call and sex="?" in pedigrees
        self.assertNotIn(("PF1.SG", "Y"), it_calls)
        it_peds = [json.loads(l) for l in result["context/roman_italy/pedigrees.jsonl"].splitlines()]
        self.assertEqual(next(r for r in it_peds if r.get("person") == "PF1.SG")["sex"], "?")
        # PROVISIONAL_PASS Ripa_Bianca burial CGG_2_019380.SG carries conservative lineage flag
        self.assertIn("PROVISIONAL_PASS", it_calls["CGG_2_019380.SG", "mt"]["flags"])

    def test_roman_iberia_panel_and_safeguards(self):
        result = self.base_result
        ib_rows = list(map(json.loads, result[lineages.path("roman_iberia")].splitlines()))
        ib_calls = {(r["person"], r["system"]): r for r in ib_rows if r["kind"] == "observation"}
        ib_holds = {(r["a"], r["b"]) for r in ib_rows if r["kind"] == "hold"}
        self.assertEqual(ib_holds, {("I3983.AG", "I4054.AG"), ("ldo048.SG", "ldo249.SG"), ("ldo058.SG", "ldo263.SG")})
        # Provisional Carrión mtDNA ("possibly X2") and inconclusive male Y stay conservatively unresolved
        self.assertIsNone(ib_calls["I29762.TW", "mt"]["branch"])
        self.assertEqual(ib_calls["I29762.TW", "mt"]["support"], "uncertain")
        self.assertTrue(any("possibly X2" in fl for fl in ib_calls["I29762.TW", "mt"]["flags"]))
        self.assertIsNone(ib_calls["I37257.TW", "Y"]["branch"])
        self.assertEqual(ib_calls["I37257.TW", "Y"]["support"], "uncertain")
        # Release-expanded (>=1.5x) Carrión libraries carry conservative warning flags
        self.assertIn("release_expanded_ge1.5x", ib_calls["I36197.TW", "mt"]["flags"])
        # Shared recorded Miroiço pair R10499.SG x R10501.SG appears once in merged pedigrees (owned by roman_iberia)
        merged_peds = self.base_merged_peds
        miroico = [r for r in merged_peds if r["kind"] == "arm" and {r["a"], r["b"]} == {"R10499.SG", "R10501.SG"}]
        self.assertEqual(len(miroico), 1)
        self.assertTrue(miroico[0]["source"].startswith("roman_iberia/"))

    def test_steppe_panels_and_safeguards(self):
        result = self.base_result
        mn_calls = {(r["person"], r["system"]): r for r in map(json.loads, result[lineages.path("xiongnu_mongolia")].splitlines())
                    if r["kind"] == "observation"}
        kz_rows = list(map(json.loads, result[lineages.path("iron_age_kazakhstan")].splitlines()))
        kz_calls = {(r["person"], r["system"]): r for r in kz_rows if r["kind"] == "observation"}
        kz_holds = {(r["a"], r["b"]) for r in kz_rows if r["kind"] == "hold"}
        # Duplicate-skeleton hold MJ-51.SG x TAL003.AG is preserved in lineages and pedigrees
        self.assertEqual(kz_holds, {("MJ-51.SG", "TAL003.AG")})
        # Sex-unknown Karashoky-1 sibling KSH001.AG has no Y record and sex="?" in pedigrees
        self.assertNotIn(("KSH001.AG", "Y"), kz_calls)
        kz_peds = [json.loads(l) for l in result["context/iron_age_kazakhstan/pedigrees.jsonl"].splitlines()]
        self.assertEqual(next(r for r in kz_peds if r.get("person") == "KSH001.AG")["sex"], "?")
        # MERGE_PASS Xiongnu profiles carry conservative lineage flags
        for who in ("CHN003.AG", "CHN004.AG", "UGU002.AG"):
            self.assertIn("MERGE_PASS", mn_calls[who, "mt"]["flags"])

    def test_silk_road_panels_and_safeguards(self):
        result = self.base_result
        dulan_calls = {(r["person"], r["system"]): r for r in map(json.loads, result[lineages.path("dulan")].splitlines())
                       if r["kind"] == "observation"}
        xj_calls = {(r["person"], r["system"]): r for r in map(json.loads, result[lineages.path("xinjiang")].splitlines())
                    if r["kind"] == "observation"}
        # BB2012.SG AADR M / n/a (female) Y anomaly is conservatively flagged and unresolved
        self.assertIsNone(dulan_calls["BB2012.SG", "Y"]["branch"])
        self.assertEqual(dulan_calls["BB2012.SG", "Y"]["support"], "uncertain")
        self.assertTrue(any("n/a (female)" in fl for fl in dulan_calls["BB2012.SG", "Y"]["flags"]))
        # C390.AG MERGE_PASS is preserved and flagged conservatively
        self.assertIn("MERGE_PASS", xj_calls["C390.AG", "Y"]["flags"])
        self.assertIn("MERGE_PASS", xj_calls["C390.AG", "mt"]["flags"])
        # Sex-unknown Xinjiang burial C3631.AG carries no Y observation and sex="?" in pedigrees
        self.assertNotIn(("C3631.AG", "Y"), xj_calls)
        xj_peds = [json.loads(l) for l in result["context/xinjiang/pedigrees.jsonl"].splitlines()]
        self.assertEqual(next(r for r in xj_peds if r.get("person") == "C3631.AG")["sex"], "?")
        # Representative tamper check for the Dulan main_pairs validator branch
        self.change_table("context/dulan/main_windows.tsv", lambda rows: rows[0].update(window="11:33.23:44.23"))
        with self.assertRaisesRegex(ValueError, "Dulan window"):
            assemble(self.files)

    def test_extended_reference_tampering(self):
        self.change_table("context/merged/trees.tsv", lambda rows: rows[0].update(parent="X"),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError, "Review input"):
            assemble(self.core_files)

    def test_date_hold_cannot_be_promoted(self):
        change(self.core_files, "context/lake_sevan/pedigrees.jsonl",
               lambda rows: next(r for r in rows if r.get("evidence") == "hold").update(evidence="recorded"))
        with self.assertRaisesRegex(ValueError, "Family evidence"):
            assemble(self.core_files)

    def test_iron_age_cohort(self):
        self.change_table("context/mediterranean/additions.tsv", lambda rows: rows.pop(),
                          files=self.core_files)
        with self.assertRaisesRegex(ValueError, "Iron Age roster"):
            assemble(self.core_files)

    def test_last_good_generation(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            ready = self.core_result
            self.assertTrue(publish(root, ready))
            old = (root / "current").resolve()
            self.assertFalse(publish(root, ready))
            # A real source edit must change the generation without replacing the old one.
            change(self.core_files, "archive/jewish-original.jsonl",
                   lambda rows: rows[0].update(name="Changed"))
            new = assemble(self.core_files)
            self.assertTrue(publish(root, new))
            self.assertNotEqual(old, (root / "current").resolve())
            verify(old)
            self.core_files["pacific.jsonl"] += b"invalid"
            with self.assertRaises(ValueError):
                publish(root, assemble(self.core_files))
            verify(root / "current", new)

    def test_only_commits_and_new_panel_quarantine(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            for repo in ("genetic-network-discovery", "adna-cross-site-kinship", "jewish-genetics"):
                folder = root / repo
                folder.mkdir()
                def git(*args):
                    subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                                    "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null",
                                    *args], cwd=folder, check=True, stdout=subprocess.DEVNULL)
                git("init", "-q", "-b", "main")
                for row in table(self.files["manifest.tsv"]):
                    if row["repository"] == repo and row["role"] != "additional":
                        dest = folder / row["path"]
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(self.files[row["file"]])
                git("add", ".")
                git("commit", "-qm", "Test fixture", "--allow-empty")
            first = collect(root)
            new_file = folder / "trial/outputs/panel.jsonl"
            new_file.parent.mkdir(parents=True)
            new_file.write_bytes(first["pacific.jsonl"])
            self.assertEqual(first, collect(root))
            git("add", ".")
            git("commit", "-qm", "Add test panel")
            second = assemble(collect(root))
            self.assertIn("additional/jewish-genetics/trial.jsonl", second)
            self.assertEqual(self.base_result["merged.jsonl"].splitlines()[1:],
                             second["merged.jsonl"].splitlines()[1:])

    def test_generic_poseidon_observations_adapter(self):
        # Generic poseidon_observations handles clean, missing, multi-branch, and provisional '(?)' calls
        male_row = {
            "sex": "M", "assessment": "Pass", "assay": "1240K",
            "mt": "H2a5 (?)", "y": "R1a;R1a1a", "warnings": "ANGSD=0.06",
        }
        calls = {
            r["system"]: r for r in lineages.poseidon_observations(
                "PL048", male_row, source="Poseidon 2026_Test 1.0.0", source_sha256="a" * 64,
            )
        }
        self.assertIsNone(calls["mt"]["branch"])
        self.assertEqual(calls["mt"]["support"], "uncertain")
        self.assertEqual(calls["mt"]["flags"], ["ANGSD=0.06", "Provisional mt assignment: H2a5 (?)"])
        self.assertIsNone(calls["Y"]["branch"])
        self.assertEqual(calls["Y"]["support"], "uncertain")
        self.assertEqual(calls["Y"]["flags"], ["ANGSD=0.06", "Multi-branch Y assignment: R1a;R1a1a"])

        clean_female = {
            "sex": "F", "assessment": "Pass", "assay": "Shotgun",
            "mt": "U4a2", "y": "NA", "warnings": "..",
        }
        f_calls = list(lineages.poseidon_observations(
            "PL040", clean_female, source="Poseidon 2026_Test 1.0.0", source_sha256="b" * 64,
        ))
        self.assertEqual(len(f_calls), 1)
        self.assertEqual(f_calls[0]["system"], "mt")
        self.assertEqual(f_calls[0]["branch"], "U4a2")
        self.assertEqual(f_calls[0]["support"], "reported")
        self.assertEqual(f_calls[0]["flags"], [])

        # Fail-closed on female carrying a non-missing Y call or unapproved assessment
        with self.assertRaisesRegex(ValueError, "Y record"):
            list(lineages.poseidon_observations(
                "BAD_F", {**clean_female, "y": "R1a"}, source="s", source_sha256="c" * 64,
            ))
        with self.assertRaisesRegex(ValueError, "status"):
            list(lineages.poseidon_observations(
                "BAD_A", {**clean_female, "assessment": "FAIL"}, source="s", source_sha256="c" * 64,
            ))

    def test_y_crosswalk_and_multi_origin_y_projection(self):
        result = self.base_result
        cw_path = "context/merged/y_crosswalk.tsv"
        cw_rows = table(result[cw_path])
        mapped = [r for r in cw_rows if r["status"] == "mapped"]
        unmapped = [r for r in cw_rows if r["status"] == "unmapped"]
        self.assertEqual((len(mapped), len(unmapped)), (270, 46))
        proj_rows = [json.loads(l) for l in result["context/merged/projection.jsonl"].splitlines()[1:]
                     if json.loads(l)["kind"] == "project"]
        y_proj = next(r for r in proj_rows if r["system"] == "Y")
        self.assertEqual(y_proj["crosswalk_source"], cw_path)
        self.assertEqual(y_proj["crosswalk_sha256"], digest(result[cw_path]))
        self.assertEqual(len(y_proj["observations"]), 5173)
        self.assertEqual(len(y_proj["crosswalk"]), 270)
        self.assertTrue(set(y_proj["observations"]).isdisjoint(y_proj["crosswalk"]))
        # Verify origins include exact AADR, exact non-AADR/Poseidon (tree=None), and Norwich BAM markers
        origins = {(o["method"], o["support"], o["tree"], o["version"]) for o in y_proj["origins"]}
        self.assertEqual(origins, {
            ("archive", "reported", None, None),
            ("archive", "reported", "YFull", "12.03"),
            ("markers", "supported", "YFull", "12.03"),
        })
        # Exact Sirak/Carrion/Tarrega/Ghalichi/Gretzinger labels enter observations; Schuetz/Golubinski/ROQ4/Gretzinger ISOGG enter crosswalk
        self.assertIn("E-CTS9507", y_proj["observations"].values())
        self.assertIn("E-Y231455", y_proj["observations"].values())
        self.assertIn("I1", y_proj["observations"].values())
        self.assertIn("G-PH1944", y_proj["crosswalk"].values())
        self.assertIn("R-YP1269", y_proj["crosswalk"].values())
        self.assertIn("I-Y6634", y_proj["crosswalk"].values())
        self.assertIn("R-Y2608", y_proj["crosswalk"].values())
        self.assertIn("I-CTS10228", y_proj["crosswalk"].values())
        self.assertIn("DRH031/Y", {r["observation_id"] for r in unmapped})
        # Conservatively unmapped profiles stay out of both observations and crosswalk
        all_y_keys = set(y_proj["observations"]) | set(y_proj["crosswalk"])
        for row in unmapped:
            k = digest(json.dumps([row["source_sha256"], row["observation_id"]], separators=(",", ":")).encode())
            self.assertNotIn(k, all_y_keys)
        # Tampering with pinned crosswalk fails verification
        saved = dict(self.files)
        self.change_table(cw_path, lambda rows: rows[0].update(target_branch="R-M269"))
        with self.assertRaisesRegex(ValueError, "Review input"):
            assemble(self.files)
        self.files = saved

    def test_canonical_registry_v1_and_evidence_layers(self):
        result = self.base_result
        merged_rows, merged = self.base_merged_rows, self.base_merged
        header = merged_rows[0]
        self.assertEqual(header["schema"], 1)
        self.assertEqual(header["protocol"], "canonical-registry-v1")
        self.assertEqual(header["maps"]["jewish"], "grch37_jewish_imputed")
        self.assertEqual(header["maps"]["slavic_period"], "grch37_1240k_std")
        self.assertTrue(all("source_networks" in p and "networks" not in p for p in merged.people.values()))
        self.assertTrue(all("map_id" in r for r in merged_rows[1:] if r["kind"] in ("link", "entry")))
        mem_rows = {r["id"]: r for r in table(result["membership.tsv"])}
        self.assertEqual(mem_rows["I24517.AG"]["map_id"], "grch37_pacific_offset")
        self.assertEqual(mem_rows["BGD001.AG"]["map_id"], "grch37_1240k_std")

        def add_evidence(files, name, map_id, records, *, register_map=True):
            copy = dict(files)
            raw = "".join(json.dumps(r, sort_keys=True) + "\n" for r in [
                dict(kind="evidence_layer", schema=1, name=f"Test {name}", build="GRCh37", min_cm="4", map_id=map_id),
                *records,
            ]).encode()
            dest = f"evidence/{name}.jsonl"
            copy[dest] = raw
            manifest = table(copy["manifest.tsv"])
            manifest.append(dict(name=name, role="evidence", repository="adna-cross-site-kinship",
                                 path=f"test/{name}.jsonl", file=dest, revision="0"*40,
                                 bytes=len(raw), sha256=digest(raw)))
            copy["manifest.tsv"] = tsv(manifest)
            if register_map:
                mrows = table(copy["maps.tsv"])
                mrows.append(dict(source=name, map_id=map_id, method="test_evidence", notes="synthetic test"))
                copy["maps.tsv"] = tsv(mrows)
            return copy

        # Synthetic evidence-layer guard tests run on the 5-panel canonical fixture so all 7 fail-closed paths stay O(1).
        core_rows, core_merged = parsed(self.core_canonical_result["merged.jsonl"])
        existing_link = next(r for r in core_rows[1:] if r["kind"] == "link" and r["network"] == "middle_east")
        same_map = add_evidence(self.core_canonical_base, "steppe_seam_test", "grch37_1240k_std", [
            dict(kind="person_check", id="I1946.AG", master_id="I1946", assay=core_merged.people["I1946.AG"]["assay"]),
            dict(kind="link", a="AH1.SG", b="AH2.SG",
                 span=[1, 1000000, 20000000, "5.0", "25.0"], ref="seam_bridge_1"),
            dict(kind="link", a=existing_link["a"], b=existing_link["b"],
                 span=existing_link["span"], ref="dup_same_segment"),
            dict(kind="arm", a="AH1.SG", b="AH2.SG", evidence="lead",
                 copy="unknown", markers=100000, parent="unknown", detection=None, source="stage3_seam"),
            dict(kind="arm", a="AH1.SG", b="I21116.AG", evidence="hold",
                 copy="unknown", markers=50000, parent="unknown", detection=None, source="synthetic_hold"),
        ])
        ev_res = assemble(same_map)
        ev_merged = parsed(ev_res["merged.jsonl"])[1]
        self.assertEqual(len(ev_merged.links), len(core_merged.links) + 1)
        self.assertIn(("AH1.SG", "AH2.SG"), {tuple(sorted((l.a, l.b))) for l in ev_merged.links})
        ev_peds = [json.loads(l) for l in ev_res[MERGED_ROLES].splitlines() if json.loads(l)["kind"] == "arm"]
        self.assertTrue(any({r["a"], r["b"]} == {"AH1.SG", "AH2.SG"} and r["evidence"] == "lead" for r in ev_peds))
        ev_lins = [json.loads(l) for l in ev_res[full.MAPPING].splitlines()[1:]]
        self.assertIn(("AH1.SG", "I21116.AG"), {(r["a"], r["b"]) for r in ev_lins if r["kind"] == "hold"})
        ev_counts = {r["name"]: r for r in table(ev_res["counts.tsv"])}
        self.assertEqual((ev_counts["steppe_seam_test"]["role"], int(ev_counts["steppe_seam_test"]["segments"])),
                         ("evidence", 2))
        with TemporaryDirectory() as d:
            root = Path(d)
            publish(root, ev_res)
            self.assertEqual(verify(root / "current"), digest(ev_res["checksums.tsv"]))

        # Cross-map guard still blocks joining grch37_1240k_std onto active pacific or jewish endpoints
        bad_pacific = add_evidence(self.core_canonical_base, "bad_pac", "grch37_1240k_std", [
            dict(kind="link", a="I24517.AG", b="AH1.SG",
                 span=[2, 1000000, 20000000, "5.0", "25.0"], ref="cross_map"),
        ])
        with self.assertRaisesRegex(ValueError, "genetic maps"):
            assemble(bad_pacific)

        bad_jewish = add_evidence(self.core_canonical_base, "bad_jew", "grch37_1240k_std", [
            dict(kind="link", a="I14850.AG", b="AH1.SG",
                 span=[2, 1000000, 20000000, "5.0", "25.0"], ref="cross_map"),
        ])
        with self.assertRaisesRegex(ValueError, "genetic maps"):
            assemble(bad_jewish)

        # Held-pair guard blocks any evidence link crossing a reviewed hold
        bad_hold = add_evidence(self.core_canonical_base, "bad_hold", "grch37_1240k_std", [
            dict(kind="link", a="IRN23.TW", b="IRN25.TW",
                 span=[2, 1000000, 20000000, "5.0", "25.0"], ref="across_hold"),
        ])
        with self.assertRaisesRegex(ValueError, "held pair"):
            assemble(bad_hold)

        # Missing maps.tsv entry, unknown endpoint, and mismatched person_check all fail closed
        no_map = add_evidence(self.core_canonical_base, "unmapped_ev", "grch37_1240k_std", [
            dict(kind="link", a="AH1.SG", b="AH2.SG",
                 span=[1, 1000000, 20000000, "5.0", "25.0"], ref="x"),
        ], register_map=False)
        with self.assertRaisesRegex(ValueError, "Missing maps.tsv"):
            assemble(no_map)

        bad_id = add_evidence(self.core_canonical_base, "bad_id", "grch37_1240k_std", [
            dict(kind="link", a="NO_SUCH_PERSON", b="AH1.SG",
                 span=[1, 1000000, 20000000, "5.0", "25.0"], ref="x"),
        ])
        with self.assertRaisesRegex(ValueError, "Unknown or reserved"):
            assemble(bad_id)

        bad_check = add_evidence(self.core_canonical_base, "bad_check", "grch37_1240k_std", [
            dict(kind="person_check", id="I1946.AG", master_id="WRONG_MASTER"),
            dict(kind="link", a="AH1.SG", b="AH2.SG",
                 span=[1, 1000000, 20000000, "5.0", "25.0"], ref="x"),
        ])
        with self.assertRaisesRegex(ValueError, "Master ID mismatch"):
            assemble(bad_check)

    def test_study56_viking_scandinavia_and_evidence_layers(self):
        result = self.base_result
        merged = self.base_merged
        vk_panel = parsed(result["viking_scandinavia.jsonl"])[1]
        self.assertEqual((len(vk_panel.people), len(vk_panel.links)), (575, 22))
        self.assertEqual(len(table(result["context/merged/trees.tsv"])), 7031)
        # Disjoint Viking-Age cohort + Trelleborg shared pit lot both present
        for who in ("CGG_2_106832.SG", "CGG_2_106833.SG", "VK279.SG", "wes056.SG"):
            self.assertEqual(person_networks(merged.people[who]), ["viking_scandinavia"])
        # Active links from viking_scandinavia and all three role: evidence layers enter merged.jsonl
        link_pairs = {tuple(sorted((l.a, l.b))) for l in merged.links}
        for pair in (
            ("DAV-A8.SG", "DAV-A9.SG"),              # viking_scandinavia
            ("TAQ005.AG", "TAQ015.AG"),              # pan_mediterranean
            ("BSB002.AG", "MJ-56.SG"),               # steppe_danube
            ("KDS-138_MNT", "CGG_2_021922.SG"),      # steppe_danube
            ("VK144.SG", "VK279.SG"),                # viking_seams
            ("VK20.SG", "wes056.SG"),                # viking_seams
        ):
            self.assertIn(tuple(sorted(pair)), link_pairs)
        # Cross-library mixture hold PCA0333.SG x PCA0386.SG propagates into merged pedigrees and lineages
        merged_peds = [r for r in self.base_merged_peds if r["kind"] == "arm"]
        self.assertTrue(any(
            {r["a"], r["b"]} == {"PCA0333.SG", "PCA0386.SG"} and r["evidence"] == "hold"
            for r in merged_peds
        ))
        merged_lins = [json.loads(l) for l in result[full.MAPPING].splitlines()[1:]]
        self.assertIn(("PCA0333.SG", "PCA0386.SG"), {(r["a"], r["b"]) for r in merged_lins if r["kind"] == "hold"})
        reg_lins = [json.loads(l) for l in result[lineages.MAPPING].splitlines()[1:]]
        self.assertIn(("PCA0333.SG", "PCA0386.SG"), {(r["a"], r["b"]) for r in reg_lins if r["kind"] == "hold"})
        # Tampering with viking_scandinavia focal window fails verification
        self.change_table("context/viking_scandinavia/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "DAV-A8.SG" and r["b"] == "DAV-A9.SG").update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "viking_scandinavia window"):
            assemble(self.files)

    def test_study57_isolated_connected_sweeps_evidence_layer(self):
        result = self.base_result
        merged = self.base_merged
        counts = {r["name"]: r for r in table(result["counts.tsv"])}
        s57 = counts["isolated_connected_sweeps"]
        self.assertEqual(s57["role"], "evidence")
        self.assertEqual((int(s57["historical"]), int(s57["linked_pairs"]), int(s57["segments"])), (102, 64, 454))
        link_pairs = {tuple(sorted((l.a, l.b))) for l in merged.links}
        for pair in (
            ("CGG_2_018917.SG", "MGS054.AG"),        # Cifer-Pac <-> Modling 94.7 km
            ("CSP002.AG", "NUR002.AG"),              # Kaspan-6 -> AKB001[11] 566.1 km
            ("BIY007.AG", "I30387.TW"),              # Omsk Sargat 45.2 km
            ("BRE001.AG", "BRE020.AG"),              # Berel cross-panel seam
            ("CGG_2_023659.SG", "CGG_2_023698.SG"),  # Hallstatt Jura merge
            ("PCA0031.SG", "PCA0059.SG"),            # Kowalewko rescue
            ("NDW084", "NDW158"),                    # Niederwuensch H1c UDG=minus rescue
            ("I17412.AG", "I19384.AG"),              # Mtwapa rescue
        ):
            self.assertIn(tuple(sorted(pair)), link_pairs)
        # Arm-only legacy-map and caveat pairs remain in pedigrees.jsonl without merged.jsonl links
        merged_arms = {
            tuple(sorted((r["a"], r["b"]))): r
            for r in self.base_merged_peds
            if r["kind"] == "arm"
        }
        for pair in (
            ("QED-2.SG", "QED-4.SG"),
            ("I18470.AG", "I18481.AG"),
            ("NDW015", "NDW079"),
            ("NDW015", "NDW195"),
            ("DA57.SG", "DA58.SG"),
            ("I17409.AG", "I19401.AG"),
        ):
            pk = tuple(sorted(pair))
            self.assertNotIn(pk, link_pairs)
            self.assertIn(pk, merged_arms)
            self.assertEqual(merged_arms[pk]["evidence"], "lead")
            self.assertTrue(merged_arms[pk]["source"].startswith("isolated_connected_sweeps/"))

    def test_studies58_59_60_central_europe_and_pontic_volga(self):
        result = self.base_result
        merged = self.base_merged
        for pname, n_people, n_links in (
            ("central_europe_steppe_ba", 746, 293),
            ("central_europe_neolithic_ca", 704, 161),
            ("pontic_volga_steppe_ba", 813, 137),
        ):
            p = parsed(result[f"{pname}.jsonl"])[1]
            self.assertEqual((len(p.people), len(p.links)), (n_people, n_links))
            self.assertIn(f"context/{pname}/trios.tsv", result)
        # Disjoint profiles (incl. retained opposite-sex Mesolithic WHG pair GFW001/GFW007 & collapsed-dup reps)
        for who, owner in (
            ("OTTM_156.AG.SG", "central_europe_steppe_ba"),
            ("BK9.SG", "central_europe_steppe_ba"),
            ("GFW001.AG", "central_europe_neolithic_ca"),
            ("GFW007.AG", "central_europe_neolithic_ca"),
            ("KO1.AG", "central_europe_neolithic_ca"),
            ("I6728.SG", "pontic_volga_steppe_ba"),
            ("Pocrovca1.SG", "pontic_volga_steppe_ba"),
        ):
            self.assertEqual(person_networks(merged.people[who]), [owner])
        # XYY male BK9.SG is flagged conservatively without a Y observation
        ceba_calls = {
            (r["person"], r["system"]): r
            for r in map(json.loads, result[lineages.path("central_europe_steppe_ba")].splitlines())
            if r["kind"] == "observation"
        }
        self.assertNotIn(("BK9.SG", "Y"), ceba_calls)
        self.assertTrue(any("XYY" in fl for fl in ceba_calls["BK9.SG", "mt"]["flags"]))
        # Key cross-site, tv_only, and Stage-2 Tier-3 links from Studies 58, 59, and 60 enter merged.jsonl
        link_pairs = {tuple(sorted((l.a, l.b))) for l in merged.links}
        for pair in (
            ("RISE1170.SG", "RISE1250.SG"),          # Study 58 Koszyce x Sandomierz GAC
            ("I7200.AG", "I14189.AG"),               # Study 58 Praha-Jinonice/Zahradnictvi
            ("GFW001.AG", "GFW007.AG"),              # Study 59 Gross Fredenwalde Mesolithic WHG 1.0d
            ("I16551.AG", "I29888.TW"),              # Study 59 Polgar-Nagy-Kasziba x Polgar-Csoszhalom
            ("I11840.AG", "I6728.SG"),               # Study 60 Samara Yamnaya hub
            ("I6408.SG", "I6737.SG"),                # Study 60 Khvalynsk-2 FRE-offset Tier-3 rescue
            ("NIK001.AG", "VOR003.SG"),              # Study 60 Yaroslavl Fatyanovo cross-pub
        ):
            self.assertIn(tuple(sorted(pair)), link_pairs)
        # Tampering with a Study 60 Tier-1 window fails verification
        self.change_table("context/pontic_volga_steppe_ba/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "I11840.AG" and r["b"] == "I6728.SG").update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "pontic_volga_steppe_ba window"):
            assemble(self.files)

    def test_study61_network_sweep_32panel_evidence_layer(self):
        result = self.base_result
        merged = self.base_merged
        counts = {r["name"]: r for r in table(result["counts.tsv"])}
        s61 = counts["network_sweep_32panel"]
        self.assertEqual(s61["role"], "evidence")
        self.assertEqual((int(s61["historical"]), int(s61["linked_pairs"]), int(s61["segments"])), (63, 31, 79))
        link_pairs = {tuple(sorted((l.a, l.b))) for l in merged.links}
        for pair in (
            ("ATS001.AG", "DA39.SG"),                # Atsyn-Am <-> Gol Mod 2 348.4 km Xiongnu
            ("CGG_2_023678.SG", "CGG_2_023691.SG"),  # Hallstatt Jura expansion
            ("I19117.AG", "I25535.AG"),              # Uelgi <-> Karanayevo 205.1 km Urals
            ("C3314.AG", "C3315.AG"),                # Caishichang 1st-degree
            ("PCA0051.SG", "PCA0059.SG"),            # Kowalewko 3-sister triad
            ("I7249.SG", "I7278.SG"),                # Brandýsek 160-yr C14
            ("Aes1.AG", "Aes12.AG"),                 # Aesch dolmen merge
            ("I11933.AG", "I21843.AG"),              # Polgár-Ferenci-hát merge
            ("I32851.TW", "I32868.TW"),              # Evdyk-1 Yamnaya
            ("BRC004_Brucken", "BRC025_Brucken"),    # Brücken UDG=minus
        ):
            self.assertIn(tuple(sorted(pair)), link_pairs)
        # Collapsed local-peer false positive (Barc) stays excluded from merged links and arms
        merged_arms = {
            tuple(sorted((r["a"], r["b"]))): r
            for r in self.base_merged_peds
            if r["kind"] == "arm"
        }
        self.assertNotIn(("I13833.AG.TW", "I13836.AG.TW"), link_pairs)
        # Arm-only legacy-map and caveat pairs remain in pedigrees.jsonl without merged.jsonl links
        for pair in (
            ("I19117.AG", "I32779.TW"),
            ("MK5001.AG", "VS5001.AG"),
            ("I14618.AG", "I14620.AG"),
            ("I19323.AG", "R11536.SG"),
        ):
            pk = tuple(sorted(pair))
            self.assertNotIn(pk, link_pairs)
            self.assertIn(pk, merged_arms)
            self.assertEqual(merged_arms[pk]["evidence"], "lead")
            self.assertTrue(merged_arms[pk]["source"].startswith("network_sweep_32panel/"))

    def test_study62_ostorf_tangermunde_diploid_evidence_layer(self):
        result = self.base_result
        merged = self.base_merged
        counts = {r["name"]: r for r in table(result["counts.tsv"])}
        s62 = counts["ostorf_tangermunde_diploid"]
        self.assertEqual(s62["role"], "evidence")
        self.assertEqual((int(s62["historical"]), int(s62["linked_pairs"]), int(s62["segments"])), (3, 3, 45))
        ost3_tgm9 = [l for l in merged.links if tuple(sorted((l.a, l.b))) == ("OST003.AG", "TGM009.AG")]
        ost2_tgm9 = [l for l in merged.links if tuple(sorted((l.a, l.b))) == ("OST002.AG", "TGM009.AG")]
        ost2_ost3 = [l for l in merged.links if tuple(sorted((l.a, l.b))) == ("OST002.AG", "OST003.AG")]
        self.assertEqual(len(ost3_tgm9), 10)
        self.assertEqual(len(ost2_tgm9), 9)
        self.assertEqual(len(ost2_ost3), 27)  # 1 Study 59 tv_only chr14 + 26 Study 62 diploid >=8 cM
        # Study 61's over-bridged chr11:52-115 cM pseudo-haploid span is superseded by diploid chr11:63.44-79.66 cM
        chr11_o3_t9 = [l for l in ost3_tgm9 if l.span.chrom == 11]
        self.assertEqual(len(chr11_o3_t9), 1)
        self.assertLess(float(chr11_o3_t9[0].span.end_cm) - float(chr11_o3_t9[0].span.start_cm), 20.0)
        merged_arms = {
            tuple(sorted((r["a"], r["b"]))): r
            for r in self.base_merged_peds
            if r["kind"] == "arm"
        }
        for pk in (("OST002.AG", "TGM009.AG"), ("OST003.AG", "TGM009.AG")):
            self.assertIn(pk, merged_arms)
            self.assertEqual(merged_arms[pk]["evidence"], "screen_segment")
            self.assertTrue(merged_arms[pk]["source"].startswith("ostorf_tangermunde_diploid/"))
        # Supplemental BAM-recovered mtDNA attaches H1 to blank-archive OST001.AG
        self.assertIn("context/supplemental/study62_ostorf_mt.tsv", result)
        ost1_obs = [
            json.loads(ln) for ln in result["context/merged/lineages.jsonl"].decode().splitlines()
            if '"person":"OST001.AG"' in ln and '"system":"mt"' in ln
        ]
        self.assertEqual(len(ost1_obs), 2)
        self.assertTrue(any(r["method"] == "markers" and r["branch"] == "H1" and r["support"] == "reported" for r in ost1_obs))

    def test_study64_global_coverage_expansion_panels_and_safeguards(self):
        result = self.base_result
        merged = self.base_merged
        expected_panels = (
            ("mainland_se_asia", 60, 5),
            ("oceania_australia_ext", 61, 0),
            ("sub_saharan_africa", 74, 0),
            ("south_caucasus", 336, 49),
            ("east_asia_tibet_sw", 320, 54),
            ("east_asia_plains_ne_jp_kr", 351, 52),
            ("south_asia_himalayas", 203, 26),
            ("siberia_far_east", 443, 57),
            ("central_asia_bmac_steppe", 355, 13),
        )
        for pname, n_people, n_links in expected_panels:
            p = parsed(result[f"{pname}.jsonl"])[1]
            self.assertEqual((len(p.people), len(p.links)), (n_people, n_links))
            self.assertIn(f"context/{pname}/distant_leads.tsv", result)
            self.assertIn(f"context/{pname}/seam_leads.tsv", result)
            # Surface-pass panels must contain strictly within-site links (0 cross-site links)
            roster = {r["genetic_id"]: r for r in table(result[f"context/{pname}/people.tsv"]) if r["group"] == "focal"}
            for lk in p.links:
                self.assertEqual(roster[lk.a]["site"], roster[lk.b]["site"])
        # Package-scoped Poseidon NAT002_ss (south_caucasus) and AADR NAT002.SG (east_asia_plains_ne_jp_kr) coexist cleanly
        self.assertEqual(person_networks(merged.people["NAT002_ss"]), ["south_caucasus"])
        self.assertEqual(person_networks(merged.people["NAT002.SG"]), ["east_asia_plains_ne_jp_kr"])
        self.assertEqual(merged.people["NAT002_ss"]["master_id"], "NAT002_ss")
        self.assertEqual(merged.people["NAT002.SG"]["master_id"], "NAT002")
        # Audited shared lots and empty skeletal codes (Zana.SG, TSV018_ss) are retained
        for who, owner in (
            ("KLD011_ss", "south_caucasus"), ("KLD016_ss", "south_caucasus"),
            ("TRB009_ss", "south_caucasus"), ("TRB013_ss", "south_caucasus"),
            ("TSH006_ss", "south_caucasus"), ("TSH007_ss", "south_caucasus"),
            ("Zana.SG", "south_caucasus"), ("TSV018_ss", "south_caucasus"),
            ("M21.TW", "east_asia_plains_ne_jp_kr"), ("M21_Wd.TW", "east_asia_plains_ne_jp_kr"),
        ):
            self.assertEqual(person_networks(merged.people[who]), [owner])
        # Aneuploid F (XXX) YPN020.SG is conservatively flagged without automatic grouping and sex="?" in pedigrees
        msea_calls = {
            (r["person"], r["system"]): r
            for r in map(json.loads, result[lineages.path("mainland_se_asia")].splitlines()[1:])
            if r["kind"] == "observation"
        }
        self.assertNotIn(("YPN020.SG", "Y"), msea_calls)
        self.assertIn("Archive sex annotation F (XXX)", msea_calls["YPN020.SG", "mt"]["flags"])
        msea_peds = [json.loads(l) for l in result["context/mainland_se_asia/pedigrees.jsonl"].splitlines()]
        self.assertEqual(next(r for r in msea_peds if r.get("person") == "YPN020.SG")["sex"], "?")
        # Poseidon Skourtanioti/Jia "can't call" / "unable to call" Y records stay conservatively unresolved
        sc_calls = {
            (r["person"], r["system"]): r
            for r in map(json.loads, result[lineages.path("south_caucasus")].splitlines()[1:])
            if r["kind"] == "observation"
        }
        for who in ("MUK001_ss", "TSV006_ss"):
            self.assertIsNone(sc_calls[who, "Y"]["branch"])
            self.assertEqual(sc_calls[who, "Y"]["support"], "uncertain")
        # Representative within-site links from Study 64 panels enter merged.jsonl
        link_pairs = {tuple(sorted((l.a, l.b))) for l in merged.links}
        for pair in (
            ("YPN003.SG", "YPN007.SG"),
            ("AG3001_ss", "AG3012-AG3013_ss"),
            ("C050.AG", "C208.AG"),
            ("95JJLM09.AG", "95JJLM10.AG"),
            ("I10000.AG", "I6554.AG"),
            ("DA334.SG", "DA335.SG"),
            ("I11519.AG", "I5604.AG"),
        ):
            self.assertIn(tuple(sorted(pair)), link_pairs)
        # Representative tamper check on a Study 64 window fails verification
        self.change_table("context/south_caucasus/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "AG3001_ss" and r["b"] == "AG3012-AG3013_ss").update(window="2:185.23:195.23"))
        with self.assertRaisesRegex(ValueError, "south_caucasus window"):
            assemble(self.files)

    def test_study64_global_expansion_evidence_layer(self):
        result = self.base_result
        merged = self.base_merged
        counts = {r["name"]: r for r in table(result["counts.tsv"])}
        s64e = counts["global_expansion_evidence"]
        self.assertEqual(s64e["role"], "evidence")
        self.assertEqual((int(s64e["historical"]), int(s64e["linked_pairs"]), int(s64e["segments"])), (130, 85, 582))
        for ctx in (
            "context/global_expansion_evidence/final_disposition.tsv",
            "context/global_expansion_evidence/stage2_global_summary.tsv",
            "context/global_expansion_evidence/local_sensitivity_summary.tsv",
            "context/global_expansion_evidence/trios_summary.tsv",
        ):
            self.assertIn(ctx, result)
        link_pairs = {tuple(sorted((l.a, l.b))) for l in merged.links}
        for pair in (
            ("R11653.SG", "R11713.SG"),          # Cross-panel Beniamin reunion (jewish x south_caucasus)
            ("THL002.SG", "YPN001.SG"),          # Mae Hong Son Log Coffin inter-valley
            ("THL002.SG", "YPN030.SG"),          # Mae Hong Son Log Coffin inter-valley
            ("RISE662.AG", "RISE683.SG"),        # Okunevo Okunev-Ulus <-> Uybat-5
            ("RISE516.SG", "RISE662.AG"),        # Okunevo Verkhny-Askiz <-> Okunev-Ulus
            ("I11752.AG", "I32499.TW"),          # Afanasievo Inskoy-Dol <-> Kamyshta-1 565.7 km
            ("I25161.AG", "I32819.TW"),          # Afanasievo Inskoy-Dol <-> Elo-1 185.1 km
            ("ARS007.AG", "ARS008.AG"),          # Arbulag-2007-9 <-> 10
            ("I13698.AG", "I14000.AG"),          # Bulgan Marzyn-Khutul <-> Kharuulyn-Gozgor
            ("DZN004_ss", "NDZ005_ss"),          # South Caucasus Zhinvali <-> Nedzikhi
            ("BZT001_ss", "VRS008_ss"),          # South Caucasus Bazaleti <-> Varsimaantkari
            ("DA248.SG", "DA341.SG"),            # Lake Baikal Shamanka-2 <-> Glazkovo
            ("STB001.AG", "mak026.SG"),          # Lake Baikal Zhigalovo <-> Makrushyno
            ("I10873.SG", "I10874.AG"),          # Shum Laka West/Central Africa rescue
            ("I10871.SG", "I10872.AG"),          # Shum Laka West/Central Africa rescue
            ("QLSZ1.AG", "QLSZ2.AG"),            # Qulongsazha rescue
            ("XingyiM18.SG", "XingyiM19.SG"),    # Xingyi rescue (AADR BCE/BP bug)
            ("I3260.AG", "I6900.AG"),            # Udegram 1st-degree rescue
            ("I7336.AG", "NEO229.SG"),           # Ust'-Belaya rescue (Irkutsk/Chukotka mixup)
        ):
            self.assertIn(tuple(sorted(pair)), link_pairs)
        # Confirmed cross-library bleed holds appear in both merged pedigrees and merged lineages
        merged_arms = {
            tuple(sorted((r["a"], r["b"]))): r
            for r in self.base_merged_peds
            if r["kind"] == "arm"
        }
        merged_lin_holds = {
            tuple(sorted((r["a"], r["b"])))
            for r in map(json.loads, result[full.MAPPING].splitlines()[1:])
            if r["kind"] == "hold"
        }
        for hp in (
            ("BSB004.AG", "KLK002.AG"),
            ("BQ4623.AG", "BQ4625.AG"),
            ("M21.TW", "M24_Wd.TW"),
            ("NAG012.AG.SG", "NAG038.AG.SG"),
        ):
            pk = tuple(sorted(hp))
            self.assertNotIn(pk, link_pairs)
            self.assertEqual(merged_arms[pk]["evidence"], "hold")
            self.assertTrue(merged_arms[pk]["source"].startswith("global_expansion_evidence/"))
            self.assertIn(pk, merged_lin_holds)
        # Excluded drift pockets, local-peer collapses, and withheld arm-only leads stay outside merged.jsonl
        for excluded in (
            ("FUT002.AG", "I4096.AG"),
            ("I13886.AG", "JpKo13.SG"),
            ("OAK013.AG", "flo011.SG"),
            ("GMGM1.SG", "L5209.AG.SG"),
            ("MH6.SG", "WPAH4.SG"),
            ("KMT002.SG", "M0831.SG"),
            ("I11048.AG.TW", "I20305.AG"),
            ("KK1.SG", "NEO281.SG"),
            ("NE30.AG", "NE4.AG"),
        ):
            self.assertNotIn(tuple(sorted(excluded)), link_pairs)
        # Monotonic arm-upgrade guard: attempting to downgrade screen_segment -> lead or override hold fails closed
        def downgrade_arm(rows):
            next(r for r in rows if r.get("kind") == "arm" and {r["a"], r["b"]} == {"BSB004.AG", "KLK002.AG"}).update(evidence="lead")
        bad_hold_override = dict(self.files)
        change(bad_hold_override, "evidence/global_expansion_evidence.jsonl", lambda rows: rows.append(
            dict(kind="arm", a="IRN23.TW", b="IRN25.TW", evidence="screen_segment",
                 copy="unknown", markers=50000, parent="unknown", detection=None, source="override_hold")
        ))
        with self.assertRaisesRegex(ValueError, "Conflicting evidence layer arm"):
            assemble(bad_hold_override)
        bad_downgrade = dict(self.files)
        change(bad_downgrade, "evidence/global_expansion_evidence.jsonl", lambda rows: rows.append(
            dict(kind="arm", a="YPN003.SG", b="YPN007.SG", evidence="lead",
                 copy="unknown", markers=50000, parent="unknown", detection=None, source="downgrade_seg")
        ))
        with self.assertRaisesRegex(ValueError, "Conflicting evidence layer arm"):
            assemble(bad_downgrade)

    def test_reconciled_source_replay(self):
        # Use the same historical inputs for both policies even after later releases.
        folder = HERE / "releases" / "d161a081d1996c69996ca11a00ab9d09109cf79f7b9546dd69ac3633483f0ad3"
        original = sources(folder)
        self.assertEqual(verify(folder), folder.name)
        manifest = table(original["manifest.tsv"])
        original["manifest.tsv"] = tsv([dict(m, pair_policy=pair_reviews.POLICY) for m in manifest])
        rebuilt = assemble(original)
        changed = {path for path, data in rebuilt.items()
                   if not (folder / path).exists() or (folder / path).read_bytes() != data}
        self.assertEqual(changed, {"manifest.tsv", MERGED_ROLES, pair_reviews.OUTPUT, "README.md", "checksums.tsv"})
        def arms(data):
            return {pair_reviews.pair(r): r for r in map(json.loads, data.splitlines()) if r["kind"] == "arm"}
        old, new = arms((folder / MERGED_ROLES).read_bytes()), arms(rebuilt[MERGED_ROLES])
        self.assertEqual(old.keys(), new.keys())
        changes = [k for k in new if old[k] != new[k]]
        self.assertEqual(len(changes), 33)
        self.assertTrue(all(old[k]["evidence"] == "screen_segment" and new[k]["evidence"] == "recorded"
                            and new[k]["parent"] == "unknown" for k in changes))
        data = list(map(json.loads, rebuilt[pair_reviews.OUTPUT].splitlines()))
        self.assertEqual(data[0]["release"], digest(rebuilt["merged.jsonl"]))
        self.assertEqual(Counter(r.get("status", r["kind"]) for r in data[1:]),
                         dict(held=39, retained=3399, review=85, unassessed=3853, prior=181))
        pairs = {pair_reviews.pair(r): r for r in data[1:] if r["kind"] == "pair"}
        regional = [r["review"] for r in pairs.values() if r["review"] and
                    r["review"]["primary"] == "regional-screen"]
        self.assertEqual(Counter(tuple(r["used"]) for r in regional),
                         {("regional-replay",): 3154, (): 159})
        self.assertEqual({r["source"][0] for r in regional if not r["used"]},
                         {"context/americas/main_windows.tsv"})
        self.assertEqual(len({r["source"][0].split("/")[1] for r in regional if r["used"]}), 31)
        self.assertTrue(all(pairs[k]["arm"] == new[k]["source"] and pairs[k]["links"] for k in changes))
        both = pairs["I10998.AG", "I20549.AG"]
        self.assertTrue({"64-screen", "65-diploid"} <= {c["id"] for c in both["checks"]})
        self.assertTrue(all(c["libraries"] is None for c in both["checks"]))
        self.assertIn("ERR", next(c["detail"] for c in both["checks"] if c["id"] == "65-reads"))
        self.assertEqual(len({p for p, _ in both["sources"] if p.startswith("evidence/")}), 2)
        self.assertEqual(sum(r["status"] == "held" for r in pairs.values()), 39)
        with self.assertRaisesRegex(ValueError, "mixed pair policy"):
            catalog.manifest_policy(tsv([dict(manifest[0], pair_policy="new"), manifest[1]]))
        def changed_control(path):
            rows = table(original[path])
            if path.endswith("negctrl_raw_verification.tsv"):
                for r in rows:
                    r["raw_R_tv"] = r["gw_R_tv"]
            return rows
        with self.assertRaisesRegex(ValueError, "comparison background"):
            pair_reviews.tatarka({}, {}, changed_control)

    def test_regional_review_checks_the_archived_decision(self):
        from types import SimpleNamespace
        link = SimpleNamespace(ref="region/main_windows.tsv/B/A", a="canonicalA", b="canonicalB",
                               span=Span.parse([2, 123, 321, "1", "13"]))
        lead = dict(a="A", b="B", trigger="1", joint="1", priority_votes_fwd="11",
                    priority_votes_rev="11", priority_window_fwd="2:1:13", priority_window_rev="2:1:13")
        window = dict(a="B", b="A", window="2:1:13", start_bp="123", end_bp="321",
                      both_alleles_excess="1", all_observed="2", all_expected="5",
                      tv_observed="1", tv_expected="2")
        tables = {"context/region/main_leads.tsv": [lead], "context/region/main_windows.tsv": [window]}
        def replay(status="unassessed"):
            row = dict(status=status, checks=[], review=None)
            pair_reviews.regional_windows({(link.a, link.b): row}, [link], {"region"}, tables, tables.get)
            return row
        self.assertEqual(replay()["review"]["used"], ["regional-replay"])
        self.assertFalse(replay("held")["checks"])
        lead["priority_votes_rev"] = "13"
        self.assertEqual(replay()["status"], "review")
        lead["priority_votes_rev"] = "11"
        lead["priority_window_rev"] = "2:2:14"
        self.assertEqual(replay()["status"], "review")
        del lead["priority_votes_rev"], lead["priority_window_rev"]
        self.assertEqual(replay()["review"]["used"], [])
        window["tv_expected"] = "1"
        self.assertEqual(replay()["status"], "unassessed")
        window.update(tv_expected="2", start_bp="124")
        with self.assertRaisesRegex(ValueError, "interval mismatch"):
            replay()

    def test_reconciliation_precedence(self):
        from types import SimpleNamespace
        from verify import permitted_change
        documented = dict(evidence="recorded", parent="unknown")
        segment = dict(evidence="screen_segment", parent="unknown")
        self.assertTrue(permitted_change(documented, segment, False))
        self.assertFalse(permitted_change(documented, segment, True))
        self.assertTrue(permitted_change(segment, documented, True))
        self.assertFalse(permitted_change(segment, documented, False))
        merged = SimpleNamespace(people={"A", "B"}, reserved=set(), links=[], digest="panel")
        def layer(kind, parent="unknown"):
            r = dict(kind="arm", a="A", b="B", evidence=kind, parent=parent, source="test")
            return None, dict(arms=[(("A","B"), r)])
        rows = {"origin":layer("recorded"), "screen":layer("screen_segment"), "later":layer("recorded")}
        def reconcile(rows):
            data, _ = catalog.rebind_evidence_layers(rows, merged, b"")
            return json.loads(data)
        self.assertEqual(reconcile(rows), reconcile(dict(reversed(list(rows.items())))))
        self.assertEqual(reconcile(rows)["source"], "later/test")
        rows.update(role=layer("parent_child", "B"))
        self.assertEqual(reconcile(rows)["parent"], "B")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            reconcile(dict(rows, other=layer("parent_child", "A")))
        rows.update(hold=layer("hold"))
        self.assertEqual(reconcile(rows)["evidence"], "hold")
        merged.links = [SimpleNamespace(a="B", b="A")]
        with self.assertRaisesRegex(ValueError, "held pair"):
            reconcile(rows)

    def test_study65_seima_turbino_kotias_diploid_evidence_layer(self):
        result = self.base_result
        merged = self.base_merged
        counts = {r["name"]: r for r in table(result["counts.tsv"])}
        s65 = counts["seima_turbino_kotias_diploid"]
        self.assertEqual(s65["role"], "evidence")
        self.assertEqual((int(s65["historical"]), int(s65["linked_pairs"]), int(s65["segments"])), (3, 3, 52))
        for ctx in (
            "context/seima_turbino_kotias_diploid/stage3_small_deme_ne_calibration.tsv",
            "context/seima_turbino_kotias_diploid/lead1_stage3_pair_summary.tsv",
            "context/seima_turbino_kotias_diploid/lead1_stage3_negctrl_raw_verification.tsv",
            "context/seima_turbino_kotias_diploid/lead2_stage3_pair_summary.tsv",
            "context/seima_turbino_kotias_diploid/lead2_stage3_direct_diploid_king_ibs0.tsv",
        ):
            self.assertIn(ctx, result)
        link_pairs = {tuple(sorted((l.a, l.b))) for l in merged.links}
        # Newly promoted diploid Tatarka-Hill link I10998.AG x I20305.AG plus diploid refinements of triad edges
        i10998_20305 = [l for l in merged.links if tuple(sorted((l.a, l.b))) == ("I10998.AG", "I20305.AG")]
        i20305_20549 = [l for l in merged.links if tuple(sorted((l.a, l.b))) == ("I20305.AG", "I20549.AG")]
        i10998_20549 = [l for l in merged.links if tuple(sorted((l.a, l.b))) == ("I10998.AG", "I20549.AG")]
        self.assertEqual(len(i10998_20305), 16)
        self.assertEqual(len(i20305_20549), 24)  # 4 Study 64 4-way + 20 Study 65 diploid >=12 cM
        self.assertEqual(len(i10998_20549), 19)  # 3 Study 64 4-way + 16 Study 65 diploid >=12 cM
        merged_arms = {
            tuple(sorted((r["a"], r["b"]))): r
            for r in self.base_merged_peds
            if r["kind"] == "arm"
        }
        current = merged_arms[("I10998.AG", "I20305.AG")]
        if pair_reviews.OUTPUT in result:
            self.assertEqual(current["evidence"], "recorded")
            self.assertTrue(current["source"].startswith("siberia_far_east/"))
        else:
            self.assertEqual(current["evidence"], "screen_segment")
            self.assertTrue(current["source"].startswith("seima_turbino_kotias_diploid/"))
        # Both resolved small-deme leads and below-floor I20547.AG stay outside measured links
        for withheld in (
            ("I11048.AG.TW", "I20305.AG"),
            ("I11048.AG.TW", "I20549.AG"),
            ("I10998.AG", "I11048.AG.TW"),
            ("I10998.AG", "I20547.AG"),
            ("KK1.SG", "NEO281.SG"),
        ):
            self.assertNotIn(tuple(sorted(withheld)), link_pairs)
        # Supplemental BAM-recovered mtDNA attaches HIGH-tier C4b1 to blank-archive I10998.AG
        self.assertIn("context/supplemental/study65_tatarka_mt.tsv", result)
        i10998_obs = [
            json.loads(ln) for ln in result["context/merged/lineages.jsonl"].decode().splitlines()
            if '"person":"I10998.AG"' in ln and '"system":"mt"' in ln
        ]
        self.assertEqual(len(i10998_obs), 2)
        self.assertTrue(any(r["method"] == "markers" and r["branch"] == "C4b1" and r["support"] == "supported" for r in i10998_obs))

    def test_study66_directed_pedigrees_and_pair_reviews(self):
        result = self.base_result
        merged = self.base_merged
        counts = {r["name"]: r for r in table(result["counts.tsv"])}
        s66 = counts["study66_directed_pedigrees"]
        self.assertEqual(s66["role"], "evidence")
        self.assertEqual((int(s66["historical"]), int(s66["linked_pairs"]), int(s66["segments"])), (509, 0, 0))
        # All 14,475 canonical profiles now have birth records in merged pedigrees (including 88 unshared jewish births + 242 Track B + 520 Study 71)
        merged_births = [r for r in self.base_merged_peds if r["kind"] == "birth"]
        self.assertEqual(len(merged_births), 14475)
        merged_arms = {tuple(sorted((r["a"], r["b"]))): r for r in self.base_merged_peds if r["kind"] == "arm"}
        directed_pc = [r for r in merged_arms.values() if r["evidence"] == "parent_child" and r["parent"] != "unknown"]
        self.assertEqual(len(directed_pc), 670)
        # Spot-check opposite-sex role-swap fixes and same-sex LOCO upgrades
        self.assertEqual(merged_arms[("I18695.AG", "I21827.AG")]["parent"], "I21827.AG")
        self.assertEqual(merged_arms[("LAK002.AG", "LAK009.AG")]["parent"], "LAK002.AG")
        self.assertEqual(merged_arms[("RKC019.AG", "RKC020.AG")]["parent"], "RKC019.AG")
        self.assertEqual(merged_arms[("KFJ009.AG", "KFJ010.AG")]["parent"], "KFJ009.AG")
        # Release-bound calendar date overrides and unified historical profiles
        ov_rows = table(result[catalog.DATE_OVERRIDES])
        self.assertEqual(len(ov_rows), 15)
        self.assertEqual({r["release"] for r in ov_rows}, {merged.digest})
        pca = next(r for r in ov_rows if r["person"] == "PCA0156.SG")
        self.assertEqual((pca["kind"], pca["early"], pca["late"], pca["age_min"], pca["age_max"]),
                         ("burial", "850", "1050", "0", "100"))
        self.assertEqual(len(table(result[catalog.HISTORICAL_PROFILES])), 14475)
        # BAM-verified LAK009.AG I-Z58 supplemental Y record and flagged archive R-S16185
        self.assertIn("context/supplemental/study66_lak009_y.tsv", result)
        lak_obs = [
            json.loads(ln) for ln in result[full.MAPPING].decode().splitlines()
            if '"person":"LAK009.AG"' in ln and '"system":"Y"' in ln
        ]
        self.assertEqual(len(lak_obs), 2)
        lak_arch = next(r for r in lak_obs if r["method"] == "archive")
        lak_supp = next(r for r in lak_obs if r["method"] == "markers")
        self.assertEqual(lak_arch["branch"], "R-S16185")
        self.assertTrue(any("ERR10036376" in fl for fl in lak_arch["flags"]))
        self.assertEqual((lak_supp["branch"], lak_supp["support"], lak_supp["flags"]), ("I-Z58", "supported", []))
        # Pair validation includes Study 66 relationship & direction checks without altering V0-V3 pair tiers
        val_rows = [json.loads(l) for l in result[pair_reviews.OUTPUT].splitlines()]
        self.assertEqual(val_rows[0]["policy"], pair_reviews.POLICY)
        val_pairs = {pair_reviews.pair(r): r for r in val_rows[1:] if r["kind"] == "pair"}
        val_priors = [r for r in val_rows[1:] if r["kind"] == "prior"]
        self.assertEqual(len(val_pairs), 7587)
        self.assertEqual(sum(not r["test"].startswith("jewish-") for r in val_priors), 240)
        self.assertEqual(len(val_priors), 1577)
        self.assertTrue(any(
            (r["a"], r["b"]) == ("KFJ017.AG", "KFJ043.AG") and r["test"] == "study66-module-a1"
            and r["outcome"] == "reject_non_pc_aadr_error" for r in val_priors
        ))
        # Rejected non-PC pairs keep pair kinship intact while flagging scope=relationship as fail
        mgs = val_pairs["MGS022.AG", "MGS423.AG"]
        self.assertEqual(mgs["status"], "retained")
        self.assertTrue(any(c["id"] == "66-relationship" and c["scope"] == "relationship" and c["outcome"] == "fail"
                            for c in mgs["checks"]))
        i1946 = val_pairs["I1946.AG", "I1947.AG"]
        self.assertTrue(any(c["id"] == "66-relationship" and c["scope"] == "relationship" and c["outcome"] == "fail"
                            for c in i1946["checks"]))
        # Tampering with Study 66 sibling controls fails closed
        self.change_table("context/study66_directed_pedigrees/phase2a_first_degree_global.tsv",
                          lambda rows: next(r for r in rows if r["pair_kind"] == "sibling_control").update(
                              autosomal_verdict="PC_SUPPORTED_STRONG_BOTH"))
        with self.assertRaisesRegex(ValueError, "sibling positive controls"):
            assemble(self.files)

    def test_study66_track_b_panels_and_stage2_evidence(self):
        result = self.base_result
        merged = self.base_merged
        counts = {r["name"]: r for r in table(result["counts.tsv"])}
        for name, n_ppl, n_links in (
            ("late_medieval_early_modern_europe", 158, 25),
            ("balkans_adriatic_ia", 84, 12),
        ):
            self.assertEqual(counts[name]["role"], "main")
            self.assertEqual((int(counts[name]["historical"]), int(counts[name]["segments"])), (n_ppl, n_links))
        ev = counts["study66_track_b_evidence"]
        self.assertEqual(ev["role"], "evidence")
        self.assertEqual((int(ev["historical"]), int(ev["linked_pairs"]), int(ev["segments"])), (13, 13, 64))
        # Track B2 named ENA genomes enter merged.jsonl, historical_profiles.tsv, and Y/mt projection
        for gid in ("BPDOM01.AG", "win001.SG", "win002.SG"):
            self.assertEqual(person_networks(merged.people[gid]), ["late_medieval_early_modern_europe"])
        proj_rows = [json.loads(l) for l in result["context/merged/projection.jsonl"].splitlines()[1:]
                     if json.loads(l)["kind"] == "project"]
        y_vals = set(next(r for r in proj_rows if r["system"] == "Y")["observations"].values())
        mt_vals = set(next(r for r in proj_rows if r["system"] == "mt")["observations"].values())
        for br in ("N-Y4341", "R-P312", "R-CTS13028"):
            self.assertIn(br, y_vals)
        for br in ("U3b3", "H3b7"):
            self.assertIn(br, mt_vals)
        # Promoted Track B Stage-2 links & pair-support-v1 validation replay
        link_pairs = {tuple(sorted((l.a, l.b))) for l in merged.links}
        for pair in (
            ("win001.SG", "win002.SG"),        # Lund Bishop Winstrup control (surface)
            ("VK237.SG", "VK244.SG"),          # Faroe Islands Sandoy Church 2 merge
            ("I5685.AG", "I5686.AG"),          # Dolge njive Hallstatt sibs rescue
            ("I5685.AG", "I5687.SG"),          # Dolge njive I5687 pedigree attachment
            ("I32872.TW", "I32996.TW"),        # Chograyskiy Yamnaya bridge (AADR date audit)
            ("I32872.TW", "I6703.SG"),         # Chograi-2 Yamnaya bridge
            ("I29573.TW", "I32872.TW"),        # Peschany-5 Catacomb bridge
        ):
            self.assertIn(pair, link_pairs)
        val_rows = [json.loads(l) for l in result[pair_reviews.OUTPUT].splitlines()]
        val_pairs = {pair_reviews.pair(r): r for r in val_rows[1:] if r["kind"] == "pair"}
        self.assertEqual(val_pairs["VK237.SG", "VK244.SG"]["status"], "retained")
        self.assertTrue(any(c["id"] == "66b-pool-local_nordic_alludg" and c["outcome"] == "pass"
                            for c in val_pairs["VK237.SG", "VK244.SG"]["checks"]))
        self.assertEqual(val_pairs["I32872.TW", "I32996.TW"]["status"], "retained")
        self.assertTrue(any(c["id"] == "66b-pool-local_pontic_yamnaya_tight" and c["outcome"] == "pass"
                            for c in val_pairs["I32872.TW", "I32996.TW"]["checks"]))
        self.assertTrue(any(c["id"] == "66b-control" and c["outcome"] == "pass"
                            for c in val_pairs["win001.SG", "win002.SG"]["checks"]))
        # Tampering with Track B Stage-2 local tract counts fails closed
        self.change_table("context/study66_track_b_evidence/local_sensitivity_tracts.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "VK237.SG" and r["local_pool"] == "local_nordic_nw_eur_nm").update(
                              null_le_pair_tv="1"))
        with self.assertRaisesRegex(ValueError, "Track B screen mismatch"):
            assemble(self.files)

    def test_trio_requires_two_shared_parents(self):
        from verify_trio import share_both
        for second in [(), ("X",), ("X","Z"), ("X","A")]:
            self.assertFalse(share_both({"A": ("X","Y"), "B": second}, "A", "B"))
        self.assertFalse(share_both({"A": (), "B": ()}, "A", "B"))
        self.assertTrue(share_both({"A": ("X","Y"), "B": ("Y","X")}, "A", "B"))

    def test_jewish_reviews_preserve_measurements(self):
        old = HERE / "releases" / JEWISH_BASE
        after = HERE / "releases" / "cdf547bc42e35c12c6c73db7c172854750ee4291c9e349a49b2ebdcac312e4c3"
        self.assertEqual(verify(old), old.name)
        self.assertEqual(verify(after), after.name)
        result = {p: (after / p).read_bytes() for p in (
            "merged.jsonl", "jewish.jsonl", "alternatives/jewish-exploratory.jsonl",
            "membership.tsv", "maps.tsv", MERGED_ROLES, pair_reviews.OUTPUT, jewish_review.SCREENS,
        )}
        after_merged = parsed(result["merged.jsonl"])[1]
        after_peds = [json.loads(line) for line in result[MERGED_ROLES].splitlines()]
        self.assertEqual((old/"merged.jsonl").read_bytes().splitlines()[1:],
                         result["merged.jsonl"].splitlines()[1:])
        for path in ("jewish.jsonl", "alternatives/jewish-exploratory.jsonl", "membership.tsv", "maps.tsv"):
            self.assertEqual((old/path).read_bytes(), result[path])
        before = map(json.loads, (old/MERGED_ROLES).read_bytes().splitlines())
        self.assertEqual([dict(r, release=after_merged.digest) for r in before], after_peds)
        rows = list(map(json.loads, result[pair_reviews.OUTPUT].splitlines()))
        pairs = {pair_reviews.pair(r):r for r in rows if r["kind"]=="pair"}
        priors = [r for r in rows if r["kind"]=="prior" and r["test"].startswith("jewish-")]
        self.assertEqual(len(priors), 1337)
        self.assertEqual(len({pair_reviews.pair(r) for r in priors}), 855)
        windows = [r for r in priors if r["test"] == "jewish-reserved"]
        self.assertEqual(len(windows), 32)
        self.assertEqual(sum("sparse" in r["outcome"] for r in windows), 4)
        self.assertFalse(any("chr7:139415408-150486169" in r["outcome"] for r in windows))
        self.assertTrue(any(pair_reviews.pair(r) == ("I14851.AG","ROQ7")
                            and "chr19:" in r["outcome"] for r in windows))
        self.assertTrue(all(pair_reviews.pair(r) not in pairs for r in priors))
        self.assertFalse(any("I8369.TW" in pair_reviews.pair(r) for r in priors))
        self.assertTrue(any(r["test"]=="jewish-erfurt-extended" and "same library" in r["outcome"]
                            for r in priors))
        reviewed = {k:r for k,r in pairs.items() if r["review"] and
                    r["review"]["source"][0] == jewish_review.PREFIX+"decisions.tsv"}
        self.assertEqual(Counter((r["status"], r["review"]["primary"]) for r in reviewed.values()),
                         {("retained","jewish-screen"):94, ("retained",None):3, ("review",None):1})
        previous = list(map(json.loads, (old/pair_reviews.OUTPUT).read_bytes().splitlines()))[1:]
        self.assertEqual([r for r in previous if r["kind"]=="prior"],
                         [r for r in rows if r["kind"]=="prior" and not r["test"].startswith("jewish-")])
        for original in previous:
            if original["kind"] != "pair":
                continue
            k = pair_reviews.pair(original)
            if k not in reviewed:
                self.assertEqual(pairs[k], original)
                continue
            self.assertEqual(original["status"], "unassessed")
            self.assertEqual(original["arm"], pairs[k]["arm"])
            self.assertEqual(original["links"], pairs[k]["links"])
            self.assertEqual(original["checks"], [c for c in pairs[k]["checks"]
                                                 if not c["id"].startswith("jewish-")])
            self.assertEqual(original["sources"], pairs[k]["sources"][:len(original["sources"])])
        self.assertEqual(reviewed["I14736.AG","ROQ7"]["status"],"review")
        self.assertEqual(reviewed["I14850.AG","I14898.AG"]["links"], [])
        self.assertTrue({"direction","relationship"} <=
                        {c["scope"] for c in reviewed["I14850.AG","I14898.AG"]["checks"]})
        self.assertEqual(Counter(c["outcome"] for r in reviewed.values() for c in r["checks"]
                                 if c["scope"]=="interval"), {"pass":152, "fail":45})
        screens = list(map(json.loads, self.base_result[jewish_review.SCREENS].splitlines()))
        self.assertEqual(len(screens), 297)
        self.assertTrue(all(r["release"] == self.base_merged.digest and
                            r["source"] != "jewish-hesi24" for r in screens))

    def test_archived_pair_review_and_window_history(self):
        earlier = HERE / "releases" / "69ee337d9d89cd8f208e9310d7fe3c12e2c99bf4389df7178217a40242e45ac9"
        self.assertEqual(verify(earlier), earlier.name)
        tables = {p:table(self.files[p]) for p in jewish_review.FILES | jewish_review.HISTORY}
        pairs = {pair_reviews.pair(r) for r in map(json.loads,self.base_result[pair_reviews.OUTPUT].splitlines())
                 if r["kind"]=="pair"}
        rows = tables[jewish_review.PREFIX+"window_index.tsv"]
        rows[0]["audit"] = "unrecognized"
        with self.assertRaisesRegex(ValueError,"Unmatched reserved window"):
            list(jewish_review.window_history(tables.__getitem__,pairs))

    def test_regional_interval_release_preserves_existing_evidence(self):
        before = HERE / "releases" / "cdf547bc42e35c12c6c73db7c172854750ee4291c9e349a49b2ebdcac312e4c3"
        after = HERE / "releases" / "81238c086aa9522981d22c516322e27394250057fdc1b8e86fb78487de1954c4"
        self.assertEqual(verify(before), before.name)
        self.assertEqual(digest((after/"checksums.tsv").read_bytes()), after.name)
        old = {r["file"]: r["sha256"] for r in table((before / "checksums.tsv").read_bytes())}
        new = {r["file"]: r["sha256"] for r in table((after / "checksums.tsv").read_bytes())}
        self.assertEqual(new.keys()-old.keys(), regional_intervals.INPUTS | {regional_intervals.OUTPUT})
        self.assertEqual({k for k, v in old.items() if new[k] != v}, {"manifest.tsv", "README.md"})
        self.assertEqual([r for r in table((after / "manifest.tsv").read_bytes())
                          if r["file"] not in regional_intervals.INPUTS],
                         table((before / "manifest.tsv").read_bytes()))

    def test_regional_intervals_recover_the_cited_source_rows(self):
        result = self.base_result
        header, *rows = map(json.loads, result[regional_intervals.OUTPUT].splitlines())
        self.assertEqual(header["release"], self.base_merged.digest)
        self.assertEqual(header["validation_sha256"], digest(result[pair_reviews.OUTPUT]))
        self.assertEqual((header["pairs"], header["intervals"]), (3385, 41309))
        self.assertEqual(len({r["network"] for r in rows}), 38)
        self.assertEqual(Counter(r["protocol"] for r in rows), {"regional-main":3300, "regional-tv-only":85})
        self.assertEqual(Counter(r["pair_status"] for r in rows), {"retained":3366, "unassessed":19})
        self.assertEqual(header["relation"], dict(contains_selected=3385, same_chromosome=861,
                                                  other_chromosome=37063))
        self.assertEqual(header["support"], dict(selected_window=3385, baseline_only=37818,
                                                 recurrent_window=85, below_threshold=21))
        measured = {s.ref: s for s in self.base_merged.links if s.ref.split("/")[1] in regional_intervals.WINDOWS}
        self.assertEqual(len(rows), len(measured))
        # Recover the exact baseline strings and selected window from the cited input rows.
        by_path = {}
        for r in rows:
            link = measured.pop(r["ref"])
            self.assertEqual([r["a"],r["b"]], sorted((link.a,link.b)))
            self.assertEqual(r["map_id"], self.base_merged.link_maps[link])
            self.assertEqual(r["selected"]["span"], link.span.values())
            self.assertEqual(sum(i["relation"]=="contains_selected" for i in r["intervals"]), 1)
            for scope in ("screen","window"):
                path, line = r["sources"][scope]
                if path not in by_path:
                    self.assertEqual(header["artifacts"][path]["sha256"], digest(result[path]))
                    by_path[path] = result[path].decode().splitlines()
                raw = by_path[path]
                original = table((raw[0]+"\n"+raw[line-1]+"\n").encode())[0]
                self.assertEqual(sorted([original["a"],original["b"]]), sorted(r["ref"].split("/")[2:]))
                if scope == "screen":
                    self.assertEqual(original["baseline"], ",".join(
                        f"{i['chrom']}:{i['start_cm']}:{i['end_cm']}" for i in r["intervals"]))
                else:
                    self.assertEqual(original["window"], f"{link.span.chrom}:{link.span.start_cm}:{link.span.end_cm}")
        self.assertFalse(measured)
        self.assertEqual(sum(i["start_cm"]=="-0.03" for r in rows for i in r["intervals"]),38)
        self.assertEqual(sum(i["replay"] is not None for r in rows for i in r["intervals"]),123)

    def test_jewish_replay_rejects_changed_decisions(self):
        data = table(self.files[jewish_review.PREFIX + "reserved.tsv"])
        jewish_review.reserved(self.base_merged,data)
        r = next(t for t in data if t["check"] == t["audit"] == "pass")
        original = r["audit_in_n"]
        r["audit_in_n"] = "0"
        with self.assertRaises(ValueError):
            jewish_review.reserved(self.base_merged,data)
        r["audit_in_n"] = original
        r["start_bp"] = str(int(r["start_bp"]) + 1)
        with self.assertRaisesRegex(ValueError, "Unbound Jewish segment"):
            jewish_review.reserved(self.base_merged,data)
        regions = table(self.files[jewish_review.PREFIX+"regional.tsv"])
        with self.assertRaisesRegex(ValueError, "Repeated or invalid regional span"):
            jewish_review.screens(self.base_merged, regions + [regions[0]])

    def test_family_reconciliation(self):
        old = HERE / "releases" / PREV_CANONICAL
        jbase = HERE / "releases" / JEWISH_BASE
        self.assertEqual((jbase / "membership.tsv").read_bytes(), (old / "membership.tsv").read_bytes())
        self.assertEqual((jbase / "merged.jsonl").read_bytes().splitlines()[1:],
                         (old / "merged.jsonl").read_bytes().splitlines()[1:])
        previous = {pair_reviews.pair(r): r for r in map(json.loads, (old / MERGED_ROLES).read_bytes().splitlines())
                    if r["kind"] == "arm"}
        j_merged = parsed((jbase / "merged.jsonl").read_bytes())[1]
        j_arms = {pair_reviews.pair(r): r for r in map(json.loads, (jbase / MERGED_ROLES).read_bytes().splitlines())
                  if r["kind"] == "arm"}
        for k, r in previous.items():
            if r["evidence"] in {"parent_child", "hold"}:
                self.assertEqual(j_arms[k], dict(r, release=j_merged.digest))
        added = j_arms.keys() - previous.keys()
        self.assertEqual(len(added), 16)
        self.assertEqual([k for k in added if j_arms[k]["evidence"] == "parent_child"],
                         [("MGS253.AG", "MGS307.AG")])
        self.assertTrue(all(j_arms[k]["parent"] == "unknown" for k in added))
        # Current release preserves every reconciled relationship and review guard
        result = self.base_result
        arms = {pair_reviews.pair(r): r for r in self.base_merged_peds if r["kind"] == "arm"}
        for k, r in previous.items():
            if r["evidence"] in {"parent_child", "hold"}:
                self.assertEqual(arms[k], dict(r, release=self.base_merged.digest))
        records = table(result[family_review.RELATIONSHIPS])
        typed = {pair_reviews.pair(r): r for r in records}
        self.assertEqual(len(typed), len(records))
        self.assertEqual(Counter(r["relationship"] for r in records),
                         dict(parent_child=878, full_sibling=506, second_degree=1, grandparent_grandchild=1,
                              second_degree_or_more_distant=2, unresolved=1))
        self.assertEqual(sum(r["relationship"] == "parent_child" and r["parent"] == "unknown"
                             for r in records), 208)
        self.assertEqual(typed["I5319.SG", "I5320.AG"]["relationship"], "full_sibling")
        self.assertEqual(typed["cambridgeshire934.SG", "cambridgeshire952.SG"]["relationship"], "unresolved")
        for k, r in typed.items():
            self.assertEqual(r["release"], self.base_merged.digest)
            self.assertEqual(r["source"], arms[k]["source"])
            self.assertEqual(r["parent"], arms[k]["parent"])
        reviewed = {pair_reviews.pair(r) for r in table(result[pair_reviews.REVIEW]) if r["decision"] == "review"}
        self.assertEqual(reviewed, {("RISE1163.SG", "RISE1168.SG"), ("RISE1168.SG", "RISE1173.SG"),
                                    ("RISE1169.SG", "RISE1173.SG"), ("RKF064.AG", "RKF136.AG")})
        self.assertTrue(reviewed.isdisjoint(typed))
        for k in reviewed:
            self.assertEqual(arms[k], dict(previous[k], release=self.base_merged.digest))
        self.assertEqual(arms["CGG_2_021738.SG", "I17143.AG"]["evidence"], "hold")
        val = {pair_reviews.pair(r): r for r in map(json.loads, result[pair_reviews.OUTPUT].splitlines())
               if r["kind"] == "pair"}
        for k in reviewed:
            self.assertIn(("family-review", "inconclusive"), {(c["id"], c["outcome"]) for c in val[k]["checks"]})
        self.assertTrue(all(not val[k]["links"] and val[k]["status"] == "unassessed" for k in added))
        # Isolate the effect of family reconciliation using its frozen release.
        # The subsequent Jewish review has its own exact delta test above.
        baseline = jbase / pair_reviews.OUTPUT
        reconciled = {pair_reviews.pair(r): r for r in map(json.loads, baseline.read_bytes().splitlines())
                      if r["kind"] == "pair"}
        for r in map(json.loads, (old / pair_reviews.OUTPUT).read_bytes().splitlines()):
            if r["kind"] == "pair":
                cur = reconciled[pair_reviews.pair(r)]
                for field in ("status", "review", "links"):
                    self.assertEqual(r[field], cur[field])
                self.assertEqual(r["checks"], [c for c in cur["checks"] if c["id"] != "family-review"])

    def test_maternal_conflict_flags(self):
        old = HERE / "releases" / PREV_CANONICAL
        jbase = HERE / "releases" / JEWISH_BASE
        previous = {r["id"]: r for r in map(json.loads, (old / full.MAPPING).read_bytes().splitlines())
                    if r["kind"] == "observation"}
        changed = set()
        for r in map(json.loads, (jbase / full.MAPPING).read_bytes().splitlines()):
            if r["kind"] != "observation":
                continue
            before = previous.pop(r["id"])
            if r != before:
                self.assertEqual(r, dict(before, flags=r["flags"]))
                self.assertEqual((r["method"], r["system"]), ("archive", "mt"))
                self.assertTrue(r["flags"][-1].startswith("Study 67 maternal mtDNA conflict"))
                changed.add(r["person"])
        self.assertFalse(previous)
        self.assertEqual(len(changed), 16)
        self.assertEqual(changed, {r[f] for r in table(self.base_result[family_review.LATER +
                                  "study67_forensic_anomalies.tsv"]) if r["anomaly_class"] == family_review.MATERNAL
                                  for f in ("pair_a", "pair_b")})
        # Current release preserves all 16 maternal conflict flags
        cur_flagged = {r["person"] for r in map(json.loads, self.base_result[full.MAPPING].splitlines())
                       if r["kind"] == "observation" and r["system"] == "mt"
                       and any(fl.startswith("Study 67 maternal mtDNA conflict") for fl in r["flags"])}
        self.assertEqual(cur_flagged, changed)

    def test_reject_unreviewed_direction(self):
        def orient(rows):
            arm = next(r for r in rows if r.get("evidence") == "parent_child")
            arm["parent"] = arm["a"]
        change(self.files, f"evidence/{pair_reviews.FAMILY}.jsonl", orient)
        with self.assertRaisesRegex(ValueError, "Unverified family arm"):
            assemble(self.files)

    def test_reject_sibling_conflict_override(self):
        self.change_table(pair_reviews.REVIEW,
                          lambda rows: next(r for r in rows if r["decision"] == "review").update(decision="accept"))
        with self.assertRaisesRegex(ValueError, "Family review decisions disagree"):
            assemble(self.files)

    def test_study67_unannotated_pedigrees(self):
        result = self.base_result
        counts = {r["name"]: r for r in table(result["counts.tsv"])}
        ev = counts["study67_unannotated_pedigrees"]
        self.assertEqual(ev["role"], "evidence")
        self.assertEqual((int(ev["historical"]), int(ev["linked_pairs"]), int(ev["segments"])), (418, 0, 0))
        ped_rows = [json.loads(l) for l in result["context/merged/pedigrees.jsonl"].splitlines()[1:]]
        pc_arms = [r for r in ped_rows if r["kind"] == "arm" and r["evidence"] == "parent_child"]
        directed_pc = [r for r in pc_arms if r["parent"] != "unknown"]
        self.assertEqual(len(pc_arms), 878)
        self.assertEqual(len(directed_pc), 670)
        pc_by_pair = {tuple(sorted((r["a"], r["b"]))): r["parent"] for r in directed_pc}
        for pair, expected_parent in (
            (("BQ4582.AG", "BQ4612.AG"), "BQ4582.AG"),
            (("AG3012-AG3013_ss", "AG3040_ss"), "AG3012-AG3013_ss"),
            (("QLSZ3.AG", "QLSZ7.AG"), "QLSZ3.AG"),
            (("I22934.AG", "I22935.AG"), "I22934.AG"),
            (("NDW019", "NDW068"), "NDW019"),
        ):
            self.assertEqual(pc_by_pair[tuple(sorted(pair))], expected_parent)
        val_rows = [json.loads(l) for l in result[pair_reviews.OUTPUT].splitlines()]
        val_pairs = {pair_reviews.pair(r): r for r in val_rows[1:] if r["kind"] == "pair"}
        self.assertTrue(any(c["id"] == "67-direction" and c["outcome"] == "pass"
                            for c in val_pairs["I22934.AG", "I22935.AG"]["checks"]))
        self.assertTrue(any(c["id"] == "67-aadr-audit" and c["outcome"] == "fail"
                            for c in val_pairs["I5319.SG", "I5320.AG"]["checks"]))
        self.assertTrue(any(c["id"] == "67-aadr-audit" and c["outcome"] == "fail"
                            for c in val_pairs["LEO055.AG", "LEO056.AG"]["checks"]))
        # Tampering with Study 67 calibration controls fails closed
        self.change_table("context/study67_unannotated_pedigrees/phase2_global41_first_degree.tsv",
                          lambda rows: next(r for r in rows if r["queue_category"] == "CALIB_SIB_CTRL").update(
                              autosomal_verdict="PC_SUPPORTED_STRONG_BOTH"))
        with self.assertRaisesRegex(ValueError, "Study 67 calibration controls"):
            assemble(self.files)

    def test_study71_west_eurasian_ancient_roots(self):
        result = self.base_result
        merged = self.base_merged
        counts = {r["name"]: r for r in table(result["counts.tsv"])}
        for name, n_ppl, n_links in (
            ("anatolia_levant_early_neolithic", 183, 5),
            ("europe_paleo_meso", 337, 11),
        ):
            self.assertEqual(counts[name]["role"], "main")
            self.assertEqual((int(counts[name]["historical"]), int(counts[name]["segments"])), (n_ppl, n_links))
        ev = counts["west_eurasian_roots_evidence"]
        self.assertEqual(ev["role"], "evidence")
        self.assertEqual((int(ev["historical"]), int(ev["linked_pairs"]), int(ev["segments"])), (23, 13, 99))
        # Shared Çatalhöyük lot 11739 (opposite-sex M/F) and Turner-karyotype U (X0) cch148.SG handled cleanly
        for gid in ("cch477.SG", "cth739.SG", "cch148.SG"):
            self.assertEqual(person_networks(merged.people[gid]), ["anatolia_levant_early_neolithic"])
        births = {r["person"]: r for r in self.base_merged_peds if r["kind"] == "birth"}
        self.assertEqual(births["cch148.SG"]["sex"], "?")
        cch148_obs = [
            json.loads(ln) for ln in result[full.MAPPING].decode().splitlines()
            if '"person":"cch148.SG"' in ln
        ]
        self.assertEqual(len(cch148_obs), 1)
        self.assertIn("Archive sex annotation U (X0)", cch148_obs[0]["flags"])
        # Promoted Study 71 Stage-2 links enter merged.jsonl & pair-support-v1 validation
        link_pairs = {tuple(sorted((l.a, l.b))) for l in merged.links}
        for pair in (
            ("NEO587.SG", "NEO932.SG"),      # Kongemose x Tudse Hage (42.37 km, Zealand Denmark)
            ("I5876.AG", "ukr102_d.SG"),     # Deriivka cross-panel brothers (pontic_volga_steppe_ba x europe_paleo_meso)
            ("I0744.AG", "I1097.AG"),        # Barcin-Hoyuk Turkey
            ("I5236.SG", "I5241.AG.BY"),     # Padina Iron Gates father-daughter (874 yr reservoir offset)
            ("I4914.SG", "I5402.AG"),        # Hajducka-Vodenica cross-pub
            ("hoe002.SG", "hoe003.SG"),      # Hoedic Mesolithic Brittany
            ("UZZ096.AG", "UZZ5054.AG"),     # Grotta dell'Uzzo Sicily
            ("RNI080.AG", "RNI085.AG"),      # Ranis 45.9 ka IUP nuclear family
            ("RNI081.AG", "RNI085.AG"),
            ("RNI080.AG", "RNI081.AG"),
        ):
            self.assertIn(tuple(sorted(pair)), link_pairs)
        # Excluded small-deme / bottleneck / caveated leads remain outside measured links
        for excluded in (
            ("Sunghir1.SG", "Sunghir2.SG"),
            ("MA1863.SG", "UZZ5054.AG"),
            ("AAT001.AG", "MPR001.AG"),
            ("I1293.AG", "I2312_d.AG"),
        ):
            self.assertNotIn(tuple(sorted(excluded)), link_pairs)
        val_rows = [json.loads(l) for l in result[pair_reviews.OUTPUT].splitlines()]
        val_pairs = {pair_reviews.pair(r): r for r in val_rows[1:] if r["kind"] == "pair"}
        val_priors = [r for r in val_rows[1:] if r["kind"] == "prior" and r["test"] == "study71-west-eurasian-roots"]
        self.assertEqual(len(val_priors), 16)
        self.assertEqual(val_pairs["NEO587.SG", "NEO932.SG"]["status"], "retained")
        self.assertTrue(any(c["id"] == "71-pool-local_whg_w_europe" and c["outcome"] == "pass"
                            for c in val_pairs["NEO587.SG", "NEO932.SG"]["checks"]))
        self.assertEqual(val_pairs["I5876.AG", "ukr102_d.SG"]["status"], "retained")
        self.assertEqual(val_pairs["RNI080.AG", "RNI085.AG"]["status"], "retained")
        # Tampering with Study 71 Stage-2 local tracts fails closed
        self.change_table("context/west_eurasian_roots_evidence/local_sensitivity_tracts.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "I0744.AG" and r["b"] == "I1097.AG").update(
                              null_le_pair_tv="1"))
        with self.assertRaisesRegex(ValueError, "Study 71 zero-null tract count mismatch"):
            assemble(self.files)

    def test_context_exhaust_guardrails(self):
        # New panels cannot register raw seam_leads.tsv or bulk non-qualifying lead exhaust
        seam_spec = [dict(name="future_panel", role="context", repository="adna-cross-site-kinship",
                          path="72_future/outputs/seam_leads.tsv", file="context/future_panel/seam_leads.tsv")]
        with self.assertRaisesRegex(ValueError, "seam_leads.tsv"):
            catalog.check_context_hygiene(seam_spec, {})

        lead_spec = [dict(name="future_panel", role="context", repository="adna-cross-site-kinship",
                          path="72_future/outputs/main_leads.tsv", file="context/future_panel/main_leads.tsv")]
        compact_rows = [
            dict(a="P1", b="P2", scope="within_cohort", geo="within_site", z="8.0", z_tv="5.0",
                 trigger="1", joint="1", reproducible="1", original="segment"),
            dict(a="P3", b="P4", scope="within_cohort", geo="within_site", z="3.9", z_tv="2.8",
                 trigger="0", joint="0", reproducible="0", original="quarantine"),
            *(dict(a=f"C{i}", b=f"D{i}", scope="within_cohort", geo="cross_site", z="4.2", z_tv="2.6",
                   trigger="0", joint="0", reproducible="0", original="genome")
              for i in range(catalog.MAX_NONQUALIFYING_LEAD_ROWS + 5)),
            dict(a="TV1", b="TV2", scope="within_cohort", geo="within_site", z="2.0", z_tv="1.5",
                 trigger="0", joint="0", reproducible="0", original="genome"),
        ]
        tv_rows = [
            dict(a="TV1", b="TV2", scope="within_cohort", geo="within_site", z="5.0", z_tv="5.0",
                 trigger="1", joint="1", reproducible="1", original="segment"),
        ]
        catalog.check_context_hygiene(lead_spec, {
            "context/future_panel/main_leads.tsv": tsv(compact_rows),
            "context/future_panel/tv_only_leads.tsv": tsv(tv_rows),
        })

        cross_exhaust = [
            dict(a="P1", b="X1", scope="cross_panel", geo="cross_site", z="4.5", z_tv="3.0",
                 trigger="0", joint="0", reproducible="0", original="genome"),
        ]
        with self.assertRaisesRegex(ValueError, "cross_panel exhaust"):
            catalog.check_context_hygiene(lead_spec, {"context/future_panel/main_leads.tsv": tsv(cross_exhaust)})

        bulk_exhaust = [
            dict(a=f"P{i}", b=f"Q{i}", scope="within_cohort", geo="within_site", z="3.6", z_tv="1.8",
                 trigger="0", joint="0", reproducible="0", original="genome")
            for i in range(catalog.MAX_NONQUALIFYING_LEAD_ROWS + 1)
        ]
        with self.assertRaisesRegex(ValueError, "Unfiltered screening exhaust"):
            catalog.check_context_hygiene(lead_spec, {"context/future_panel/main_leads.tsv": tsv(bulk_exhaust)})


if __name__ == "__main__":
    unittest.main()
