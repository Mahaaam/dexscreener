# Phase 05 — Solana daily token census

Status: `PHASE_05_PARTIAL`. Reusable census pipeline for tokens created in a fixed window.

Census window:

- Start: `2026-12-21T00:00:00+03:30` (`2026-12-20T20:30:00Z`)
- End: `2026-12-21T17:49:00+03:30` (`2026-12-21T14:19:00Z`)

## Scope actually extractable

A complete list of every new Solana mint, including non-launchpad mints and NFTs, was not available from the free sources checked.

The runnable census is the Pump.fun launch list from PumpData daily and since feeds, sample-checked against Pump.fun mint lookups and one Helius creation transaction.

Historical trade, price, liquidity, and fee series for every token were not available at census scale from free sources. Those fields stay `UNAVAILABLE`. Current snapshots are stored separately and are not treated as creation-horizon measurements.

## Run

```text
python research/phase-05/scripts/census.py --stage ingest
python research/phase-05/scripts/census.py --stage qc
python research/phase-05/scripts/census.py --stage enrich-dex
python research/phase-05/scripts/census.py --stage enrich-pump
python research/phase-05/scripts/export.py
```

Resume:

- `ingest` reuses cached PumpData files and upserts mints.
- `enrich-dex` and `enrich-pump` skip rows already marked `FETCHED`.
- Re-run `export.py` after any later snapshot update.

Lifecycle update without re-downloading existing mint snapshots:

```text
python research/phase-05/scripts/census.py --stage enrich-pump
python research/phase-05/scripts/export.py
```

To refresh a snapshot, set the relevant status back from `FETCHED` only for the mints that need a new read.

API keys are read from `.env` or `tools/solana-extractor/.env`. They are not written to outputs.

## Outputs

- `ALL_TOKENS.csv`
- `TOKEN_PERFORMANCE.csv`
- `TOKEN_LIFECYCLE.csv`
- `CREATOR_ANALYSIS.csv`
- `LIQUIDITY_ANALYSIS.csv`
- `FEE_REVENUE.csv`
- `MARKET_CENSUS.sqlite`
- `MARKET_REPORT.xlsx`
- `DATA_COVERAGE.json`
- `API_USAGE.json`
- `DATA_MANIFEST.json`
- `FINAL_REPORT.fa.md`

Raw responses are cached under `research/phase-05/raw/` and are local working files.

`TOKEN_PERFORMANCE.csv` is larger than the GitHub file limit and stays local. Its path, size, hash, and record count are listed in `DATA_MANIFEST.json`.

Pump.fun per-mint enrichment is resumable. Re-run `enrich-pump` later; already `FETCHED` mints are skipped.
