# SOL-Research-05 — Independent Forensic Investigation: CATILITY

- **Token**: Catility (CATILITY)
- **Mint**: Ry9DXCANFh5kkdw2jTWg9fKngqYan1jLjQvqkAbpump (SPL Token-2022, 6 decimals, Mint/Freeze/Update authorities revoked)
- **PumpSwap Pool**: FGEePdKqn2D2b17imvubozte3LFAaLmxVwzPdbrhD664 (Canonical; 100% LP burned)
- **Bonding Curve**: E7YW4HGRnCdYFJEQSBfcbrijGfmZEs2EDEj7wmiDmvpj
- **Creator**: CznPgJz4AzXm64D3seXvHUHymkFZzK4HkDhNivfbUMRV (Funded 16x by DUcZCJLj8mbqLV58TzdfFrVAdeNoTKwAu5ykRt3RysRZ)
- **Research Cutoff**: 2026-12-19T21:56:00Z (2026-12-20T01:26:00+03:30 Tehran, Unix 1797717360)
- **Completion & Data Quality**: VERIFIED_COMPLETE (100% pagination complete, 4,256/4,256 priority txs fetched via v1 with 0 errors/nulls, 0 post-cutoff txs)

## 1. Reconciliation & Coverage (VERIFIED)
- **Signature Census**: 5,279 unique pre-cutoff signatures (3,932 succeeded token txs + 1,347 failed txs; 0 post-cutoff). Plus 324 extra pre-cutoff creator history txs (337 creator txs total).
- **Pump.fun Bonding Curve**: 23 buys / 15 sells = 38 swaps, USD 6,815.05 (DexScreener: 23B/15S = 38, USD 6,802.77 — 100% exact count match, 0.18% FX diff).
- **PumpSwap Pool**: 708 user buys + 29 protocol buybacks + 734 sells = 1,471 swaps, USD 30,406.90 total / USD 29,352.68 user-only (DexScreener: 705B/734S = 1,439, USD 29,182.38 — 100% sell match, 0.58% user volume diff).
- **Non-Swap Mint Activity**: 52 ATA-init-only txs + 2,363 bot/sniper probe txs + 1,347 failed txs (25.5% failure rate, excluded from volume).

## 2. Protocol Boost Reconciliation — Review 02 (VERIFIED)
- **Boost Vault**: HyvEi6Ji2C85LtTBo5E5E6s7TJeqdnxhrQjoZWN3UWgf (Authority: 7BVXmfbKwUKQh3RRfveB2nUTMJ6DxYdKGKCN35bBH1DT)
- **init_boost (8ce9215e845ac28f)**: Migration tx 293QYEPfRdcTFcJQULVYv8RMuqU2LEdQZyC49f4q8LRdyfx8zVhbWTmD4AHkNfCbMhfqGjGMA4jX8E1YDYqWbmTD funded 17.584505298 WSOL (USD 1,053.49) from pool WSOL vault 6huqsPb88VskSh2tSQsZ9xzKepS6K3M3cwodcMjg4yaF.
- **boost_buy_and_burn (694406af000723a2)**: 29 executions spending 17.584505298 WSOL (USD 1,054.22) — 0 lamports reconciliation difference — burning 28,496,083.868012 CATILITY (2.85% of 1B supply; remaining supply 971,503,916.131987). Vault closed with 0 lamports remaining.
- **Share of Volume**: 2.83% of total volume (3.47% of PumpSwap volume). User volume excluding protocol buybacks: USD 36,167.73.

## 3. Creator Forensic Investigation (VERIFIED)
- **Serial Launcher**: CznPgJz4AzXm64D3seXvHUHymkFZzK4HkDhNivfbUMRV created 16 Pump.fun tokens on Dec 19, 2026 (08:16–21:45 UTC), funded 1s prior to each launch with 22–25.4 SOL by DUcZCJLj8mbqLV58TzdfFrVAdeNoTKwAu5ykRt3RysRZ, including a second CATILITY mint (BXjvZtEhdt7FXcwbheV2qZnEPNEoJiPcquX2yW5pump) at 21:45:05 UTC.
- **8-Category Financials**: Fee revenue = 0.065181 SOL (USD 3.90); Gross sales = 67.803518370 SOL (USD 4,065.95, 14 sales incl. 49.9205 SOL dump sig 5byJRhCZKpRs9zMjs9qAqbmDxNade425A56Fto5kNhvhU6qin2kS45pivpKrZXwAa4kT6bZUx24VgJ85EGdh3Cz9); Acquisition cost = 22.00 SOL (USD 1,317.36 for 450,711,217.16 tokens); Expenses = 0.000320 SOL (USD 0.02); LP flows = 0; Realized PnL = +45.868368 SOL (+USD 2752.47); Unrealized = 0; Unattributed transfers = 0.

## 4. Market Integrity, Liquidity & Marketing (VERIFIED)
- **Concentration**: 707 unique wallets; Top 1 (Bwdh18..., +USD 2,796.42 PnL) = 31.36%, Top 5 = 87.06%, Top 10 = 91.63% (HHI = 0.1848). Three major post-migration buyers suffered -USD 4,912.49 combined realized losses.
- **Liquidity Collapse**: Despite 100% LP burn, pool SOL reserves collapsed -98.93% to 0.724 SOL (USD 87.09 symmetric depth / USD 43.55 quote side); price fell -98.68% from USD 75,202.06 peak mcap.
- **Marketing**: @CatilityCoin (created 2025-12-23, 22 followers), catility.lol returns HTTP 404 (Vercel DEPLOYMENT_NOT_FOUND), no Telegram/GitHub. Paid DEX Screener tokenProfile (19:37:55 UTC) and @GemChaserSOL paid signal (19:42:42 UTC) occurred after creator 49.92 SOL dump (19:34:20 UTC) and full exit (19:42:00 UTC).

## 5. Deliverables
- Excel (26 sheets, Persian RTL, 0 formula errors): excel/05_CATILITY_Forensic_Research.xlsx
- PDF Report (19 sections, Persian RTL, 10 pages): reports/05_CATILITY_Research_Report_FA.pdf
- Machine-readable datasets: processed/*.csv, processed/analysis_bundle.json, raw/tx_cache.jsonl.gz + raw/manifest.json