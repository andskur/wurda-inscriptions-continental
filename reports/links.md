# Continental Inscription Linking Report

Source: RunesDB.de find data (RuneS), CC BY-SA 4.0, <https://zenodo.org/records/17531311>.
Cross-link source: English Wiktionary via Wiktextract (`2026.10.01-3`, dump `2026-10-01`, CC BY-SA 4.0).

## Counts

- Inscriptions: 155
- Tokens: 302
- Accepted `sources_agree` links: **4**
  - `direct`: 4
  - `compound`: 0
- Distinct attested entries: **3**
- Proposed links (excluded from packs): **24**
- Selected in `docs/review-2026-12-24.md`: **24**
- Unlinked tokens: 277
  - `lacuna`: 29
  - `latin_script`: 4
  - `no_entry`: 79
  - `non_elder_futhark`: 5
  - `non_lexical`: 12
  - `uncertain_reading`: 148

## Accepted links (both sources cited)

| Find | Token | Entry | Lang | Wiktionary form | RuneS source | Wiktionary source |
| --- | --- | --- | --- | --- | --- | --- |
| Bosman/Looijenga1996;9 (`bosman-looijenga1996-9`) | `ann` | `gem-pro/ann-1` (*ann*) | `odt` | `ᚨᚾᚾ` | [RuneS #378](https://www.runesdb.de/en/find/378) | [Reconstruction:Proto-Germanic/ann](https://en.wiktionary.org/wiki/Reconstruction:Proto-Germanic/ann) (dump `2026-10-01`) |
| Bosman/Looijenga1996;9 (`bosman-looijenga1996-9`) | `ann` | `gem-pro/unnana-1` (*unnaną*) | `odt` | `ᚨᚾᚾ` | [RuneS #378](https://www.runesdb.de/en/find/378) | [Reconstruction:Proto-Germanic/unnaną](https://en.wiktionary.org/wiki/Reconstruction:Proto-Germanic/unnan%C4%85) (dump `2026-10-01`) |
| EROFris-NL-4 (`erofris-nl-4`) | `kobu` | `gem-pro/kambaz-1` (*kambaz*) | `ofs` | `ᚳᚩᛒᚢ` | [RuneS #704](https://www.runesdb.de/en/find/704) | [Reconstruction:Proto-Germanic/kambaz](https://en.wiktionary.org/wiki/Reconstruction:Proto-Germanic/kambaz) (dump `2026-10-01`) |
| SG-36 (`sg-36`) | `kaba` | `gem-pro/kambaz-1` (*kambaz*) | `gmw-pro` | `ᚲᚨᛒᚨ` | [RuneS #441](https://www.runesdb.de/en/find/441) | [Reconstruction:Proto-Germanic/kambaz](https://en.wiktionary.org/wiki/Reconstruction:Proto-Germanic/kambaz) (dump `2026-10-01`) |

## Maintainer decision (2026-12-25)

The counts above are those of the automatic run. The maintainer then accepted **24** proposals
(`basis: "reviewed"`, `config/reviewed-links.json`). **0** stay proposed and out of the packs.
Distinct attested entries after the review: **20**.

| Find | Token | Entry | Kind | Reason |
| --- | --- | --- | --- | --- |
| IK 74 (`ik-74`) | `alu` | `gem-pro/alu-1` | direct | alu is listed as a Proto-Norse runic form of the entry; the maintainer accepts it for this find |
| KJ46 (`kj46`) | `alu` | `gem-pro/alu-1` | direct | alu is listed as a Proto-Norse runic form of the entry; the maintainer accepts it for this find |
| SG-10 (`sg-10-a`) | `leub` | `gem-pro/leubaz-1` | direct | RuneS translates the line with 'dear' or 'well' (leub) |
| SG-104 (`sg-104`) | `leubo` | `gem-pro/leubaz-1` | direct | leubo has the stem of the entry; RuneS gives no translation |
| SG-105 (`sg-105`) | `leuba` | `gem-pro/leubaz-1` | direct | RuneS reads leuba as the name Leuba, which has the stem of the entry |
| SG-125 (`sg-125-a`) | `leob` | `gem-pro/leubaz-1` | direct | leob has the stem of the entry; RuneS leaves the word untranslated |
| SG-13 (`sg-13-b`) | `segun` | `gem-pro/sehwana-1` | direct | suggested only by a form lookup, and RuneS translates segun as 'blessing'; accepted by the maintainer |
| SG-134 (`sg-134-a`) | `hagal` | `gem-pro/haglaz-1` | direct | hagal has the stem of the entry; RuneS gives no translation |
| SG-134 (`sg-134-c`) | `hari` | `gem-pro/harjaz-1` | direct | hari has the stem of the entry; RuneS gives no translation |
| SG-134 (`sg-134-c`) | `dede` | `gem-pro/deana-1` | direct | suggested only by a form lookup; accepted by the maintainer; RuneS gives no translation |
| SG-27 (`sg-27`) | `domo` | `gem-pro/domaz-1` | direct | suggested only by a form lookup; accepted by the maintainer; RuneS keeps Dōmo untranslated |
| SG-27 (`sg-27`) | `domo` | `gem-pro/domaz-2` | direct | suggested only by a form lookup; accepted by the maintainer; RuneS keeps Dōmo untranslated |
| SG-34 (`sg-34`) | `wraetruna` | `gem-pro/writana-1` | compound | wraet, listed by Wiktionary as Old High German, stands in wraetruna; RuneS translates 'carved the rune/runes' |
| SG-54 (`sg-54`) | `alu` | `gem-pro/alu-1` | direct | alu is listed as a Proto-Norse runic form of the entry; the maintainer accepts it for this find |
| SG-70 (`sg-70`) | `moto` | `gem-pro/mota-1` | direct | suggested only by a form lookup; accepted by the maintainer; RuneS keeps Mōt(t)o untranslated |
| SG-70 (`sg-70`) | `moto` | `gem-pro/moto-1` | direct | suggested only by a form lookup; accepted by the maintainer; RuneS keeps Mōt(t)o untranslated |
| SG-77 (`sg-77`) | `leub` | `gem-pro/leubaz-1` | direct | RuneS translates leub as 'the best' or as the name Leub |
| SG-80 (`sg-80`) | `aun` | `gem-pro/aunaz-1` | direct | suggested only by a form lookup; accepted by the maintainer; RuneS gives no translation |
| SG-86 (`sg-86`) | `midu` | `gem-pro/mithana-1` | direct | suggested only by a form lookup; accepted by the maintainer; RuneS gives no translation |
| SG-88 (`sg-88`) | `wodan(0-1?)` | `gem-pro/wodanaz-1` | direct | RuneS translates the line as Wōdan; a further rune may follow |
| SG-88 (`sg-88`) | `wig(1-2?)þ(0-1?)onar` | `gem-pro/thunraz-1` | compound | Wiktionary lists Old High German wigiþonar under the entry; some runes are uncertain |
| SG-97 (`sg-97`) | `ltahugasokun` | `gem-pro/gasakana-1` | compound | gasokun, listed by Wiktionary as Old High German, stands in ltahugasokun; the words are run together |
| SG-98 (`sg-98`) | `urait` | `gem-pro/writana-1` | direct | RuneS translates urait as 'wrote' |
| SG-98 (`sg-98`) | `runa` | `gem-pro/runo-1` | direct | RuneS translates runa as 'the runes' |
