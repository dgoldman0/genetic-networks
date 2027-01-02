"""Check what changed between the 45-panel collection and Akbari admission."""
from collections import Counter
from pathlib import Path
import json
import unittest

import akbari
from catalog import parsed, table
from verify import expected_replicate_pair

RELEASES = Path(__file__).resolve().parent / "releases"
OLD = RELEASES / "5d425938e5e2fcfd1a4af90c77b7a8faa437fa19b6bc5e8adb6f177e433e0fd2"
NEW = RELEASES / "d20b8508e4cd7c275687addc163d3ffb5c54dc7c85ce0468b5ac94862fc35039"


def rows(path):
    return table((NEW / path).read_bytes())


def records(folder, path):
    return [json.loads(line) for line in (folder / path).read_bytes().splitlines()]


class Admission(unittest.TestCase):
    def test_identity_dates_and_maps(self):
        before, after = [parsed((folder / "merged.jsonl").read_bytes())[1] for folder in (OLD, NEW)]
        self.assertEqual(before.people, {w: after.people[w] for w in before.people})
        self.assertEqual(before.modern, after.modern)
        self.assertEqual(before.entries, after.entries)
        self.assertEqual({s: after.link_maps[s] for s in before.links}, before.link_maps)
        cohort = set(after.people) - before.people.keys()
        self.assertEqual(len(cohort), 9371)
        self.assertTrue(cohort.isdisjoint(r["capture"] for r in rows("context/akbari/excluded.tsv")))
        held = {r[k] for r in rows("context/akbari/identity.tsv") for k in ("a", "b")}
        self.assertEqual(len(held), 13)
        self.assertTrue(held <= cohort)
        added = set(after.links) - set(before.links)
        self.assertEqual(Counter(after.link_maps[s] for s in added),
                         {akbari.OBSERVED: 598, akbari.IMPUTED: 12})
        self.assertTrue(all(held.isdisjoint((s.a, s.b)) and s.span.length >= 12 for s in added))
        profile = rows("context/merged/historical_profiles.tsv")
        self.assertEqual({r["genetic_id"] for r in profile if r["primary_panel"] == "akbari"}, cohort)
        self.assertEqual({r["genetic_id"] for r in profile if r["has_measured_link"] == "yes"},
                         {who for s in after.links for who in (s.a, s.b)})
        self.assertEqual((NEW / akbari.BASE).read_bytes(),
                         (OLD / "context/merged/historical_profiles.tsv").read_bytes())
        for r in profile:
            if r["genetic_id"] in cohort:
                self.assertTrue(r["mean_ce"])
                self.assertFalse(r["birth_early"] or r["birth_late"] or r["site"])
        old = records(OLD, "context/merged/pedigrees.jsonl")
        merged = records(NEW, "context/merged/pedigrees.jsonl")
        self.assertEqual([dict(r, release=after.digest) for r in old if r["kind"] == "birth"],
                         [r for r in merged if r["kind"] == "birth"])
        self.assertTrue(all(r["evidence"] == "hold" or held.isdisjoint((r["a"], r["b"]))
                            for r in merged if r["kind"] == "arm"))

    def test_prior_records_and_dependent_support(self):
        path = "context/merged/validation.jsonl"
        new = records(NEW, path)[1:]
        self.assertEqual(records(OLD, path)[1:],
                         [r for r in new if not any(x.startswith("akbari4:") for x in akbari.pair(r))])
        capture = [r for r in new if any(x.startswith("akbari4:") for x in akbari.pair(r))]
        self.assertEqual(Counter(r.get("status", "prior") for r in capture),
                         {"held": 8, "retained": 55, "review": 1396, "prior": 101})
        for r in capture:
            if r.get("status") == "retained":
                self.assertIsNone(r["review"]["independent"])
                self.assertEqual(next(c["depends"] for c in r["checks"] if c["test"] == "replay"),
                                 ["akbari-screen"])
            else:
                self.assertFalse(r.get("links"))
        priors = {akbari.pair(r): r["outcome"] for r in capture if r["kind"] == "prior"}
        focal = "akbari4:I34375.TW"
        self.assertEqual(priors["SB676.SG", focal], "below_12cm")
        self.assertEqual(priors["akbari4:I26624.AG", focal], "oppositions_across_full_intersection")
        self.assertEqual(sum(r["action"] == "map_review" for r in rows("context/akbari/measurements.tsv")), 29)

    def test_interval_replay_fails_on_wrong_map_or_local_null(self):
        observed = rows("context/akbari/measurements.tsv")[0]
        f, line = observed["ref"].split("/")
        def altered(path):
            data = rows(path)
            if path == akbari.CAP + f:
                akbari.cited(data, line)["null_le_pair_tv"] = "1"
            if path == akbari.SE + "positions.tsv":
                for r in data:
                    r["cm"] = "0"
            return data
        people = rows("context/akbari/people.tsv")
        ids = {r["source_master_id"]: r["genetic_id"] for r in people}
        with self.assertRaisesRegex(ValueError, "observed interval"):
            next(akbari.observed(altered, set(), set(ids.values())))
        with self.assertRaisesRegex(ValueError, "imputed interval"):
            next(akbari.imputed(altered, set(), ids))

    def test_concordant_marker_calls_preserve_provenance(self):
        calls = records(NEW, "context/akbari/lineages.jsonl")
        mt = [r for r in calls if r.get("system") == "mt" and r["person"] == "akbari4:I12682.AG.TW"]
        self.assertTrue(expected_replicate_pair(*mt))
        archive, marker = sorted(mt, key=lambda r: r["method"])
        self.assertFalse(expected_replicate_pair(archive, dict(marker, branch="H")))
        self.assertFalse(expected_replicate_pair(archive, dict(marker, source_sha256="0"*64)))
