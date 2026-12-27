#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Validate wurda-inscriptions-continental records, reviewer registry, and source metadata."""

from __future__ import annotations

import json
import pathlib
import sys
from typing import Any

import yaml
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_validator(schema_path: pathlib.Path) -> Draft202012Validator:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def check_schema(
    path: pathlib.Path,
    validator: Draft202012Validator,
    data: Any,
    errors: list[str],
) -> None:
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.path)):
        loc = ".".join(str(p) for p in err.path) or "<root>"
        errors.append(f"{path}: {loc}: {err.message}")


def validate_repo(root: pathlib.Path = ROOT, schemas: pathlib.Path | None = None) -> list[str]:
    """Validate one corpus; `schemas` is the schema folder when the corpus has none of its own."""
    errors: list[str] = []

    reviewers_schema = load_validator((schemas or root / "schemas") / "reviewers.schema.json")
    inscription_schema = load_validator((schemas or root / "schemas") / "inscription.schema.json")

    reviewers_path = root / "reviewers.yaml"
    reviewers_data = yaml.safe_load(reviewers_path.read_text(encoding="utf-8"))
    check_schema(reviewers_path, reviewers_schema, reviewers_data, errors)
    known_reviewers: set[str] = set()
    if isinstance(reviewers_data, dict) and isinstance(reviewers_data.get("reviewers"), dict):
        known_reviewers = set(reviewers_data["reviewers"].keys())

    source_path = root / "config" / "source.json"
    source_meta = json.loads(source_path.read_text(encoding="utf-8"))
    expected_sha = source_meta.get("sha256")
    if not isinstance(expected_sha, str) or len(expected_sha) != 64:
        errors.append(f"{source_path}: sha256 must be a 64-character lowercase hex string")

    inscriptions_dir = root / "inscriptions"
    files = sorted(inscriptions_dir.glob("*.json")) if inscriptions_dir.is_dir() else []
    if not files:
        errors.append(f"{inscriptions_dir}: no inscription JSON files found")
        return errors

    seen_ids: dict[str, pathlib.Path] = {}
    seen_source_ids: dict[str, pathlib.Path] = {}

    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{path}: invalid JSON: {exc}")
            continue

        file_errors: list[str] = []
        check_schema(path, inscription_schema, data, file_errors)
        if file_errors:
            errors.extend(file_errors)
            continue

        rec_id = data["id"]
        if path.stem != rec_id:
            errors.append(f"{path}: filename stem '{path.stem}' does not match id '{rec_id}'")
        if rec_id in seen_ids:
            errors.append(f"{path}: duplicate id '{rec_id}' (also in {seen_ids[rec_id]})")
        seen_ids[rec_id] = path

        for field, key in (("corpus", "corpus_id"), ("corpus_label", "corpus_label")):
            if data[field] != source_meta.get(key):
                errors.append(f"{path}: {field} '{data[field]}' != config/source.json '{source_meta.get(key)}'")

        src_id = data["source_id"]
        if src_id in seen_source_ids:
            errors.append(f"{path}: duplicate source_id '{src_id}' (also in {seen_source_ids[src_id]})")
        seen_source_ids[src_id] = path

        expected_url = f"https://www.runesdb.de/en/find/{src_id}"
        if data["source_url"] != expected_url:
            errors.append(f"{path}: source_url '{data['source_url']}' != '{expected_url}'")

        if isinstance(expected_sha, str) and data["source"]["sha256"] != expected_sha:
            errors.append(
                f"{path}: source.sha256 '{data['source']['sha256']}' != config/source.json '{expected_sha}'"
            )

        # Unknown provenance must never retain bogus coordinates or place names.
        fp = data["object"]["find_place"]
        if fp["unknown_provenance"]:
            if fp["coordinates"] is not None or fp["place"] is not None:
                errors.append(f"{path}: unknown_provenance record must have null place and coordinates")

        # Validate line damage spans and ensure uncertain runes are not stripped of parentheses.
        for sec in data["inscription"]["sections"]:
            for ln in sec["lines"]:
                ln_bytes = ln["text"].encode("utf-8")
                for d_idx, ds in enumerate(ln["damage"] or []):
                    if ds["start"] > ds["end"] or ds["end"] > len(ln_bytes):
                        errors.append(
                            f"{path}: section {sec['label']} line {ln['index']} damage[{d_idx}]: invalid span"
                        )
                    else:
                        try:
                            ln_bytes[ds["start"] : ds["end"]].decode("utf-8")
                        except UnicodeDecodeError as exc:
                            errors.append(
                                f"{path}: section {sec['label']} line {ln['index']} damage[{d_idx}]: splits UTF-8: {exc}"
                            )
                if ln["runes"] is not None and ln["runes_basis"] != "rendering_of_reading":
                    errors.append(
                        f"{path}: section {sec['label']} line {ln['index']}: runes must have runes_basis='rendering_of_reading'"
                    )
                if ln["runes"] is None and not ln["runes_reason"]:
                    errors.append(
                        f"{path}: section {sec['label']} line {ln['index']}: null runes must include runes_reason"
                    )
                # Ensure no uncertain rune group in text became bare runes in line["runes"].
                if ln["runes"] is not None:
                    uncertain_count = sum(1 for ds in (ln["damage"] or []) if ds["kind"] == "uncertain")
                    if uncertain_count > 0 and "(" not in ln["runes"]:
                        errors.append(
                            f"{path}: section {sec['label']} line {ln['index']}: uncertain runes missing parentheses in rendered runes"
                        )

        translit_bytes = data["inscription"]["transliteration"].encode("utf-8")
        section_labels = {s["label"] for s in data["inscription"]["sections"]}

        for tok in data["tokens"]:
            span = tok["span"]
            start, end = span["start"], span["end"]
            if start > end or end > len(translit_bytes):
                errors.append(
                    f"{path}: token[{tok['index']}]: invalid byte span {start}..{end} (len {len(translit_bytes)})"
                )
            else:
                try:
                    sliced = translit_bytes[start:end].decode("utf-8")
                except UnicodeDecodeError as exc:
                    errors.append(
                        f"{path}: token[{tok['index']}]: byte span {start}..{end} splits UTF-8: {exc}"
                    )
                else:
                    if sliced != tok["raw"]:
                        errors.append(
                            f"{path}: token[{tok['index']}]: span slice {sliced!r} != raw {tok['raw']!r}"
                        )

            if tok["section"] not in section_labels:
                errors.append(
                    f"{path}: token[{tok['index']}]: unknown section '{tok['section']}'"
                )

            for link_idx, link in enumerate(tok["links"]):
                if link["status"] == "accepted" and link["basis"] == "sources_agree":
                    src_kinds = {s["kind"] for s in link["sources"]}
                    if not {"runesdb", "wiktionary"}.issubset(src_kinds):
                        errors.append(
                            f"{path}: token[{tok['index']}].links[{link_idx}]: sources_agree must cite both runesdb and wiktionary"
                        )
                    for s in link["sources"]:
                        if s["kind"] == "wiktionary" and s.get("lang") == "gmq-pro":
                            errors.append(
                                f"{path}: token[{tok['index']}].links[{link_idx}]: gmq-pro cannot be auto-accepted for continental finds"
                            )
                if link["basis"] == "reviewed":
                    reviewer = link["by"]
                    if reviewer not in known_reviewers:
                        errors.append(
                            f"{path}: token[{tok['index']}].links[{link_idx}]: unknown reviewer '{reviewer}'"
                        )

    return errors


def main() -> int:
    corpora = [ROOT, ROOT / "old-english"]
    errors = [err for corpus in corpora for err in validate_repo(corpus, ROOT / "schemas")]
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    counts = [len(list((corpus / "inscriptions").glob("*.json"))) for corpus in corpora]
    print(
        f"Validated reviewers.yaml, config/source.json, and {counts[0]} inscription file(s), "
        f"and the same for {counts[1]} Old English find(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
