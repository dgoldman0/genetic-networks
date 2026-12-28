"""Exercise source joins, marker selection replay and the portable interval search."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from catalog import HERE, digest, table
import regional_intervals as ri
from schema_v1 import Link, Span, encode
from search_intervals import search

CURRENT = (HERE / "current").resolve()


class RegionalIntervals(unittest.TestCase):
    def test_coordinates_and_whole_window_votes(self):
        for invalid in ("", "none", "23:0.00:13.00", "1:0.00:11.99", "1:-0.03:14.00",
                        "17:-0.04:14.00", "1:0.00:NaN", "1:1.00:16.00,1:15.99:28.00",
                        "3:0.00:14.00,2:0.00:14.00"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ri.intervals(invalid)
        region, = ri.intervals("1:1.00:41.00")
        one = ri.intervals("1:2.00:14.00,1:22.00:34.00")
        two = ri.intervals("1:2.01:14.01")
        # Even a 0.01 cM shift prevents a second vote for the full 12 cM.
        self.assertEqual(ri.best_window(region, [one,two]), dict(window="1:2.00:14.00", votes=1))
        self.assertEqual(ri.best_window(region, [one,two,two]), dict(window="1:2.01:14.01", votes=2))
        self.assertEqual(ri.best_window(region, [ri.intervals("2:1.00:15.00")]), dict(window=None, votes=0))
        with self.assertRaisesRegex(ValueError, "Missing or ambiguous"):
            ri.candidates(Span.parse([1, 20, 45, "30", "42"]), [region], None)

    def test_draw_integrity(self):
        draws = table((CURRENT/"context/dulan/main_draws.tsv").read_bytes())
        lead, = [r for r in table((CURRENT/"context/dulan/main_pairs.tsv").read_bytes())
                 if {r["a"], r["b"]} == {"BB2005","BB2011"}]
        def replay(rows, record=lead):
            return ri.replay(rows, ri.intervals(lead["baseline"]), record, "dulan_main")

        self.assertEqual(replay(draws), replay(draws[::-1]))
        self.assertEqual(replay(draws)[0]["priority"], dict(votes=19, window="11:33.23:45.23"))
        for bad in (draws[:-1], [*draws,draws[0]], [dict(draws[0], study="other"),*draws[1:]],
                    [dict(draws[0], tv_n="1"), *draws[1:]], [dict(draws[0], joint="0"), *draws[1:]]):
            with self.assertRaises(ValueError):
                replay(bad)
        with self.assertRaisesRegex(ValueError, "priority"):
            replay(draws, dict(lead, priority_votes="20"))
        with self.assertRaisesRegex(ValueError, "density"):
            replay(draws, dict(lead, density_window="11:33.23:45.23"))

    def test_bad_source_binding(self):
        prefix = "context/dulan/"
        link = Link("BB2005.SG", "BB2011.SG", Span.parse([11,19494518,26564594,"33.23","45.23"]),
                    "dulan/main_windows.tsv/BB2005/BB2011")
        second = Link("I1946.AG", "I1947.AG", Span.parse([1,187575386,202130006,"195.46","207.46"]),
                      "middle_east/main_windows.tsv/I1946/I1947")
        sources = {link:"dulan", second:"middle_east"}
        people = {i:dict(master_id=i.split(".")[0], source_networks=[name])
                  for item, name in sources.items() for i in (item.a, item.b)}
        panel = SimpleNamespace(links=list(sources), link_maps=dict.fromkeys(sources,ri.MAP), link_sources=sources,
                                people=people, build="GRCh37", digest="test")
        paths = ri.INPUTS | {"dulan.jsonl",prefix+"main_pairs.tsv",prefix+"main_windows.tsv",
                             "middle_east.jsonl","context/middle_east/main_windows.tsv"}
        files = {path:(CURRENT/path).read_bytes() for path in paths}
        manifest = [r for r in table((CURRENT/"manifest.tsv").read_bytes()) if r["file"] in files]

        def build(status="unassessed", owner=manifest):
            reviews = [dict(kind="pair", a=s.a, b=s.b, status=status, links=[s.ref]) for s in sources]
            checks = "\n".join(map(encode, [dict(release=panel.digest), *reviews])).encode()
            return ri.build(panel, checks, files, owner, table)

        self.assertEqual(len(build().splitlines()), 3)
        with self.assertRaisesRegex(ValueError, "Held or unbound"):
            build("held")
        with self.assertRaisesRegex(ValueError, "Invalid regional source"):
            build(owner=[dict(r, name="other") if r["file"] == prefix+"main_draws.tsv" else r for r in manifest])
        with self.assertRaisesRegex(ValueError, "Unbound measurements"):
            build(owner=[dict(r, sha256=digest(b"changed")) if r["file"] == "context/middle_east/main.tsv"
                         else r for r in manifest])
        panel.link_maps[link] = "grch37_armenia_offset"
        with self.assertRaisesRegex(ValueError, "reference or map"):
            build()
        panel.link_maps[link] = ri.MAP
        people[link.a]["master_id"] = "other"
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            build()
        people[link.a]["master_id"] = "BB2005"
        windows = prefix+"main_windows.tsv"
        files[windows] = files[windows].replace(b"19494518", b"19494519")
        with self.assertRaisesRegex(ValueError, "Unbound window"):
            build()
        files[windows] += files[windows].splitlines(keepends=True)[1]
        with self.assertRaisesRegex(ValueError, "Ambiguous regional pair"):
            build()
        del files[prefix+"main_draws.tsv"]
        with self.assertRaisesRegex(ValueError, "Incomplete regional interval"):
            build()

    def test_query_scope(self):
        ids = ("KFP-6.SG","A1821.AG")
        matches = list(search(CURRENT, people=ids))
        self.assertEqual(len(matches), 6)
        self.assertEqual(matches, list(search(CURRENT, people=ids[::-1])))
        self.assertEqual(matches[0]["selected"]["markers"]["tv_sites"], 299)
        self.assertEqual(matches[0]["selection"]["priority_votes"], 20)
        self.assertEqual(Counter(r["interval"]["support"] for r in matches),
                         dict(selected_window=1, baseline_only=5))
        self.assertTrue(all(r["interval"]["replay"] is None for r in matches))
        # The overlap is with the baseline and never implies a hit on its selected 12 cM.
        hit, = search(CURRENT, people=ids, region=(1,"179.55","190"), minimum="4")
        self.assertEqual(hit["overlap_cm"], "4.00")
        self.assertFalse(list(search(CURRENT, people=ids, region=(1,"179.56","190"), minimum="4")))
        self.assertFalse(list(search(CURRENT, people=ids, region=(1,"183.55","190"))))
        self.assertFalse(list(search(CURRENT, people=("I14850.AG","I14898.AG"))))
        for args in (dict(people=("not-a-person",)), dict(people=("A1821.AG","A1821.AG")),
                     dict(chrom=0), dict(minimum=4), dict(region=(1,"NaN","12")), dict(region=(1,10,1))):
            with self.assertRaises(ValueError):
                list(search(CURRENT, **args))

    def test_command_reports_exact_snapshot_for_a_shared_panel(self):
        result = subprocess.run([sys.executable, "-B", str(HERE / "search_intervals.py"), str(CURRENT),
                                 "--person", "I1946.AG", "--region", "2", "170", "180",
                                 "--min-overlap-cm", "4", "--jsonl"], check=True, capture_output=True)
        hit = json.loads(result.stdout)
        self.assertEqual(hit["collection"], CURRENT.name)
        self.assertEqual(hit["release"], digest((CURRENT/"merged.jsonl").read_bytes()))
        self.assertEqual(hit["overlap_cm"], "10")
        self.assertEqual(hit["kind"], "regional_candidate")
        self.assertEqual(hit["ref"], "middle_east/main_windows.tsv/I1946/I1947")

    def test_recurrence_and_marker_scope(self):
        row, = search(CURRENT, people=["I1946.AG"], chrom=2, support="recurrent_window")
        self.assertIsNone(row["selected"]["markers"])
        self.assertEqual(row["outside_chromosome"]["all_observed"], "15721.0")
        self.assertEqual(row["interval"]["replay"]["priority"], dict(votes=19, window="2:162.71:174.71"))
        row, = search(CURRENT, people=["I20692.AG","I20694.AG"], chrom=8, support="below_threshold")
        self.assertEqual(row["interval"]["replay"]["priority"]["votes"], 4)
        self.assertEqual(row["interval"]["replay"]["density"]["votes"], 19)

    def test_query_rejects_mixed_files(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/ri.OUTPUT).parent.mkdir(parents=True)
            (folder/"checksums.tsv").write_bytes((CURRENT/"checksums.tsv").read_bytes())
            content = (CURRENT/ri.OUTPUT).read_bytes()
            (folder/ri.OUTPUT).write_bytes(content+b"\n")
            with self.assertRaisesRegex(ValueError, "Changed release file"):
                list(search(folder))
            (folder/ri.OUTPUT).write_bytes(content)
            (folder/"merged.jsonl").write_bytes(b"other panel")
            with self.assertRaisesRegex(ValueError, "merged.jsonl"):
                list(search(folder))
