#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""RuneS notation of the Old English finds: lines, damage, tokens, and Anglo-Saxon runes.

Has the same functions as `normalise.py`, which reads the Elder Futhark finds. The rules are in
`old-english/docs/normalisation.md`.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterator

from normalise import certainty_note_for_count, split_sections_and_lines  # noqa: F401

# RuneS letter to rune. `link_old_english.py` checks every one against `wurda translit` when it runs.
RUNES = {
    "f": "ᚠ", "u": "ᚢ", "þ": "ᚦ", "o": "ᚩ", "r": "ᚱ", "c": "ᚳ", "g": "ᚷ", "w": "ᚹ",
    "h": "ᚻ", "n": "ᚾ", "i": "ᛁ", "ᴊ": "ᛡ", "ï": "ᛇ", "ʜ": "ᛇ", "p": "ᛈ", "x": "ᛉ",
    "s": "ᛋ", "t": "ᛏ", "b": "ᛒ", "e": "ᛖ", "ŋ": "ᛝ", "d": "ᛞ", "l": "ᛚ", "m": "ᛗ",
    "œ": "ᛟ", "a": "ᚪ", "æ": "ᚫ", "y": "ᚣ", "k": "ᛣ", "ᴋ": "ᛤ", "G": "ᚸ",
}  # fmt: skip
# RuneS writes j only on the Brandon pin (OE-GB-10), beside ᴊ for the usual star shape.
RUNES["j"] = "ᛄ"
EAR = "ᛠ"
# Letters as `wurda translit` writes them, where RuneS has another one.
STANDARD = {"ᴊ": "j", "ʜ": "ï", "G": "ḡ"}

EAR_RE = re.compile("e\u035c?\\^a")
# In this order: the end of a round bracket opened on the line before, a round bracket, a closed
# square bracket, a square bracket that stays open to the end of the line, a broken left edge,
# the e^a rune, or one character.
PART_RE = re.compile("^[^()]*\\)|\\([^)]*\\)?|\\[[^\\]]*\\]|\\[.*|\\]|e\u035c?\\^a|.", re.DOTALL)
JOINERS = set("^\u035c")
UNREAD = set("?*.…")
GAP = "…"


def is_latin_line(line: str) -> bool:
    """Latin letters are capitals. Among runes only, G is the rune gar (ᚸ), as on Ruthwell."""
    capitals = [c for c in line if c.isupper() or c in "{}"]
    return any(c != "G" for c in capitals)


def _letters(text: str) -> str | None:
    """Runes for plain letters, or None when a letter has no rune."""
    out = ""
    for part in re.findall("e\u035c?\\^a|.", text, re.DOTALL):
        if EAR_RE.fullmatch(part):
            out += EAR
        elif part in JOINERS:
            continue
        elif part in RUNES:
            out += RUNES[part]
        else:
            return None
    return out


def _uncertain(inner: str) -> str | None:
    """Runes for the inside of `(...)`, with `/` between the possible readings."""
    readings = []
    for reading in inner.split("/"):
        words = []
        for word in reading.split():
            pieces = [GAP if p[0] in UNREAD else _letters(p) for p in re.findall(r"[?*.…]+|[^?*.…]+", word)]
            if None in pieces:
                return None
            words.append("".join(pieces))
        readings.append(" ".join(words))
    text = "/".join(readings)
    return GAP if set(text) <= {GAP, "/"} else f"({text})"


def render_line_runes(
    line_text: str, alphabet_cache: Any = None, force_non_elder: bool = False
) -> tuple[str | None, str | None, str | None]:
    """Return (runes, runes_basis, runes_reason) for one line."""
    if is_latin_line(line_text):
        return None, None, "contains_latin_letters"
    if count_certain_runes(line_text) == 0:
        return None, None, "no_certain_runes"
    out = ""
    for part in PART_RE.findall(line_text):
        if part[0] == "(" or part[-1] == ")":
            piece = _uncertain(part.strip("()"))
        elif part[0] in "[]" or part in UNREAD:
            piece = GAP
        elif part == ":" or part.isspace():
            piece = " "
        else:
            piece = _letters(part)
        if piece is None:
            return None, None, "letter_without_rune"
        out += piece
    out = re.sub(f"{GAP}+", GAP, re.sub(r"\s+", " ", out)).strip()
    return out, "rendering_of_reading", None


def count_certain_runes(transliteration: str) -> int:
    """Runes read without doubt: outside brackets, and not on lines in Latin letters."""
    count = 0
    for line in re.split(r"[|‖\n]", transliteration):
        if not is_latin_line(line):
            count += sum(EAR_RE.fullmatch(p) is not None or p in RUNES for p in PART_RE.findall(line))
    return count


def note_for(transliteration: str) -> str | None:
    """Say so when few runes are certain, unless part of the text is in Latin letters."""
    if any(is_latin_line(line) for line in re.split(r"[|‖\n]", transliteration)):
        return None
    return certainty_note_for_count(count_certain_runes(transliteration))


def extract_damage_spans(line_text: str) -> list[dict[str, Any]]:
    """UTF-8 byte spans of uncertain, unreadable and lost parts."""
    spans = []
    start = 0
    for part in PART_RE.findall(line_text):
        end = start + len(part.encode("utf-8"))
        kind = None
        if part[0] == "(" or part[-1] == ")":
            kind = "unreadable" if set(part) <= UNREAD | set("()/ ") else "uncertain"
        elif part[0] in "[]…":
            kind = "lacuna"
        elif part in UNREAD:
            kind = "unreadable"
        if kind:
            spans.append({"kind": kind, "start": start, "end": end})
        start = end
    return spans


def clean_line(line_text: str) -> str:
    """The reading with carved dividers (`:`) shown as spaces."""
    return re.sub(r"\s+", " ", line_text.replace(":", " ")).strip()


def normalise_token(raw: str, latin_line: bool = False) -> tuple[str | None, str | None]:
    """Return (normalised_form, unlinked_reason). Only fully read words get a form."""
    if latin_line:
        return None, "latin_script"
    if any(c in raw for c in "[]…"):
        return None, "lacuna"
    if any(c in raw for c in "()/?*.") or _letters(raw) is None:
        return None, "uncertain_reading"
    text = EAR_RE.sub("êa", raw)
    text = "".join(STANDARD.get(c, c) for c in text if c not in JOINERS)
    return unicodedata.normalize("NFC", text), "futhark_row" if text.startswith("fuþor") else None


def token_runes(raw: str) -> str | None:
    """Runes of a fully read word."""
    return _letters(raw) if normalise_token(raw)[0] is not None else None


def _pieces(transliteration: str) -> Iterator[tuple[int, int, int, bool]]:
    """Yield (start, end, section, latin_line) for every piece between dividers."""
    section = 0
    for line in re.finditer(r"[^|‖\n]+|[|‖\n]", transliteration):
        if line.group() == "‖":
            section += 1
        latin = is_latin_line(line.group())
        for word in re.finditer(r"(?:\([^)]*\)|[^\s:|‖])+", line.group()):
            yield line.start() + word.start(), line.start() + word.end(), section, latin


def segment_tokens(transliteration: str) -> list[dict[str, Any]]:
    """Tokens between carved dividers, line ends and sides, with UTF-8 byte spans."""
    tokens = []
    for start, end, section, latin in _pieces(transliteration):
        raw = transliteration[start:end]
        first = len(transliteration[:start].encode("utf-8"))
        form, reason = normalise_token(raw, latin)
        tokens.append(
            {
                "index": len(tokens),
                "section": chr(ord("A") + section) if section < 26 else f"S{section + 1}",
                "raw": raw,
                "span": {"start": first, "end": first + len(raw.encode("utf-8"))},
                "normalised": form,
                "links": [],
                "unlinked_reason": reason or "no_entry",
            }
        )
    return tokens
