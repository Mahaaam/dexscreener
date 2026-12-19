# Research decisions

1. **Cutoff** `2026-12-19T21:56:00Z` (unix 1797717360) applies to all five tokens.
2. **Execution model:** five isolated research workstreams under the Central Controller, each writing only to its own folder; the controller alone writes to GitHub.
3. **SOL/USD:** Coinbase 1-minute candle close (fallback Kraken); Binance blocked (451), CoinGecko rate-limited.
4. **Primary evidence:** Solana RPC transactions (publicnode + mainnet-beta). DexScreener/GeckoTerminal/RugCheck are secondary, for reconciliation.
5. **Pump.fun API unavailable** → bonding-curve phase reconstructed on-chain.
6. **Dedup** by signature + event_id; multiple swaps per tx retained; routed legs flagged.
7. **Missing values** are null/UNKNOWN, never zero.

## Review 01 Methodology Updates (2026-12-19T22:18:04Z)
8. **Transaction version support:** Default `maxSupportedTransactionVersion=1` (live mainnet includes v1 txs; v0 returns `-32015`) with automatic bump and explicit `SUCCESS|FAILED|NULL_OR_MISSING|UNSUPPORTED_VERSION|FETCH_ERROR` classification.
9. **Instruction-level decoding:** Anchor 8-byte SHA-256 discriminators (primary, immune to 10 KB log truncation) + `stackHeight`-scoped child transfer slicing. Event types strictly separated into `BUY`, `SELL`, `ADD_LIQUIDITY`, `REMOVE_LIQUIDITY`, `MIGRATION`, `TRANSFER`, `FEE_COLLECTION`, `UNKNOWN`. Opposing SOL/WSOL & token flows required for `BUY`/`SELL`.
10. **Multi-event & router handling:** Deterministic `event_id = <sig>:<outer_ix>:<inner_ix>:<ordinal>`. Never collapse multiple swaps into one net balance diff. Routed txs emit only underlying Pump.fun/PumpSwap executions (no router double-count); `transaction_count` and `swap_event_count` reported separately.
11. **Wallet attribution:** `fee_payer`, `signers`, `token_account_owner`, `sol_recipient`, `actual_trader`, `router_program`, and `co_signers` always extracted separately. Shared signers/fee-payers are never merged into one trader.
12. **Numeric accuracy:** Exact integer `token_amount_raw` and `sol_lamports` preserved; all financial math uses `decimal.Decimal` (prec=28); missing prices are `null`/`UNKNOWN` and fallback candles flagged `is_estimated=True`.

