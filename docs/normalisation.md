# RuneS Reading Conventions and Normalisation

This corpus keeps every upstream RuneS `inscriptionTranscription` verbatim in
`inscription.transliteration` and each line verbatim in `Line.text`.

Derived fields follow these rules:

- `(a)`, `(abc)`: uncertain reading. Recorded as a `damage` span of kind
  `uncertain` and kept inside parentheses in `Line.runes`, for example `(ᚱ)`.
  An uncertain rune is never rendered as certain.
- `(1?)`, `(1-2?)`, `(0-1?)`, `(N 4?)`, `(rN)`: unreadable rune count. Recorded
  as a `damage` span of kind `unreadable` and rendered as a gap (`…`).
- `[...]`, `[0-?]`, `[1-?]`, `[?]`, `[.]`, `[..]`: lost part (lacuna). Recorded
  as a `damage` span of kind `lacuna` and rendered as a gap (`…`).
- `(1Z)`, `(3O)`, `(3Z)`: non-runic marks or ornaments. Kept verbatim in `text`
  and omitted from rendered runes.
- `(i/n)`, `(r/u)`, `(u/V)`, `(a/æ)`: alternative readings. Kept verbatim.
- `ˈ`: word divider. Used as a token separator and shown as a space in `cleaned`
  and rendered runes.
- `|`, `‖`, and line breaks: `‖` starts a new section; `|` and line breaks start
  a new line.
- `^`: bind-rune marker. Omitted only inside rendered Elder Futhark strings and
  clean token normalisation.
- Uppercase ASCII letters outside ornament markers: Latin letters. Lines with
  Latin letters set `runes: null` and `runes_reason: "contains_latin_letters"`.
- Finds with a Frisian number (`EROFris`, `PreOFris`) are written in the
  Anglo-Frisian futhorc. RuneS writes a plain `a` for more than one rune, so
  `config/futhorc.json` says for each find which rune it is, with the source. A
  line stays without runes where no source tells it.
- The three finds with an `R-NL` number have rune shapes or readings that are
  disputed: `runes: null` and `runes_reason: "rune_shapes_disputed"`.
- Any other line with `æ`, `œ`, `ᴀ`, `ᴊ`, `c`, `y`, `v`, `q` or `x`:
  `runes: null` and `runes_reason: "frisian_or_non_elder_futhark_runes"`.
- Lines with zero certain Elder Futhark runes: set `runes: null` and
  `runes_reason: "no_certain_runes"`.
- Every non-null `Line.runes` string carries `runes_basis: "rendering_of_reading"`
  to make clear it is generated from the reading via `wurda-alphabet`, not a
  drawing of the carved object.
