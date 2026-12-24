#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for scripts/import_runesdb.py."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import import_runesdb as imp


class ImportTests(unittest.TestCase):
    def test_format_dating_zero_is_unknown(self):
        self.assertEqual(imp.format_dating(0, 0), ("unknown", None, None))
        self.assertEqual(imp.format_dating(0, 200), ("up to 200", None, 200))
        self.assertEqual(imp.format_dating(450, 0), ("from 450", 450, None))
        self.assertEqual(imp.format_dating(585, 610), ("585-610", 585, 610))
        self.assertEqual(imp.format_dating(500, 500), ("500", 500, 500))

    def test_assign_stable_ids_shared_signa(self):
        recs = [
            {"signum": "SG-125", "title_en": "Weimar, bow brooch B", "source_id": "149"},
            {"signum": "SG-125", "title_en": "Weimar, bow brooch A", "source_id": "148"},
            {"signum": "SG-97", "title_en": "Pforzen, buckle", "source_id": "201"},
        ]
        imp.assign_stable_ids(recs)
        by_src = {r["source_id"]: r["id"] for r in recs}
        self.assertEqual(by_src["148"], "sg-125-a")
        self.assertEqual(by_src["149"], "sg-125-b")
        self.assertEqual(by_src["201"], "sg-97")

    def test_region_labels_never_invent_language(self):
        label = imp.region_label_for_family("SG")
        self.assertEqual(label, "South Germanic (SG)")
        self.assertNotIn("Proto-Norse", label)
        self.assertNotIn("Proto-Germanic", label)


if __name__ == "__main__":
    unittest.main()
