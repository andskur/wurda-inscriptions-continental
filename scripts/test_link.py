#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for scripts/link_inscriptions.py rules."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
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


if __name__ == "__main__":
    unittest.main()
