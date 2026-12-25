#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for scripts/validate.py."""

import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validate as val

ROOT = pathlib.Path(__file__).resolve().parent.parent


class ValidateTests(unittest.TestCase):
    def test_repo_validates_cleanly(self):
        self.assertEqual(val.validate_repo(ROOT), [])

    def test_expected_count_and_traps(self):
        files = sorted((ROOT / "inscriptions").glob("*.json"))
        self.assertEqual(len(files), 151)

        sg122 = json.loads((ROOT / "inscriptions" / "sg-122.json").read_text(encoding="utf-8"))
        self.assertTrue(sg122["object"]["find_place"]["unknown_provenance"])
        self.assertIsNone(sg122["object"]["find_place"]["place"])
        self.assertIsNone(sg122["object"]["find_place"]["coordinates"])

        sg121 = json.loads((ROOT / "inscriptions" / "sg-121.json").read_text(encoding="utf-8"))
        self.assertTrue(sg121["object"]["find_place"]["unknown_provenance"])

        # Shared signum SG-134 has 3 records.
        sg134 = sorted((ROOT / "inscriptions").glob("sg-134-*.json"))
        self.assertEqual(len(sg134), 3)

        # No gmq-pro auto-accepted links anywhere.
        for p in files:
            rec = json.loads(p.read_text(encoding="utf-8"))
            for tok in rec["tokens"]:
                for link in tok["links"]:
                    if link["basis"] == "sources_agree":
                        for src in link["sources"]:
                            if src["kind"] == "wiktionary":
                                self.assertNotEqual(src.get("lang"), "gmq-pro")


if __name__ == "__main__":
    unittest.main()
