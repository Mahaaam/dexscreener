# Changelog

## Milestone 01 — Project initialization (2026-12-19T22:01:30Z)
- Repository initialized; directory structure, common schema, cutoff locked at 2026-12-19T21:56:00Z.
- API probe results recorded; agent assignments and initial status files created.

## Independent Review 01 — Methodology Corrections (2026-12-19T22:18:04Z)
- Upgraded `solana_rpc.py` to `maxSupportedTransactionVersion=1`, Anchor 8-byte discriminator + `stackHeight` instruction decoding, strict 8-type event classification, multi-event `event_id`s, router non-double-counting, full wallet attribution, and integer+Decimal arithmetic.
- Upgraded `sol_price.py` with `sol_usd_at_decimal()` and explicit `is_estimated` flag.
- Updated `common_schema.json` to v1.1.0.
- Validated on real mainnet signatures (`shared/validation/review_01_validation.json` & `.md`).

## Independent Review 02 — Official PumpSwap Boost Decoding & Post-Cutoff Guard (2026-12-19T22:32:49Z)
- Added official `pump_amm.json` IDL (`shared/schemas/pump_amm_idl.json`) and verified all 4 boost discriminators.
- Upgraded `solana_rpc.py` to decode `init_boost`, `boost_buy_and_burn` (with SPL `burn`/`burnChecked` & vault closure), strict `activity_category`, and `include_in_aggregates` post-cutoff exclusion.
- Updated `common_schema.json` to v1.2.0 with `Protocol_Boost_Analysis` worksheet (26 sheets total).
- Reconciled CATILITY's `17.584505298 WSOL` boost vault across all 29 `boost_buy_and_burn` txs (0 lamports diff, `28,496,083.868012` CATILITY burned) and verified post-cutoff aggregate exclusion (`shared/validation/review_02_validation.json` & `.md`).


## Milestone 04 — SANTARALLY VERIFIED_COMPLETE (2026-12-19T22:45:00Z)
- Pushed SOL-Research-03 deliverables (26-sheet Excel, 8-page Persian PDF, processed data, evidence, scripts, raw manifest/cache) and updated coordination files.

## Milestone 02 — SixM VERIFIED_PARTIAL (2026-12-19T22:50:00Z)
- Pushed SOL-Research-01 deliverables (26-sheet Excel incl. Protocol_Boost_Analysis, 6-page Persian PDF, processed data, evidence, scripts, raw manifest/cache) and updated coordination files.
- Binaries stored as base64 (.b64) / ordered chunks; REASSEMBLY.sh restores and checks SHA-256. raw/sigs_pumpswap_pool.json.gz (29.4 MB) kept local only, documented in raw/MANIFEST.json.

## Milestone 03 — CHIPS VERIFIED_COMPLETE (2026-12-19T22:52:53Z)
- Pushed SOL-Research-02 deliverables (26-sheet Excel incl. Protocol_Boost_Analysis, 11-page Persian PDF, processed data, evidence, scripts, raw metadata/manifest) and updated coordination files.
- Binaries and >3.2 MB text stored as base64 (gzip for text) / ordered chunks; REASSEMBLY.sh restores and checks SHA-256. raw/tx_parts/part_000..005.jsonl.gz (35.9 MB) kept local only, documented in raw/manifest.json.

## Milestone 05 — RUCKUS VERIFIED_PARTIAL (2026-12-19T22:58:00Z)
- Pushed SOL-Research-04 deliverables (26-sheet Excel incl. Protocol_Boost_Analysis, 8-page Persian PDF, processed data, evidence, scripts, raw metadata/manifest) and updated coordination files.
- Binaries stored as base64 (.b64); raw/sigs_mint.json (19.8 MB) as gzip+base64 chunks; REASSEMBLY.sh restores and checks SHA-256. raw/tx_cache.jsonl.gz (13.5 MB) kept local only, documented in raw/manifest.json.

## Milestone 06 — CATILITY VERIFIED_COMPLETE (2026-12-19T23:05:00Z)
- Pushed SOL-Research-05 deliverables (26-sheet Excel incl. Protocol_Boost_Analysis, 10-page Persian PDF, processed data, evidence, scripts, raw metadata/manifest) and updated coordination files.
- Binaries stored as base64 (.b64); REASSEMBLY.sh restores and checks SHA-256. raw/tx_cache.jsonl.gz (6,239,481 B) kept local only, documented in raw/manifest.json.

## Milestone 07 & Independent Review 03 — Financial Reconciliation, Comparative Analysis & Remote Integrity Verification (2026-12-19T23:36:15Z)
- Reconciled all 4 Review 03 financial items to exact 0 lamports discrepancy (`01-SixM`, `03-SANTARALLY`, `04-RUCKUS`, `05-CATILITY`); recorded in `coordination/FINANCIAL_RECONCILIATION_REVIEW03.{json,md}`.
- Refreshed `research/phase-01/comparative-analysis/` (12-sheet Persian RTL Excel with 0 formula errors, 7-page Persian RTL PDF with 6 charts, CSVs, `REASSEMBLY.sh`).
- Rebuilt local 12-file `SOLANA_LAUNCH_INTELLIGENCE_PHASE_01.zip` (`12,291,947 B`, `unzip -t` OK) and published `deliverables/phase-01/MANIFEST.json`.
- Recorded `REQ-20261220-001` PR #1 connection test completion and set Phase 01 handover status to `READY_FOR_CHATGPT_INDEPENDENT_REVIEW`.
