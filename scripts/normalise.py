#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Line cleaning, damage span extraction, token normalisation, and rune rendering for RuneS."""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
from collections.abc import Collection, Mapping
from typing import Any

ELDER_FUTHARK_CHARS = set("fuþarkgwhnijïpzstbemlŋod")
ELDER_FUTHARK_MAP = {
    "f": "ᚠ",
    "u": "ᚢ",
    "þ": "ᚦ",
    "a": "ᚨ",
    "r": "ᚱ",
    "k": "ᚲ",
    "g": "ᚷ",
    "w": "ᚹ",
    "h": "ᚺ",
    "n": "ᚾ",
    "i": "ᛁ",
    "j": "ᛃ",
    "ï": "ᛇ",
    "p": "ᛈ",
    "z": "ᛉ",
    "s": "ᛊ",
    "t": "ᛏ",
    "b": "ᛒ",
    "e": "ᛖ",
    "m": "ᛗ",
    "l": "ᛚ",
    "ŋ": "ᛜ",
    "o": "ᛟ",
    "d": "ᛞ",
}
NON_ELDER_RUNE_CHARS = set("æœᴀᴊcyvqx")

# Markers inside parentheses that represent ornaments or non-runic signs (not runes).
ORNAMENT_RE = re.compile(r"^\d+[ZO](?:\s+\d+[ZO])*$")
# Counted unreadable rune markers inside parentheses, e.g. 1?, 1-2?, 0-1?, ?, N 4?, rN.
UNREADABLE_ATOM_RE = re.compile(r"^(?:\d+(?:-\d*\??)?\?|\?|N\s*\d+\?|rN)$")
# Token splitter for `inscription.transliteration`.
# Splits on whitespace, ˈ, |, ‖, while keeping parenthesised/bracketed groups intact.
SPLIT_DELIMS = set(" \t\r\nˈ|‖")


def is_latin_upper(ch: str) -> bool:
    return "A" <= ch <= "Z"


def _strip_markers_for_classification(
    line_text: str, letters: Collection[str] = ELDER_FUTHARK_MAP
) -> tuple[bool, bool, int]:
    """Return (has_latin, has_other_letters, certain_count) for the rune row `letters`."""
    has_latin = False
    has_non_ef = False
    certain_count = 0
    i = 0
    n = len(line_text)
    in_paren = False
    in_bracket = False
    while i < n:
        ch = line_text[i]
        if ch == "(":
            j = line_text.find(")", i + 1)
            if j == -1:
                in_paren = True
                i += 1
                continue
            inner = line_text[i + 1 : j].strip()
            if ORNAMENT_RE.fullmatch(inner):
                i = j + 1
                continue
            # Inspect non-marker content inside parentheses.
            for tok in re.split(r"[\sˈ/]+", inner):
                if not tok or ORNAMENT_RE.fullmatch(tok) or UNREADABLE_ATOM_RE.fullmatch(tok):
                    continue
                if re.fullmatch(r"\d+(?:-\d*)?\??", tok):
                    continue
                if tok in {"N", "rN", "Z", "O"}:
                    continue
                for c in tok:
                    if c in "^*:,.?0123456789-":
                        continue
                    if is_latin_upper(c):
                        has_latin = True
                    elif c not in letters:
                        has_non_ef = True
            i = j + 1
            continue
        if ch == "[":
            j = line_text.find("]", i + 1)
            if j == -1:
                in_bracket = True
                i += 1
                continue
            i = j + 1
            continue
        if ch == ")":
            in_paren = False
            i += 1
            continue
        if ch == "]":
            in_bracket = False
            i += 1
            continue
        if in_paren or in_bracket:
            i += 1
            continue
        if ch in SPLIT_DELIMS or ch in "^*:,.?0123456789-":
            i += 1
            continue
        if is_latin_upper(ch):
            has_latin = True
        elif ch in letters:
            certain_count += 1
        elif ch.isalpha():
            has_non_ef = True
        i += 1
    return has_latin, has_non_ef, certain_count


def count_certain_runes(transliteration: str) -> int:
    """Count certain runic letters outside (...), [...], ornaments, and Latin capitals."""
    count = 0
    in_paren = 0
    in_bracket = 0
    for ch in transliteration:
        if ch == "(":
            in_paren += 1
            continue
        if ch == ")":
            in_paren = max(0, in_paren - 1)
            continue
        if ch == "[":
            in_bracket += 1
            continue
        if ch == "]":
            in_bracket = max(0, in_bracket - 1)
            continue
        if in_paren > 0 or in_bracket > 0:
            continue
        if ch in ELDER_FUTHARK_CHARS or ch in NON_ELDER_RUNE_CHARS:
            count += 1
    return count


def certainty_note_for_count(certain_count: int) -> str | None:
    if certain_count == 0:
        return "No runes are read with certainty in the source."
    if certain_count == 1:
        return "Only 1 rune is read with certainty in the source."
    if certain_count == 2:
        return "Only 2 runes are read with certainty in the source."
    return None


def extract_damage_spans(line_text: str) -> list[dict[str, Any]]:
    """Extract UTF-8 byte damage spans (`uncertain`, `unreadable`, `lacuna`) in `line_text`."""
    spans: list[dict[str, Any]] = []
    i = 0
    n = len(line_text)

    def bpos(char_idx: int) -> int:
        return len(line_text[:char_idx].encode("utf-8"))

    while i < n:
        ch = line_text[i]
        if ch == "[":
            j = line_text.find("]", i + 1)
            end = j + 1 if j != -1 else n
            spans.append({"kind": "lacuna", "start": bpos(i), "end": bpos(end)})
            i = end
            continue
        if ch == "(":
            j = line_text.find(")", i + 1)
            end = j + 1 if j != -1 else n
            inner = line_text[i + 1 : j].strip() if j != -1 else line_text[i + 1 :].strip()
            if ORNAMENT_RE.fullmatch(inner):
                i = end
                continue
            parts = [p for p in re.split(r"\s+", inner) if p]
            if parts and all(
                UNREADABLE_ATOM_RE.fullmatch(p)
                or ORNAMENT_RE.fullmatch(p)
                or p in {"N", "rN", "ˈ"}
                or bool(re.fullmatch(r"\d+(?:-\d*)?\??", p))
                for p in parts
            ):
                spans.append({"kind": "unreadable", "start": bpos(i), "end": bpos(end)})
            else:
                spans.append({"kind": "uncertain", "start": bpos(i), "end": bpos(end)})
            i = end
            continue
        i += 1
    return spans


def clean_line(line_text: str) -> str:
    """Produce a cleaned human-readable reading string preserving uncertainty markers."""
    s = line_text.replace("ˈ", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _render_ef_letters(
    text: str,
    alphabet_cache: dict[str, str] | None = None,
    letters: Mapping[str, str] = ELDER_FUTHARK_MAP,
) -> str:
    if alphabet_cache is not None and text in alphabet_cache:
        return alphabet_cache[text]
    out = "".join(letters[ch] for ch in text)
    if alphabet_cache is not None:
        alphabet_cache[text] = out
    return out


def render_line_runes(
    line_text: str,
    alphabet_cache: dict[str, str] | None = None,
    letters: Mapping[str, str] = ELDER_FUTHARK_MAP,
) -> tuple[str | None, str | None, str | None]:
    """Render a RuneS line into runes, by default in the Elder Futhark.

    `letters` maps the letters of the reading to runes. Finds with a Frisian number pass the
    futhorc letters of `config/futhorc.json`.

    Returns (runes, runes_basis, runes_reason).
    - Never renders Latin letters, or a line with a letter that is not in `letters`.
    - Never renders an uncertain rune as certain: uncertain runs stay wrapped in `(...)`.
    - Renders unread/lost rune spans as `…`.
    """
    has_latin, has_non_ef, certain_count = _strip_markers_for_classification(line_text, letters)
    if has_latin:
        return None, None, "contains_latin_letters"
    if not letters:
        return None, None, "rune_shapes_disputed"
    if has_non_ef:
        return None, None, "frisian_or_non_elder_futhark_runes"
    if certain_count == 0:
        return None, None, "no_certain_runes"

    out_parts: list[str] = []
    i = 0
    n = len(line_text)
    while i < n:
        ch = line_text[i]
        if ch == "(":
            j = line_text.find(")", i + 1)
            if j == -1:
                out_parts.append("…")
                break
            inner = line_text[i + 1 : j].strip()
            i = j + 1
            if ORNAMENT_RE.fullmatch(inner):
                continue
            rendered_inner: list[str] = []
            for seg in re.split(r"(\s+|ˈ|/)", inner):
                if not seg:
                    continue
                if seg in {"ˈ", " "} or seg.isspace():
                    rendered_inner.append(" ")
                elif seg == "/":
                    rendered_inner.append("/")
                elif ORNAMENT_RE.fullmatch(seg):
                    continue
                elif (
                    UNREADABLE_ATOM_RE.fullmatch(seg)
                    or seg in {"N", "rN"}
                    or bool(re.fullmatch(r"\d+(?:-\d*)?\??", seg))
                ):
                    rendered_inner.append("…")
                else:
                    # Handle mixed forms like `ue2?` or `h1?ali`.
                    buf = ""
                    k = 0
                    while k < len(seg):
                        c = seg[k]
                        if c in letters:
                            buf += c
                            k += 1
                        elif c == "^":
                            k += 1
                        elif c.isdigit() or c in "-?":
                            if buf:
                                rendered_inner.append(_render_ef_letters(buf, alphabet_cache, letters))
                                buf = ""
                            while k < len(seg) and (seg[k].isdigit() or seg[k] in "-?"):
                                k += 1
                            rendered_inner.append("…")
                        else:
                            if buf:
                                rendered_inner.append(_render_ef_letters(buf, alphabet_cache, letters))
                                buf = ""
                            rendered_inner.append(c)
                            k += 1
                    if buf:
                        rendered_inner.append(_render_ef_letters(buf, alphabet_cache, letters))
            inner_str = re.sub(r"\s+", " ", "".join(rendered_inner)).strip()
            if inner_str == "…":
                out_parts.append("…")
            elif inner_str:
                out_parts.append(f"({inner_str})")
            continue
        if ch == "[":
            j = line_text.find("]", i + 1)
            i = j + 1 if j != -1 else n
            out_parts.append("…")
            continue
        if ch in {"ˈ", "\n", "\r", "\t", " "}:
            if out_parts and not out_parts[-1].endswith(" "):
                out_parts.append(" ")
            i += 1
            continue
        if ch == "^":
            i += 1
            continue
        if ch in letters:
            j = i
            while j < n and (line_text[j] in letters or line_text[j] == "^"):
                j += 1
            run = line_text[i:j].replace("^", "")
            out_parts.append(_render_ef_letters(run, alphabet_cache, letters))
            i = j
            continue
        if ch in ":,.":
            if out_parts and not out_parts[-1].endswith(" "):
                out_parts.append(" ")
            i += 1
            continue
        if ch == "]":  # the text before the first sign is lost
            out_parts.append("…")
            i += 1
            continue
        # Any unexpected sign stays preserved.
        out_parts.append(ch)
        i += 1

    rendered = re.sub(r"\s+", " ", "".join(out_parts)).strip()
    if not rendered:
        return None, None, "no_certain_runes"
    return rendered, "rendering_of_reading", None


def verify_runes_with_wurda(wurda_bin: pathlib.Path, ef_strings: set[str]) -> None:
    """Cross-check every Elder Futhark transliteration string against `wurda translit --reverse`."""
    for s in sorted(ef_strings):
        if not s:
            continue
        proc = subprocess.run(
            [str(wurda_bin), "--json", "translit", "--reverse", s],
            check=False,
            capture_output=True,
            text=True,
        )
        env = json.loads(proc.stdout)
        if not env.get("ok"):
            raise RuntimeError(f"wurda translit failed for {s!r}: {env}")
        expected = env["result"]["output"]
        actual = _render_ef_letters(s)
        if actual != expected:
            raise RuntimeError(f"rune mismatch for {s!r}: local={actual!r} wurda={expected!r}")


def split_sections_and_lines(transliteration: str) -> list[tuple[str, list[str]]]:
    """Split a RuneS transcription on `‖` into sections, and on `|` / newlines into lines."""
    raw_sections = transliteration.split("‖")
    sections: list[tuple[str, list[str]]] = []
    for s_idx, raw_sec in enumerate(raw_sections):
        label = chr(ord("A") + s_idx) if s_idx < 26 else f"S{s_idx + 1}"
        # Split on line breaks and `|`, removing empty trailing segments.
        raw_lines = re.split(r"\|+|\r?\n", raw_sec)
        lines = [ln.strip() for ln in raw_lines if ln.strip()]
        if not lines:
            lines = [raw_sec.strip()]
        sections.append((label, lines))
    return sections


def segment_tokens(transliteration: str) -> list[dict[str, Any]]:
    """Segment `transliteration` into tokens with exact UTF-8 byte spans and section labels."""
    tokens: list[dict[str, Any]] = []
    raw_bytes = transliteration.encode("utf-8")
    i = 0
    n = len(transliteration)
    section_idx = 0
    paren_depth = 0
    bracket_depth = 0
    tok_start: int | None = None

    def flush(end_idx: int) -> None:
        nonlocal tok_start
        if tok_start is None or tok_start >= end_idx:
            tok_start = None
            return
        raw = transliteration[tok_start:end_idx]
        b_start = len(transliteration[:tok_start].encode("utf-8"))
        b_end = len(transliteration[:end_idx].encode("utf-8"))
        assert raw_bytes[b_start:b_end].decode("utf-8") == raw
        label = chr(ord("A") + section_idx) if section_idx < 26 else f"S{section_idx + 1}"
        p_norm, special = normalise_token(raw)
        tokens.append(
            {
                "index": len(tokens),
                "section": label,
                "raw": raw,
                "span": {"start": b_start, "end": b_end},
                "normalised": p_norm,
                "links": [],
                "unlinked_reason": special if special is not None else "no_entry",
            }
        )
        tok_start = None

    while i < n:
        ch = transliteration[i]
        if ch == "(":
            if tok_start is None:
                tok_start = i
            paren_depth += 1
        elif ch == ")":
            paren_depth = max(0, paren_depth - 1)
        elif ch == "[":
            if tok_start is None:
                tok_start = i
            bracket_depth += 1
        elif ch == "]":
            bracket_depth = max(0, bracket_depth - 1)
        elif ch == "‖" and paren_depth == 0:
            flush(i)
            bracket_depth = 0
            section_idx += 1
        elif paren_depth == 0 and bracket_depth == 0 and ch in SPLIT_DELIMS:
            flush(i)
        else:
            if tok_start is None:
                tok_start = i
        i += 1
    flush(n)
    return tokens


def normalise_token(raw: str) -> tuple[str | None, str | None]:
    """Return (normalised_form, unlinked_reason) for a RuneS token.

    Only clearly read tokens (no uncertain `(...)`, unreadable, lacuna `[...]`,
    ornament, slash alternative, or Latin uppercase) receive a normalised form.
    """
    stripped = raw.strip(".,:")
    if not stripped:
        return None, "non_lexical"
    # Ornament-only token, e.g. (1Z), (3O).
    if stripped.startswith("(") and stripped.endswith(")"):
        inner = stripped[1:-1].strip()
        if ORNAMENT_RE.fullmatch(inner):
            return None, "non_lexical"
    if "[" in stripped or "]" in stripped:
        return None, "lacuna"
    if "(" in stripped or ")" in stripped or "?" in stripped or "/" in stripped:
        return None, "uncertain_reading"
    # Remove bind-rune marker `^`.
    cleaned = stripped.replace("^", "").replace("*", "")
    if not cleaned:
        return None, "non_lexical"
    if any(is_latin_upper(c) for c in cleaned):
        return None, "latin_script"
    # Check Frisian / non-Elder-Futhark letters.
    if any(c in NON_ELDER_RUNE_CHARS for c in cleaned):
        return cleaned, "non_elder_futhark"
    if all(c in ELDER_FUTHARK_CHARS for c in cleaned):
        return cleaned, None
    return None, "uncertain_reading"
