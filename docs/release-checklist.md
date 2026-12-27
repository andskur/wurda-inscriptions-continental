# Continental Inscriptions Pack Release Checklist

Do not sign, tag, or publish a pack until every item below is complete.

## Before release

1. Confirm `config/source.json` pins `merged_lido.xml` (MD5
   `32c60c3e7be733a72021af312a07e8c7`, SHA-256 verified).
2. Run validation and unit tests on `main`:
   - `python3 scripts/validate.py`
   - `python3 -m unittest discover -s scripts -p 'test_*.py'`
   - Confirm CI (`ci / Validate Data Repository`) is green.
3. Verify `reports/import.md` shows 155 finds and zero differences against
   `tools/south.tsv`.
4. Confirm proposals in `docs/review-2026-12-24.md` stay `status: "proposed"`
   unless reviewed with an entry in `reviewers.yaml`.

## Build reproducibly

Build twice into separate directories with the released `wurda` binary and
lexicon pack:

```sh
wurda build inscriptions \
  --corpus /path/to/wurda-inscriptions-continental \
  --lexicon /path/to/wurda-lexicon-gem-pro-2026.10.01-3.wpk \
  --out dist-a \
  --data-version YYYY.MM.DD-1

wurda build inscriptions \
  --corpus /path/to/wurda-inscriptions-continental \
  --lexicon /path/to/wurda-lexicon-gem-pro-2026.10.01-3.wpk \
  --out dist-b \
  --data-version YYYY.MM.DD-1

cmp dist-a/wurda-inscriptions-continental-YYYY.MM.DD-1.wpk \
    dist-b/wurda-inscriptions-continental-YYYY.MM.DD-1.wpk
cmp dist-a/manifest.json dist-b/manifest.json
```

Verify pack size is under `1,000,000` bytes and `report.md` shows zero build
errors and `stripped_proposed` equal to the corpus proposal count.

## Sign and publish (maintainer machine only, never in CI)

1. `wurda verify --unsigned dist-a/wurda-inscriptions-continental-YYYY.MM.DD-1.wpk`
2. `wurda verify --unsigned dist-a/manifest.json`
3. Sign both files locally with the existing release key.
4. `wurda verify dist-a/wurda-inscriptions-continental-YYYY.MM.DD-1.wpk`
5. `wurda verify --require-packs dist-a/manifest.json`
6. Attach `ATTRIBUTION.md`, `LICENSE`, `LICENSE-MPL-2.0`, `import-report.md`,
   `links-report.md`, `manifest.json`, `manifest.json.minisig`, `report.json`,
   `report.md`, `SHA256SUMS`, the `.wpk`, and the `.wpk.minisig`.

## The Old English pack

The finds in `old-english/` are built, checked and signed in the same way, into
a pack of their own:

```sh
wurda build inscriptions \
  --corpus /path/to/wurda-inscriptions-continental/old-english \
  --schema /path/to/wurda-inscriptions-continental/schemas/inscription.schema.json \
  --lexicon /path/to/wurda-lexicon-ang-YYYY.MM.DD-1.wpk \
  --compress \
  --out dist-oe-a \
  --data-version YYYY.MM.DD-1
```

- `old-english/reports/import.md` shows 93 finds.
- `old-english/docs/review-2026-12-25.md` lists the proposals. Those not in
  `old-english/config/reviewed-links.json` stay `status: "proposed"`.
- Tags are shared by both packs, so use a data version that no release has yet.
- The build needs a `wurda` that reads `script` and `orthography` from
  `config/source.json`, and a released Old English lexicon pack.
