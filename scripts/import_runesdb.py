#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Import continental early runic inscriptions from RunesDB.de find data (merged_lido.xml).

Source: https://zenodo.org/records/17531311 (CC BY-SA 4.0), Göttingen Academy
of Sciences and Humanities in Lower Saxony, project RuneS.
"""

from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET
from typing import Any

import futhorc
import normalise as norm

ROOT = pathlib.Path(__file__).resolve().parent.parent

L = "{http://www.lido-schema.org}"
S = "{http://www.w3.org/2004/02/skos/core#}"
G = "{http://www.opengis.net/gml}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"

SOUTH_FAMILIES = {"SG", "KJ", "IK", "PreOFris", "EROFris", "R", "Krause", "NOR", "Bosman", "D"}
EXPECTED_COUNT = 155
# Finds with a Frisian number outside the area or the time of the other finds (GB-71, GB-75 and
# GB-5 were found in England; NL-14 is dated 775 to 825).
FRISIAN_IDS = {665, 669, 705, 714}
EXPECTED_NON_SG_IDS = {
    701, 702, 703, 704, 178, 706, 707, 708, 709, 710, 711, 713, 715, 717, 719,
    720, 721, 712, 731, 22, 23, 56, 38, 40, 287, 289, 134, 437, 135, 312, 313,
    314, 320, 326, 339, 139, 423, 210, 197, 264, 378,
} | FRISIAN_IDS

# Known art-market or unknown find-place records verified directly in merged_lido.xml.
UNKNOWN_PROVENANCE_RUNES_IDS = {"440", "452"}  # SG-122 ("Berlin", art market), SG-121 (unknown)

# The Old English finds have a scholarly number of their own, for example OE-F-3 (Franks Casket).
OLD_ENGLISH = "old-english"
EXPECTED_OLD_ENGLISH_COUNT = 93

REGION_LABELS = {
    "OE": "Old English finds (OE)",
    "SG": "South Germanic (SG)",
    "KJ": "Continental early runic (KJ)",
    "IK": "Continental bracteate (IK)",
    "PreOFris": "Continental North Sea / Frisian (PreOFris)",
    "EROFris": "Continental North Sea / Frisian (EROFris)",
    "OE/EROFris": "Old English or Frisian (OE/EROFris)",
    "PreOE/PreOFris": "Old English or Frisian (PreOE/PreOFris)",
}


def flat(s: str | None) -> str:
    return " ".join((s or "").split())


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def region_label_for_family(family: str) -> str:
    return REGION_LABELS.get(family, f"Continental early runic ({family})")


def slugify_signum(signum: str) -> str:
    s = signum.lower().replace("ü", "u").replace("ö", "o").replace("ä", "a").replace("ț", "t")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def assign_stable_ids(records: list[dict[str, Any]]) -> None:
    """Assign stable IDs, appending `-a`, `-b`, `-c` when multiple finds share a signum."""
    groups: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for rec in records:
        groups[rec["signum"]].append(rec)

    for signum, items in groups.items():
        base = slugify_signum(signum)
        if len(items) == 1:
            items[0]["id"] = base
            continue

        def sort_key(item: dict[str, Any]) -> tuple[int, str, int]:
            title = item.get("title_en") or item.get("title_de") or ""
            m = re.search(r"\b([A-Z]|\d+)\s*$", title.strip())
            if m:
                tok = m.group(1)
                if tok.isdigit():
                    return (0, f"{int(tok):04d}", int(item["source_id"]))
                return (0, tok, int(item["source_id"]))
            return (1, title, int(item["source_id"]))

        items.sort(key=sort_key)
        for idx, item in enumerate(items):
            suffix = chr(ord("a") + idx)
            item["id"] = f"{base}-{suffix}"


def format_dating(year_from: int, year_to: int) -> tuple[str, int | None, int | None]:
    if year_from == 0 and year_to == 0:
        return "unknown", None, None
    if year_from == 0 and year_to > 0:
        return f"up to {year_to}", None, year_to
    if year_from > 0 and year_to == 0:
        return f"from {year_from}", year_from, None
    if year_from == year_to:
        return str(year_from), year_from, year_to
    return f"{year_from}-{year_to}", year_from, year_to


def parse_lido_records(xml_path: pathlib.Path, source_cfg: dict[str, Any]) -> list[dict[str, Any]]:
    corpus_source = {
        "database": source_cfg["database"],
        "version": source_cfg["version"],
        "archive": source_cfg["archive"],
        "sha256": source_cfg["sha256"],
        "downloaded": source_cfg["downloaded"],
        "url": source_cfg["official_url"],
        "licence": source_cfg["licence"],
    }

    old_english = source_cfg["corpus_id"] == OLD_ENGLISH
    notation = futhorc if old_english else norm
    period = "anglo_saxon" if old_english else "early_runic"
    frisian = json.loads((ROOT / "config" / "futhorc.json").read_text(encoding="utf-8"))

    selected: list[dict[str, Any]] = []
    for _, r in ET.iterparse(str(xml_path)):
        if r.tag != L + "lido":
            continue
        runes_id = flat(r.findtext(L + "lidoRecID")).split("/")[-1]
        sigla = [flat(w.text) for w in r.iter(L + "workID") if flat(w.text)]
        if not sigla:
            r.clear()
            continue
        primary = sigla[0]
        family_match = re.match(r"[A-Za-z]*", primary)
        family = family_match.group(0) if family_match else ""

        made = found = None
        for e in r.iter(L + "event"):
            et = e.find(L + "eventType")
            if et is None:
                continue
            kind = next((flat(p.text) for p in et.iter(S + "prefLabel") if p.get(LANG) == "en"), "")
            if kind == "Production":
                made = e
            if kind.startswith("Finding"):
                found = e

        date_vals = [0, 0]
        if made is not None:
            for idx, tag in enumerate(("earliestDate", "latestDate")):
                nums = re.findall(r"\d+", flat(made.findtext(f".//{L}{tag}")))
                date_vals[idx] = int(nums[0]) if nums else 0

        pos_el = found.find(f"{L}eventPlace//{G}pos") if found is not None else None
        pos = (
            [float(v) for v in pos_el.text.split()]
            if pos_el is not None and len((pos_el.text or "").split()) == 2
            else None
        )

        take = family == "SG" or int(runes_id) in FRISIAN_IDS or (
            family in SOUTH_FAMILIES
            and pos is not None
            and 42 < pos[0] < 54.6
            and 2.4 < pos[1] < 40
            and date_vals[0] <= 750
            and not re.search(r"\bfol\b|\d[rv]\b", primary)
        )
        if old_english:
            take = primary.startswith("OE-")
        if not (take and not any(re.match(r"DR ?\S|DRBr", s) for s in sigla)):
            r.clear()
            continue

        title_en = next(
            (flat(a.text) for a in r.iterfind(f".//{L}titleSet/{L}appellationValue") if a.get(LANG) == "en"),
            "",
        ) or None
        title_de = next(
            (flat(a.text) for a in r.iterfind(f".//{L}titleSet/{L}appellationValue") if a.get(LANG) == "de"),
            "",
        ) or None

        obj_type_en = next(
            (flat(p.text) for o in r.iter(L + "objectWorkType") for p in o.iter(S + "prefLabel") if p.get(LANG) == "en"),
            "",
        ) or None
        obj_type_de = next(
            (flat(p.text) for o in r.iter(L + "objectWorkType") for p in o.iter(S + "prefLabel") if p.get(LANG) == "de"),
            "",
        ) or None
        if obj_type_en == "-":
            obj_type_en = None
        if obj_type_de == "-":
            obj_type_de = None

        mats_en = [
            flat(p.text)
            for t in r.iter(L + "termMaterialsTech")
            if (t.get(L + "type") or "").endswith("132")
            for p in t.iter(S + "prefLabel")
            if p.get(LANG) == "en" and flat(p.text) and flat(p.text) != "-"
        ]
        mats_de = [
            flat(p.text)
            for t in r.iter(L + "termMaterialsTech")
            if (t.get(L + "type") or "").endswith("132")
            for p in t.iter(S + "prefLabel")
            if p.get(LANG) == "de" and flat(p.text) and flat(p.text) != "-"
        ]
        material_en = ", ".join(dict.fromkeys(mats_en)) or None
        material_de = ", ".join(dict.fromkeys(mats_de)) or None

        place_name = None
        if found is not None:
            place_name = next(
                (flat(a.text) for np in found.iter(L + "namePlaceSet") for a in np.iter(L + "appellationValue") if flat(a.text)),
                None,
            )
        unknown_prov = (
            runes_id in UNKNOWN_PROVENANCE_RUNES_IDS
            or (place_name is not None and any(w in place_name.lower() for w in ("unbekannt", "unknown")))
        )
        if unknown_prov:
            find_place = {
                "place": None,
                "parish": None,
                "district": None,
                "municipality": None,
                "country": None,
                "coordinates": None,
                "unknown_provenance": True,
            }
        else:
            coords = (
                {"lat": round(pos[0], 6), "lon": round(pos[1], 6)}
                if pos is not None
                else None
            )
            find_place = {
                "place": place_name,
                "parish": None,
                "district": None,
                "municipality": None,
                "country": None,
                "coordinates": coords,
                "unknown_provenance": False,
            }

        repo = next(
            (flat(a.text) for rn in r.iter(L + "repositoryName") for a in rn.iter(L + "appellationValue") if flat(a.text) and flat(a.text) != "-"),
            None,
        )

        translit = next(((t.text or "").strip() for t in r.iter(L + "inscriptionTranscription")), "")
        source_url = f"https://www.runesdb.de/en/find/{runes_id}"
        reading_source = {
            "database": "RunesDB.de find data",
            "runes_id": runes_id,
            "url": source_url,
            "signum": primary,
        }

        readings: list[dict[str, Any]] = []
        seen_readings: set[tuple[str, str]] = set()
        for ins_desc in r.iter(L + "inscriptionDescription"):
            for note in ins_desc.iter(L + "descriptiveNoteValue"):
                lg = note.get(LANG)
                txt = flat(note.text)
                if not txt or txt == "-":
                    continue
                if lg == "en":
                    kind, label = "translation_en", "English"
                elif lg == "de":
                    kind, label = "translation_de", "German"
                else:
                    continue
                if (kind, txt) not in seen_readings:
                    seen_readings.add((kind, txt))
                    readings.append(
                        {
                            "kind": kind,
                            "language_label": label,
                            "text": txt,
                            "scholar": None,
                            "source": reading_source,
                        }
                    )

        for obj_desc in r.iter(L + "objectDescriptionSet"):
            for note in obj_desc.iter(L + "descriptiveNoteValue"):
                lg = note.get(LANG)
                txt = flat(note.text)
                if not txt or txt == "-":
                    continue
                if lg == "en":
                    kind, label = "note_en", "English"
                else:
                    kind, label = "note_de", "German"
                if (kind, txt) not in seen_readings:
                    seen_readings.add((kind, txt))
                    readings.append(
                        {
                            "kind": kind,
                            "language_label": label,
                            "text": txt,
                            "scholar": None,
                            "source": reading_source,
                        }
                    )

        dating_text, year_from, year_to = format_dating(date_vals[0], date_vals[1])
        find = frisian["finds"].get(primary, {})
        # The reading as rendered; the stored transliteration stays as RuneS has it.
        respelled = str.maketrans(find.get("notation", {}))
        certain_count = notation.count_certain_runes(translit.translate(respelled))
        certainty_note = (
            futhorc.note_for(translit) if old_english else norm.certainty_note_for_count(certain_count)
        )

        if primary in frisian["finds"]:
            letters = {**frisian["letters"], **find["letters"]}
            if "a" not in find["letters"]:
                letters.pop("a", None)
        elif primary in frisian["without_runes"]:
            letters = {}
        elif "Fris" in primary or family == "R":
            raise ValueError(f"config/futhorc.json has no entry for {primary}")
        else:
            letters = norm.ELDER_FUTHARK_MAP
        parsed_sections: list[dict[str, Any]] = []
        for sec_label, raw_lines in notation.split_sections_and_lines(translit):
            lines_out: list[dict[str, Any]] = []
            for l_idx, ln in enumerate(raw_lines):
                if old_english:
                    runes, runes_basis, runes_reason = futhorc.render_line_runes(ln)
                else:
                    shown = ln.translate(respelled)
                    for old, new in find.get("replace", {}).items():
                        shown = shown.replace(old, new)
                    runes, runes_basis, runes_reason = norm.render_line_runes(shown, letters=letters)
                lines_out.append(
                    {
                        "index": l_idx,
                        "text": ln,
                        "cleaned": notation.clean_line(ln),
                        "runes": runes,
                        "runes_basis": runes_basis,
                        "runes_reason": runes_reason,
                        "letter_ids": None,
                        "direction": None,
                        "damage": notation.extract_damage_spans(ln),
                    }
                )
            parsed_sections.append(
                {
                    "label": sec_label,
                    "variant_group": None,
                    "period": period,
                    "lines": lines_out,
                }
            )

        other_signa = list(dict.fromkeys(s for s in sigla[1:] if s != primary))
        tokens = notation.segment_tokens(translit)
        if respelled:
            for tok in tokens:
                tok["normalised"], reason = norm.normalise_token(tok["raw"].translate(respelled))
                tok["unlinked_reason"] = reason or "no_entry"

        selected.append(
            {
                "format_version": 2,
                "id": "",  # filled by assign_stable_ids
                "corpus": source_cfg["corpus_id"],
                "corpus_label": source_cfg["corpus_label"],
                "signum": primary,
                "source_id": runes_id,
                "source_url": source_url,
                "other_signa": other_signa,
                "region_label": region_label_for_family(
                    re.match(r"[A-Za-z/]*", primary).group(0) if int(runes_id) in FRISIAN_IDS else family
                ),
                "title_en": title_en,
                "title_de": title_de,
                "object": {
                    "type": obj_type_en or obj_type_de,
                    "object_type_en": obj_type_en,
                    "object_type_de": obj_type_de,
                    "material_type": None,
                    "material_type_en": None,
                    "material": material_en or material_de,
                    "material_en": material_en,
                    "material_de": material_de,
                    "find_place": find_place,
                    "current_location": repo,
                    "lost": False,
                },
                "dating": {
                    "text": dating_text,
                    "period": period,
                    "year_from": year_from,
                    "year_to": year_to,
                    "basis": None,
                },
                "inscription": {
                    "transliteration": translit,
                    "ornamental": False,
                    "certain_rune_count": certain_count,
                    "certainty_note": certainty_note,
                    "sections": parsed_sections,
                },
                "readings": readings,
                "tokens": tokens,
                "source": corpus_source,
            }
        )
        r.clear()

    assign_stable_ids(selected)
    selected.sort(key=lambda rec: rec["id"])
    return selected


def compare_with_south_tsv(records: list[dict[str, Any]], tsv_path: pathlib.Path) -> list[str]:
    """Compare the 151 records of the first import against wurda-site's tools/south.tsv."""
    lines = [ln for ln in tsv_path.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    reader = csv.DictReader(lines, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
    tsv_by_id = {row["runes_id"]: row for row in reader}
    rec_by_id = {rec["source_id"]: rec for rec in records}

    diffs: list[str] = []
    only_tsv = sorted(set(tsv_by_id) - set(rec_by_id))
    only_rec = sorted(set(rec_by_id) - set(tsv_by_id) - {str(i) for i in FRISIAN_IDS})
    if only_tsv:
        diffs.append(f"Only in south.tsv: {only_tsv}")
    if only_rec:
        diffs.append(f"Only in importer: {only_rec}")

    for rid in sorted(set(tsv_by_id) & set(rec_by_id), key=int):
        t = tsv_by_id[rid]
        rec = rec_by_id[rid]
        if t["siglum"] != rec["signum"]:
            diffs.append(f"[{rid}] siglum mismatch: tsv={t['siglum']!r} rec={rec['signum']!r}")
        if (t["title"] or None) != rec["title_en"]:
            diffs.append(f"[{rid}] title mismatch: tsv={t['title']!r} rec={rec['title_en']!r}")
        if (t["material"] or None) != rec["object"]["material_en"]:
            diffs.append(f"[{rid}] material mismatch: tsv={t['material']!r} rec={rec['object']['material_en']!r}")
        tsv_from = int(t["from"]) if t["from"] else None
        tsv_to = int(t["to"]) if t["to"] else None
        if tsv_from != rec["dating"]["year_from"] or tsv_to != rec["dating"]["year_to"]:
            diffs.append(
                f"[{rid}] dating mismatch: tsv=({tsv_from},{tsv_to}) rec=({rec['dating']['year_from']},{rec['dating']['year_to']})"
            )
        tsv_trans = re.sub(r"\s+", " ", t["transcription"]).strip()
        rec_trans = re.sub(r"\s+", " ", rec["inscription"]["transliteration"]).strip()
        if tsv_trans != rec_trans:
            diffs.append(f"[{rid}] transcription mismatch: tsv={tsv_trans!r} rec={rec_trans!r}")
    return diffs


def write_import_report(
    records: list[dict[str, Any]],
    source_cfg: dict[str, Any],
    tsv_diffs: list[str],
    out_path: pathlib.Path,
) -> None:
    fam_counts: collections.Counter[str] = collections.Counter()
    sg_nums: set[int] = set()
    zero_certain: list[dict[str, Any]] = []
    one_two_certain: list[dict[str, Any]] = []
    sg_zero: list[str] = []
    sg_one_two: list[str] = []
    shared_signa: dict[str, list[str]] = collections.defaultdict(list)
    non_ascii: collections.Counter[str] = collections.Counter()
    swapped_en: list[str] = []
    unknown_prov: list[str] = []

    for rec in records:
        fam = re.match(r"[A-Za-z]*", rec["signum"]).group(0)
        fam_counts[fam] += 1
        shared_signa[rec["signum"]].append(f"{rec['id']} (#{rec['source_id']})")
        if fam == "SG":
            m = re.match(r"SG-(\d+)", rec["signum"])
            if m:
                sg_nums.add(int(m.group(1)))
        c = rec["inscription"]["certain_rune_count"]
        if c == 0:
            zero_certain.append(rec)
            if fam == "SG":
                sg_zero.append(f"{rec['signum']} (`{rec['id']}`)")
        elif c <= 2:
            one_two_certain.append(rec)
            if fam == "SG":
                sg_one_two.append(f"{rec['signum']} (`{rec['id']}`, {c} certain)")
        for ch in rec["inscription"]["transliteration"]:
            if ord(ch) >= 128:
                non_ascii[ch] += 1
        if rec["object"]["find_place"]["unknown_provenance"]:
            unknown_prov.append(f"{rec['signum']} (`{rec['id']}`, RuneS #{rec['source_id']})")
        en_texts = [rd["text"] for rd in rec["readings"] if rd["kind"] == "translation_en"]
        if any(t.startswith("Ich,") or " und " in t for t in en_texts):
            swapped_en.append(f"{rec['signum']} (`{rec['id']}`): {en_texts[0]!r}")

    missing_sg = sorted(set(range(1, 137)) - sg_nums)
    shared = {k: v for k, v in sorted(shared_signa.items()) if len(v) > 1}
    total_tokens = sum(len(r["tokens"]) for r in records)
    lines_with_runes = sum(
        1 for r in records for s in r["inscription"]["sections"] for ln in s["lines"] if ln["runes"] is not None
    )
    total_lines = sum(len(s["lines"]) for r in records for s in r["inscription"]["sections"])

    out: list[str] = [
        "# Continental Inscriptions Import Report",
        "",
        f"Source: {source_cfg['database']} ({source_cfg['version']})",
        f"- URL: <{source_cfg['official_url']}>",
        f"- Archive: `{source_cfg['archive']}`",
        f"- MD5: `{source_cfg['md5']}`",
        f"- SHA-256: `{source_cfg['sha256']}`",
        f"- Licence: `{source_cfg['licence']}`",
        "",
        "## Counts",
        "",
        f"- Total imported finds: **{len(records)}**",
        f"- Total lines: {total_lines} ({lines_with_runes} rendered to runes; {total_lines - lines_with_runes} without runes)",
        f"- Total tokens: {total_tokens}",
        "",
        "### By scholarly number family",
        "",
        "| Family | Count |",
        "| --- | ---: |",
    ]
    for fam, count in fam_counts.most_common():
        out.append(f"| `{fam}` | {count} |")

    out.extend(
        [
            "",
            "## Certainty and unread finds",
            "",
            f"- Finds with 0 certain runes (all {len(records)}): **{len(zero_certain)}** (SG only: **{len(sg_zero)}**)",
            f"- Finds with 1 or 2 certain runes (all {len(records)}): **{len(one_two_certain)}** (SG only: **{len(sg_one_two)}**)",
            "",
            "### Finds with 0 certain runes",
            "",
            ", ".join(f"{r['signum']} (`{r['id']}`)" for r in zero_certain) or "None",
            "",
            "### Finds with 1 or 2 certain runes",
            "",
            ", ".join(f"{r['signum']} (`{r['id']}`, {r['inscription']['certain_rune_count']})" for r in one_two_certain) or "None",
            "",
            "## Shared scholarly numbers",
            "",
            "| Signum | Assigned IDs |",
            "| --- | --- |",
        ]
    )
    for sig, ids in shared.items():
        out.append(f"| `{sig}` | {', '.join(ids)} |")

    out.extend(
        [
            "",
            f"## Missing SG numbers in SG-1..SG-136 ({len(missing_sg)})",
            "",
            "RuneS does not list these numbers; they are not filled from books:",
            "",
            ", ".join(f"SG-{n}" for n in missing_sg),
            "",
            "## Provenance and translation anomalies preserved verbatim",
            "",
            f"- Unknown / art-market provenance cleared to `unknown_provenance: true`: {', '.join(unknown_prov)}",
            f"- English translation fields containing German text: {', '.join(swapped_en) or 'None'}",
            "- Non-ASCII characters preserved in transcriptions: "
            + ", ".join(f"`{ch}` (U+{ord(ch):04X}): {cnt}" for ch, cnt in non_ascii.most_common()),
            "",
            "## Unclear or special notation kept verbatim",
            "",
            "- `(a)` uncertain rune; kept as damage span `uncertain` and wrapped in `(...)` in rendered runes.",
            "- `(1?)`, `(1-2?)`, `(0-1?)`, `(N 4?)`, `(rN)` unreadable rune counts; kept as damage span `unreadable` and shown as `…` in rendered runes.",
            "- `[...]`, `[0-?]`, `[1-?]`, `[?]`, `[.]`, `[..]` lacunae; kept as damage span `lacuna` and shown as `…` in rendered runes.",
            "- `(1Z)`, `(3O)`, `(3Z)` non-runic marks or ornaments; kept verbatim in `text` and omitted from rendered runes.",
            "- `(i/n)`, `(r/u)`, `(u/V)`, `(a/æ)` ambiguous alternatives; kept verbatim.",
            "- `(ue2?)`, `(h 1? ali)`, `(2? nhsig)` mixed uncertain/unreadable groups; kept verbatim.",
            "- Frisian/Anglo-Frisian transliteration signs (`æ`, `œ`, `ᴀ`, `ᴊ`, `c`) kept verbatim. Finds with a Frisian number are rendered in the futhorc as `config/futhorc.json` says.",
            "",
            "## Cross-check with `tools/south.tsv`",
            "",
        ]
    )
    if tsv_diffs:
        for d in tsv_diffs:
            out.append(f"- {d}")
    else:
        out.append("Zero differences across the 151 records of the first import (ID, signum, title, material, dates, and transcription match).")
    out.append("")
    out_path.write_text("\n".join(out), encoding="utf-8")


def write_old_english_report(records: list[dict[str, Any]], source_cfg: dict[str, Any], out_path: pathlib.Path) -> None:
    lines = [ln for r in records for s in r["inscription"]["sections"] for ln in s["lines"]]
    reasons = collections.Counter(ln["runes_reason"] for ln in lines if ln["runes"] is None)
    unread = [r for r in records if r["inscription"]["certain_rune_count"] == 0]
    out = [
        "# Old English finds: import report",
        "",
        f"Source: {source_cfg['database']} ({source_cfg['version']}), <{source_cfg['official_url']}>, `{source_cfg['licence']}`.",
        f"File `{source_cfg['archive']}`, SHA-256 `{source_cfg['sha256']}`.",
        "",
        "The corpus has every find whose first scholarly number starts with `OE-`.",
        "",
        f"- Finds: **{len(records)}**",
        f"- Lines: {len(lines)}, of which {sum(ln['runes'] is not None for ln in lines)} are shown in Anglo-Saxon runes",
        *(f"- Lines without runes, `{reason}`: {n}" for reason, n in sorted(reasons.items())),
        f"- Tokens: {sum(len(r['tokens']) for r in records)}",
        f"- Finds with a place on the map: {sum(r['object']['find_place']['coordinates'] is not None for r in records)}",
        f"- Finds without any certain rune ({len(unread)}): "
        + (", ".join(f"{r['signum']} (`{r['id']}`)" for r in unread) or "none"),
        "",
        "## Finds",
        "",
        "| Number | ID | Find | Dating | Certain runes |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for r in records:
        out.append(
            f"| [{r['signum']}]({r['source_url']}) | `{r['id']}` | {r['title_en'] or r['title_de']} "
            f"| {r['dating']['text']} | {r['inscription']['certain_rune_count']} |"
        )
    out_path.write_text("\n".join([*out, ""]), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml", type=pathlib.Path, required=True)
    parser.add_argument("--old-english", action="store_true", help="import the Old English finds")
    parser.add_argument("--out", type=pathlib.Path)
    parser.add_argument("--report", type=pathlib.Path)
    parser.add_argument("--config", type=pathlib.Path)
    parser.add_argument("--south-tsv", type=pathlib.Path, default=None)
    parser.add_argument("--wurda-bin", type=pathlib.Path, default=None)
    parser.add_argument(
        "--keep-links",
        action="store_true",
        help="carry over the links of records that are already in --out and whose tokens did not change",
    )
    args = parser.parse_args(argv)
    corpus_root = ROOT / OLD_ENGLISH if args.old_english else ROOT
    args.out = args.out or corpus_root / "inscriptions"
    args.report = args.report or corpus_root / "reports" / "import.md"
    args.config = args.config or corpus_root / "config" / "source.json"

    source_cfg = json.loads(args.config.read_text(encoding="utf-8"))
    actual_sha = sha256_file(args.xml)
    if actual_sha != source_cfg["sha256"]:
        print(
            f"ERROR: SHA-256 mismatch for {args.xml}: got {actual_sha}, expected {source_cfg['sha256']}",
            file=sys.stderr,
        )
        return 1

    records = parse_lido_records(args.xml, source_cfg)
    expected = EXPECTED_OLD_ENGLISH_COUNT if args.old_english else EXPECTED_COUNT
    if len(records) != expected:
        print(f"ERROR: expected {expected} records, got {len(records)}", file=sys.stderr)
        return 1

    non_sg_ids = {int(r["source_id"]) for r in records if not r["signum"].startswith("SG-")}
    if not args.old_english and non_sg_ids != EXPECTED_NON_SG_IDS:
        print(f"ERROR: non-SG RuneS IDs differ: {non_sg_ids ^ EXPECTED_NON_SG_IDS}", file=sys.stderr)
        return 1

    if args.wurda_bin is not None:
        ef_runs = set()
        for rec in records:
            for sec in rec["inscription"]["sections"]:
                for ln in sec["lines"]:
                    if ln["runes"] and "Fris" not in rec["signum"]:
                        for run in re.findall(r"[fuþarkgwhnijïpzstbemlŋod]+", ln["text"]):
                            ef_runs.add(run)
        if not args.old_english:
            norm.verify_runes_with_wurda(args.wurda_bin, ef_runs)

    args.out.mkdir(parents=True, exist_ok=True)
    if args.keep_links:
        for rec in records:
            old_file = args.out / f"{rec['id']}.json"
            if old_file.is_file():
                old_tokens = json.loads(old_file.read_text(encoding="utf-8"))["tokens"]
                if [t["raw"] for t in old_tokens] == [t["raw"] for t in rec["tokens"]]:
                    rec["tokens"] = old_tokens
    # Remove stale files in out directory.
    for old in args.out.glob("*.json"):
        old.unlink()
    for rec in records:
        out_file = args.out / f"{rec['id']}.json"
        out_file.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    tsv_diffs: list[str] = []
    if args.south_tsv is not None and args.south_tsv.is_file():
        tsv_diffs = compare_with_south_tsv(records, args.south_tsv)

    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        if args.old_english:
            write_old_english_report(records, source_cfg, args.report)
        else:
            write_import_report(records, source_cfg, tsv_diffs, args.report)

    print(f"Imported {len(records)} inscription records into {args.out}")
    if tsv_diffs:
        print(f"south.tsv diffs ({len(tsv_diffs)}):")
        for d in tsv_diffs[:10]:
            print(f"  {d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
