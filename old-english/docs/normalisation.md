# How the readings of RuneS become Anglo-Saxon runes

Each record keeps the reading of RuneS word for word in
`inscription.transliteration`, and each line in `Line.text`. The runes in
`Line.runes` are made from that reading. They are not a drawing of the find:
the exact shape of a rune can differ.

| RuneS writes | Rune | Note |
| --- | --- | --- |
| `f u þ o r c g w h n i` | ᚠ ᚢ ᚦ ᚩ ᚱ ᚳ ᚷ ᚹ ᚻ ᚾ ᛁ | |
| `ᴊ` | ᛡ | the usual star shape |
| `j` | ᛄ | only on the Brandon pin (OE-GB-10) |
| `ï`, `ʜ` | ᛇ | `ʜ` where the rune stands for a consonant |
| `p x s t b e ŋ d l m œ` | ᛈ ᛉ ᛋ ᛏ ᛒ ᛖ ᛝ ᛞ ᛚ ᛗ ᛟ | |
| `a æ y` | ᚪ ᚫ ᚣ | |
| `e^a` | ᛠ | one rune; every other `^` joins two runes that share a stave |
| `k ᴋ G` | ᛣ ᛤ ᚸ | `ᴋ` and `G` on the Ruthwell cross |

Every rune in this table is checked against `wurda translit` when
`scripts/link_old_english.py` runs.

Other signs:

- `:` is a carved divider. It is shown as a space.
- `|` is a line end and `‖` a new side. A line end does not mean that a word
  ends there. The Ruthwell cross breaks words after two or three runes.
- `(a)` is an uncertain rune. It stays in brackets: `(ᚪ)`. A bracket that is
  open at a line end goes on in the next line.
- `[...]` and `]` are lost parts, and `?`, `*` and `.` are unread runes. Both
  are shown as `…`.
- Capital letters are Latin letters, except `G` among runes. A line in Latin
  letters gets no runes, with the reason `contains_latin_letters`.
- A line without a single certain rune gets no runes either, with the reason
  `no_certain_runes`.
- One line has a sign that no known rune stands for
  (`letter_without_rune`).

Only a word that is read without any doubt gets a `normalised` form. In that
form `e^a` is `êa`, `G` is `ḡ` and `ᴊ` is `j`, as `wurda translit` writes them.

## One signum for two finds

RuneS uses the signum OE-GB-105 twice: for the whalebone mount from Ipswich
([find 697](https://www.runesdb.de/en/find/697)) and for the bone from the
Guildhall in London ([find 700](https://www.runesdb.de/en/find/700)). Here they
are two records, `oe-gb-105-a` and `oe-gb-105-b`, with the signum as RuneS
writes it.
