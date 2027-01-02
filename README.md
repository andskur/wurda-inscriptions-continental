# Wurda Continental Inscriptions Corpus

Early runic inscriptions from Germany and its neighbours and the Frisian finds (155 finds) for Wurda,
derived from RunesDB.de find data (RuneS), Göttingen Academy of Sciences and
Humanities in Lower Saxony, CC BY-SA 4.0:
<https://zenodo.org/records/17531311>.

This repository is separate from `wurdanet/wurda-inscriptions` (Rundata 3.1,
ODbL 1.0 / DbCL 1.0). Nothing is copied between the two corpora.

The folder `old-english/` holds a second corpus from the same source: 93 finds
with Old English runic inscriptions, among them the Franks Casket, the Ruthwell
cross and the Thames sax. It has its own pack. See
[old-english/reports/import.md](old-english/reports/import.md),
[old-english/reports/links.md](old-english/reports/links.md) and
[old-english/docs/normalisation.md](old-english/docs/normalisation.md).

## Licences

- Data (`inscriptions/`, `old-english/`, `reports/`, `docs/`): CC BY-SA 4.0 (`LICENSE`).
- Scripts (`scripts/`): MPL-2.0 (`LICENSE-MPL-2.0`).

See [ATTRIBUTION.md](ATTRIBUTION.md), [reports/import.md](reports/import.md),
[reports/links.md](reports/links.md), and [docs/decisions.md](docs/decisions.md).

## Validation and tests

```sh
python3 scripts/validate.py
python3 -m unittest discover -s scripts -p 'test_*.py'
```
