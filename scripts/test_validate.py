#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for scripts/validate.py."""

import json
import pathlib
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validate as val

ROOT = pathlib.Path(__file__).resolve().parent.parent


class ValidateTests(unittest.TestCase):
    def test_repo_validates_cleanly(self):
        self.assertEqual(val.validate_repo(ROOT), [])

    def test_expected_count_and_traps(self):
        files = sorted((ROOT / "inscriptions").glob("*.json"))
        self.assertEqual(len(files), 155)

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

    def test_record_of_another_corpus_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "old-english"
            shutil.copytree(ROOT / "old-english", root)
            path = root / "inscriptions" / "oe-f-3.json"
            rec = json.loads(path.read_text(encoding="utf-8"))
            rec["corpus"] = "continental"
            path.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
            errors = val.validate_repo(root, ROOT / "schemas")
        self.assertEqual(len(errors), 1)
        self.assertIn("corpus 'continental'", errors[0])


if __name__ == "__main__":
    unittest.main()
