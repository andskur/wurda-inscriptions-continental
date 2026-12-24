#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for scripts/normalise.py."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import normalise as norm


class NormaliseTests(unittest.TestCase):
    def test_uncertain_rune_never_bare(self):
        runes, basis, reason = norm.render_line_runes("wodan(0-1?)")
        self.assertEqual(runes, "ᚹᛟᛞᚨᚾ…")
        self.assertEqual(basis, "rendering_of_reading")
        self.assertIsNone(reason)

        runes2, basis2, _ = norm.render_line_runes("(awal)eubwini(1-3?)")
        self.assertEqual(runes2, "(ᚨᚹᚨᛚ)ᛖᚢᛒᚹᛁᚾᛁ…")
        self.assertEqual(basis2, "rendering_of_reading")

    def test_latin_and_frisian_omitted(self):
        runes, basis, reason = norm.render_line_runes("DEOS ˈ DE")
        self.assertIsNone(runes)
        self.assertIsNone(basis)
        self.assertEqual(reason, "contains_latin_letters")

        runes2, _, reason2 = norm.render_line_runes("(ekumæditok)a")
        self.assertIsNone(runes2)
        self.assertEqual(reason2, "frisian_or_non_elder_futhark_runes")

    def test_damage_spans_utf8_offsets(self):
        text = "godu(n) ˈ [0-1?](u)lo"
        spans = norm.extract_damage_spans(text)
        raw = text.encode("utf-8")
        slices = [(s["kind"], raw[s["start"] : s["end"]].decode("utf-8")) for s in spans]
        self.assertEqual(
            slices,
            [
                ("uncertain", "(n)"),
                ("lacuna", "[0-1?]"),
                ("uncertain", "(u)"),
            ],
        )

    def test_ornaments_omitted_from_runes(self):
        runes, basis, _ = norm.render_line_runes("aigilandiaïlrun ˈ (1Z)")
        self.assertEqual(runes, "ᚨᛁᚷᛁᛚᚨᚾᛞᛁᚨᛇᛚᚱᚢᚾ")
        self.assertEqual(basis, "rendering_of_reading")
        self.assertEqual(norm.extract_damage_spans("aigilandiaïlrun ˈ (1Z)"), [])

    def test_section_break_flushes_unclosed_bracket(self):
        toks = norm.segment_tokens("þ(k)ni(a/æ)be(r/u)etdu(d)‖]n:b(k)(r/u)(k)dmi[‖[...]")
        self.assertEqual([t["section"] for t in toks], ["A", "B", "C"])
        self.assertEqual(toks[2]["raw"], "[...]")


if __name__ == "__main__":
    unittest.main()
