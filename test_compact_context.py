"""Check the packaging change against the same 45 panels before compaction."""
import json
import unittest

import catalog
import combined_lineages
import family_review
import lead_replay
import pair_reviews
import panel_registry
import regional_intervals
import regional_lineages
import union_metadata
from catalog import HERE, digest, table

BEFORE = HERE / "releases" / "a836c695d7c894c16a7893174d265b37286dad636b4b9d9513a86b7bc6a9509c"
AFTER = HERE / "releases" / "5b5f6c49e43a5d416ecfbb9a874afc4afc3c019d36966f75db30f7582571552b"


def checksums(folder):
    raw = (folder / "checksums.tsv").read_bytes()
    if digest(raw) != folder.name:
        raise ValueError(f"Changed release identifier {folder.name}")
    return {r["file"]: r["sha256"] for r in table(raw)}


class CompactContext(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = table((AFTER / "manifest.tsv").read_bytes())
        cls.extracts = {r["file"]: r for r in cls.manifest if r["source_sha256"]}

    def test_only_packaging_changed(self):
        old, new = checksums(BEFORE), checksums(AFTER)
        seams = {p for p in old if p.endswith("/seam_leads.tsv")}
        self.assertEqual(len(seams), 13)
        self.assertEqual(old.keys() - new.keys(), seams | {regional_lineages.MAPPING})
        self.assertFalse(new.keys() - old.keys())
        self.assertEqual({p for p in new if old[p] != new[p]},
                         self.extracts.keys() | {"manifest.tsv", "README.md", pair_reviews.OUTPUT,
                                                regional_intervals.OUTPUT})
        # The validation header identifies the packaged files. All decisions must match verbatim.
        self.assertEqual((BEFORE / pair_reviews.OUTPUT).read_bytes().split(b"\n", 1)[1],
                         (AFTER / pair_reviews.OUTPUT).read_bytes().split(b"\n", 1)[1])
        merged = catalog.parsed((AFTER / "merged.jsonl").read_bytes())[1]
        records = map(json.loads, (AFTER / combined_lineages.MAPPING).read_bytes().splitlines())
        _, *regional = regional_lineages.regional_view(merged, records)
        self.assertEqual(regional_lineages.jsonl(merged, regional),
                         (BEFORE / regional_lineages.MAPPING).read_bytes())

    def test_extracts_preserve_exact_rows_and_interval_evidence(self):
        self.assertEqual(len(self.extracts), 36)
        self.assertEqual(len({r["name"] for r in self.extracts.values()}), 19)
        original_lines = {}
        registered = lead_replay.pins(table)
        for path, meta in self.extracts.items():
            raw = (BEFORE / path).read_bytes()
            data = (AFTER / path).read_bytes()
            self.assertEqual(meta["source_sha256"], digest(raw))
            self.assertEqual(meta["sha256"], digest(data))
            self.assertEqual(registered[path, digest(raw)], digest(data))
            source, rows = raw.splitlines(), data.splitlines()
            self.assertEqual(rows[0], source[0] + b"\tsource_line")
            previous = 1
            for line, row in enumerate(rows[1:], 2):
                values, number = row.rsplit(b"\t", 1)
                original = int(number)
                self.assertGreater(original, previous)
                previous = original
                self.assertEqual(values, source[previous - 1])
                original_lines[path, line] = previous
        self.assertEqual(len(original_lines), 4571)
        path = regional_intervals.OUTPUT
        before = map(json.loads, (BEFORE / path).read_bytes().splitlines())
        after = map(json.loads, (AFTER / path).read_bytes().splitlines())
        old_header, new_header = next(before), next(after)
        for name, artifact in new_header["artifacts"].items():
            if name in self.extracts:
                self.assertEqual(artifact["source_sha256"], old_header["artifacts"][name]["sha256"])
                self.assertEqual(artifact["sha256"], self.extracts[name]["sha256"])
        for old, new in zip(before, after, strict=True):
            screen, line = new["sources"]["screen"]
            if screen in self.extracts:
                new["sources"]["screen"][1] = original_lines[screen, line]
            self.assertEqual(new, old)

    def test_extract_provenance_is_required_for_both_screens(self):
        for filename in lead_replay.LEADS:
            lead = next(r for p, r in self.extracts.items() if p.endswith("/" + filename))
            owner = next(r for r in self.manifest if r["file"] == lead["name"] + ".jsonl")
            files = {r["file"]: (AFTER / r["file"]).read_bytes() for r in (owner, lead)}
            lead_replay.check_sources([owner, lead], files, table)
            for field, value in (("source_sha256", ""), ("source_sha256", "0"*64), ("sha256", "0"*64),
                                 ("path", "other/" + filename), ("revision", "other")):
                with self.subTest(screen=filename, field=field, value=value), self.assertRaises(ValueError):
                    lead_replay.check_sources([owner, dict(lead, **{field: value})], files, table)
        with self.assertRaisesRegex(ValueError, "seam_leads"):
            lead_replay.check_name(dict(lead, path="study/outputs/seam_leads.tsv"))
        with self.assertRaisesRegex(ValueError, "Renamed"):
            lead_replay.check_name(dict(lead, file="context/other.tsv"))

    def test_inventory_and_context_policy(self):
        primary = {r["name"] for r in self.manifest if r["role"] == "main"}
        original = [name for name in panel_registry.PANELS if name != "akbari"]
        self.assertEqual(primary, {"pacific", "jewish", *original})
        names = panel_registry.active_regions(primary)
        self.assertEqual(names, panel_registry.active_regions(AFTER))
        self.assertEqual(names, panel_registry.active_regions(checksums(AFTER)))
        self.assertEqual(list(names), original)
        for missing in ("lake_sevan", "roman_italy", "europe_paleo_meso"):
            with self.subTest(missing=missing), self.assertRaisesRegex(ValueError, "Incomplete regional"):
                panel_registry.active_regions(primary - {missing})
        self.assertTrue(catalog.compact_context(self.manifest))
        self.assertFalse(catalog.compact_context(table((BEFORE / "manifest.tsv").read_bytes())))
        for bad in ([{}, self.manifest[0]], [{"context_policy": "unknown"}], [{"source_sha256": "a"*64}]):
            with self.assertRaises(ValueError):
                catalog.compact_context(bad)

    def test_study_inputs_and_union_profiles_are_independent(self):
        frozen = {p: (AFTER / p).read_bytes() for p in (family_review.INPUTS, "manifest.tsv")}
        original = family_review.check_inputs(frozen, table)
        self.assertNotEqual(original, digest((AFTER / union_metadata.HISTORICAL_PROFILES).read_bytes()))
        frozen[family_review.INPUTS] = frozen[family_review.INPUTS].replace(original.encode(), b"0" * 64)
        with self.assertRaisesRegex(ValueError, "family review inputs"):
            family_review.check_inputs(frozen, table)
        regions = panel_registry.active_regions(AFTER)
        union = {path: (AFTER / path).read_bytes() for path in
                 (union_metadata.ARCHIVE, union_metadata.TREES, union_metadata.Y_CROSSWALK,
                  union_metadata.HISTORICAL_PROFILES)}
        union_metadata.check(union, regions, table)
        for path in union:
            with self.subTest(path=path), self.assertRaises(ValueError):
                union_metadata.check({**union, path: union[path] + b"changed"}, regions, table)
        person = dict(master_id="M", source_networks=["jewish", "regional"])
        profile = dict(genetic_id="P", master_id="M", source_networks="jewish,regional", primary_panel="regional")
        union_metadata.check_profiles([profile], {"P": person})
        for field in profile:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Historical profile"):
                union_metadata.check_profiles([dict(profile, **{field: "other"})], {"P": person})
