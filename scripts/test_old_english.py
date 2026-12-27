#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the Old English finds: notation, links and records."""

import csv
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import apply_review
import futhorc
import link_old_english as lnk
import validate as val

ROOT = pathlib.Path(__file__).resolve().parent.parent
FINDS = ROOT / "old-english" / "inscriptions"


def find(name):
    return json.loads((FINDS / f"{name}.json").read_text(encoding="utf-8"))


class NotationTests(unittest.TestCase):
    def runes(self, line):
        return futhorc.render_line_runes(line)[0]

    def test_runes(self):
        self.assertEqual(self.runes("fisc:flodu"), "ᚠᛁᛋᚳ ᚠᛚᚩᛞᚢ")
        self.assertEqual(self.runes("be^agnoþ"), "ᛒᛠᚷᚾᚩᚦ")
        self.assertEqual(self.runes("e\u035c^adbald"), "ᛠᛞᛒᚪᛚᛞ")
        self.assertEqual(self.runes("iGa"), "ᛁᚸᚪ")
        self.assertEqual(self.runes("jᴊ"), "ᛄᛡ")

    def test_doubt_and_damage(self):
        self.assertEqual(self.runes("(h)ring"), "(ᚻ)ᚱᛁᚾᚷ")
        self.assertEqual(self.runes("a[...]b"), "ᚪ…ᛒ")
        self.assertEqual(self.runes("dæg[(f)[.]"), "ᛞᚫᚷ…")
        self.assertEqual(self.runes("ab(cd"), "ᚪᛒ(ᚳᛞ)")
        self.assertEqual(self.runes("cd)ab"), "(ᚳᛞ)ᚪᛒ")
        self.assertEqual(
            futhorc.extract_damage_spans("cd)æ(b)"),
            [{"kind": "uncertain", "start": 0, "end": 3}, {"kind": "uncertain", "start": 5, "end": 8}],
        )
        self.assertEqual(futhorc.count_certain_runes("a(b)c|ABC"), 2)

    def test_latin_letters_have_no_runes(self):
        self.assertEqual(futhorc.render_line_runes("HICFUGIANT"), (None, None, "contains_latin_letters"))

    def test_words(self):
        self.assertEqual(futhorc.normalise_token("be^agnoþ"), ("bêagnoþ", None))
        self.assertEqual(futhorc.normalise_token("a(b)"), (None, "uncertain_reading"))
        self.assertEqual(futhorc.normalise_token("a[...]"), (None, "lacuna"))
        self.assertEqual(futhorc.normalise_token("fuþorc")[1], "futhark_row")


class LinkTests(unittest.TestCase):
    def test_line_ends_do_not_make_words(self):
        self.assertEqual(lnk.whole_words("ew|al|de"), set())
        self.assertEqual(lnk.whole_words("a:fisc:flodu:aho|fon‖dom"), {"a", "fisc", "flodu", "dom"})
        self.assertEqual(lnk.whole_words("fuþorcg|beagnoþ"), {"beagnoþ"})

    def test_meanings(self):
        self.assertEqual(lnk.meaning_in("flowing of the tide", "by means of the floods/high tide"), "tide")
        self.assertIsNone(lnk.meaning_in("flowing of the sea", "by means of the floods"))
        self.assertEqual(lnk.meaning_in("Bēagnōþ", "Beagnoþ"), "beagnoþ")

    def test_accepted_links(self):
        accepted = set()
        with lnk.SPELLINGS.open(encoding="utf-8", newline="") as lines:
            listed = {(r["runes"], r["entry"]) for r in csv.DictReader(lines, delimiter="\t")}
        for path in FINDS.glob("*.json"):
            for tok in json.loads(path.read_text(encoding="utf-8"))["tokens"]:
                for link in tok["links"]:
                    if link["basis"] == "sources_agree":
                        accepted.add((path.stem, tok["raw"], link["entry"]))
                        self.assertIn((futhorc.token_runes(tok["raw"]), link["entry"]), listed)
        self.assertEqual(
            accepted,
            {
                ("oe-f-3", "fisc", "ang/fisc-1"),
                ("oe-f-3", "flodu", "ang/flod-1"),
                ("oe-gb-52", "be^agnoþ", "ang/beagnoth-1"),
            },
        )


    def test_reviewed_links_match_config_and_are_stable(self):
        corpus = ROOT / "old-english"
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "old-english"
            shutil.copytree(corpus, root)
            result = apply_review.apply_review(root)
            for name in ("inscriptions", "reports"):
                for path in (root / name).iterdir():
                    self.assertEqual(path.read_bytes(), (corpus / name / path.name).read_bytes(), path.name)
        self.assertEqual(result, {"accepted_by_review": 11, "still_proposed": 0, "attested_entries": 14})


class RecordTests(unittest.TestCase):
    def test_records_validate(self):
        self.assertEqual(val.validate_repo(ROOT / "old-english", ROOT / "schemas"), [])
        self.assertEqual(len(list(FINDS.glob("*.json"))), 93)

    def test_known_finds(self):
        casket = [ln["runes"] for s in find("oe-f-3")["inscription"]["sections"] for ln in s["lines"]]
        self.assertTrue(any(runes and runes.startswith("ᚠᛁᛋᚳ ᚠᛚᚩᛞᚢ") for runes in casket))
        sax = [ln["runes"] for s in find("oe-gb-52")["inscription"]["sections"] for ln in s["lines"]]
        self.assertIn("ᛒᛠᚷᚾᚩᚦ", sax)


if __name__ == "__main__":
    unittest.main()
