#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Mark the links that the maintainer accepted in config/reviewed-links.json.

`link_inscriptions.py` writes every link from scratch and runs this step at its
end, so a new linking run keeps the maintainer's decisions. Running it twice
changes nothing. Links that are not listed keep their status.
"""

from __future__ import annotations

import json
import pathlib
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADING = "## Maintainer decision"


def apply_review(root: pathlib.Path = ROOT) -> dict[str, int]:
    review = json.loads((root / "config" / "reviewed-links.json").read_text(encoding="utf-8"))
    by, date = review["reviewer"], review["date"]
    wanted = {(r["find"], r["entry"]): r["why"] for r in review["accepted"]}
    if len(wanted) != len(review["accepted"]):
        raise ValueError("config/reviewed-links.json lists a link twice")

    rows: list[str] = []
    found: set[tuple[str, str]] = set()
    still_proposed: list[str] = []
    entries: set[str] = set()
    for path in sorted((root / "inscriptions").glob("*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        changed = False
        for tok in rec["tokens"]:
            for link in tok["links"]:
                key = (rec["id"], link["entry"])
                if key in wanted:
                    if link["basis"] == "sources_agree":
                        raise ValueError(f"{key} is already accepted by the automatic rule")
                    if key in found:
                        raise ValueError(f"{key} matches more than one token")
                    found.add(key)
                    link.update(basis="reviewed", status="accepted", why=wanted[key], by=by, date=date)
                    changed = True
                    rows.append(
                        f"| {rec['signum']} (`{rec['id']}`) | `{tok['raw']}` | `{link['entry']}` | {link['kind']} | {wanted[key]} |"
                    )
                elif link["status"] == "proposed":
                    still_proposed.append(f"- {rec['signum']} (`{rec['id']}`): `{tok['raw']}` to `{link['entry']}`")
                if link["status"] == "accepted":
                    entries.add(link["entry"])
        if changed:
            path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if missing := set(wanted) - found:
        raise ValueError(f"reviewed links without a proposal in the corpus: {sorted(missing)}")

    report = root / "reports" / "links.md"
    text = report.read_text(encoding="utf-8").split(f"\n{HEADING}")[0].rstrip("\n")
    report.write_text(
        "\n".join(
            [
                text,
                "",
                f"{HEADING} ({date})",
                "",
                f"The counts above are those of the automatic run. The maintainer then accepted **{len(rows)}** proposals",
                f"(`basis: \"reviewed\"`, `config/reviewed-links.json`). **{len(still_proposed)}** stay proposed and out of the packs.",
                f"Distinct attested entries after the review: **{len(entries)}**.",
                "",
                "| Find | Token | Entry | Kind | Reason |",
                "| --- | --- | --- | --- | --- |",
                *rows,
                "",
                "Still proposed:",
                "",
                *still_proposed,
                "",
            ]
        ),
        encoding="utf-8",
    )
    return {"accepted_by_review": len(rows), "still_proposed": len(still_proposed), "attested_entries": len(entries)}


if __name__ == "__main__":
    print(json.dumps(apply_review(), indent=2))
