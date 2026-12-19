# Changelog

## Milestone 01 — Project initialization (2026-12-19T22:01:30Z)
- Repository initialized; directory structure, common schema, cutoff locked at 2026-12-19T21:56:00Z.
- API probe results recorded; agent assignments and initial status files created.

## Independent Review 01 — Methodology Corrections (2026-12-19T22:18:04Z)
- Upgraded `solana_rpc.py` to `maxSupportedTransactionVersion=1`, Anchor 8-byte discriminator + `stackHeight` instruction decoding, strict 8-type event classification, multi-event `event_id`s, router non-double-counting, full wallet attribution, and integer+Decimal arithmetic.
- Upgraded `sol_price.py` with `sol_usd_at_decimal()` and explicit `is_estimated` flag.
- Updated `common_schema.json` to v1.1.0.
- Validated on real mainnet signatures (`shared/validation/review_01_validation.json` & `.md`).

