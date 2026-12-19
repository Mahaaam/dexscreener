# SOL-Research-02 — CHIPS Independent Forensic Research Findings (Phase 01, Schema v1.2.0)

- **Token:** CHIPS (EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump, SPL Token-2022, 6 decimals)
- **Canonical PumpSwap Pool:** q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a (Additional dust pool: Meteora 27MGSbZMDr3A6GX6vgNoVLGBD7S4ciUeW4yiJ1Qsv4xF, liq 0.39 USD)
- **Bonding Curve PDA:** GFxEJS3njhzXW3nBstugP2JaJpdjAB5t6F41QxzhDoMk
- **Verified Creator:** 6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o
- **Fee Sharing Config:** 4xTKE3E1zaW6QwzstcMZJuqbzbLqbJvzW4dUbY4twUXm
- **Disclosed Website Treasury:** 9m83NDPUrYXomrE2X3ipPugn1x15ZRprcKJzjtdtYjVj (https://weshipchips.fun/)
- **PumpSwap Protocol Boost Vault:** 8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d (WSOL: 3nux5AHJAPBfKGafDDGTMHh89zyqQQkB3f8MUWfZbken)
- **Common Cutoff:** 2026-12-19T21:56:00Z | Tehran 2026-12-20T01:26:00+03:30 | Unix 1797717360
- **Completion Classification:** VERIFIED_COMPLETE (100.00% of 25,949 successful pre-cutoff txs decoded; 0 nulls; 0 fetch errors; 0 unknown discriminators; 13 post-cutoff txs excluded)

## Key Verified Findings
1. **Launch & 29-Second Creator Dump (VERIFIED):** Created at 2026-12-19T19:10:44Z (slot 483513625, tx v1 34GT2zTgzeA1dcUB9jku4wmMuEgAGBDeYWf5H8mJMsNLt2Kq53oBt9ePHFWqYnaVRy2uTW6srZ4FkrrVzPihtvsn). Creator bought 34,612,903.225805 CHIPS (3.4613% of 1B supply) for 1.000860 SOL (1.027985 SOL incl. fees/rent), immediately set up FeeSharingConfig (onruKrYg...) in the same slot, and sold 100% of holdings 27-29s later via GMGN (2uWAQe1z..., 2kMmgvcW...) for 4.239436 SOL gross (4.174738 SOL net), realizing **+3.1421 SOL (+187.87 USD, +304% ROI)**. Creator holds 0 CHIPS at cutoff.
2. **Migration & PumpSwap Protocol Boost (VERIFIED — Independent Review 02):** Graduated in 357s (5m 57s) at 2026-12-19T19:16:41Z (slot 483515267, sCVedZWY...). 96.7740 SOL exited the bonding curve: 79.1745 SOL + 181,735,050.75 CHIPS seeded PumpSwap (9,462.94 USD initial liquidity), and **17.584505803 SOL (1,050.85 USD)** funded the **PumpSwap Protocol Boost Vault** via init_boost (8ce9215e845ac28f). Over 5m 26s (19:16:43Z-19:22:09Z), 30 boost_buy_and_burn (694406af000723a2) executions spent **17.584506 SOL (1,052.55 USD)**, burned **82,408,207.067629 CHIPS (8.2408% of initial supply)**, and exhausted the vault to **0 SOL / 0 WSOL** on-chain. Protocol buybacks represented **1.49%** of PumpSwap volume (0.80% of total volume). Combined with 5 tiny user burns (277.198303 CHIPS), reconstructed cutoff supply (917,591,515.734068) matches live RPC to 6 decimal places.
3. **Trading Activity & DEX Screener Reconciliation (VERIFIED):**
   - Total pre-cutoff signatures: **54,313** (25,949 succeeded, 28,364 failed [52.2%]; 20,167 of succeeded txs [77.7%] were zero-event MEV/arb no-op probes).
   - Combined verified swaps (incl. protocol): **5,721** (131,093.59 USD, 2,191.84 SOL) across **1,413 unique wallets** (Top-10 volume share: 17.66%, Gini: 0.7417).
   - Combined verified swaps (excl. protocol buybacks): **5,691** (130,041.07 USD, 2,174.26 SOL).
   - PumpSwap excl. protocol: **3,443 swaps** (69,612.89 USD) vs DexScreener snapshot (3,176 swaps, 64,159.90 USD — 108.4% on-chain recovery). Bonding curve: **2,248 swaps** (60,428.18 USD).
4. **Market Deterioration (VERIFIED):** Peak market cap 34,041.64 USD at 19:17:07Z (26s post-migration); max drawdown **-94.91%**; PumpSwap SOL reserve fell **88.1%** from 79.17 SOL (9,462.94 USD) to 9.42 SOL (1,137.14 USD real 2x SOL liquidity at cutoff).
5. **Marketing vs Reality (SUPPORTED):** @WeShipChips posted 31s pre-mint and announced 'd3x paid.' at 19:18:15Z (exact spend UNKNOWN; DEX Screener boosts = 0). weshipchips.fun reports claimedSol=0 and one manual 0.505956 SOL deposit used for a 21.75 USDC SP3ND order (3zQ9AZ7M...) to a private recipient in Santa Clara, not NVIDIA HQ.
