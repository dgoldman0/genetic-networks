"""Check source isolation, union policy, failure handling and atomic publication."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from catalog import HERE, assemble, digest, parsed, publish, table, tsv, verify, collect


def sources(folder):
    files = {k: (folder / k).read_bytes() for k in ("manifest.tsv", "identities.tsv")}
    for item in table(files["manifest.tsv"]):
        files[item["file"]] = (folder / item["file"]).read_bytes()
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
        links = []
        for row in rows:
            if row["role"] == "main":
                panel = parsed(self.files[row["file"]])[1]
                links += [(s.a, s.b, s.span, row["name"] + "/" + s.ref) for s in panel.links]
        self.assertCountEqual(links, [(s.a, s.b, s.span, s.ref) for s in merged.links])

    def test_family_context(self):
        result = assemble(self.files)
        source = parsed(result["pacific.jsonl"])[1]
        merged = parsed(result["merged.jsonl"])[1]
        for name,panel in [("pacific",source),("merged",merged)]:
            records = [json.loads(line) for line in result[f"context/{name}/pedigrees.jsonl"].splitlines()]
            self.assertEqual({r["release"] for r in records},{panel.digest})
            self.assertEqual({r["person"] for r in records if r["kind"]=="birth"},source.people.keys())
        change(self.files, "pacific.jsonl", lambda rows: rows[0].update(name="Changed"))
        with self.assertRaisesRegex(ValueError, "Outdated"):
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

    def test_last_good_generation(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            ready = assemble(self.files)
            self.assertTrue(publish(root, ready))
            old = (root / "current").resolve()
            self.assertFalse(publish(root, ready))
            # A real source edit must change the generation without replacing the old one.
            change(self.files, "jewish.jsonl", lambda rows: rows[0].update(name="Changed"))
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


if __name__ == "__main__":
    unittest.main()
