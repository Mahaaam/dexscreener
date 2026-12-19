# SOL-Research-04: RUCKUS Forensic Research Findings (Schema v1.2.0)

- **Token**: Ruckus (`RUCKUS`) | **Mint**: `9uNx3spzxySEvdqaBcVjuB46weTAruskQUKVkxyXpump` (SPL Token-2022, 6 decimals)
- **Canonical PumpSwap Pool**: `2urcbyRgXM94z44ZCmgmUqJULHFkPeQGu4jEoP22M7vW`
- **Bonding Curve PDA**: `87sgSNfLUsou7tAsY6AXtRXtZNypBvttr5Za3pNcENqv`
- **Verified Creator**: `EArQZbNCTQ8JDHNbCsoFVJK9qESqeiHguGtTSuT8kAXR`
- **Common Cutoff**: `2026-12-19T21:56:00Z` (`2026-12-20T01:26:00+03:30` Tehran | Unix `1797717360`)
- **Completion Classification**: `VERIFIED_PARTIAL` (100% VERIFIED_COMPLETE for PumpSwap pool & Creator; systematic sample for mid-Bonding-Curve)

## 1. Key Verified Findings
1. **Creation & Immediate Creator Dump (`VERIFIED`)**: Created at `18:25:58Z` (slot `483501240`, tx `4GovXCdHJNbfUxxpUMzv9kpU6DcbL1cvzPL9g7d4JmDYv9v1RXqaa62ZxKGydCQcesWQt5mNfocqmwdzPa8U1PRx`) via uXento (`discord.gg/uxento`) 44 seconds after `@sunshinenath0` promised a CTO/hold on X. Creator bought `96,449,438.14 RUCKUS` (9.645%) for `3.0360 SOL`, then sold `89,667,837.02 RUCKUS` (93%) within 29 seconds across 5 `SellV3` txs for `4.3891 SOL` ($264.09).
2. **Bonding Curve No-Op Bot Discovery (`VERIFIED`)**: Of 74,215 bonding-curve-only mint signatures over 86.4 min, systematic sampling (2,996 succeeded txs) proved **87.6%** were custom MEV/arb probe programs (`GcKJeQNPbM1TmLo5EYj3bLanbnHWHgvTZjfbzK5VgjNc` & `8Tww5R7ZqEH1YNULRsPfhodvpePaeWSj7LiQnSiQ413y`) with **99.89% zero token balance change**.
3. **Migration & Official PumpSwap Protocol Boost (`VERIFIED`)**: Migrated at `19:52:21Z` (slot `483525110`, tx `NQs5NyyeZpfzxoSeEGsuE8zwuuvZ9ffjRn66nAjaowyWz2CDmMrGDbbG8Z45BbWWeoDtXoFrGBkwK6fYacfmxQu`). `85.0725 SOL` drained from Bonding Curve: `67.4730 SOL` + `206.74M RUCKUS` -> PumpSwap Pool LP (100% locked/burned), and **`17.584505690 SOL`** -> Protocol Boost Vault (`DzrHx9sWkiTvCoYiySXbyr3f4XocHWR5YgrYM81KwMwk`) via `init_boost` (`8ce9215e845ac28f`). Exactly **29 `boost_buy_and_burn`** (`694406af000723a2`) events spent all `17.5845 SOL` ($1,051.77, **2.49%** of total PumpSwap volume) and burned **`52,371,876.126833 RUCKUS`** (5.237% of supply), reconciling to current supply `947,628,123.873166`. Boost vault is now **CLOSED (0 balance)**.
4. **PumpSwap Complete Market Activity & Reconciliation (`VERIFIED`)**: 100% of all 3,358 succeeded pool txs <= cutoff decoded -> **1,786 regular swaps** (990 buys, 796 sells) = `689.8790 SOL` ($41,282.47), exceeding DexScreener's 1,602 swaps ($36,413.28) by +184 swaps (+11.5%). Total incl. boost = $42,334.24. Zero trades exceeded $500.
5. **Creator Financials (`VERIFIED`)**: Gross sales `4.3891 SOL` ($264.09), Official creator fee claims (7 txs) `4.2982 SOL` ($256.85), Acquisition costs `4.0520 SOL` ($243.63), Net realized cashflow incl. fees **`+4.6335 SOL` (+$277.20)**. Also locked `17,085,000 RUCKUS` in Streamflow (`DLdUya4PypcwS2G1yyMSqoP6uJ2cvHBnFpBeEnfq1DeT`) and transferred `3,000,000 RUCKUS` to `BuKqctfDskAcmz9XTHqcjxm6rfWhroKUNAr4jHHeWeuh`.
6. **Market Deterioration (`VERIFIED`)**: Peak Market Cap $25,484.23, Max Drawdown -84.23%, Liquidity fell -65.1% ($8,076.51 -> $2,817.29) purely from net selling; activity collapsed to 3 trades in the final 10 minutes before cutoff.

## 2. Deliverables
- Excel (26 sheets, Persian RTL): `excel/04_RUCKUS_Forensic_Research.xlsx`
- PDF Report (Persian RTL): `reports/04_RUCKUS_Research_Report_FA.pdf`
- Processed datasets: `processed/` (`all_events.csv`, `pumpswap_swaps.csv`, `protocol_boost_events.csv`, `wallets_summary.csv`, `creator_ledger.csv`, `timeline_a_b.csv`, `minute_analysis.csv`, `analytics_summary.json`)
- Raw compressed cache & SHA-256 manifest: `raw/tx_cache.jsonl.gz`, `raw/manifest.json`
