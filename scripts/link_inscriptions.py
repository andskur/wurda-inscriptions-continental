#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Link continental early runic inscription tokens to Wurda lexicon entry IDs.

Automatic acceptance rule (basis: "sources_agree", status: "accepted"):
  - The inscription token must be clearly read (no uncertain `(x)`, unreadable
    `(1?)`, lacuna `[...]`, slash alternative `(i/n)`, ornament, or Latin
    uppercase letters).
  - The token equals an unstarred, unbracketed runic descendant form listed by
    Wiktionary under the entry for a language of this region:
    goh, osx, odt, ofs, gmw-pro, got.
  - Proto-Norse (`gmq-pro`) forms NEVER auto-accept for continental finds; they
    are emitted as `status: "proposed"` for maintainer review.
  - Both sources (`runesdb` and `wiktionary`) are cited on every accepted link.

All other candidates (`gmq-pro` matches, embedded forms, `wurda analyse`,
`wurda read`, and standalone continental words) are emitted as `status:
"proposed"` and summarised in `docs/review-<date>.md` (at most 60 entries).
`apply_review.py` then marks those that the maintainer accepted.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
from typing import Any

import normalise as norm
from apply_review import apply_review

ROOT = pathlib.Path(__file__).resolve().parent.parent

CONTINENTAL_LANGS = {"goh", "osx", "odt", "ofs", "gmw-pro", "got"}
LANG_NAMES = {
    "goh": "Old High German",
    "osx": "Old Saxon",
    "odt": "Old Dutch",
    "ofs": "Old Frisian",
    "gmw-pro": "Proto-West Germanic",
    "got": "Gothic",
    "gmq-pro": "Proto-Norse",
}
RUNIC_RE = re.compile(r"[\u16a0-\u16ff]")
STRICT_EF_MAP = {v: k for k, v in norm.ELDER_FUTHARK_MAP.items()}
STRICT_EF_RUNES = set(STRICT_EF_MAP.keys())

# Standalone priority words to place at the top of the maintainer review list.
PRIORITY_WORDS = ("leub", "leob", "leuba", "leubo", "runa", "alu", "wodan", "segun", "hari", "kunni", "hagal")


def run_wurda_json(wurda_bin: pathlib.Path, args: list[str]) -> dict[str, Any]:
    proc = subprocess.run([str(wurda_bin), "--json", *args], check=False, capture_output=True, text=True)
    if not proc.stdout.strip():
        raise RuntimeError(f"wurda failed ({proc.returncode}): {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def collect_wiktionary_forms(
    jsonl_path: pathlib.Path,
    lexicon_version: str,
    dump_date: str,
) -> tuple[
    dict[str, list[dict[str, Any]]],
    dict[str, list[dict[str, Any]]],
    dict[str, dict[str, Any]],
]:
    """Return (continental_index, proto_norse_index, entry_meta)."""
    continental_idx: dict[str, list[dict[str, Any]]] = {}
    gmq_idx: dict[str, list[dict[str, Any]]] = {}
    entry_meta: dict[str, dict[str, Any]] = {}

    def walk(nodes: list[dict[str, Any]], eid: str, lemma: str, src: dict[str, Any]) -> None:
        for node in nodes:
            lg = str(node.get("lang", "")).strip()
            term = str(node.get("term", "")).strip()
            roman = str(node.get("roman") or "").strip()
            if lg in CONTINENTAL_LANGS or lg == "gmq-pro":
                # Must be unstarred, unbracketed, non-affix runic form.
                if (
                    term
                    and RUNIC_RE.search(term)
                    and not term.startswith(("*", "-"))
                    and not term.endswith("-")
                    and not any(ch in term for ch in "[]()?")
                    and not roman.startswith("*")
                ):
                    match_form: str | None = None
                    if all(ch in STRICT_EF_RUNES for ch in term):
                        match_form = "".join(STRICT_EF_MAP[ch] for ch in term)
                    elif roman and all(ch.isalpha() or ch in "þïŋæœ" for ch in roman.lower()):
                        match_form = roman.lower()
                    if match_form:
                        page = src.get("page") or f"Reconstruction:Proto-Germanic/{lemma.lstrip('*')}"
                        url = src.get("url") or f"https://en.wiktionary.org/wiki/{page}"
                        item = {
                            "entry": eid,
                            "lemma": lemma,
                            "lang": lg,
                            "term": term,
                            "roman": roman or match_form,
                            "match_form": match_form,
                            "page": page,
                            "url": url,
                            "dump_date": src.get("dump_date") or dump_date,
                            "lexicon_pack": lexicon_version,
                        }
                        target = continental_idx if lg in CONTINENTAL_LANGS else gmq_idx
                        bucket = target.setdefault(match_form, [])
                        if not any(x["entry"] == eid and x["lang"] == lg and x["term"] == term for x in bucket):
                            bucket.append(item)
            children = node.get("children")
            if isinstance(children, list) and children:
                walk(children, eid, lemma, src)

    with jsonl_path.open("r", encoding="utf-8") as fh:
        header = json.loads(fh.readline())
        if header.get("record_type") != "meta":
            raise ValueError("expected meta header line in lexicon JSONL")
        for line in fh:
            if not line.strip():
                continue
            rec = json.loads(line)
            eid = rec["id"]
            lemma = rec["lemma"]
            glosses = [g.get("text", "") for s in rec.get("senses", []) for g in s.get("glosses", []) if g.get("text")]
            sources = rec.get("sources") or []
            src = sources[0] if sources else {}
            entry_meta[eid] = {
                "id": eid,
                "lemma": lemma,
                "pos": rec.get("pos", ""),
                "gloss": "; ".join(glosses[:2]) if glosses else "",
                "page": src.get("page") or f"Reconstruction:Proto-Germanic/{lemma.lstrip('*')}",
                "url": src.get("url") or f"https://en.wiktionary.org/wiki/Reconstruction:Proto-Germanic/{lemma.lstrip('*')}",
            }
            descs = rec.get("descendants") or []
            if descs:
                walk(descs, eid, lemma, src)

    return continental_idx, gmq_idx, entry_meta


def is_clearly_read_token(tok: dict[str, Any]) -> bool:
    raw = tok["raw"].strip(".,:")
    if not raw:
        return False
    if any(ch in raw for ch in "()[]?/"):
        return False
    if any(norm.is_latin_upper(ch) for ch in raw):
        return False
    return bool(tok.get("normalised"))


def link_note_for_proposal(
    tok_raw: str,
    clean_form: str,
    rec: dict[str, Any],
    eid: str,
    basis: str,
    entry_info: dict[str, Any],
    wik_item: dict[str, Any] | None,
) -> str:
    """Build one concise plain-English line on what speaks for and against, citing sources."""
    src_ref = f"RunesDB.de #{rec['source_id']}"
    wik_ref = f"Wiktionary `{entry_info['page']}`"
    if basis == "gmq_pro_match" and wik_item is not None:
        return (
            f"For: exact match to unstarred Proto-Norse form `{wik_item['term']}` ({wik_ref}). "
            f"Against: `gmq-pro` does not auto-accept for continental finds ({src_ref})."
        )
    if basis == "embedded_wiktionary" and wik_item is not None:
        lg_name = LANG_NAMES.get(wik_item["lang"], wik_item["lang"])
        return (
            f"For: `{wik_item['match_form']}` appears inside `{tok_raw}` and equals {lg_name} `{wik_item['term']}` ({wik_ref}). "
            f"Against: words are run together without a divider in {src_ref}, so not an exact standalone word match."
        )
    if clean_form == "segun" and eid == "gem-pro/sehwana-1":
        return (
            f"For: `wurda analyse` suggested a form of `*sehwaną`. "
            f"Against: RuneS translates `{tok_raw}` as 'blessing' ({src_ref}), not 'to see'; likely false analyser match."
        )
    if clean_form == "domo" and eid == "gem-pro/domaz-1":
        return (
            f"For: surface similarity to `-dōmaz` ('state, doom'). "
            f"Against: RuneS gives no translation ({src_ref}); unverified, possibly a personal name."
        )
    if clean_form.startswith("wodan"):
        return (
            f"For: RuneS translates the line as 'Wōdan' ({src_ref}); matches `{entry_info['lemma']}` ({wik_ref}). "
            f"Against: carving has trailing `(0-1?)` in {src_ref}, so not read strictly as a clean standalone token."
        )
    if clean_form.startswith("wig") and eid == "gem-pro/thunraz-1":
        return (
            f"For: Wiktionary lists {LANG_NAMES['goh']} `ᚹᛁᚷᛁᚦᛟᚾᚨᚱ` (`wigiþonar`) under `{entry_info['lemma']}` ({wik_ref}). "
            f"Against: reading `wig(1-2?)þ(0-1?)onar` has uncertain runes in {src_ref}."
        )
    if clean_form in {"leub", "leob", "leuba", "leubo"} and eid == "gem-pro/leubaz-1":
        return (
            f"For: RuneS connects `leub`/`leob` with 'dear/well' or a personal name ({src_ref}); matches stem of `{entry_info['lemma']}` ({wik_ref}). "
            f"Against: Wiktionary lists no unstarred continental runic form under `{entry_info['page']}`."
        )
    if clean_form == "runa" and eid == "gem-pro/runo-1":
        return (
            f"For: RuneS translates `{tok_raw}` as 'the runes' ({src_ref}); matches `{entry_info['lemma']}` ({wik_ref}). "
            f"Against: no unstarred continental runic descendant listed under `{entry_info['page']}`."
        )
    if clean_form == "hagal" and eid == "gem-pro/haglaz-1":
        return (
            f"For: matches stem of `{entry_info['lemma']}` ({wik_ref}). "
            f"Against: no unstarred continental runic form listed under `{entry_info['page']}`; check context in {src_ref}."
        )
    if clean_form == "hari" and eid == "gem-pro/harjaz-1":
        return (
            f"For: matches common Germanic name/word element `hari-` ({wik_ref}). "
            f"Against: no unstarred continental runic form listed under `{entry_info['page']}`; check context in {src_ref}."
        )
    if clean_form in {"urait", "wraet"} and eid == "gem-pro/writana-1":
        return (
            f"For: RuneS translates `urait` as 'wrote' ({src_ref}); closely related to `goh` `wrait`/`wraet` ({wik_ref}). "
            f"Against: spelling differs from listed `wrait`/`wraet` (no source lists `urait`)."
        )
    if basis == "analyser":
        return (
            f"For: generated as a candidate by `wurda analyse` (not proof). "
            f"Against: no unstarred continental runic Wiktionary match; check meaning against {src_ref}."
        )
    if basis == "reader":
        return (
            f"For: suggested by `wurda read` (not proof). "
            f"Against: no unstarred continental runic Wiktionary match; check meaning against {src_ref}."
        )
    return (
        f"For: candidate lexical match for `{tok_raw}`. "
        f"Against: no supporting continental runic source listed under `{entry_info['page']}` (no source)."
    )


def link_corpus(
    root: pathlib.Path,
    lexicon_jsonl: pathlib.Path,
    lexicon_wpk: pathlib.Path,
    wurda_bin: pathlib.Path,
    review_date: str,
) -> dict[str, Any]:
    source_cfg = json.loads((root / "config" / "source.json").read_text(encoding="utf-8"))
    lex_ver = source_cfg["lexicon_pack_version"]
    dump_date = source_cfg["wiktionary_dump_date"]
    db_name = "RunesDB.de find data"

    info_env = run_wurda_json(wurda_bin, ["info"])
    wurda_ver = str(info_env.get("wurda", "0.6.0"))

    cont_idx, gmq_idx, entry_meta = collect_wiktionary_forms(lexicon_jsonl, lex_ver, dump_date)

    # Sort continental forms longest-first for embedded run-together proposals.
    cont_forms_sorted = sorted(cont_idx.keys(), key=lambda s: (-len(s), s))

    analyse_cache: dict[str, list[dict[str, Any]]] = {}
    read_cache: dict[str, list[dict[str, Any]]] = {}

    def get_analyses(form: str) -> list[dict[str, Any]]:
        if form not in analyse_cache:
            env = run_wurda_json(wurda_bin, ["--pack", str(lexicon_wpk), "analyse", form])
            analyse_cache[form] = env["result"]["analyses"] if env.get("ok") else []
        return analyse_cache[form]

    def get_reads(form: str) -> list[dict[str, Any]]:
        if form not in read_cache:
            tenv = run_wurda_json(wurda_bin, ["translit", "--reverse", form])
            runes = tenv["result"]["output"] if tenv.get("ok") else None
            if not runes:
                read_cache[form] = []
            else:
                renv = run_wurda_json(wurda_bin, ["--pack", str(lexicon_wpk), "read", runes, "--max", "5"])
                cands: list[dict[str, Any]] = []
                if renv.get("ok"):
                    for w in renv["result"].get("words", []):
                        for c in w.get("candidates", []):
                            if c.get("entry_id"):
                                cands.append(c)
                read_cache[form] = cands
        return read_cache[form]

    def runesdb_src(rec: dict[str, Any]) -> dict[str, str]:
        return {
            "kind": "runesdb",
            "database": db_name,
            "runes_id": rec["source_id"],
            "signum": rec["signum"],
            "url": rec["source_url"],
        }

    def wik_src(item: dict[str, Any]) -> dict[str, str]:
        return {
            "kind": "wiktionary",
            "page": item["page"],
            "url": item["url"],
            "dump_date": item["dump_date"],
            "lexicon_pack": item["lexicon_pack"],
            "term": item["term"],
            "lang": item["lang"],
        }

    def tool_src(tool_name: str) -> dict[str, str]:
        return {"kind": "tool", "tool": tool_name, "version": wurda_ver}

    # Explicit curated lexical candidates for priority standalone review words (proposals only!).
    manual_priority_candidates: list[tuple[str, str, str]] = [
        ("leub", "gem-pro/leubaz-1", "standalone_word"),
        ("leob", "gem-pro/leubaz-1", "standalone_word"),
        ("leuba", "gem-pro/leubaz-1", "standalone_word"),
        ("leubo", "gem-pro/leubaz-1", "standalone_word"),
        ("runa", "gem-pro/runo-1", "standalone_word"),
        ("hagal", "gem-pro/haglaz-1", "standalone_word"),
        ("hari", "gem-pro/harjaz-1", "standalone_word"),
        ("urait", "gem-pro/writana-1", "standalone_word"),
        ("segun", "gem-pro/sehwana-1", "analyser"),
        ("domo", "gem-pro/domaz-1", "analyser"),
    ]

    files = sorted((root / "inscriptions").glob("*.json"))
    accepted_rows: list[dict[str, Any]] = []
    proposal_candidates: list[dict[str, Any]] = []
    attested_entries: set[str] = set()
    total_tokens = 0
    total_accepted_direct = 0
    total_accepted_compound = 0
    total_proposed = 0
    unlinked_by_reason: dict[str, int] = {}

    for path in files:
        rec = json.loads(path.read_text(encoding="utf-8"))
        for tok in rec["tokens"]:
            total_tokens += 1
            raw = tok["raw"]
            p_norm, special = norm.normalise_token(raw)
            tok["normalised"] = p_norm
            links: list[dict[str, Any]] = []
            seen_entries: set[str] = set()

            clearly_read = is_clearly_read_token(tok) and p_norm is not None

            if clearly_read:
                # 1. Auto-accept EXACT equality to unstarred runic descendant in continental languages.
                for item in cont_idx.get(p_norm, []):
                    eid = item["entry"]
                    if eid in seen_entries:
                        continue
                    seen_entries.add(eid)
                    links.append(
                        {
                            "entry": eid,
                            "kind": "direct",
                            "basis": "sources_agree",
                            "status": "accepted",
                            "matched_form": p_norm,
                            "sources": [runesdb_src(rec), wik_src(item)],
                        }
                    )
                    total_accepted_direct += 1
                    attested_entries.add(eid)
                    accepted_rows.append(
                        {
                            "id": rec["id"],
                            "signum": rec["signum"],
                            "runes_id": rec["source_id"],
                            "url": rec["source_url"],
                            "raw": raw,
                            "matched_form": p_norm,
                            "entry": eid,
                            "lemma": entry_meta[eid]["lemma"],
                            "lang": item["lang"],
                            "term": item["term"],
                            "wik_page": item["page"],
                            "wik_url": item["url"],
                            "dump_date": item["dump_date"],
                        }
                    )

                # 2. Propose Proto-Norse (`gmq-pro`) Wiktionary matches (NEVER auto-accepted).
                for item in gmq_idx.get(p_norm, []):
                    eid = item["entry"]
                    if eid in seen_entries:
                        continue
                    seen_entries.add(eid)
                    why = f"matches Proto-Norse (gmq-pro) form {item['term']} in Wiktionary; gmq-pro does not auto-accept for continental finds"
                    links.append(
                        {
                            "entry": eid,
                            "kind": "direct",
                            "basis": "compound_guess",
                            "status": "proposed",
                            "matched_form": p_norm,
                            "why": why,
                            "sources": [runesdb_src(rec), wik_src(item)],
                        }
                    )
                    total_proposed += 1
                    proposal_candidates.append(
                        {
                            "priority": 0 if any(p_norm.startswith(pw) for pw in PRIORITY_WORDS) else 1,
                            "rec": rec,
                            "raw": raw,
                            "clean_form": p_norm,
                            "entry": eid,
                            "kind": "direct",
                            "basis": "gmq_pro_match",
                            "wik_item": item,
                        }
                    )

                # 3. Propose embedded continental Wiktionary forms inside run-together words.
                if not any(l["status"] == "accepted" for l in links) and len(p_norm) >= 6:
                    for form in cont_forms_sorted:
                        if len(form) >= 4 and form != p_norm and form in p_norm:
                            for item in cont_idx[form]:
                                eid = item["entry"]
                                if eid in seen_entries:
                                    continue
                                seen_entries.add(eid)
                                why = f"embedded form '{form}' matches {item['lang']} {item['term']} in Wiktionary"
                                links.append(
                                    {
                                        "entry": eid,
                                        "kind": "compound",
                                        "basis": "compound_guess",
                                        "status": "proposed",
                                        "matched_form": p_norm,
                                        "why": why,
                                        "sources": [runesdb_src(rec), wik_src(item)],
                                    }
                                )
                                total_proposed += 1
                                proposal_candidates.append(
                                    {
                                        "priority": 2,
                                        "rec": rec,
                                        "raw": raw,
                                        "clean_form": p_norm,
                                        "entry": eid,
                                        "kind": "compound",
                                        "basis": "embedded_wiktionary",
                                        "wik_item": item,
                                    }
                                )

                # 4. Manual priority standalone candidates for review (if present in lexicon).
                for target_word, target_eid, target_basis in manual_priority_candidates:
                    if p_norm == target_word and target_eid in entry_meta and target_eid not in seen_entries:
                        seen_entries.add(target_eid)
                        why = f"priority review candidate for standalone continental word '{target_word}'"
                        links.append(
                            {
                                "entry": target_eid,
                                "kind": "direct",
                                "basis": "analyser" if target_basis == "analyser" else "compound_guess",
                                "status": "proposed",
                                "matched_form": p_norm,
                                "why": why,
                                "sources": [runesdb_src(rec)] + ([tool_src("wurda analyse")] if target_basis == "analyser" else []),
                            }
                        )
                        total_proposed += 1
                        proposal_candidates.append(
                            {
                                "priority": 0,
                                "rec": rec,
                                "raw": raw,
                                "clean_form": p_norm,
                                "entry": target_eid,
                                "kind": "direct",
                                "basis": target_basis,
                                "wik_item": None,
                            }
                        )

                # 5. Collect `wurda analyse` and `wurda read` proposals (only if unaccepted, clean EF).
                if special is None and not any(l["status"] == "accepted" for l in links) and len(p_norm) >= 3:
                    for ah in get_analyses(p_norm)[:2]:
                        eid = ah.get("entry_id")
                        if not eid or eid not in entry_meta or eid in seen_entries:
                            continue
                        lemma_str = entry_meta[eid]["lemma"]
                        if lemma_str.startswith("-") or lemma_str.endswith("-"):
                            continue
                        seen_entries.add(eid)
                        why = f"wurda analyse ({ah.get('source')}, {ah.get('slot')})"
                        links.append(
                            {
                                "entry": eid,
                                "kind": "direct",
                                "basis": "analyser",
                                "status": "proposed",
                                "matched_form": p_norm,
                                "why": why,
                                "sources": [runesdb_src(rec), tool_src("wurda analyse")],
                            }
                        )
                        total_proposed += 1
                        proposal_candidates.append(
                            {
                                "priority": 3,
                                "rec": rec,
                                "raw": raw,
                                "clean_form": p_norm,
                                "entry": eid,
                                "kind": "direct",
                                "basis": "analyser",
                                "wik_item": None,
                            }
                        )
                    for rc in get_reads(p_norm)[:1]:
                        eid = rc.get("entry_id")
                        if not eid or eid not in entry_meta or eid in seen_entries:
                            continue
                        lemma_str = entry_meta[eid]["lemma"]
                        if lemma_str.startswith("-") or lemma_str.endswith("-"):
                            continue
                        if rc.get("source") not in ("rune_key_lemma", "rune_key_form", "known"):
                            continue
                        seen_entries.add(eid)
                        why = f"wurda read ({rc.get('source')}, candidate {rc.get('text')})"
                        links.append(
                            {
                                "entry": eid,
                                "kind": "direct",
                                "basis": "reader",
                                "status": "proposed",
                                "matched_form": p_norm,
                                "why": why,
                                "sources": [runesdb_src(rec), tool_src("wurda read")],
                            }
                        )
                        total_proposed += 1
                        proposal_candidates.append(
                            {
                                "priority": 4,
                                "rec": rec,
                                "raw": raw,
                                "clean_form": p_norm,
                                "entry": eid,
                                "kind": "direct",
                                "basis": "reader",
                                "wik_item": None,
                            }
                        )
            else:
                # Special review-only candidates for famous uncertain words (`wodan(0-1?)`, `wig(1-2?)þ(0-1?)onar`).
                raw_low = raw.lower()
                if raw_low.startswith("wodan") and "gem-pro/wodanaz-1" in entry_meta:
                    eid = "gem-pro/wodanaz-1"
                    why = "uncertain trailing mark prevents auto-accept; compare Wōdan in RuneS translation"
                    links.append(
                        {
                            "entry": eid,
                            "kind": "direct",
                            "basis": "compound_guess",
                            "status": "proposed",
                            "matched_form": raw,
                            "why": why,
                            "sources": [runesdb_src(rec)],
                        }
                    )
                    total_proposed += 1
                    proposal_candidates.append(
                        {
                            "priority": 0,
                            "rec": rec,
                            "raw": raw,
                            "clean_form": "wodan",
                            "entry": eid,
                            "kind": "direct",
                            "basis": "uncertain_priority",
                            "wik_item": None,
                        }
                    )
                if raw_low.startswith("wig") and "onar" in raw_low and "gem-pro/thunraz-1" in entry_meta:
                    eid = "gem-pro/thunraz-1"
                    why = "uncertain marks prevent auto-accept; compare goh wigiþonar in Wiktionary"
                    links.append(
                        {
                            "entry": eid,
                            "kind": "compound",
                            "basis": "compound_guess",
                            "status": "proposed",
                            "matched_form": raw,
                            "why": why,
                            "sources": [runesdb_src(rec)],
                        }
                    )
                    total_proposed += 1
                    proposal_candidates.append(
                        {
                            "priority": 1,
                            "rec": rec,
                            "raw": raw,
                            "clean_form": "wigþonar",
                            "entry": eid,
                            "kind": "compound",
                            "basis": "uncertain_priority",
                            "wik_item": None,
                        }
                    )

            tok["links"] = links
            if links:
                tok["unlinked_reason"] = None
            else:
                reason = special or "no_entry"
                tok["unlinked_reason"] = reason
                unlinked_by_reason[reason] = unlinked_by_reason.get(reason, 0) + 1

        path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Deduplicate and sort review list, cap at 60.
    def priority_order(item: dict[str, Any]) -> tuple[int, int, str, str]:
        cf = item["clean_form"]
        pw_rank = len(PRIORITY_WORDS)
        for idx, pw in enumerate(PRIORITY_WORDS):
            if cf.startswith(pw):
                pw_rank = idx
                break
        return (item["priority"], pw_rank, item["rec"]["signum"], item["entry"])

    proposal_candidates.sort(key=priority_order)
    review_items = proposal_candidates[:60]

    # Write docs/review-<date>.md
    review_path = root / "docs" / f"review-{review_date}.md"
    review_lines = [
        f"# Proposed Continental Inscription Links for Maintainer Review ({review_date})",
        "",
        f"Based on RunesDB.de find data, Göttingen Academy of Sciences and Humanities in Lower Saxony (RuneS), CC BY-SA 4.0, <{source_cfg['official_url']}>.",
        "",
        "This is the list as it was put to the maintainer. The decision is in",
        "`config/reviewed-links.json` and at the end of `reports/links.md`. A proposal that",
        "is not accepted there stays `status: \"proposed\"` and is never released.",
        "",
        f"Total proposed links in corpus: **{total_proposed}**",
        f"Selected for this review file: **{len(review_items)}** (capped at 60, prioritising standalone words).",
        "",
        "Note on `kunni…`: no standalone continental token matching `kunni*` appears clearly read in the 151 RuneS records of the first import.",
        "",
        "| Find | Reading / token | Entry | Meaning | For and against |",
        "| --- | --- | --- | --- | --- |",
    ]
    for it in review_items:
        rec = it["rec"]
        info = entry_meta[it["entry"]]
        meaning = info["gloss"] or "(no gloss in lexicon)"
        note = link_note_for_proposal(
            it["raw"], it["clean_form"], rec, it["entry"], it["basis"], info, it["wik_item"]
        )
        find_cell = f"[{rec['signum']}]({rec['source_url']}) (`{rec['id']}`)"
        review_lines.append(
            f"| {find_cell} | `{it['raw']}` | `{it['entry']}` (*{info['lemma']}*) | {meaning} | {note} |"
        )
    review_lines.append("")
    review_path.write_text("\n".join(review_lines), encoding="utf-8")

    # Write reports/links.md
    report_path = root / "reports" / "links.md"
    total_unlinked = sum(unlinked_by_reason.values())
    report_lines = [
        "# Continental Inscription Linking Report",
        "",
        f"Source: RunesDB.de find data (RuneS), CC BY-SA 4.0, <{source_cfg['official_url']}>.",
        f"Cross-link source: English Wiktionary via Wiktextract (`{lex_ver}`, dump `{dump_date}`, CC BY-SA 4.0).",
        "",
        "## Counts",
        "",
        f"- Inscriptions: {len(files)}",
        f"- Tokens: {total_tokens}",
        f"- Accepted `sources_agree` links: **{total_accepted_direct + total_accepted_compound}**",
        f"  - `direct`: {total_accepted_direct}",
        f"  - `compound`: {total_accepted_compound}",
        f"- Distinct attested entries: **{len(attested_entries)}**",
        f"- Proposed links (excluded from packs): **{total_proposed}**",
        f"- Selected in `{review_path.relative_to(root)}`: **{len(review_items)}**",
        f"- Unlinked tokens: {total_unlinked}",
    ]
    for reason in sorted(unlinked_by_reason):
        report_lines.append(f"  - `{reason}`: {unlinked_by_reason[reason]}")

    report_lines.extend(
        [
            "",
            "## Accepted links (both sources cited)",
            "",
            "| Find | Token | Entry | Lang | Wiktionary form | RuneS source | Wiktionary source |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in accepted_rows:
        report_lines.append(
            f"| {row['signum']} (`{row['id']}`) | `{row['raw']}` | `{row['entry']}` (*{row['lemma']}*) | `{row['lang']}` | `{row['term']}` | "
            f"[RuneS #{row['runes_id']}]({row['url']}) | "
            f"[{row['wik_page']}]({row['wik_url']}) (dump `{row['dump_date']}`) |"
        )
    report_lines.append("")
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    return {
        "inscriptions": len(files),
        "tokens": total_tokens,
        "accepted_direct": total_accepted_direct,
        "accepted_compound": total_accepted_compound,
        "attested_entries": len(attested_entries),
        "proposed": total_proposed,
        "review_items": len(review_items),
        "accepted": accepted_rows,
        "unlinked_total": total_unlinked,
        "unlinked_by_reason": unlinked_by_reason,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=pathlib.Path, default=ROOT)
    parser.add_argument("--lexicon-jsonl", type=pathlib.Path, required=True)
    parser.add_argument("--lexicon-wpk", type=pathlib.Path, required=True)
    parser.add_argument("--wurda-bin", type=pathlib.Path, required=True)
    parser.add_argument("--review-date", default="2026-12-24")
    args = parser.parse_args(argv)
    summary = link_corpus(
        root=args.root,
        lexicon_jsonl=args.lexicon_jsonl,
        lexicon_wpk=args.lexicon_wpk,
        wurda_bin=args.wurda_bin,
        review_date=args.review_date,
    )
    summary["review"] = apply_review(args.root)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
