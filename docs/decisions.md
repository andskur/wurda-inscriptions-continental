# Design Decisions

## Separate CC BY-SA 4.0 repository

RunesDB.de find data is licensed under CC BY-SA 4.0. The Scandinavian corpus in
`andskur/wurda-inscriptions` is derived from Rundata 3.1 under ODbL 1.0 and
DbCL 1.0. Because both are share-alike licences, the two corpora live in
separate repositories, packs, and releases. Nothing is copied between them.

## No invented language labels

RuneS does not assign a language field to these finds. Each record carries
`region_label` built from the scholarly number family and region (for example
`South Germanic (SG)`). Records are not labelled Proto-Germanic or Proto-Norse.
The `dating.period` field uses the neutral value `early_runic`.

## Linking rule

Automatic links (`basis: "sources_agree"`, `status: "accepted"`) require an
exact match between a clearly read token and an unstarred, unbracketed runic
descendant form listed by Wiktionary for one of the continental languages
(`goh`, `osx`, `odt`, `ofs`, `gmw-pro`, `got`). Proto-Norse (`gmq-pro`) forms
are never auto-accepted for continental finds; they appear only as proposals.
Generated forms from `wurda analyse` or `wurda read` never prove a link.

## Provenance and zero-date handling

- `0` in RuneS dating fields means unknown. Ranges such as Meldorf (`0` to `200`)
  and Osterrönfeld (`0` to `100`) record `year_from: null` and their stated
  `year_to`.
- SG-122 ("Berlin") was bought on the art market without a known find spot, and
  SG-121 has no known find spot. Both set `unknown_provenance: true`, `place: null`,
  `country: null`, and `coordinates: null`, while keeping the RuneS notes verbatim.
- Shared scholarly numbers (`SG-10`, `SG-13`, `SG-23`, `SG-82`, `SG-118`,
  `SG-119`, `SG-125`, `SG-134`) receive deterministic suffixes (`-a`, `-b`, `-c`)
  ordered by title suffix and RuneS numeric ID.

## Reviewed links

The reviewer registry holds one key, `maintainer`, without a name. On 2026-12-25
the maintainer accepted all 24 proposed links. They are listed with a reason in
`config/reviewed-links.json`, and `scripts/apply_review.py` marks them in the
records.

Eight of them rest on a form lookup alone, and the maintainer accepted them
knowing this: `segun` (RuneS translates it as "blessing", the entry means "to
see"), `domo` (two entries), `moto` (two entries), `dede`, `aun` and `midu`.
Their reason says so.

## Frisian finds in the futhorc

- **Runes.** Finds with a Frisian number are rendered in the Anglo-Frisian futhorc
  and no longer left in Latin letters. The rune behind a plain `a` comes from
  Looijenga, *Runes around the North Sea and on the Continent* (1997, chapter 9),
  Beers, *The corpus of Frisian runic inscriptions*, or the note in RuneS. Each
  decision is in `config/futhorc.json` with its source. `k` and `c` are both ᚳ,
  because RuneS says that the two letters are customs of two fields of study.
- **Four more finds.** RuneS gives 19 finds a Frisian number or a number shared with
  Old English. Four of them were outside the area or the time of the first import:
  Folkestone (`EROFris-GB-5`), Southampton (`OE/EROFris-GB-75`), the *skanomodu*
  solidus (`PreOE/PreOFris-GB-71`) and Bernsterburen (`EROFris-NL-14`, 775 to 825).
  The two finds shared with Old English are only in this pack.
- **Not a language label.** The finds are centuries older than the Old Frisian
  manuscripts, so they are not used to call an Old Frisian dictionary word attested
  in runes.
## Old English finds as a second corpus

The 93 finds with an `OE-` number come from the same RuneS file and under the
same licence, so they live in this repository, in `old-english/`. They are a
corpus of their own, with their own `config/source.json`, reports and pack
(`wurda-inscriptions-old-english`), because they have other runes, link to
another lexicon and can be released on their own.

A link is accepted without review only when all of this is true:

- RuneS reads the word without doubt, and it stands between carved dividers or
  alone on its side. A line end is not enough: `al` on the Ruthwell cross is a
  part of `w|al|de`, and Wiktionary also lists ᚪᛚ as a spelling of `eall`.
- The runes are the title of a "Runic spelling of" page of Wiktionary.
- The English translation of RuneS has the same meaning or name.

Three words pass: ᚠᛁᛋᚳ and ᚠᛚᚩᛞᚢ on the Franks Casket (OE-F-3) and ᛒᛠᚷᚾᚩᚦ on the
Thames sax (OE-GB-52). All other links are proposals, in
`old-english/docs/review-2026-12-25.md`. On 2026-12-25 the maintainer accepted
all 11 of them. They are listed with a reason in
`old-english/config/reviewed-links.json` and marked `basis: "reviewed"`.
