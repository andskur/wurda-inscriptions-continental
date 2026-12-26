#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Link words of the Old English finds to entries of the Old English Wurda lexicon.

A link is accepted (`basis: "sources_agree"`) only when all of this is true:

- RuneS reads the word without any doubt, and it stands alone: between dividers, or on its own side.
  A line end is not enough, because many finds break words there: `al` on the Ruthwell cross is a
  part of `wal|de`. Only a line that follows a whole futhorc row counts, as on the Thames sax.
- Its runes are exactly a "Runic spelling of ..." page of Wiktionary, which names the word.
- The English translation of RuneS has the meaning or the name that the entry has.

Everything else is `status: "proposed"`, listed for the maintainer in `old-english/docs/`, and not in
a pack until `old-english/config/reviewed-links.json` accepts it: exact spellings whose meaning RuneS does not give, spellings inside words that are
written together, and words that only `wurda read` finds.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import pathlib
import re
import subprocess
import unicodedata
from typing import Any

import apply_review
import futhorc

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORPUS = ROOT / "old-english"
SPELLINGS = CORPUS / "config" / "wiktionary-rune-spellings.tsv"
FIELDS = ["runes", "lemma", "entry", "meaning", "page"]
# Kaikki's part of speech names that the Wurda lexicon spells in another way.
POS = {"prep": "adp", "conj": "cconj", "name": "propn"}
# Words too common to show that two meanings are the same.
COMMON = set("a an and as at be by for from he her him his in is it of on one or she that the their them they this to was were who with yet".split())


class Wurda:
    def __init__(self, binary: pathlib.Path, lexicon: pathlib.Path):
        self.command = [str(binary), "--json", "--lang", "ang", "--pack", str(lexicon)]

    def __call__(self, *args: str) -> dict[str, Any]:
        done = subprocess.run([*self.command, *args], capture_output=True, text=True, check=False)
        answer = json.loads(done.stdout)
        return answer["result"] if answer.get("ok") else {}


def check_runes(wurda: Wurda) -> None:
    """Stop when `futhorc.py` and wurda-alphabet do not agree about a rune."""
    letters = {futhorc.STANDARD.get(letter, letter): rune for letter, rune in futhorc.RUNES.items() if letter != "ᴊ"}
    letters["êa"] = futhorc.EAR
    letters.pop("j")  # wurda writes ᛡ, the usual shape; RuneS tells the two apart
    for letter, rune in letters.items():
        written = wurda("translit", "--reverse", "--pairing", "ang.futhorc", letter).get("output")
        if written != rune:
            raise SystemExit(f"{letter}: {rune} here, {written} in wurda")


def fold(text: str) -> str:
    """Plain lower case letters, so that Bēagnōþ and Beagnoþ are the same."""
    text = unicodedata.normalize("NFD", text.lower().replace("æ", "ae").replace("œ", "oe").replace("ð", "þ"))
    return "".join(c for c in text if not unicodedata.combining(c) and c != "\u035c")


def meaning_in(meaning: str, translation: str) -> str | None:
    """The word of `meaning` that the translation has too, also with an ending (flood, floods)."""
    translated = re.findall(r"[^\W\d_]+", fold(translation))
    for word in re.findall(r"[^\W\d_]+", fold(meaning)):
        if word in COMMON or len(word) < 3:
            continue
        for other in translated:
            if word == other or (len(word) >= 4 and other.startswith(word)):
                return word
    return None


def collect_spellings(extract: pathlib.Path, wurda: Wurda) -> list[dict[str, str]]:
    """Read Wiktionary's "Runic spelling of ..." pages from the kaikki.org extract."""
    rows = {}
    with gzip.open(extract, "rt", encoding="utf-8") as lines:
        for line in lines:
            if "unic spelling of" not in line:
                continue
            record = json.loads(line)
            for sense in record.get("senses", []):
                gloss = (sense.get("glosses") or [""])[0]
                found = re.match(r"Runic spelling of (\S+?)(?: \(“(.+)”\))?$", gloss)
                if not found or not re.fullmatch(r"[\u16a0-\u16ff]+", record["word"]):
                    continue
                lemma, meaning = found.groups()
                entries = [h for h in wurda("search", lemma, "--limit", "20").get("hits", []) if h["lemma"] == lemma]
                pos = POS.get(record["pos"], record["pos"])
                same = [h for h in entries if h["pos"] == pos] or entries
                if len(same) != 1:
                    print(f"skipped {record['word']} ({lemma}, {pos}): {len(same)} entries")
                    continue
                rows[record["word"], same[0]["entry_id"]] = {
                    "runes": record["word"],
                    "lemma": lemma,
                    "entry": same[0]["entry_id"],
                    "meaning": lemma if pos == "propn" else meaning or same[0]["gloss_preview"],
                    "page": record["word"],
                }
    return [rows[key] for key in sorted(rows)]


def whole_words(transliteration: str) -> set[str]:
    """The words whose two ends are certain."""
    found = set()
    for side in transliteration.split("‖"):
        lines = side.split("|")
        if len(lines) > 1 and re.match(r"\W*fuþorc", lines[0]):
            lines = lines[1:]
        words = re.split(r"[:\s]+", "|".join(lines))
        found.update(word for word in words if word and "|" not in word)
    return found


def link_find(rec: dict[str, Any], spellings: list[dict[str, str]], wurda: Wurda, cfg: dict[str, Any]) -> list[dict]:
    """Set the links of every token and return them as rows for the reports."""
    translation = " ".join(r["text"] for r in rec["readings"] if r["kind"] == "translation_en")
    runes_db = {
        "kind": "runesdb",
        "database": "RunesDB.de find data",
        "runes_id": rec["source_id"],
        "signum": rec["signum"],
        "url": rec["source_url"],
    }
    whole = whole_words(rec["inscription"]["transliteration"])
    rows = []
    for tok in rec["tokens"]:
        tok["links"] = []
        tok["unlinked_reason"] = tok["unlinked_reason"] or "no_entry"
        runes = futhorc.token_runes(tok["raw"]) if tok["normalised"] else None
        if runes is None or tok["unlinked_reason"] == "futhark_row":
            continue
        if len(runes) < 3 and tok["raw"] not in whole:
            continue
        candidates = []
        for row in spellings:
            exact = row["runes"] == runes
            if not exact and (len(row["runes"]) < 3 or row["runes"] not in runes):
                continue
            shared = meaning_in(row["meaning"], translation)
            if not exact and not shared:
                continue
            page = f"https://en.wiktionary.org/wiki/{row['page']}"
            source = {
                "kind": "wiktionary",
                "page": row["page"],
                "url": page,
                "dump_date": cfg["wiktionary_dump_date"],
                "lexicon_pack": cfg["lexicon_pack_version"],
                "term": row["runes"],
                "lang": "ang",
            }
            accepted = exact and bool(shared) and tok["raw"] in whole
            if exact and shared:
                why = f"Wiktionary lists these runes for {row['lemma']}, and RuneS translates with \"{shared}\""
                if not accepted:
                    why += ", but the line ends do not show that this is a whole word"
            elif exact:
                why = f"Wiktionary lists these runes for {row['lemma']}, but the RuneS translation does not show the meaning"
            else:
                why = f"{row['runes']} ({row['lemma']}) stands inside a longer run of runes, and RuneS translates with \"{shared}\""
            candidates.append((accepted, exact, row, [runes_db, source], why))
        if not candidates and len(runes) >= 3 and translation:
            words = wurda("read", runes, "--pairing", "ang.futhorc", "--max", "8").get("words", [])
            for cand in words[0]["candidates"] if len(words) == 1 else []:
                entry = wurda("entry", cand["entry_id"]).get("found", {}) if cand.get("entry_id") else {}
                glosses = [g["text"] for s in entry.get("senses", []) for g in s["glosses"]]
                meaning = entry.get("lemma", "") if entry.get("pos") == "propn" else "; ".join(glosses[:3])
                if entry and (shared := meaning_in(meaning, translation)):
                    row = {"entry": entry["id"], "lemma": entry["lemma"]}
                    tool = {"kind": "tool", "tool": "wurda read", "version": cfg["wurda_version"]}
                    why = f"wurda read finds {entry['lemma']}, and RuneS translates with \"{shared}\"; no page lists these runes"
                    candidates.append((False, True, row, [runes_db, tool], why))
                    break
        for accepted, exact, row, sources, why in candidates:
            tok["links"].append(
                {
                    "entry": row["entry"],
                    # A reader match that ends at a line end can be a part of a longer name, as `hild|diyþ` is.
                    "kind": "direct" if exact and ("runes" in row or tok["raw"] in whole) else "compound",
                    "basis": "sources_agree" if accepted else "compound_guess" if "runes" in row else "reader",
                    "status": "accepted" if accepted else "proposed",
                    "matched_form": tok["normalised"],
                    "why": why,
                    "sources": sources,
                }
            )
            rows.append({"rec": rec, "raw": tok["raw"], "runes": runes, "why": why, "accepted": accepted, **row})
        tok["unlinked_reason"] = None if tok["links"] else "no_entry"
    return rows


def table(rows: list[dict[str, Any]]) -> list[str]:
    out = ["| Find | RuneS reading | Runes | Entry | Why |", "| --- | --- | --- | --- | --- |"]
    for r in rows:
        find = f"[{r['rec']['signum']}]({r['rec']['source_url']}), {r['rec']['title_en']}"
        out.append(f"| {find} | `{r['raw']}` | {r['runes']} | `{r['entry']}` ({r['lemma']}) | {r['why']} |")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wurda-bin", type=pathlib.Path, required=True)
    parser.add_argument("--lexicon-wpk", type=pathlib.Path, required=True)
    parser.add_argument("--extract", type=pathlib.Path, help="kaikki.org Old English extract (.jsonl.gz), to make the list of spellings again")
    parser.add_argument("--review-date", default="2026-12-25")
    args = parser.parse_args()
    wurda = Wurda(args.wurda_bin, args.lexicon_wpk)

    check_runes(wurda)
    if args.extract:
        with SPELLINGS.open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, FIELDS, delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(collect_spellings(args.extract, wurda))
    with SPELLINGS.open(encoding="utf-8", newline="") as lines:
        spellings = list(csv.DictReader(lines, delimiter="\t"))

    cfg = json.loads((CORPUS / "config" / "source.json").read_text(encoding="utf-8"))
    cfg["wurda_version"] = subprocess.run([args.wurda_bin, "--version"], capture_output=True, text=True, check=True).stdout.split()[-1]
    rows = []
    tokens = 0
    for path in sorted((CORPUS / "inscriptions").glob("*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        rows += link_find(rec, spellings, wurda, cfg)
        tokens += len(rec["tokens"])
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    accepted = [r for r in rows if r["accepted"]]
    proposed = [r for r in rows if not r["accepted"]]
    counts = [
        f"- Tokens: {tokens}",
        f"- Accepted links: **{len(accepted)}**, to {len({r['entry'] for r in accepted})} entries",
        f"- Proposed links: **{len(proposed)}**",
    ]
    sources = (
        "Sources: RunesDB.de find data (RuneS), CC BY-SA 4.0, and the \"Runic spelling of\" pages of English "
        f"Wiktionary (dump `{cfg['wiktionary_dump_date']}`, CC BY-SA 4.0), in `config/wiktionary-rune-spellings.tsv`."
    )
    (CORPUS / "reports" / "links.md").write_text(
        "\n".join(["# Old English finds: links to words", "", sources, "", *counts, "", "## Accepted", "", *table(accepted), ""]),
        encoding="utf-8",
    )
    (CORPUS / "docs" / f"review-{args.review_date}.md").write_text(
        "\n".join(
            [
                f"# Old English finds: proposed links for review ({args.review_date})",
                "",
                "The linking script proposed these links. Only those that the maintainer accepted, listed with the date in",
                "`config/reviewed-links.json` and `reports/links.md`, are in the packs.",
                "",
                sources,
                "",
                *table(proposed),
                "",
            ]
        ),
        encoding="utf-8",
    )
    print("\n".join(counts))
    print(json.dumps(apply_review.apply_review(CORPUS)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
