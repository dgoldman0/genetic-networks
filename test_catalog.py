"""Check source isolation, union policy, failure handling and atomic publication."""
import json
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


class Collection(unittest.TestCase):
    def setUp(self):
        self.files = sources(HERE / "current")

    def test_current(self):
        merged = parsed(assemble(self.files)["merged.jsonl"])[1]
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
        result = assemble(self.files)
        source = parsed(result["pacific.jsonl"])[1]
        merged = parsed(result["merged.jsonl"])[1]
        for name,panel in [("pacific",source),("merged",merged)]:
            records = [json.loads(line) for line in result[f"context/{name}/pedigrees.jsonl"].splitlines()]
            self.assertEqual({r["release"] for r in records},{panel.digest})
            self.assertEqual({r["person"] for r in records if r["kind"]=="birth"
                              and r["person"] in source.people},source.people.keys())
        change(self.files, "pacific.jsonl", lambda rows: rows[0].update(name="Changed"))
        with self.assertRaisesRegex(ValueError, "Outdated"):
            assemble(self.files)

    def test_jewish_context(self):
        result = assemble(self.files)
        source = parsed(result["jewish.jsonl"])[1]
        merged = parsed(result["merged.jsonl"])[1]
        rows = [json.loads(line) for line in result[JEWISH_ROLES].splitlines()]
        deferred = {("R10499.SG", "R10501.SG"), ("I33810.TW", "I33886.TW"), ("I33886.TW", "I33888.TW")}
        expected = [dict(r, release=merged.digest, source="jewish/"+r["source"]) for r in rows
                    if not (r["kind"] == "arm" and tuple(sorted((r["a"], r["b"]))) in deferred)]
        actual = [json.loads(line) for line in result[MERGED_ROLES].splitlines()]
        self.assertEqual(expected,[r for r in actual if r["source"].startswith("jewish/")])
        self.assertEqual(source.roots,{r["person"] for r in rows if r["kind"]=="birth"})
        pairs = {(r["a"],r["b"]) for r in rows if r["kind"]=="arm"}
        self.assertIn(("I14850.AG","I14898.AG"),pairs)
        self.assertNotIn(("I14741.AG.TW","QED-7.SG"),pairs)
        self.assertNotIn(("I14850.AG","I14898.AG"),{(l.a,l.b) for l in merged.links})

    def test_outdated_jewish_release(self):
        change(self.files,"jewish.jsonl",lambda rows: rows[0].update(name="Revised"))
        with self.assertRaisesRegex(ValueError,"Outdated"):
            assemble(self.files)

    def test_distinct_alternative(self):
        change(self.files,EXPLORATORY_ROLES,lambda rows: rows[0].update(early=0))
        with self.assertRaisesRegex(ValueError,"Exploratory"):
            assemble(self.files)

    def test_cross_panel_contact(self):
        def bad(rows):
            next(r for r in rows if r.get("evidence")=="lead")["a"]="QED-7.SG"
        for key in (JEWISH_ROLES, EXPLORATORY_ROLES):
            change(self.files,key,bad)
        with self.assertRaisesRegex(ValueError,"Invalid pedigree comparison"):
            assemble(self.files)

    def test_pending_and_retired(self):
        name = "context/jewish/reviews.tsv"
        rows = table(self.files[name])
        next(r for r in rows if r["window"]=="W0147")["proposal"]="retired"
        self.files[name] = tsv(rows)
        manifest = table(self.files["manifest.tsv"])
        next(r for r in manifest if r["file"]==name).update(
            bytes=len(self.files[name]),sha256=digest(self.files[name]))
        self.files["manifest.tsv"] = tsv(manifest)
        with self.assertRaisesRegex(ValueError,"Review proposal"):
            assemble(self.files)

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
        result = assemble(self.files)
        panel = parsed(result["merged.jsonl"])[1]
        self.assertEqual(len(panel.people),len({r["master_id"] for r in panel.people.values()}))
        self.assertEqual({"mediterranean","jewish","pacific","lake_sevan","middle_east",
                          "dulan","xinjiang","xiongnu_mongolia","iron_age_kazakhstan","roman_iberia","roman_italy","roman_balkans","roman_anatolia","punic_greek_med","carpathian_migration","aegean_anatolia_ba","iron_age_nw_europe","medieval_mediterranean","medieval_nw_europe","maghreb_canaries","nubia_kulubnarti","steppe_altai","oceania_isea","americas","sarmatian_wielbark","kazakh_elite_nomads","swahili_coast","slavic_period","viking_scandinavia","central_europe_steppe_ba","central_europe_neolithic_ca","pontic_volga_steppe_ba"},
                         {r["name"] for r in table(result["manifest.tsv"]) if r["role"]=="main"})
        self.assertEqual({"pan_mediterranean", "steppe_danube", "viking_seams", "isolated_connected_sweeps"},
                         {r["name"] for r in table(result["manifest.tsv"]) if r["role"]=="evidence"})
        by_id = {r["id"]:r for r in table(result["membership.tsv"])}
        self.assertEqual(by_id["I21116.AG"], dict(id="I21116.AG", panels="jewish,middle_east",
                         roots="middle_east", segment_or_entry_source="", map_id=""))
        self.assertEqual(by_id["QED-7.SG"]["segment_or_entry_source"], "mediterranean")
        self.assertEqual(by_id["QED-7.SG"]["map_id"], "grch37_mediterranean_legacy")
        self.assertEqual(panel.people["I21116.AG"]["root_in"],["middle_east"])
        self.assertEqual(panel.people["I21116.AG"]["archive_assessment"],"Pass")
        self.assertEqual(panel.people["I21116.AG"]["review"],"none")
        records = [json.loads(line) for line in result[MERGED_ROLES].splitlines()]
        for name in ("mediterranean","lake_sevan","middle_east","dulan","xinjiang","xiongnu_mongolia","iron_age_kazakhstan","roman_iberia","roman_italy","roman_balkans","roman_anatolia","punic_greek_med","carpathian_migration","aegean_anatolia_ba","iron_age_nw_europe","medieval_mediterranean","medieval_nw_europe","maghreb_canaries","nubia_kulubnarti","steppe_altai","oceania_isea","americas","sarmatian_wielbark","kazakh_elite_nomads","swahili_coast","slavic_period","viking_scandinavia","central_europe_steppe_ba","central_europe_neolithic_ca","pontic_volga_steppe_ba"):
            source = self.files[f"context/{name}/pedigrees.jsonl"]
            self.assertEqual([dict(r,release=panel.digest,source=name+"/"+r["source"])
                              for r in map(json.loads,source.splitlines())],
                             [r for r in records if r["source"].startswith(name+"/")])
        self.assertEqual(sum(r.get("person")=="I21116.AG" for r in records),1)
        self.assertTrue(any(r.get("evidence")=="hold" and r["source"].startswith("middle_east/")
                            for r in records))

    def change_table(self, name, edit):
        rows = table(self.files[name])
        edit(rows)
        self.files[name] = tsv(rows)
        manifest = table(self.files["manifest.tsv"])
        next(r for r in manifest if r["file"]==name).update(
            bytes=len(self.files[name]),sha256=digest(self.files[name]))
        self.files["manifest.tsv"] = tsv(manifest)

    def test_shared_specimen_conflict(self):
        self.change_table("context/middle_east/people.tsv",
                          lambda rows: next(r for r in rows if r["master_id"]=="I21116").update(skeletal_code="other"))
        with self.assertRaisesRegex(ValueError,"skeletal_code"):
            assemble(self.files)

    def test_master_alias(self):
        self.change_table("context/lake_sevan/people.tsv", lambda rows: rows[0].update(master_id="I21116"))
        with self.assertRaisesRegex(ValueError,"master ID"):
            assemble(self.files)

    def test_shared_review_conflict(self):
        change(self.files,"middle_east.jsonl",
               lambda rows: next(r for r in rows if r.get("id")=="I21116.AG").update(review="Pass"))
        with self.assertRaisesRegex(ValueError,"review"):
            assemble(self.files)

    def test_changed_sevan_map(self):
        self.change_table("context/lake_sevan/map.tsv", lambda rows: rows[0].update(offset_cm="123"))
        with self.assertRaisesRegex(ValueError,"Regional interval"):
            assemble(self.files)

    def test_unbound_regional_evidence(self):
        change(self.files,"context/mediterranean/pedigrees.jsonl",
               lambda rows: rows[0].update(release="different"))
        with self.assertRaisesRegex(ValueError,"Outdated"):
            assemble(self.files)

    def test_changed_regional_parent(self):
        change(self.files,"context/lake_sevan/pedigrees.jsonl",
               lambda rows: next(r for r in rows if r.get("evidence")=="parent_child").update(
                   parent="unknown",evidence="recorded"))
        with self.assertRaisesRegex(ValueError,"Family evidence"):
            assemble(self.files)

    def test_missing_regional_family_context(self):
        key = "context/middle_east/pedigrees.jsonl"
        del self.files[key]
        self.files["manifest.tsv"]=tsv([r for r in table(self.files["manifest.tsv"]) if r["file"]!=key])
        with self.assertRaisesRegex(ValueError,"Incomplete regional family"):
            assemble(self.files)

    def test_inferred_roles_excluded(self):
        def bad(rows):
            next(r for r in rows if r["kind"]=="arm")["evidence"]="inferred"
        change(self.files,"context/pacific/pedigrees.jsonl",bad)
        with self.assertRaisesRegex(ValueError,"Unknown pedigree evidence"):
            assemble(self.files)

    def test_identity(self):
        self.files["identities.tsv"] = tsv(table(self.files["identities.tsv"])[1:])
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            assemble(self.files)

    def test_conflict(self):
        def disagreement(rows):
            next(r for r in rows if r.get("id") == "QED-7.SG")["assay"] = "conflict"
        change(self.files, "mediterranean.jsonl", disagreement)
        with self.assertRaisesRegex(ValueError, "assay"):
            assemble(self.files)

    def test_incompatible_build(self):
        change(self.files, "pacific.jsonl", lambda rows: rows[0].update(build="other"))
        with self.assertRaisesRegex(ValueError, "incompatible"):
            assemble(self.files)

    def test_new_bridge(self):
        def bridge(rows):
            rows.append(dict(kind="link", a="QED-7.SG", b="I14741.AG.TW",
                             span=[3, 38401677, 53217413, "61", "69"], ref="artificial test only"))
        change(self.files, "jewish.jsonl", bridge)
        with self.assertRaisesRegex(ValueError, "genetic maps"):
            assemble(self.files)

    def test_regional_lineage_scope(self):
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
        header, *reg_rows = map(json.loads, result[lineages.MAPPING].splitlines())
        self.assertEqual(header, dict(kind="lineages", schema=1, release=merged.digest))
        self.assertFalse([r for r in reg_rows if r["kind"] == "mapping"])
        seen, keys, blocked = set(), set(), set()
        for name in lineages.EUROPE_STEPPE_PREHISTORIC_NETWORKS:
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
        self.assertEqual(len(seen), 11422)
        self.assertEqual(len(keys), 17385)
        self.assertEqual(len([r for r in reg_rows if r["kind"] == "observation"]), 17385)
        self.assertEqual({(r["a"], r["b"]) for r in reg_rows if r["kind"] == "hold"},
                         blocked | {("PCA0333.SG", "PCA0386.SG")})
        self.assertEqual({who for who in seen if "jewish" in person_networks(merged.people[who])},
                         {r["id"] for r in table(result["identities.tsv"])})

    def test_lineage_calls_and_limits(self):
        result = assemble(self.files)
        counts = table(result[lineages.COUNTS])
        totals = [sum(int(r[k]) for r in counts) for k in
                  ("people","any_reported","y_reported","mt_reported","any_unflagged",
                   "y_unflagged","mt_unflagged","missing_calls","held_pairs")]
        self.assertEqual(totals, [11422,10084,5701,9266,8454,4504,8070,2301,34])
        calls = {(r["person"],r["system"]): r for name in lineages.EUROPE_STEPPE_PREHISTORIC_NETWORKS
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
        self.change_table("context/pacific/people.tsv", lambda rows: rows[0].update(mt_haplo="H"))
        with self.assertRaisesRegex(ValueError, "Archive lineage mismatch"):
            assemble(self.files)

    def test_changed_public_archive(self):
        self.change_table(lineages.PACIFIC_INPUTS, lambda rows: rows[0].update(sha256="0"*64))
        with self.assertRaisesRegex(ValueError, "annotation provenance"):
            assemble(self.files)

    def test_changed_lineage_extract(self):
        self.files[lineages.ARCHIVE] += b"altered"
        with self.assertRaisesRegex(ValueError, "annotation extract"):
            assemble(self.files)
        del self.files[lineages.ARCHIVE]
        with self.assertRaisesRegex(ValueError, "Incomplete regional lineage inputs"):
            assemble(self.files)

    def test_earlier_regional_release_and_offline_integrity(self):
        old = HERE / "releases" / "393ff1c403a9613b0b9c4381fd9216e3447b06d8bf5b285e8a927c086eada34c"
        self.assertEqual(verify(old), old.name)
        result = assemble(self.files)
        prior = dict(self.files)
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
        old = HERE / "releases" / "d374a4414fffaf5727cf1d20e6e4c4803a7b03154c4d4bbd06e7ce6e61c167a5"
        self.assertEqual(verify(old), old.name)
        result = assemble(self.files)
        prior = {k: v for k, v in self.files.items() if k not in full.TABLES}
        prior["manifest.tsv"] = tsv([r for r in table(prior["manifest.tsv"]) if r["file"] in prior])
        for name, data in assemble(prior).items():
            if name not in {"README.md", "checksums.tsv", "manifest.tsv"}:
                self.assertEqual(result[name], data, name)
        # Canonical mode emits standalone deduplicated merged lineages with zero mapping rows
        c_head, *c_rows = map(json.loads, result[full.MAPPING].splitlines())
        target = parsed(result["merged.jsonl"])[1]
        self.assertEqual(c_head, dict(kind="lineages", schema=1, release=target.digest))
        self.assertFalse([r for r in c_rows if r["kind"] == "mapping"])
        self.assertEqual(len([r for r in c_rows if r["kind"] == "observation"]), 17519)
        self.assertEqual(len([r for r in c_rows if r["kind"] == "hold"]), 35)
        # Legacy mode (without maps.tsv) rejects evidence layers, and without them preserves union mapping rows
        no_maps = {k: v for k, v in self.files.items() if k != "maps.tsv"}
        with self.assertRaisesRegex(ValueError, "Evidence layers require maps.tsv"):
            assemble(no_maps)
        ev_files = {r["file"] for r in table(self.files["manifest.tsv"]) if r["role"] == "evidence"}
        legacy_files = {k: v for k, v in no_maps.items() if k not in ev_files}
        legacy_files["manifest.tsv"] = tsv([r for r in table(self.files["manifest.tsv"]) if r["role"] != "evidence"])
        legacy_res = assemble(legacy_files)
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
            [11510,10164,8524,17519,17971,35])

    def test_jewish_companions(self):
        result = assemble(self.files)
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
                          next(r for r in rows if r["person"]=="I21116.AG").update(branch="Other"))
        with self.assertRaisesRegex(ValueError, "Jewish observations"):
            assemble(self.files)

    def test_changed_companion_binding(self):
        self.change_table(full.BASE+"lineage_bindings.tsv",
                          lambda rows: rows[1].update(family="pedigrees.jsonl"))
        with self.assertRaisesRegex(ValueError, "Outdated lineage binding"):
            assemble(self.files)

    def test_changed_family_lineage_claim(self):
        self.change_table(full.BASE+"lineage_connections.tsv", lambda rows:
                          rows[0].update(mt="label_only"))
        with self.assertRaisesRegex(ValueError, "Jewish comparison disagreement"):
            assemble(self.files)

    def test_incomplete_lineage_handoff(self):
        del self.files[full.BASE+"erfurt_labels.tsv"]
        self.files["manifest.tsv"] = tsv([r for r in table(self.files["manifest.tsv"]) if r["file"] in self.files])
        with self.assertRaisesRegex(ValueError, "Incomplete Jewish lineage handoff"):
            assemble(self.files)

    def test_extended_release(self):
        old = HERE / "releases" / "ac3643e7e47b3d867428e1a0465212121fae27806141b762c2bf128841db6175"
        self.assertEqual(verify(old), old.name)
        prev5 = HERE / "releases" / "d59993f6d77ef741a91fb700c0747d34860d5278f9ede1f77550eba7f4d290c5"
        self.assertEqual(verify(prev5), prev5.name)
        prev7 = HERE / "releases" / "dcf30796a3b723b9e0aa716a14a69ad2887b56ec6455d699bf11bcc13b4b2a11"
        self.assertEqual(verify(prev7), prev7.name)
        prev9 = HERE / "releases" / "cdffac3fd021b5902c1ca759ecfd76219d65ad5d9ccf82fa38d01224a31ca209"
        self.assertEqual(verify(prev9), prev9.name)
        prev10 = HERE / "releases" / "5baabc1682f1870c73314012cdc4ab30120ff16dcfc6704e9db0b835a8a817d9"
        self.assertEqual(verify(prev10), prev10.name)
        prev11 = HERE / "releases" / "6791e2640deff360457838324ca529c883266cdd8353c32513e763f5e04b9ca3"
        self.assertEqual(verify(prev11), prev11.name)
        prev12 = HERE / "releases" / "a5cd52363113bce90d7d659ef0550c0a27af39c5508a30747c4ca75bde75ca48"
        self.assertEqual(verify(prev12), prev12.name)
        prev13 = HERE / "releases" / "325e517e1ce0620f4acaba827fe92c54e71c53f08be578119a81a0eb05704c78"
        self.assertEqual(verify(prev13), prev13.name)
        prev14 = HERE / "releases" / "6236c6ae1db4b901d7b431d449b22142774d71c3da9a832d16ef00428b5da4a5"
        self.assertEqual(verify(prev14), prev14.name)
        prev15 = HERE / "releases" / "da650205be64876c2617607b723ded141bec20ee7fe5d45eb8b24d343116dc5f"
        self.assertEqual(verify(prev15), prev15.name)
        prev15_norwich = HERE / "releases" / "aeec015625d356661ea6e0454a48e4efd84e174e8534ebc90382f0bab9b8d80b"
        self.assertEqual(verify(prev15_norwich), prev15_norwich.name)
        prev17 = HERE / "releases" / "a12da9f71af1af11616c1c21410806f6240eab2b613e8077a56ba2de474f4525"
        self.assertEqual(verify(prev17), prev17.name)
        prev17_supp = HERE / "releases" / "073ec56aba7e41b30f4d0c8e9205b6fba10ceae189a7aa36d4cde8ab5125864b"
        self.assertEqual(verify(prev17_supp), prev17_supp.name)
        prev19 = HERE / "releases" / "cd1cc150202b1515f8860c976a29541755f3b283436b996a08c0a5ac684f043a"
        self.assertEqual(verify(prev19), prev19.name)
        prev22 = HERE / "releases" / "d9ddd37cd2a9c5d9e5466706c9f0d8bbc1c789629c45fbaa80bf65ef146f8d9c"
        self.assertEqual(verify(prev22), prev22.name)
        prev22_roq12 = HERE / "releases" / "95803805d819495fb9b2b20cf2f14bcf6b26a6fd69c2927fcb917a8bf6d028f1"
        self.assertEqual(verify(prev22_roq12), prev22_roq12.name)
        prev24 = HERE / "releases" / "d677899aeffd7e57a05ae9912dbf13b41a747791e225982a9c20bbf8ea033fdf"
        self.assertEqual(verify(prev24), prev24.name)
        prev26 = HERE / "releases" / "2fa6aa3bc88d68ed3d8f78e5aea589dd3af0fe35351a0dc4332681c3cabb61bf"
        self.assertEqual(verify(prev26), prev26.name)
        prev26_ycw = HERE / "releases" / "d149e9c352d16064bcd1be39a5c7b49091a1bb405d7d447d692cfa22ad037003"
        self.assertEqual(verify(prev26_ycw), prev26_ycw.name)
        prev27 = HERE / "releases" / "7a520ab9a9f1c345d311d385ad904527ffd23996985d00abd31d7f679e9ccb1e"
        self.assertEqual(verify(prev27), prev27.name)
        prev28_legacy = HERE / "releases" / "dc80a7b6bedb8db195b3ad3a0367a9960c2357a7b09e26de7481b296d172ae5a"
        self.assertEqual(verify(prev28_legacy), prev28_legacy.name)
        prev28_clean_v1 = HERE / "releases" / "7348bc78c18b3d22ea4973e31ac9ca85fe36ea3d7542bf6155cc271c2b821c49"
        self.assertEqual(verify(prev28_clean_v1), prev28_clean_v1.name)
        prev28_v1 = HERE / "releases" / "1702f433214e1fbc43bfd3131b117a3152ba4c738ca63ac293a4001c9c935037"
        self.assertEqual(verify(prev28_v1), prev28_v1.name)
        prev29_v1 = HERE / "releases" / "0da4119fa5f4ff4be87548b70d832cfb356538c760dfa833c5f0f41da7e56ebd"
        self.assertEqual(verify(prev29_v1), prev29_v1.name)
        prev29_s57 = HERE / "releases" / "aeae696a32e0949b0f52783f68877e0758d1001d1138f9ce80976d8256605947"
        self.assertEqual(verify(prev29_s57), prev29_s57.name)
        result = assemble(self.files)
        index_text = result["README.md"].decode()
        self.assertNotIn(" addition\n", index_text)
        self.assertIn("## Companion files by panel", index_text)
        self.assertIn("canonical-registry-v1", index_text)
        merged = parsed(result["merged.jsonl"])[1]
        before = parsed((prev29_s57 / "merged.jsonl").read_bytes())[1]
        self.assertTrue(all(merged.people[k]["master_id"] == r["master_id"] for k, r in before.people.items()))
        self.assertEqual((len(merged.people), len(merged.links), len(merged.roots), len(merged.entries)), (11510, 6476, 11210, 1918))
        self.assertTrue(set(before.links) <= set(merged.links))
        header, *records = map(json.loads, result["context/merged/projection.jsonl"].splitlines())
        self.assertEqual(header["release"], merged.digest)
        self.assertEqual(sum(len(r.get("observations", {})) + len(r.get("crosswalk", {})) for r in records), 11808)
        # Verify preserved pre-Norwich archives, ROQ12 + ROQ12xROQ2 arm, direct Norwich entries, and Norwich cohort leads
        old_main = parsed(result["archive/jewish-erfurt-tarrega.jsonl"])[1]
        old_exp = parsed(result["archive/jewish-exploratory-erfurt-tarrega.jsonl"])[1]
        cur_main = parsed(result["jewish.jsonl"])[1]
        cur_exp = parsed(result["alternatives/jewish-exploratory.jsonl"])[1]
        self.assertEqual((len(old_main.people), len(old_main.links)), (379, 139))
        self.assertEqual((len(old_exp.people), len(old_exp.links)), (379, 144))
        self.assertEqual((len(cur_main.people), len(cur_main.links), len(cur_main.entries)), (383, 197, 1918))
        self.assertEqual((len(cur_exp.people), len(cur_exp.links), len(cur_exp.entries)), (383, 367, 1918))
        merged_peds = [json.loads(l) for l in result[MERGED_ROLES].splitlines()]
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
        result = assemble(self.files)
        cm_rows = list(map(json.loads, result[lineages.path("carpathian_migration")].splitlines()))
        cm_calls = {(r["person"], r["system"]): r for r in cm_rows if r["kind"] == "observation"}
        cm_holds = {(r["a"], r["b"]) for r in cm_rows if r["kind"] == "hold"}
        # Cross-publication Kunpeszér duplicate hold preserved in lineages and pedigrees
        self.assertEqual(cm_holds, {("KFP-7.SG", "KUP004.AG")})
        merged = parsed(result["merged.jsonl"])[1]
        # 29 Jewish-arm profiles remain owned solely by jewish
        for who in ("MGS110.AG", "MGS115.AG", "TGH058.AG", "OBT-56.SG"):
            self.assertEqual(person_networks(merged.people[who]), ["jewish"])
        # Shared arm-free profile KFP-7.SG carries both panel memberships
        self.assertEqual(person_networks(merged.people["KFP-7.SG"]), ["carpathian_migration", "jewish"])
        # Unannotated Tisza Avar pair SZOD1-829.SG x TMH-199.SG is present in merged links
        self.assertIn(("SZOD1-829.SG", "TMH-199.SG"), {tuple(sorted((l.a, l.b))) for l in merged.links})
        # Stage 3 diploid-validated cross-site leads are preserved in merged pedigrees
        merged_peds = [json.loads(l) for l in result[MERGED_ROLES].splitlines()]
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
        # Tampering with Carpathian focal interval evidence fails verification
        self.change_table("context/carpathian_migration/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["pair_role"] == "focal").update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "carpathian_migration window"):
            assemble(self.files)

    def test_aegean_ba_and_iron_age_nw_panels_and_safeguards(self):
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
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
        merged_peds = [json.loads(l) for l in result[MERGED_ROLES].splitlines()]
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
        # Tampering with iron_age_nw_europe focal interval evidence fails verification
        self.change_table("context/iron_age_nw_europe/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "CGG_2_021839" and r["b"] == "I17145").update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "iron_age_nw_europe window"):
            assemble(self.files)

    def test_supplemental_lineage_standard_and_safeguards(self):
        result = assemble(self.files)
        supp_path = "context/supplemental/prjeb53564_mt.tsv"
        supp_sha = digest(result[supp_path])
        all_obs = [
            r for name in lineages.MEDIEVAL_NW_NETWORKS
            for r in map(json.loads, result[lineages.path(name)].splitlines())
            if r["kind"] == "observation"
        ]
        supp_obs = {r["person"]: r for r in all_obs if r["method"] == "markers"}
        arch_obs = {(r["person"], r["system"]): r for r in all_obs if r["method"] == "archive"}
        # 117 PRJEB53564 recoveries attached across 9 regional panels (103 HIGH, 12 MODERATE, 2 LOW_QC)
        self.assertEqual(len(supp_obs), 117)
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
        self.assertEqual(len(by_sys["Y"]["observations"]), 4207)
        self.assertEqual(len(by_sys["Y"]["crosswalk"]), 270)
        self.assertEqual(len(by_sys["Y"]["origins"]), 3)
        self.assertEqual(len(by_sys["mt"]["observations"]), 7331)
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
        for mutate, pattern in (
            (lambda rows: next(r for r in rows if r["genetic_id"] == "R11109.SG").update(master_id="WRONG"),
             "Supplemental identity or assay mismatch"),
            (lambda rows: next(r for r in rows if r["genetic_id"] == "R11109.SG").update(assay="1240k"),
             "Supplemental identity or assay mismatch"),
            (lambda rows: next(r for r in rows if r["genetic_id"] == "R11109.SG").update(source_sha256="bad"),
             "Invalid supplemental source_sha256"),
            (lambda rows: next(r for r in rows if r["genetic_id"] == "R11109.SG").update(callable_ref=".."),
             "Missing supplemental marker provenance"),
        ):
            saved = dict(self.files)
            self.change_table(supp_path, mutate)
            with self.assertRaisesRegex(ValueError, pattern):
                assemble(self.files)
            self.files = saved

    def test_medieval_med_and_medieval_nw_panels_and_safeguards(self):
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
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
        # Tampering with medieval_nw_europe focal interval evidence fails verification
        self.change_table("context/medieval_nw_europe/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "ST0027" and r["b"] == "ST2101").update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "medieval_nw_europe window"):
            assemble(self.files)

    def test_north_africa_and_steppe_altai_panels_and_safeguards(self):
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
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
        # Tampering with steppe_altai focal interval evidence fails verification
        self.change_table("context/steppe_altai/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "BGD001" and r["b"] == "I30387").update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "steppe_altai window"):
            assemble(self.files)

    def test_oceania_isea_and_americas_panels_and_safeguards(self):
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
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
        # Tampering with oceania_isea or americas focal interval evidence fails verification
        saved = dict(self.files)
        self.change_table("context/oceania_isea/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "APN001" and r["b"] == "APN005").update(window="4:80.62:90.62"))
        with self.assertRaisesRegex(ValueError, "oceania_isea window"):
            assemble(self.files)
        self.files = saved
        self.change_table("context/americas/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "2417J" and r["b"] == "333B").update(window="2:18.83:28.83"))
        with self.assertRaisesRegex(ValueError, "americas window"):
            assemble(self.files)

    def test_study51_sarmatian_wielbark_and_kazakh_elite_nomads_safeguards(self):
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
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
        merged_peds = [json.loads(l) for l in result[MERGED_ROLES].splitlines()]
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
        ke_arms = {tuple(sorted((r["a"], r["b"]))): r["evidence"] for r in merged_peds if r["kind"] == "arm" and r["source"].startswith("kazakh_elite_nomads/")}
        self.assertEqual(ke_arms, {
            ("BIR004", "BIR005"): "lead",
            ("BIR004", "BIR006"): "lead",
            ("BKB002", "BKB003"): "lead",
            ("BRE016", "BRE027"): "lead",
            ("ESZ011", "ESZ012"): "recorded",
        })
        self.assertNotIn(("BIR002", "SHI002"), ke_arms)
        # Tampering with Study 51 focal interval evidence fails verification
        saved = dict(self.files)
        self.change_table("context/sarmatian_wielbark/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "AND-128" and r["b"] == "AND-138").update(window="1:115.23:125.23"))
        with self.assertRaisesRegex(ValueError, "sarmatian_wielbark window"):
            assemble(self.files)
        self.files = saved
        self.change_table("context/kazakh_elite_nomads/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "ESZ011" and r["b"] == "ESZ012").update(window="1:24.26:34.26"))
        with self.assertRaisesRegex(ValueError, "kazakh_elite_nomads window"):
            assemble(self.files)

    def test_study17_swahili_coast_and_study52_levant_modern_safeguards(self):
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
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
        # Tampering with swahili_coast intervals or levant_modern pedigree release fails verification
        saved = dict(self.files)
        self.change_table("context/swahili_coast/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "I7934" and r["b"] == "I7942").update(window="1:45.64:55.64"))
        with self.assertRaisesRegex(ValueError, "swahili_coast window"):
            assemble(self.files)
        self.files = saved
        change(self.files, LEVANT_MODERN_ROLES, lambda rows: rows[0].update(release="different"))
        with self.assertRaisesRegex(ValueError, "Outdated Levant modern"):
            assemble(self.files)

    def test_study54_slavic_period_safeguards(self):
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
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
        # 339 merged pedigree arms: 335 screen_segment + 4 Stage-2 validated Niederwünsch-Steuden leads
        merged_peds = [json.loads(l) for l in result[MERGED_ROLES].splitlines()]
        sp_arms = [r for r in merged_peds if r["kind"] == "arm" and r["source"].startswith("slavic_period/")]
        self.assertEqual(len(sp_arms), 339)
        self.assertEqual(sum(r["evidence"] == "screen_segment" for r in sp_arms), 335)
        sp_leads = {tuple(sorted((r["a"], r["b"]))) for r in sp_arms if r["evidence"] == "lead"}
        self.assertEqual(sp_leads, {
            ("NDW061", "SDN022"), ("NDW159", "SDN007"),
            ("NDW159", "SDN008"), ("NDW159", "SDN009"),
        })
        # Tampering with either main_windows.tsv or tv_only_windows.tsv fails verification
        saved = dict(self.files)
        self.change_table("context/slavic_period/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "OBM027" and r["b"] == "OBM031").update(window="1:84.60:94.60"))
        with self.assertRaisesRegex(ValueError, "slavic_period window"):
            assemble(self.files)
        self.files = saved
        self.change_table("context/slavic_period/tv_only_windows.tsv",
                          lambda rows: next(r for r in rows if r["a"] == "NDW008" and r["b"] == "NDW183").update(window="12:101.63:111.63"))
        with self.assertRaisesRegex(ValueError, "slavic_period tv_only window"):
            assemble(self.files)

    def test_punic_greek_med_panel_and_safeguards(self):
        result = assemble(self.files)
        pg_rows = list(map(json.loads, result[lineages.path("punic_greek_med")].splitlines()))
        pg_holds = {(r["a"], r["b"]) for r in pg_rows if r["kind"] == "hold"}
        # Unannotated Etruscan Monteriggioni duplicate hold preserved in lineages and pedigrees
        self.assertEqual(pg_holds, {("EV19.SG", "EV7A.SG")})
        # Anchor profiles remain owned by mediterranean and Roman panels without regional duplication
        merged = parsed(result["merged.jsonl"])[1]
        self.assertEqual(person_networks(merged.people["I2201.AG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["I35325.TW"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["I7221.SG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["TAQ015.AG"]), ["roman_italy"])
        # Sex-unknown Monteriggioni profiles carry sex="?" in pedigrees
        pg_peds = [json.loads(l) for l in result["context/punic_greek_med/pedigrees.jsonl"].splitlines()]
        self.assertEqual(next(r for r in pg_peds if r.get("person") == "EV19.SG")["sex"], "?")
        # Tampering with Punic-Greek focal interval evidence fails verification
        self.change_table("context/punic_greek_med/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["pair_role"] == "focal").update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "punic_greek_med window"):
            assemble(self.files)

    def test_roman_anatolia_panel_and_safeguards(self):
        result = assemble(self.files)
        an_rows = list(map(json.loads, result[lineages.path("roman_anatolia")].splitlines()))
        an_calls = {(r["person"], r["system"]): r for r in an_rows if r["kind"] == "observation"}
        an_holds = {(r["a"], r["b"]) for r in an_rows if r["kind"] == "hold"}
        self.assertEqual(an_holds, set())
        # Anchor profiles remain owned by mediterranean without regional duplication or cross-map bridges
        merged = parsed(result["merged.jsonl"])[1]
        self.assertEqual(person_networks(merged.people["NEV021.AG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["QED-2.SG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["QED-7.SG"]), ["jewish", "mediterranean"])
        # Normalized ASCII date on EphesosOctagonI.SG is preserved and printable
        self.assertTrue(merged.people["EphesosOctagonI.SG"]["date"].isprintable())
        self.assertIn("2180 ± 15 BP", merged.people["EphesosOctagonI.SG"]["date"])
        # Archive warning flag on I10429.AG is preserved conservatively
        self.assertTrue(any("mtcontam" in fl for fl in an_calls["I10429.AG", "mt"]["flags"]))
        # Tampering with Roman Anatolia focal interval evidence fails verification
        self.change_table("context/roman_anatolia/main_windows.tsv",
                          lambda rows: next(r for r in rows if r["pair_role"] == "focal").update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "roman_anatolia window"):
            assemble(self.files)

    def test_roman_balkans_panel_and_safeguards(self):
        result = assemble(self.files)
        bk_rows = list(map(json.loads, result[lineages.path("roman_balkans")].splitlines()))
        bk_calls = {(r["person"], r["system"]): r for r in bk_rows if r["kind"] == "observation"}
        bk_holds = {(r["a"], r["b"]) for r in bk_rows if r["kind"] == "hold"}
        self.assertEqual(bk_holds, set())
        # Anchor profiles remain in their existing panels without regional duplication or cross-map bridges
        merged = parsed(result["merged.jsonl"])[1]
        self.assertEqual(person_networks(merged.people["I26709.AG"]), ["jewish", "mediterranean"])
        self.assertEqual(person_networks(merged.people["I26753.AG"]), ["jewish", "mediterranean"])
        self.assertEqual(person_networks(merged.people["I33809.TW"]), ["jewish"])
        self.assertEqual(person_networks(merged.people["I33893.TW"]), ["jewish"])
        self.assertEqual(person_networks(merged.people["ASZK-1.SG"]), ["jewish"])
        # PROVISIONAL_PASS Bulgaria burial CGG_2_018087.SG carries conservative lineage flag
        self.assertIn("PROVISIONAL_PASS", bk_calls["CGG_2_018087.SG", "mt"]["flags"])
        # Shared recorded Hvar arms owned once by roman_balkans in merged pedigrees
        merged_peds = [json.loads(l) for l in result[MERGED_ROLES].splitlines()]
        for pair in ({"I33810.TW", "I33886.TW"}, {"I33886.TW", "I33888.TW"}):
            hits = [r for r in merged_peds if r["kind"] == "arm" and {r["a"], r["b"]} == pair]
            self.assertEqual(len(hits), 1)
            self.assertTrue(hits[0]["source"].startswith("roman_balkans/"))
        # Tampering with Roman Balkans interval evidence fails verification
        self.change_table("context/roman_balkans/main_windows.tsv",
                          lambda rows: rows[0].update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "roman_balkans window"):
            assemble(self.files)

    def test_roman_italy_panel_and_safeguards(self):
        result = assemble(self.files)
        it_rows = list(map(json.loads, result[lineages.path("roman_italy")].splitlines()))
        it_calls = {(r["person"], r["system"]): r for r in it_rows if r["kind"] == "observation"}
        it_holds = {(r["a"], r["b"]) for r in it_rows if r["kind"] == "hold"}
        self.assertEqual(it_holds, set())
        # R68.SG and VEN015.AG remain owned by mediterranean (not duplicated in roman_italy)
        merged = parsed(result["merged.jsonl"])[1]
        self.assertEqual(person_networks(merged.people["R68.SG"]), ["mediterranean"])
        self.assertEqual(person_networks(merged.people["VEN015.AG"]), ["jewish", "mediterranean"])
        # Sex-unknown Pesaro burial PF1.SG has no Y call and sex="?" in pedigrees
        self.assertNotIn(("PF1.SG", "Y"), it_calls)
        it_peds = [json.loads(l) for l in result["context/roman_italy/pedigrees.jsonl"].splitlines()]
        self.assertEqual(next(r for r in it_peds if r.get("person") == "PF1.SG")["sex"], "?")
        # PROVISIONAL_PASS Ripa_Bianca burial CGG_2_019380.SG carries conservative lineage flag
        self.assertIn("PROVISIONAL_PASS", it_calls["CGG_2_019380.SG", "mt"]["flags"])
        # Tampering with Roman Italy interval evidence fails verification
        self.change_table("context/roman_italy/main_windows.tsv",
                          lambda rows: rows[0].update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "roman_italy window"):
            assemble(self.files)

    def test_roman_iberia_panel_and_safeguards(self):
        result = assemble(self.files)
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
        merged_peds = [json.loads(l) for l in result[MERGED_ROLES].splitlines()]
        miroico = [r for r in merged_peds if r["kind"] == "arm" and {r["a"], r["b"]} == {"R10499.SG", "R10501.SG"}]
        self.assertEqual(len(miroico), 1)
        self.assertTrue(miroico[0]["source"].startswith("roman_iberia/"))
        # Tampering with Roman Iberia interval evidence fails verification
        self.change_table("context/roman_iberia/main_windows.tsv",
                          lambda rows: rows[0].update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "roman_iberia window"):
            assemble(self.files)

    def test_steppe_panels_and_safeguards(self):
        result = assemble(self.files)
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
        # Tampering with Xiongnu Mongolia interval evidence fails verification
        self.change_table("context/xiongnu_mongolia/main_windows.tsv",
                          lambda rows: rows[0].update(window="1:10.00:20.00"))
        with self.assertRaisesRegex(ValueError, "xiongnu_mongolia window"):
            assemble(self.files)

    def test_silk_road_panels_and_safeguards(self):
        result = assemble(self.files)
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
        # Tampering with Dulan or Xinjiang interval evidence fails verification
        self.change_table("context/dulan/main_windows.tsv", lambda rows: rows[0].update(window="11:33.23:44.23"))
        with self.assertRaisesRegex(ValueError, "Dulan window"):
            assemble(self.files)

    def test_extended_reference_tampering(self):
        self.change_table("context/merged/trees.tsv", lambda rows: rows[0].update(parent="X"))
        with self.assertRaisesRegex(ValueError, "Review input"):
            assemble(self.files)

    def test_date_hold_cannot_be_promoted(self):
        change(self.files, "context/lake_sevan/pedigrees.jsonl",
               lambda rows: next(r for r in rows if r.get("evidence") == "hold").update(evidence="recorded"))
        with self.assertRaisesRegex(ValueError, "Family evidence"):
            assemble(self.files)

    def test_iron_age_cohort(self):
        self.change_table("context/mediterranean/additions.tsv", lambda rows: rows.pop())
        with self.assertRaisesRegex(ValueError, "Iron Age roster"):
            assemble(self.files)

    def test_last_good_generation(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            ready = assemble(self.files)
            self.assertTrue(publish(root, ready))
            old = (root / "current").resolve()
            self.assertFalse(publish(root, ready))
            # A real source edit must change the generation without replacing the old one.
            change(self.files, "archive/jewish-original.jsonl",
                   lambda rows: rows[0].update(name="Changed"))
            new = assemble(self.files)
            self.assertTrue(publish(root, new))
            self.assertNotEqual(old, (root / "current").resolve())
            verify(old)
            self.files["pacific.jsonl"] += b"invalid"
            with self.assertRaises(ValueError):
                publish(root, assemble(self.files))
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
            self.assertEqual(assemble(first)["merged.jsonl"], second["merged.jsonl"])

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
        result = assemble(self.files)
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
        self.assertEqual(len(y_proj["observations"]), 4207)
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
        result = assemble(self.files)
        merged_rows, merged = parsed(result["merged.jsonl"])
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

        # Existing link inside steppe_altai to confirm identical-segment deduplication
        existing_link = next(r for r in merged_rows[1:] if r["kind"] == "link" and r["network"] == "steppe_altai")
        # Same-map cross-panel link joining two already-active grch37_1240k_std profiles
        # (BGD001.AG in steppe_altai x SZOD1-829.SG in carpathian_migration) + new arm + new hold
        same_map = add_evidence(self.files, "steppe_seam_test", "grch37_1240k_std", [
            dict(kind="person_check", id="BGD001.AG", master_id="BGD001", assay=merged.people["BGD001.AG"]["assay"]),
            dict(kind="link", a="BGD001.AG", b="SZOD1-829.SG",
                 span=[1, 1000000, 20000000, "5.0", "25.0"], ref="seam_bridge_1"),
            dict(kind="link", a=existing_link["a"], b=existing_link["b"],
                 span=existing_link["span"], ref="dup_same_segment"),
            dict(kind="arm", a="BGD001.AG", b="SZOD1-829.SG", evidence="lead",
                 copy="unknown", markers=100000, parent="unknown", detection=None, source="stage3_seam"),
            dict(kind="arm", a="BGD001.AG", b="I21116.AG", evidence="hold",
                 copy="unknown", markers=50000, parent="unknown", detection=None, source="synthetic_hold"),
        ])
        ev_res = assemble(same_map)
        ev_merged = parsed(ev_res["merged.jsonl"])[1]
        self.assertEqual(len(ev_merged.links), len(merged.links) + 1)
        self.assertIn(("BGD001.AG", "SZOD1-829.SG"), {tuple(sorted((l.a, l.b))) for l in ev_merged.links})
        ev_peds = [json.loads(l) for l in ev_res[MERGED_ROLES].splitlines() if json.loads(l)["kind"] == "arm"]
        self.assertTrue(any({r["a"], r["b"]} == {"BGD001.AG", "SZOD1-829.SG"} and r["evidence"] == "lead" for r in ev_peds))
        ev_lins = [json.loads(l) for l in ev_res[full.MAPPING].splitlines()[1:]]
        self.assertIn(("BGD001.AG", "I21116.AG"), {(r["a"], r["b"]) for r in ev_lins if r["kind"] == "hold"})
        ev_counts = {r["name"]: r for r in table(ev_res["counts.tsv"])}
        self.assertEqual((ev_counts["steppe_seam_test"]["role"], int(ev_counts["steppe_seam_test"]["segments"])),
                         ("evidence", 2))
        with TemporaryDirectory() as d:
            root = Path(d)
            publish(root, ev_res)
            self.assertEqual(verify(root / "current"), digest(ev_res["checksums.tsv"]))

        # Cross-map guard still blocks joining grch37_1240k_std onto active pacific or jewish endpoints
        bad_pacific = add_evidence(self.files, "bad_pac", "grch37_1240k_std", [
            dict(kind="link", a="I24517.AG", b="BGD001.AG",
                 span=[2, 1000000, 20000000, "5.0", "25.0"], ref="cross_map"),
        ])
        with self.assertRaisesRegex(ValueError, "genetic maps"):
            assemble(bad_pacific)

        bad_jewish = add_evidence(self.files, "bad_jew", "grch37_1240k_std", [
            dict(kind="link", a="I14850.AG", b="BGD001.AG",
                 span=[2, 1000000, 20000000, "5.0", "25.0"], ref="cross_map"),
        ])
        with self.assertRaisesRegex(ValueError, "genetic maps"):
            assemble(bad_jewish)

        # Held-pair guard blocks any evidence link crossing a reviewed hold
        bad_hold = add_evidence(self.files, "bad_hold", "grch37_1240k_std", [
            dict(kind="link", a="MJ-51.SG", b="TAL003.AG",
                 span=[2, 1000000, 20000000, "5.0", "25.0"], ref="across_hold"),
        ])
        with self.assertRaisesRegex(ValueError, "held pair"):
            assemble(bad_hold)

        # Missing maps.tsv entry, unknown endpoint, and mismatched person_check all fail closed
        no_map = add_evidence(self.files, "unmapped_ev", "grch37_1240k_std", [
            dict(kind="link", a="BGD001.AG", b="SZOD1-829.SG",
                 span=[1, 1000000, 20000000, "5.0", "25.0"], ref="x"),
        ], register_map=False)
        with self.assertRaisesRegex(ValueError, "Missing maps.tsv"):
            assemble(no_map)

        bad_id = add_evidence(self.files, "bad_id", "grch37_1240k_std", [
            dict(kind="link", a="NO_SUCH_PERSON", b="BGD001.AG",
                 span=[1, 1000000, 20000000, "5.0", "25.0"], ref="x"),
        ])
        with self.assertRaisesRegex(ValueError, "Unknown or reserved"):
            assemble(bad_id)

        bad_check = add_evidence(self.files, "bad_check", "grch37_1240k_std", [
            dict(kind="person_check", id="BGD001.AG", master_id="WRONG_MASTER"),
            dict(kind="link", a="BGD001.AG", b="SZOD1-829.SG",
                 span=[1, 1000000, 20000000, "5.0", "25.0"], ref="x"),
        ])
        with self.assertRaisesRegex(ValueError, "Master ID mismatch"):
            assemble(bad_check)

    def test_study56_viking_scandinavia_and_evidence_layers(self):
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
        vk_panel = parsed(result["viking_scandinavia.jsonl"])[1]
        self.assertEqual((len(vk_panel.people), len(vk_panel.links)), (575, 22))
        self.assertEqual(len(table(result["context/merged/trees.tsv"])), 6260)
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
        merged_peds = [json.loads(l) for l in result[MERGED_ROLES].splitlines() if json.loads(l)["kind"] == "arm"]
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
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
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
            for r in (json.loads(l) for l in result[MERGED_ROLES].splitlines())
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
        result = assemble(self.files)
        merged = parsed(result["merged.jsonl"])[1]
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


if __name__ == "__main__":
    unittest.main()
