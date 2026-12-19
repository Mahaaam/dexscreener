# Phase 01 Cross-Token Comparative Forensic Analysis — Findings (Schema v1.2.0)

- **Tokens Analyzed (5)**: SixM (VERIFIED_PARTIAL), CHIPS (VERIFIED_COMPLETE), SANTARALLY (VERIFIED_COMPLETE), RUCKUS (VERIFIED_PARTIAL), CATILITY (VERIFIED_COMPLETE)
- **Locked Common Cutoff**: 2026-12-19T21:56:00Z | 2026-12-20T01:26:00+03:30 (Tehran) | Unix 1797717360
- **Post-Cutoff Exclusion**: Verified across all 5 tokens (2,879 SixM + 13 CHIPS + 33 RUCKUS = 2,925 post-cutoff signatures strictly excluded).

## 1. Universal Official PumpSwap Protocol Boost Discovery (VERIFIED_FACT — Review 02)
- All 5 tokens executed init_boost (8ce9215e845ac28f) at PumpSwap migration, funding dedicated boost vaults with virtually identical reserves (17.584505 to 17.585260 SOL, ~$1,051-$1,054).
- Total across all 5 tokens: 87.923277 SOL ($5,258.50) across 146 succeeded boost_buy_and_burn (694406af000723a2) transactions, burning 216,631,356.37 tokens (1.57% to 8.24% of 1B supply).
- 5 of 5 boost vaults are exhausted (0 lamports remaining) and closed on-chain.
- Protocol buybacks accounted for 0.10% (SixM) to 3.47% (CATILITY PumpSwap) of observed volume and are strictly separated from creator investment, organic trading, and DEX Screener paid advertising.

## 2. Creator Monetization Divergence & Serial Deployers (VERIFIED_FACT)
- Fee-Only Model (SixM): Creator FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz sold 0 tokens (locked 10,000,000 SixM in escrow 8torN9gKpYwwwmm9SShYCRUfyChhnWJLJVKTfesJ3eXj), sweeping 103.8414 SOL ($6,202.70) in verified SixM-only fees plus 54.075076475 WSOL ($3,262.89 at cutoff) unclaimed.
- Extractive Dump Models (CHIPS, SANTARALLY, RUCKUS, CATILITY): All 4 collapsed tokens saw rapid creator dumps (CHIPS 100% in 29s for +$187.87 + $416.16 fees; RUCKUS 93% in 29s - 0.2151 SOL Streamflow + $132.46 RUCKUS-only fees = +$139.67 [+$264.38 all-7-claims]; CATILITY 45.07% supply dumped in 17m for +$2,702.05 wallet-only / +$2,865.34 creator+funder combined; SANTARALLY 53.32% supply dumped across 46 sells + $60.44 fees = +$3,606.30).
- Serial Deployers: 3 of 5 creators (SANTARALLY, CATILITY, RUCKUS) are verified serial deployers, led by CATILITY creator (16 launches on Dec 19 funded 1s prior by DUcZCJLj8mbqLV58TzdfFrVAdeNoTKwAu5ykRt3RysRZ) and SANTARALLY creator (19,709 historical txs, 10 other mints in 24h).

## 3. 100% LP Lock/Burn Myth vs Liquidity Collapse (VERIFIED_FACT)
- All 5 pools had 100% LP locked/burned, yet 4 of 5 collapsed via net selling (CHIPS -87.98%, RUCKUS -65.12%, SANTARALLY -98.01%, CATILITY -98.93% liquidity; -84.23% to -98.68% mcap drawdown).
- Only SixM grew liquidity +276.98% ($8,277.59 -> $31,204.80) and recovered to ~$200,338 mcap at cutoff.

## 4. Equivalent Elapsed-Time Windows (VERIFIED_FACT)
- Post-migration volume front-loading: SANTARALLY (99.88%) and CATILITY (99.87%) generated virtually their entire lifetime PumpSwap volume within the first 15 minutes; CHIPS (89.09%). By contrast, SixM generated 51.88% of its $1,048,112.72 PumpSwap volume after minute 15.

## 5. Evidence-Tier Boundaries (SUPPORTED / HYPOTHESIS / MISSING)
- Supported: Fee-aligned creator incentives correlate with survival; paid DEX Screener profiles and X calls on CATILITY and SANTARALLY acted as exit liquidity around/after creator dumps.
- Unverified Hypothesis: Potential off-chain coordination between creators and top early wallets (e.g., SANTARALLY 7s graduation co-buyer CekgnQ8u..., CATILITY top-5 wallets at 87.06% volume).
- Missing Information: Off-chain USD amounts paid for DEX Screener Enhanced Token Profiles & X KOL calls (UNKNOWN; DEX Screener Boosts = 0 across all 5 tokens); full transaction-level swap decoding for all 189,198 succeeded SixM txs and 74,215 RUCKUS bonding-curve txs (NOT AVAILABLE over free public RPC).
