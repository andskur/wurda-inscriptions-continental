# Continental Inscriptions Import Report

Source: RunesDB.de find data (RuneS), Göttingen Academy of Sciences and Humanities in Lower Saxony (RuneS Zenodo 17531311 (2025-11-05))
- URL: <https://zenodo.org/records/17531311>
- Archive: `merged_lido.xml`
- MD5: `32c60c3e7be733a72021af312a07e8c7`
- SHA-256: `cc4844386136b8825594e56ace5e0787c21e7a705ccb83bf0687d78d966b8815`
- Licence: `CC-BY-SA-4.0`

## Counts

- Total imported finds: **155**
- Total lines: 262 (195 rendered to runes; 67 without runes)
- Total tokens: 302

### By scholarly number family

| Family | Count |
| --- | ---: |
| `SG` | 110 |
| `IK` | 13 |
| `EROFris` | 10 |
| `PreOFris` | 7 |
| `KJ` | 6 |
| `R` | 3 |
| `Bosman` | 1 |
| `D` | 1 |
| `Krause` | 1 |
| `NOR` | 1 |
| `OE` | 1 |
| `PreOE` | 1 |

## Certainty and unread finds

- Finds with 0 certain runes (all 155): **20** (SG only: **15**)
- Finds with 1 or 2 certain runes (all 155): **21** (SG only: **15**)

### Finds with 0 certain runes

Düwel/Gebühr1981;168 (`duwel-gebuhr1981-168`), EROFris-NL-8 (`erofris-nl-8`), IK 182,3 (`ik-182-3`), IK 239 (`ik-239`), NOR1994;16 (`nor1994-16`), SG-10 (`sg-10-b`), SG-116 (`sg-116`), SG-118 (`sg-118-b`), SG-120 (`sg-120`), SG-133 (`sg-133`), SG-15 (`sg-15`), SG-37 (`sg-37`), SG-42 (`sg-42`), SG-51 (`sg-51`), SG-60 (`sg-60`), SG-66 (`sg-66`), SG-82 (`sg-82-b`), SG-83 (`sg-83`), SG-84 (`sg-84`), SG-96 (`sg-96`)

### Finds with 1 or 2 certain runes

IK 153,2 (`ik-153-2`, 2), IK 217 (`ik-217`, 1), IK 619,1 (`ik-619-1`, 2), PreOFris-B-1 (`preofris-b-1`, 2), PreOFris/EROFris-NL-19 (`preofris-erofris-nl-19`, 2), PreOFris-NL-18 (`preofris-nl-18`, 1), SG-103 (`sg-103`, 2), SG-106 (`sg-106`, 1), SG-115 (`sg-115`, 1), SG-118 (`sg-118-a`, 1), SG-119 (`sg-119-a`, 1), SG-119 (`sg-119-b`, 1), SG-17 (`sg-17`, 1), SG-23 (`sg-23-b`, 2), SG-43 (`sg-43`, 2), SG-47 (`sg-47`, 2), SG-53 (`sg-53`, 2), SG-56 (`sg-56`, 2), SG-72 (`sg-72`, 2), SG-8 (`sg-8`, 1), SG-99 (`sg-99`, 2)

## Shared scholarly numbers

| Signum | Assigned IDs |
| --- | --- |
| `SG-10` | sg-10-a (#399), sg-10-b (#400) |
| `SG-118` | sg-118-a (#165), sg-118-b (#166) |
| `SG-119` | sg-119-a (#167), sg-119-b (#168) |
| `SG-125` | sg-125-a (#148), sg-125-b (#149) |
| `SG-13` | sg-13-a (#172), sg-13-b (#173) |
| `SG-134` | sg-134-a (#205), sg-134-b (#206), sg-134-c (#207) |
| `SG-23` | sg-23-a (#157), sg-23-b (#158) |
| `SG-82` | sg-82-a (#198), sg-82-b (#256) |

## Missing SG numbers in SG-1..SG-136 (35)

RuneS does not list these numbers; they are not filled from books:

SG-3, SG-5, SG-14, SG-22, SG-29, SG-30, SG-31, SG-32, SG-33, SG-39, SG-40, SG-45, SG-46, SG-49, SG-59, SG-61, SG-65, SG-67, SG-73, SG-76, SG-78, SG-79, SG-81, SG-91, SG-92, SG-93, SG-100, SG-101, SG-102, SG-110, SG-114, SG-117, SG-123, SG-131, SG-132

## Provenance and translation anomalies preserved verbatim

- Unknown / art-market provenance cleared to `unknown_provenance: true`: PreOE/PreOFris-GB-71 (`preoe-preofris-gb-71`, RuneS #665), SG-121 (`sg-121`, RuneS #452), SG-122 (`sg-122`, RuneS #440)
- English translation fields containing German text: EROFris-NL-7 (`erofris-nl-7`): 'Ich, Umae...'
- Non-ASCII characters preserved in transcriptions: `ˈ` (U+02C8): 55, `þ` (U+00FE): 35, `æ` (U+00E6): 10, `‖` (U+2016): 7, `ï` (U+00EF): 7, `ŋ` (U+014B): 5, `ᴊ` (U+1D0A): 3, `ᴀ` (U+1D00): 2, `œ` (U+0153): 1

## Unclear or special notation kept verbatim

- `(a)` uncertain rune; kept as damage span `uncertain` and wrapped in `(...)` in rendered runes.
- `(1?)`, `(1-2?)`, `(0-1?)`, `(N 4?)`, `(rN)` unreadable rune counts; kept as damage span `unreadable` and shown as `…` in rendered runes.
- `[...]`, `[0-?]`, `[1-?]`, `[?]`, `[.]`, `[..]` lacunae; kept as damage span `lacuna` and shown as `…` in rendered runes.
- `(1Z)`, `(3O)`, `(3Z)` non-runic marks or ornaments; kept verbatim in `text` and omitted from rendered runes.
- `(i/n)`, `(r/u)`, `(u/V)`, `(a/æ)` ambiguous alternatives; kept verbatim.
- `(ue2?)`, `(h 1? ali)`, `(2? nhsig)` mixed uncertain/unreadable groups; kept verbatim.
- Frisian/Anglo-Frisian transliteration signs (`æ`, `œ`, `ᴀ`, `ᴊ`, `c`) kept verbatim. Finds with a Frisian number are rendered in the futhorc as `config/futhorc.json` says.

## Cross-check with `tools/south.tsv`

Zero differences across the 151 records of the first import (ID, signum, title, material, dates, and transcription match).
