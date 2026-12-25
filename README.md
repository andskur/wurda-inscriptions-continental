# Wurda Continental Inscriptions Corpus

Early runic inscriptions from Germany and its neighbours and the Frisian finds (155 finds) for Wurda,
derived from RunesDB.de find data (RuneS), Göttingen Academy of Sciences and
Humanities in Lower Saxony, CC BY-SA 4.0:
<https://zenodo.org/records/17531311>.

This repository is separate from `andskur/wurda-inscriptions` (Rundata 3.1,
ODbL 1.0 / DbCL 1.0). Nothing is copied between the two corpora.

## Licences

- Data (`inscriptions/`, `reports/`, `docs/`): CC BY-SA 4.0 (`LICENSE`).
- Scripts (`scripts/`): MPL-2.0 (`LICENSE-MPL-2.0`).

See [ATTRIBUTION.md](ATTRIBUTION.md), [reports/import.md](reports/import.md),
[reports/links.md](reports/links.md), and [docs/decisions.md](docs/decisions.md).

## Validation and tests

```sh
python3 scripts/validate.py
python3 -m unittest discover -s scripts -p 'test_*.py'
```
