# Attribution

This repository contains the Wurda Continental Inscriptions Corpus. It is **not**
RunesDB.de. It is a derived corpus based on RunesDB.de find data from the
Göttingen Academy of Sciences and Humanities in Lower Saxony.

## Primary source: RunesDB.de find data (RuneS)

- Name: RunesDB.de find data
- Publisher: Göttingen Academy of Sciences and Humanities in Lower Saxony,
  project "Runic writing in the Germanic languages" (RuneS)
- Zenodo record: https://zenodo.org/records/17531311
- Published: `2025-11-05`
- File: `merged_lido.xml` (`107,791,347` bytes)
- MD5: `32c60c3e7be733a72021af312a07e8c7`
- SHA-256: recorded in `config/source.json`
- Download date: `2026-12-24`
- Licence: Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0),
  https://creativecommons.org/licenses/by-sa/4.0/
- Find page link pattern: `https://www.runesdb.de/en/find/<number>`

Every record keeps the upstream RuneS numeric ID, scholarly numbers, reading,
translations, and notes as given in `merged_lido.xml`, and links back to its
RunesDB.de find page. No data is copied from the RuneS website, from the
separate "inscription data" file, or from printed books.

## Cross-linking source: English Wiktionary via Wiktextract

Auto-accepted links (`basis: "sources_agree"`) compare clearly read words of
an inscription against unstarred runic descendant forms listed under the entry
in the released Wurda Proto-Germanic lexicon pack (`2026.10.01-3`), for the
languages of this region (`goh`, `osx`, `odt`, `ofs`, `gmw-pro`, `got`). Proto-Norse
(`gmq-pro`) forms are never auto-accepted for continental finds and appear only
as review proposals.

- Source dump date: `2026-10-01`
- Wurda lexicon release: `2026.10.01-3`
  (https://github.com/andskur/wurda-lexicon-data/releases/tag/2026.10.01-3)
- Licence of Wiktionary and `wurda-lexicon-data`: CC BY-SA 4.0

Every accepted link cites both the RunesDB.de record and the Wiktionary page
(with dump date and lexicon release).

The Old English finds in `old-english/` are compared with the "Runic spelling
of" pages of English Wiktionary (dump `2026-10-01`, CC BY-SA 4.0). The pages are
listed in `old-english/config/wiktionary-rune-spellings.tsv`, each with the
entry of the Wurda Old English lexicon that it belongs to.

## Separation from Rundata

Scandinavian inscriptions live in `wurdanet/wurda-inscriptions` under ODbL 1.0
and DbCL 1.0. Nothing is copied between that repository and this one.

## Code licence

Scripts under `scripts/` are licensed under the Mozilla Public License 2.0
(`LICENSE-MPL-2.0`).
