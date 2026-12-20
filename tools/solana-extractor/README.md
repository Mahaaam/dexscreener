# Solana first-hour extractor

Read-only Python 3.10+ utility. No signing and no transactions are submitted. Given a mint, it identifies Pump creation and extracts the interval **[creation blockTime, creation blockTime + duration)**. Default duration is 60 minutes.

Primary source is Birdeye trades and transfers. Helius supplies creation discovery, the creator buy if Birdeye omits it, and failed signatures. The existing RPC cache is used only for validation. Bulk raw `getTransaction` paging is not used.

## Setup

```sh
copy .env.example .env
```

Set `BIRDEYE_API_KEY` and `HELIUS_API_KEY` in `.env`. Do not commit `.env`. The tool does not enable paid plans.

## Run

From this directory:

```sh
python extract.py AGaMrsHMrdAJ6ZdFLQirUtFidMzAL8qufVfaDqnTpump --minutes 60 --migration-signature 67W4bgupMPcN7JLj9mN5V8785dKYUXg8WQmRwdYhxkbBap4K8u45r5vaKpJrqjJwb7NJi8TCtc7YbjePXSujHd1T --out results/Rattle_Client --resume
```

`--resume` reuses `.api-cache/` responses and the checkpoint. `--reanalyze` rebuilds order, minute OHLC, new traders, and balances from existing outputs and caches without fetching Birdeye history again. Amount filters `--min-sol` and `--min-usd` affect analysis counts only. Raw CSV files stay unfiltered.

Validate CSV integrity with `python validate.py results/Rattle_Client`. This is not a chain-completeness proof.

## Output

Each mint writes a dedicated folder:

- `token_info.json`
- `trades.csv`
- `transfers.csv`
- `wallets.csv`
- `creator_activity.csv`
- `liquidity.csv`
- `failed_transactions.csv`
- `transactions_audit.csv`
- `minute_analysis.csv`
- `coverage.json`
- `REPORT.fa.md`

CSV files are UTF-8 with BOM for Excel. Each row records `source` as `birdeye`, `helius`, or `rpc_cache`. Trader wallet is Birdeye `owner`. Unknown fees stay blank. Net cash flow is not realized PnL.

API cache stays in `.api-cache/` and the RPC cache stays in `.rpc-cache/`. Neither should be committed.

## Limits

Birdeye trade offset pagination stops at 10,000 rows; the extractor then splits the time window. Live transfer cursors did not advance by a full page, so transfers are collected by splitting the time window until each slice fits one page and matches `/token/v1/transfer/total`. Coverage is reported per dataset as `VERIFIED_COMPLETE`, `VERIFIED_PARTIAL`, `UNVERIFIED`, or `FAILED`. Pagination completion alone is not treated as chain-wide trade completeness.
