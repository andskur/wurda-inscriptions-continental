#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for scripts/link_inscriptions.py rules."""

import json
import pathlib
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import apply_review
import link_inscriptions as lnk


class LinkTests(unittest.TestCase):
    def test_clearly_read_rejects_uncertainty(self):
        self.assertFalse(lnk.is_clearly_read_token({"raw": "wodan(0-1?)", "normalised": "wodan"}))
        self.assertFalse(lnk.is_clearly_read_token({"raw": "[...]alu", "normalised": "alu"}))
        self.assertFalse(lnk.is_clearly_read_token({"raw": "DEOS", "normalised": "deos"}))
        self.assertTrue(lnk.is_clearly_read_token({"raw": "kaba", "normalised": "kaba"}))
        self.assertTrue(lnk.is_clearly_read_token({"raw": "kobu", "normalised": "kobu"}))

    def test_gmq_pro_not_continental(self):
        self.assertNotIn("gmq-pro", lnk.CONTINENTAL_LANGS)
        for lg in ("goh", "osx", "odt", "ofs", "gmw-pro", "got"):
            self.assertIn(lg, lnk.CONTINENTAL_LANGS)

    def test_reviewed_links_match_config_and_are_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            for name in ("config", "inscriptions", "reports"):
                shutil.copytree(lnk.ROOT / name, root / name)
            apply_review.apply_review(root)
            for name in ("inscriptions", "reports"):
                for path in (root / name).iterdir():
                    self.assertEqual(path.read_bytes(), (lnk.ROOT / name / path.name).read_bytes(), path.name)
        review = json.loads((lnk.ROOT / "config" / "reviewed-links.json").read_text(encoding="utf-8"))
        wanted = {(r["find"], r["entry"]) for r in review["accepted"]}
        marked = {
            (rec["id"], link["entry"])
            for rec in (json.loads(p.read_text(encoding="utf-8")) for p in (lnk.ROOT / "inscriptions").glob("*.json"))
            for tok in rec["tokens"]
            for link in tok["links"]
            if link["basis"] == "reviewed"
        }
        self.assertEqual(marked, wanted)


if __name__ == "__main__":
    unittest.main()
