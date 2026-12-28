"""The collection can be navigated in a fresh checkout without a local refresh."""
from pathlib import Path
import re
import unittest


class PublishedLinks(unittest.TestCase):
    def test_collection_links(self):
        root = Path(__file__).resolve().parent
        readme = (root/"README.md").read_text(encoding="utf8")
        release, = set(re.findall(r"releases/[a-f0-9]{64}", readme))
        for page in ("README.md", "GUIDE.md", "PANELS.md", "OPERATIONS.md", "GENOTYPES.md", "CONTRIBUTING.md", release+"/README.md"):
            path = root/page
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf8")):
                target = link.partition("#")[0]
                if not target or "://" in target:
                    continue
                with self.subTest(page=page, link=link):
                    self.assertNotIn("current", Path(target).parts)
                    if target.startswith("releases/"):
                        self.assertTrue(target.startswith(release+"/"))
                    self.assertTrue((path.parent/target).exists(), target)
