"""Test release binding and offline verification with small synthetic files."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import genotype_bundle as bundles


def pin(path):
    data = path.read_bytes()
    return f"{path.name}\t{len(data)}\t{sha256(data).hexdigest()}\n"


class GenotypeBundleTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.release = self.root / "renamed"
        self.release.mkdir()
        graph = self.release / "merged.jsonl"
        graph.write_bytes(b"graph")
        self.manifest = self.release / "checksums.tsv"
        self.manifest.write_text("file\tbytes\tsha256\n" + pin(graph), encoding="utf8")
        collection = bundles.digest(self.manifest)
        self.bundle = self.root / "genotype-bundles" / sha256(b"merge_manifest.tsv").hexdigest()
        self.bundle.mkdir(parents=True)
        self.pins = self.root / "pins.tsv"
        lines = ["collection_sha256\tfile\tbytes\tsha256\n"]
        for name in bundles.FILES:
            path = self.bundle / name
            path.write_bytes(name.encode())
            lines.append(f"{collection}\t{pin(path)}")
        self.pins.write_text("".join(lines), encoding="utf8")

    def test_resolve_and_check_copy(self):
        with patch.object(bundles, "ROOT", self.root):
            self.assertEqual(bundles.verify(self.release, pins=self.pins), self.bundle)
        copy = self.bundle.rename(self.root / "elsewhere")
        self.assertEqual(bundles.verify(self.release, copy, pins=self.pins), copy)

    def test_changed_or_missing_file(self):
        for path in [self.release / "merged.jsonl", *(self.bundle / n for n in bundles.FILES)]:
            with self.subTest(file=path.name):
                original = path.read_bytes()
                path.write_bytes(b"x" * len(original))
                with self.assertRaisesRegex(ValueError, "mismatch"):
                    bundles.verify(self.release, self.bundle, pins=self.pins)
                path.write_bytes(original)
        (self.bundle / "panel.tsv").unlink()
        with self.assertRaises(FileNotFoundError):
            bundles.verify(self.release, self.bundle, pins=self.pins)

    def test_unknown_collection_and_ambiguous_pins(self):
        rows = self.pins.read_bytes().splitlines(keepends=True)
        for changed in (rows[:-1], rows + rows[-1:]):
            self.pins.write_bytes(b"".join(changed))
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                bundles.verify(self.release, self.bundle, pins=self.pins)
        self.manifest.write_bytes(b"other release")
        with self.assertRaisesRegex(ValueError, "No genotype bundle"):
            bundles.verify(self.release, self.bundle, pins=self.pins)

    def test_multi_bundle_selection_preserves_default(self):
        collection = bundles.digest(self.manifest)
        b1_id = sha256(b"merge_manifest.tsv").hexdigest()
        b2_id = sha256(b"merge_manifest_v2").hexdigest()
        b2 = self.root / "genotype-bundles" / b2_id
        b2.mkdir(parents=True)
        (b2 / "merge_manifest.tsv").write_bytes(b"merge_manifest_v2")
        for name in ("panel.tsv", "markers.snp", "panel.npz"):
            (b2 / name).write_bytes((name + "_v2").encode())

        multi_pins = self.root / "multi_pins.tsv"
        lines = ["collection_sha256\tbundle_id\trole\tfile\tbytes\tsha256\n"]
        for name in bundles.FILES:
            lines.append(f"{collection}\t{b1_id}\tdefault\t{pin(self.bundle / name)}")
        for name in bundles.FILES:
            lines.append(f"{collection}\t{b2_id}\tcomplete_45panel\t{pin(b2 / name)}")
        multi_pins.write_text("".join(lines), encoding="utf8")

        with patch.object(bundles, "ROOT", self.root):
            self.assertEqual(bundles.verify(self.release, pins=multi_pins), self.bundle)
            self.assertEqual(bundles.verify(self.release, bundle_id=b2_id, pins=multi_pins), b2)
            with self.assertRaisesRegex(ValueError, "No genotype bundle"):
                bundles.verify(self.release, bundle_id="0" * 64, pins=multi_pins)
