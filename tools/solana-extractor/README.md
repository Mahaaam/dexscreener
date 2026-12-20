# Solana first-hour extractor

Read-only Python 3.10+ utility, no external packages, accounts, credentials, signing, or transactions submitted. It verifies the Pump CreateEvent for a single mint and uses the interval **[creation blockTime, creation blockTime + 3600 seconds)**, UTC. A slot and transaction signature accompany each on-chain record. Solana blockTime is the chain's second-resolution estimate, not an instrumented wall-clock execution time.

## Reproduce the Rattle Client test

From this directory:

```sh
python extract.py AGaMrsHMrdAJ6ZdFLQirUtFidMzAL8qufVfaDqnTpump \
  --creation-signature 4vbnGDRBuXhUrRZpY1MN9XgNWxAYkB7zK6rm9JtAELAtacjk8ucByXZKg4FShKTBwokQEJ1Z7cjonDWkXWHY21fD \
  --migration-signature 67W4bgupMPcN7JLj9mN5V8785dKYUXg8WQmRwdYhxkbBap4K8u45r5vaKpJrqjJwb7NJi8TCtc7YbjePXSujHd1T \
  --rpc https://api.mainnet.solana.com --end-anchor-slot 483199881 \
  --max-pages 25 --max-details 100 --batch 8 --workers 4 --coinbase-usd --out my-run
```

Validate the exported files with `python validate.py my-run`. This checks internal CSV integrity, not completeness across venues.

The command above reruns a **bounded sample**; it need not return the exact same records. The published [Persian report](results/REPORT.fa.md) describes the archived RPC responses that were actually retained and validated after public endpoint throttling. To request all discovered transaction details, remove `--max-details 100`; increase the page budget only as needed and respect your RPC quota. A run with a page limit or missing details is still partial.

To reuse on a different Pump mint, omit the example's creation signature and slot, or replace them with that mint's verified anchors. Unanchored histories page backwards until the configured limit, and may need a free archival endpoint configured by `SOLANA_RPC_URL`. The program does not switch to a paid plan or provider automatically. Use `--pool` or `--address` for additional known venues/vaults, `--transfer-rounds 1 --max-transfer-accounts 40` to expand the search by a bounded number of discovered token accounts, and `--migration-signature` to verify a known migration separately, even outside the hour. A supplied `--before ADDRESS=SIGNATURE` must be after the window and is still subject to the provider's address indexing. Avoid loading CSVs with uncontrolled text into spreadsheet formulas; these outputs use on-chain public account IDs and numeric/event fields.

## Output

- `trades.csv`: successful decoded Pump/PumpSwap legs, BUY/SELL, traded base and quote amounts, on-chain event actor (not necessarily transaction fee payer), optional USD estimates. No value threshold. One transaction may emit multiple legs. SOL amounts are protocol trade quote amounts, not net wallet spend, priority fees, or tips.
- `transfers.csv`: observed SPL and Token-2022 transfer instructions, including swap and liquidity legs marked by the transaction context. Do not add these to trade volume. Missing account owner metadata is left blank; program vault owners can appear here. Mint/burn instructions are not transfers.
- `wallets.csv`: per observed event actor or transfer owner; raw-token totals, buy/sell lamports and count; not a position, unique human count or P&L. Transfer totals include protocol movements and vault owners.
- `liquidity.csv`: supported PumpSwap pool creations, deposits, withdrawals and verified Pump migration events during the window. Empty output means no such event was decoded, not proof of no activity everywhere.
- `transactions.csv`: deduplicated signature audit, with failed index rows separate from successful trades, unmatched/missing transactions, and rows requiring review. Non-Pump/PumpSwap swaps are not promoted to trades merely because their token balances changed.
- `coverage.json`: sources' paging bounds/stop reasons, missing or unclassified transactions, effective timestamps and exact output counts. Time span is not a coverage percentage. `cross_index_duplicates` counts repeated sightings across addresses and known seed, not repeat executions.

## Limits, sources and cost

[Solana address history](https://solana.com/developers/docs/rpc/http/getsignaturesforaddress) only indexes transaction account keys. Mint-only history misses some unchecked SPL transfers; the curve, pool and optional token-account scans reduce but do not eliminate this gap. This is not a full block scan, and no cross-DEX or all-wallet completeness is implied. Parsed account metadata, archived transaction availability and program layouts also limit coverage. If a provider returns no rows or errors, do not infer zero activity. `review` and missing entries are excluded from the trade file.

The [official Pump/PumpSwap IDLs](https://github.com/pump-fun/pump-public-docs/tree/e244b35ba70864c029411e81ed1bbd4dee4d2926/idl) provide event discriminators and required field prefixes in `event-layouts.json`. Anchor CPI payloads are primary; program-scoped logs add unmatched events only. This decoder does not claim support for all historical or future layouts. Pump SOL quote is inferred from verified SOL-only creation layouts for legacy events. USD uses the matching UTC minute SOL-USD close from [Coinbase Exchange historical candles](https://docs.cdp.coinbase.com/exchange/reference/exchangerestapi_getproductcandles) where returned, and is an estimate rather than an execution price. No candle means no USD estimate. [DexScreener pair API](https://docs.dexscreener.com/api/reference) can locate pools, but pair times do not prove on-chain migration and its summaries are not complete historic fills.

Default public Solana RPC costs **$0 in provider fees**. Public providers can rate-limit, time out, or have archive/index gaps. A paid archive/indexer might help with throughput or token-account discovery but cannot by itself establish completeness; no paid service was enabled, and this tool does not require a paid key.

A next step before any purchase is an authorized [Helius Free](https://www.helius.dev/pricing) key ($0/month; documented 1M credits and 10 RPC requests/s), provided by the owner through their local environment. The listed Developer tier is $49/month, not required for this tool or purchased for the test. Even a larger account index must be independently reconciled.
