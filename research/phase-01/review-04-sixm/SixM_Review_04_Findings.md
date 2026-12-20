# Phase 01 — Review 04: SixM Complete Trade & Wallet Forensic Findings

- **Status:** `VERIFIED_COMPLETE`
- **Token:** `SixM` (`HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump`)
- **Venues:** Pump.fun Bonding Curve (`HgrfaPJm1Mjp1q4BbhGmC3hNMZXkDp39kDGvq8YaHMya`) -> PumpSwap Pool (`5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts`)
- **Creator:** `FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz`
- **Common Research Cutoff:** `2026-12-19T21:56:00Z` (`2026-12-20T01:26:00+03:30` Tehran / unix `1797717360` / slot `483559351`)
- **RPC Extraction Cost:** `$0.00` (100% free public Solana RPCs: publicnode, zan, pocket, mainnet-beta; 1,306 already-cached OK txs reused without re-downloading)

---

## 1. Data Coverage & Independent Volume Reconciliation

| Metric | Value | Notes |
|---|---|---|
| Total On-Chain Signatures <= cutoff (Union) | **419,983** | PumpSwap 388,726 + Bonding Curve 31,222 |
| Failed Transactions (err != None) | **230,750** | Excluded pre-fetch (0 executed volume) |
| Unique Succeeded Signatures (err == None) | **189,233** | PumpSwap 170,389 + Bonding Curve 18,809 |
| Succeeded Transactions Fetched & Parsed | **189,233** (100.0000%) | Missing/unfetched: **0** |
| Normal Market Swaps Recovered (BUY + SELL) | **26,273** | PumpSwap 25,456 + Bonding Curve 817 |
| Unique Normal Trading Wallets | **4,473** | Expanded from 372 in Phase 01 sample (1.73% -> 100.16% PumpSwap coverage) |
| Recovered PumpSwap Normal Volume (USD) | **$1,049,768.88** | **100.16%** of GeckoTerminal 1m OHLCV ($1,048,112.72) |
| Recovered Bonding Curve Normal Volume (USD) | **$36,116.12** | Pre-graduation Pump.fun volume |
| Total Recovered Normal Volume (USD / SOL) | **$1,085,884.99** (18,170.1708 SOL) | DexScreener 24h snapshot benchmark: $961,724.74 |
| Excluded: Protocol Boost (boost_buy_and_burn) | **28 txs / $1,048.42** (17.584505 SOL) | 15,686,676.45 SixM burned; strictly separated |
| Excluded: NOOP / Zero-Delta Probe Transactions | **162,843** | Includes 10,531 txs invoking MEV probe GcKJeQNP... |
| Excluded: Direct Transfers / Liquidity / Fee Claims | **126** transfers, **1** liq, **37** fee | Strictly excluded from normal swap volume |

**Reconciliation Note:** Minor single-digit percentage differences vs GeckoTerminal (100.16%) reflect minute-candle SOL/USD pricing (Coinbase 1m close vs GeckoTerminal tick pricing) and whether GeckoTerminal includes/excludes PumpSwap LP/protocol fee legs or the $1,048 Protocol Boost buybacks.

---

## 2. Market Health, Volume Origin & Cohort Breakdown

- **Wallet Breadth:** 4,473 unique wallets executed 26,273 normal swaps.
- **Volume Concentration:** Top 10 wallets account for **18.08%** of normal volume; Top 50 wallets account for **33.79%**.
- **Automated / Bot / MEV Share:** Wallets tagged MEV_SAME_TX_ARB, HIGH_FREQ_BOT_SUSPECTED, or CROSS_TOKEN_BOT_SUSPECTED account for **$237,750.38** (**21.89%**) of normal volume.
- **Round-Trip Symmetry (>= 10 trades & buy/sell symmetry >= 0.85):** 261 wallets generated **$330,974.77** (**30.48%**) of normal volume.
- **Synchronized Slot Co-Trading:** 200 active wallet pairs co-traded in the exact same slot on the same side >= 5 times (documented in Wallet_Linkage_And_Creator).

| Cohort / Role | Wallets | Trades | Volume (USD) | Vol Share | Net Capital Flow (USD) | Known Realized PnL (USD) |
|---|---:|---:|---:|---:|---:|---:|
| RETAIL | 3,923 | 11,174 | $469,190.44 | 43.21% | $-30,689.63 | $28,785.52 (3,490 wallets) |
| ACTIVE_TRADER | 507 | 9,573 | $368,872.14 | 33.97% | $19,439.68 | $48,574.49 (476 wallets) |
| HIGH_FREQ_BOT_SUSPECTED | 40 | 3,812 | $137,745.76 | 12.69% | $4,108.01 | $4,619.33 (30 wallets) |
| CROSS_TOKEN_BOT_SUSPECTED | 1 | 1,667 | $100,004.61 | 9.21% | $-16,233.15 | $0.00 (0 wallets) |
| WHALE | 1 | 46 | $10,055.05 | 0.93% | $419.90 | $419.90 (1 wallets) |
| CREATOR | 1 | 1 | $16.98 | 0.00% | $-16.98 | $0.00 (1 wallets) |

> **Methodology Warning (Net Capital Flow vs Realized PnL):** net_capital_flow = sell - buy is raw cashflow and is **NOT** realized profit. A wallet that buys 10,000 USD and holds its tokens at cutoff shows -10,000 USD net capital flow and 0.00 USD realized PnL (OPEN_POSITION_ONLY). Realized PnL is computed strictly via FIFO on matched bought-and-sold tokens; wallets selling tokens whose acquisition cost was not observed in normal swaps are explicitly labeled UNKNOWN_MISSING_COST.

---

## 3. Top 15 Wallets by Normal Trading Volume

| # | Wallet | Role | Trades (B/S) | Volume (USD) | Share | Net Cashflow (USD) | Realized PnL (USD) |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | `ARu4n5mFdZogZAravu7CcizaojWnS6oqka37gdLT5SZn` | CROSS_TOKEN_BOT_SUSPECTED | 1,667 (994/673) | $100,004.61 | 9.21% | $-16,233.15 | UNKNOWN (UNKNOWN_MISSING_COST) |
| 2 | `kEFiAX3jo5NmemysQov342TZ9mGh6yp92GDRjhA8XDf` | HIGH_FREQ_BOT_SUSPECTED | 134 (67/67) | $15,743.97 | 1.45% | $183.07 | 183.07 (FULL_ROUND_TRIP) |
| 3 | `GoneDviiDx7cnXg3e72LMJh6a2k3NZPpr3i7eMJoJUTu` | HIGH_FREQ_BOT_SUSPECTED | 279 (24/255) | $13,856.04 | 1.28% | $1,040.51 | 1040.51 (FULL_ROUND_TRIP) |
| 4 | `nnnBBfAqeTnJgxMjNgUGquNFSYnw5CbcpemU89tznUj` | HIGH_FREQ_BOT_SUSPECTED | 126 (63/63) | $12,053.92 | 1.11% | $46.45 | 46.45 (FULL_ROUND_TRIP) |
| 5 | `sssssv2ivFNk1ogpBnEkcijSHzvib5vKfhiJMhRT2NT` | HIGH_FREQ_BOT_SUSPECTED | 149 (93/56) | $11,936.05 | 1.10% | $244.56 | 244.56 (FULL_ROUND_TRIP) |
| 6 | `68AESPjosEzXHTY3v2krAQfqy2WjeKCT5PVdqkpGvwfF` | WHALE | 46 (23/23) | $10,055.05 | 0.93% | $419.90 | 419.90 (FULL_ROUND_TRIP) |
| 7 | `ETjzeiEVxMW96svTQbn3wx148qc466uobS8c8xxTwysr` | HIGH_FREQ_BOT_SUSPECTED | 102 (51/51) | $9,226.20 | 0.85% | $111.31 | UNKNOWN (UNKNOWN_MISSING_COST) |
| 8 | `7NxRKVgvtPoj7QBpcJ7PG7EgHqEonQ2Cz9uGQb9D2k9Z` | HIGH_FREQ_BOT_SUSPECTED | 80 (40/40) | $9,225.76 | 0.85% | $223.11 | UNKNOWN (UNKNOWN_MISSING_COST) |
| 9 | `93Hobd4ihEZwKtQQnaaB8wtXPZUodVysxMpDsGjx8Cfr` | ACTIVE_TRADER | 45 (19/26) | $7,253.30 | 0.67% | $-32.12 | 132.61 (PARTIAL_REALIZED) |
| 10 | `7ZyvHRoK1pdgchs2C3i5fBTgatfQaeCUMETHHqjLUVKU` | HIGH_FREQ_BOT_SUSPECTED | 95 (63/32) | $6,968.52 | 0.64% | $424.31 | 424.31 (FULL_ROUND_TRIP) |
| 11 | `4nwfXw7n98jEQn93VWY7Cuf1jnn1scHXuXCPGVYS9k6T` | ACTIVE_TRADER | 20 (11/9) | $6,899.57 | 0.64% | $1,273.75 | 1273.75 (FULL_ROUND_TRIP) |
| 12 | `AM1ksSyoYnpDhDEPjWry6tKGQ8KKyQhECKXqzgE5X8sr` | ACTIVE_TRADER | 45 (23/22) | $6,875.58 | 0.63% | $-7.23 | 131.68 (PARTIAL_REALIZED) |
| 13 | `2yDEStr5muT5f11k8PUZTgbpMt77LQ8CVf4DEzSNA4ia` | ACTIVE_TRADER | 26 (12/14) | $6,139.09 | 0.57% | $177.18 | 177.18 (FULL_ROUND_TRIP) |
| 14 | `BANGeR3NupnmTsLE6jfBAQ8bjaeUGhEEiBS4S7WQPUMP` | ACTIVE_TRADER | 26 (11/15) | $5,807.84 | 0.53% | $103.53 | 103.53 (FULL_ROUND_TRIP) |
| 15 | `33xTmS8ZSEkNH4oXZZapDwJUGd4YU8bHkELaRGLyekvk` | HIGH_FREQ_BOT_SUSPECTED | 96 (48/48) | $5,555.19 | 0.51% | $199.72 | 199.72 (FULL_ROUND_TRIP) |

---

## 4. Creator Behavior & CROSS_TOKEN_BOT_SUSPECTED Separate Reporting

### SixM Creator (`FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz`)
- Confirmed **0 creator token sells** on Bonding Curve or PumpSwap up to cutoff (consistent with Phase 01 & Review 03). Creator monetization occurred strictly through PumpSwap creator fee accrual (103.841440889 SOL claimed + 54.075076475 WSOL historical cutoff vault balance).

### Mandatory Cross-Token Bot Exception (`ARu4n5mFdZogZAravu7CcizaojWnS6oqka37gdLT5SZn`)
- **Label:** `CROSS_TOKEN_BOT_SUSPECTED`
- **Treatment:** All trades are **retained** in SixM raw data and real market volume calculations, and **reported separately** from creator behavior across all five Phase 01 tokens. No independent on-chain evidence links this wallet to any of the five token creators; it exhibits classic multi-launch automated/MEV trading behavior across unrelated Pump.fun/PumpSwap launches.

| Token Dataset | Buys | Sells | Total Trades | Volume (USD) | Net Flow (USD) | Status / Realized PnL |
|---|---:|---:|---:|---:|---:|---|
| **01-SixM (Review 04 Full)** | 994 | 673 | **1,667** | **$100,004.61** | $-16,233.15 | UNKNOWN (UNKNOWN_MISSING_COST) |
| 01-SixM (Phase 01 Old Sample) | 23 | 20 | 43 | $1,810.85 | $728.43 | Separated (`CROSS_TOKEN_BOT_SUSPECTED`) |
| 02-CHIPS | 92 | 92 | 184 | $7,854.62 | $-274.56 | Separated (`CROSS_TOKEN_BOT_SUSPECTED`) |
| 03-SANTARALLY | 5 | 5 | 10 | $62.61 | $-51.81 | Separated (`CROSS_TOKEN_BOT_SUSPECTED`) |
| 04-RUCKUS | 36 | 44 | 80 | $2,537.88 | $799.56 | Separated (`CROSS_TOKEN_BOT_SUSPECTED`) |
| 05-CATILITY | 5 | 4 | 9 | $77.98 | $-77.10 | Separated (`CROSS_TOKEN_BOT_SUSPECTED`) |

---

## 5. Remaining Technical Limitations & Verification Verdict

- **Shortfall:** 0 out of 189,233 succeeded signatures (0.0000%) were unresolved on free RPCs.
- **Off-Chain Transfers:** Wallets that received SixM tokens via direct SPL transfer (rather than a swap) and later sold them have unobserved cost basis and are transparently marked UNKNOWN_MISSING_COST rather than assigned fabricated PnL.
- **Final Verdict:** **`VERIFIED_COMPLETE`**
