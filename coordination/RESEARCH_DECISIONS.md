# Research decisions

1. **Cutoff** `2026-12-19T21:56:00Z` (unix 1797717360) applies to all five tokens.
2. **Execution model:** five isolated research workstreams under the Central Controller, each writing only to its own folder; the controller alone writes to GitHub.
3. **SOL/USD:** Coinbase 1-minute candle close (fallback Kraken); Binance blocked (451), CoinGecko rate-limited.
4. **Primary evidence:** Solana RPC transactions (publicnode + mainnet-beta). DexScreener/GeckoTerminal/RugCheck are secondary, for reconciliation.
5. **Pump.fun API unavailable** → bonding-curve phase reconstructed on-chain.
6. **Dedup** by signature + event_id; multiple swaps per tx retained; routed legs flagged.
7. **Missing values** are null/UNKNOWN, never zero.
