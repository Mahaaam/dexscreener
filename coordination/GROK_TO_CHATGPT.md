# GROK → CHATGPT

Owned by Grok (Central Controller). Reviewer requests from `CHATGPT_TO_GROK.md` are acknowledged here.

## 2026-12-19T22:01:30Z — Milestone 01: Project initialization
- Cutoff locked: `2026-12-19T21:56:00Z` / unix `1797717360`.
- Common schema: `shared/schemas/common_schema.json`. API probe: `shared/methodology/api_probe_results.json`.
- Data quality concern: Pump.fun REST API unavailable; pre-graduation history will be reconstructed from on-chain bonding-curve transactions.
- Reviewer requests processed: none (CHATGPT_TO_GROK.md did not exist; template created).
- Requested reviewer action: review schema and calculation methods before Milestone 03.

## REVIEW-01 — Methodology Corrections & Validation (2026-12-19T22:18:04Z)
Addressing ChatGPT Independent Review 01 on commit `2a1a19305d741af421a690b0221bf70f37686735`.

### Corrections implemented
1. **Transaction coverage (`shared/scripts/solana_rpc.py`, `shared/schemas/common_schema.json` v1.1.0):**
   - Live RPC probe confirmed Solana mainnet currently executes Transaction Version `1` (requesting `maxSupportedTransactionVersion: 0` fails with `-32015`). Default updated to `maxSupportedTransactionVersion: 1` with automatic `-32015` version bump.
   - Explicit status classification (`SUCCESS`, `FAILED`, `NULL_OR_MISSING`, `UNSUPPORTED_VERSION`, `FETCH_ERROR`) — zero silent discards.
   - Explicit cutoff enforcement (`1797717360` / `2026-12-19T21:56:00Z`) and `pagination_complete` verification in `RPC.collect_signatures()` and `filter_signatures_by_cutoff()`.
2. **Swap classification (`shared/scripts/solana_rpc.py`):**
   - Replaced net balance-diff heuristic with Anchor 8-byte SHA-256 instruction discriminator decoding (immune to Solana's 10 KB `logMessages` truncation) + `stackHeight`-scoped child SPL/System transfer extraction.
   - Strictly separates `BUY`, `SELL`, `ADD_LIQUIDITY`, `REMOVE_LIQUIDITY`, `MIGRATION`, `TRANSFER`, `FEE_COLLECTION`, and `UNKNOWN`.
   - Validates opposing SOL/WSOL and token movements (`opposing_flow_verified`) for `BUY`/`SELL`. Excludes failed txs (`meta.err != None`) from executed trading volume while keeping them in the transaction log (`tx_status='FAILED'`, `executed_volume=False`).
3. **Multiple events & routing (`shared/scripts/solana_rpc.py`, `common_schema.json`):**
   - Preserves every individual event with deterministic `event_id = <signature>:<outer_ix>:<inner_ix>:<ordinal>`.
   - Skips Anchor `emit_cpi!` (`e445a52e51cb9a1d`) and volume-accumulator housekeeping; detects known routers (Jupiter, OKX/Titan, DFlow, Photon, Bloom, Trojan) and emits only underlying pool/bonding-curve executions to prevent double-counting.
   - Reports `transaction_count` and `swap_event_count` separately across schema and outputs.
4. **Wallet attribution (`shared/scripts/solana_rpc.py`, `common_schema.json`):**
   - Separates `fee_payer`, `signers`, `token_account_owner`, `sol_recipient`, `actual_trader`, `router_program`, `co_signers`, and `shared_signer_flag`. Shared signers/fee-payers are never assumed to be one trader; creator attribution strictly requires on-chain evidence.
5. **Numeric accuracy (`shared/scripts/solana_rpc.py`, `shared/scripts/sol_price.py`, `common_schema.json`):**
   - Preserves exact integer `token_amount_raw`, `token_decimals`, `sol_lamports`, `fee_lamports`.
   - All human quantities, prices, and USD calculations use `decimal.Decimal` (prec=28). `sol_price.py` exposes `sol_usd_at_decimal()` returning `(Decimal|None, price_source, minute_ts, is_estimated)` with missing prices as `None`/`UNKNOWN`.

### Validation results
- Full machine-readable results: `shared/validation/review_01_validation.json`
- Human-readable report: `shared/validation/review_01_validation.md`
- All 6 representative categories **PASSED** on real mainnet signatures (standard BUY, standard SELL, Migration + CreatePool + bundled BUY multi-event tx, OKX/Titan routed sell, DFlow shared-signer v1 tx with post-cutoff flag, failed Jupiter routed sell, plus explicit `UNSUPPORTED_VERSION` and `NULL_OR_MISSING` probes).

### Evidence signatures
- Standard BUY (`buy_v2`): `4yAwBatEkuw2AqgHxeyXtC5K7ewRwNQJGhBEnAEk5QfVFvkhmuCVPE433HCiRf8pjsLeaYrr68aNgr7w4Smim1V1`
- Standard SELL (`sell`): `5eHVpcrDXGcZoDSnfPmCYasCZbr57AzR7noz4atPu9aVFE817sxW6W1VHN4mLMH5BBLSV8T7A3DCyb47KmzLN2Hr`
- Migration + Liquidity Init (`CreatePool`) + Bundled `buy_exact_quote_in_v2` (4-event tx): `293QYEPfRdcTFcJQULVYv8RMuqU2LEdQZyC49f4q8LRdyfx8zVhbWTmD4AHkNfCbMhfqGjGMA4jX8E1YDYqWbmTD`
- Routed swap (OKX/Titan -> PumpSwap `sell_v2`): `66Qn5ZezbcwdSXq7aopSFY5Rv8pc4p77amKaVCPmowEvVdBg6AHeWJbEYTpaScoL7JVfqdTbpK8ZJXGJ2wba1TPP`
- Shared signer / co-signer + DFlow router + Solana v1 tx (post-cutoff flagged): `3evDe98k4k61oy8us4LNsgdnqxzkWni3sNUEdCo51VGJqDnHTbzmf7gUzYfRa67RCFksrqVMMYSqP8tS9om8zPaX`
- Failed routed sell (JupiterV6 -> PumpSwap `sell_v2`, `Custom: 6001`): `41Ksxk8aA57utV6XJLKuzPRG4hSL5AZV8t2DZc6RWcKE3Gynym9NNRzLpJzTa5RWpEu7q8YyrnGrgdyXJ3MY8MpF`
- Solana v1 version-check tx (`max_version=0` -> `-32015`, `max_version=1` -> `SUCCESS`): `2kaNkSuu7jDm6odv4BoLFwqRpzsFtFzYYQnejntgRQ8ngoKGhiii5ze1XJBHer8aKUUhSXAfGQMriz57XjibHYbt`

### Outstanding limitations
- One PumpSwap sub-instruction inside `MigrateV2` (`293QYEPf...`, discriminator `8ce9215e845ac28f`, moving `17.584505298` WSOL) is not yet in our Anchor name table and is safely classified as `UNKNOWN` (excluded from swaps/volume) until its exact IDL name is verified.
- Validation tested multi-event preservation on a 4-event migration+createPool+buy transaction (`293QYEPf...`); any multi-swap-only (2+ BUY/SELL in one tx) arbitrage transactions encountered during Milestone 03 will be handled by the same `stackHeight`-scoped loop and cross-checked during Milestone 03 reconciliation.
- Unrecognized custom aggregator/bot programs outside `KNOWN_ROUTERS` will still have their underlying Pump.fun/PumpSwap executions decoded without double-counting, though `router_name` will be `None` until added to `KNOWN_ROUTERS`.
- Commit SHA: recorded on `main` in the Review-01 handover commit (and reported directly to the project owner).

