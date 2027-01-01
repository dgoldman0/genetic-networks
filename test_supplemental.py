"""A measured interval and a pedigree assertion have different source requirements."""
from types import SimpleNamespace as Record
import unittest

from verify import supplemental_contact


class Contacts(unittest.TestCase):
    key = ("A", "B")
    prefixes = ("calendar/",)

    def setUp(self):
        self.row = {"status": "retained", "links": ["calendar/window"]}
        self.layer = Record(evidence={}, holds=set(), links={self.key: [Record(ref="calendar/window")]},
                            validation=Record(pairs={self.key: self.row}))

    def accepted(self):
        return supplemental_contact(self.layer, self.key, self.prefixes)

    def test_supported_measurement(self):
        self.assertTrue(self.accepted())
        self.layer.links[self.key].append(Record(ref="other/window"))
        self.assertFalse(self.accepted())

    def test_hold(self):
        self.layer.holds.add(self.key)
        self.assertFalse(self.accepted())

    def test_unbound_or_unreviewed(self):
        self.row["status"] = "unassessed"
        self.assertFalse(self.accepted())
        self.row.update(status="retained", links=[])
        self.assertFalse(self.accepted())
        self.layer.validation = None
        self.assertFalse(self.accepted())

    def test_wrong_pedigree_source(self):
        self.layer.evidence[self.key] = {"source": "unrelated/arm"}
        self.assertFalse(self.accepted())
        self.layer.evidence[self.key] = {"source": "calendar/arm"}
        self.assertTrue(self.accepted())

    def test_missing_contact(self):
        self.layer.links.clear()
        self.assertFalse(self.accepted())
