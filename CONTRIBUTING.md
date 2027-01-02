# Contributing

Thank you for helping improve the Wurda Continental Inscriptions Corpus.

## Rules

- Do not copy translations, comments, or readings from printed books or
  websites. Every upstream record comes from the pinned Zenodo archive
  (`config/source.json`, RunesDB.de find data, CC BY-SA 4.0).
- Do not copy data from `wurdanet/wurda-inscriptions` (ODbL 1.0).
- Never mark a link `basis: "reviewed"` without an approved entry in
  `reviewers.yaml` with explicit consent.
- Keep commits and docs in plain English without em dashes.

## Checks

```sh
python3 scripts/validate.py
python3 -m unittest discover -s scripts -p 'test_*.py'
```

## Licences

By contributing data under `inscriptions/`, `reports/`, or `docs/`, you agree
to licence it under CC BY-SA 4.0 (`LICENSE`). Contributions under `scripts/`
are licensed under MPL-2.0 (`LICENSE-MPL-2.0`).
