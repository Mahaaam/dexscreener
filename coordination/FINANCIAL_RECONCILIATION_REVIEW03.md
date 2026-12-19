# Independent Review 03 — Financial Reconciliation Corrections

Generated (UTC): `2026-12-19T23:24:41Z`  
Common Research Cutoff: `2026-12-19T21:56:00Z` (Unix `1797717360`)  
Arithmetic Standard: Exact integer lamports & 28-digit `Decimal` (zero estimation).  
Original local `raw/` and `processed/` datasets preserved untouched; pre-correction deliverables backed up to `/workspace/solana-intel/backups/pre-review03/`.  
`02-CHIPS`: Untouched (no financial reconciliation discrepancies raised).

---

## Master Summary Table (Old vs. Corrected)

| Token | Metric | Old Figure | Corrected Figure | Exact Delta | Status |
|---|---|---|---|---|---|
| **01-SixM** | Unclaimed Creator Fee Vault (`HxAWP6..`) at Cutoff | `57.099482445 WSOL` (`$3,445.38`, slot `483565421`) | **`54.075076475 WSOL`** (`$3,262.89`, slot `483559351`) | `-3.024405970 WSOL` (`-$182.49`) | `RECONCILED_EXACT_0_LAMPORTS_DIFF` |
| **03-SANTARALLY** | Verified SANTARALLY Creator Fee Revenue | `6.856958609 SOL` (`$410.92`) | **`1.009635623 SOL`** (`$60.44`) | `-5.847322986 SOL` (`-$350.48`) | `RECONCILED_EXACT_0_LAMPORTS_DIFF` |
| **03-SANTARALLY** | Creator Realized PnL | `66.018961956 SOL` (`$3,956.78`) | **`60.171638970 SOL`** (`$3,606.30`) | `-5.847322986 SOL` (`-$350.48`) | `RECONCILED_EXACT_0_LAMPORTS_DIFF` |
| **04-RUCKUS** | Streamflow Lock Expense (`5Wp8qAMV..`) | Recorded in metadata, `0` deducted | **`-0.215115225 SOL`** deducted | `-0.215115225 SOL` | `RECONCILED_EXACT_0_LAMPORTS_DIFF` |
| **04-RUCKUS** | Verified Creator Fees (RUCKUS-Only vs. Multi-Token Claims) | `4.298170197 SOL` (`$256.85`, all 7 claims) | **`2.213674207 SOL`** claimed net (`$132.46`) / **`2.219627946 SOL`** accrued (`$132.81`) *(excl. `2.084495990 SOL` prior-launch PF vault balance)* | `-2.084495990 SOL` | `RECONCILED_EXACT_0_LAMPORTS_DIFF` |
| **04-RUCKUS** | Creator Net Realized Cashflow | `4.633472697 SOL` (`$277.20`) | **`2.334081379 SOL`** (`$139.67`, RUCKUS-only) / **`4.418577369 SOL`** (`$264.38`, incl. all 7 multi-token claims) | `-2.299391318 SOL` (RUCKUS-only) / `-0.214895328 SOL` (all claims) | `RECONCILED_EXACT_0_LAMPORTS_DIFF` |
| **05-CATILITY** | Net Buy/Sell Wallet Change (Creator `CznPgJ..`) | `45.803198370 SOL` (`$2,748.59` CSV) / `45.87 SOL` (`$2,752.47` summary) | **`45.027240309 SOL`** (`$2,702.05`, exact 0-lamport match) | `-0.775958061 SOL` (vs CSV) | `RECONCILED_EXACT_0_LAMPORTS_DIFF` |
| **05-CATILITY** | Reconciled Creator Net PnL (Wallet-Only / Creator+Funder) | `45.87 SOL` (`$2,752.47`) | **`45.027235309 SOL`** (`$2,702.05` wallet-only) / **`47.752378548 SOL`** (`$2,865.34` incl. `2.725133239 SOL` CATILITY vault fees claimed by funder `DUcZCJLj..`) | `-0.842764691 SOL` (wallet-only) / `+1.882378548 SOL` (combined) | `RECONCILED_EXACT_0_LAMPORTS_DIFF` |

---

## Per-Token Forensic Breakdown

### 1. `01-SixM` — Historical Cutoff Vault Balance
- **Root Cause:** `raw/fee_vault_info.json` used a post-cutoff `getAccountInfo` snapshot at slot `483565421` (`57.099482445 WSOL`).
- **Exact Cutoff Proof:**
  - Last pre-cutoff tx touching `HxAWP6nxrbEZyFBmGVKB44VCe83zCgx2i5AArGeipkCk`: `XYPM22Z42Brr9nXc4ssJUeRG4dGr636NdFuUC2gwyTnVk9J5v5Qrr9ws4Q6wmFWnarJirm6tuH2V8JDZZ61bz85` (`2026-12-19T21:55:44Z`, slot `483559351`) -> `postTokenBalances = 54,075,076,475 lamports` (**`54.075076475 WSOL`**, `$3,262.89` at cutoff SOL/USD `$60.34`; `native_post = 54,075,830,950 lamports` incl. `754,475 lamports` rent-exempt reserve).
  - First post-cutoff tx touching `HxAWP6..`: `3ToExpx8PGSVmedfoqPmvKEMLSrvVV5ES1rdhgg7o6Cu1GHmmwKGBMLaCWWZcCQMnXDy2DTRLV8QMTmaSFTZHGKN` (`2026-12-19T21:56:03Z`, slot `483559439`) -> `preTokenBalances = 54,075,076,475 lamports` (exact boundary match = `True`, proving 0 lamports delta between `21:55:44Z` and `21:56:00Z`).
- **Claimed Creator Fees:** Unchanged at `103.841440889 SOL` (`$6,202.70`) strictly from SixM.

### 2. `03-SANTARALLY` — Deduplicated Creator Fee Attribution
- **Root Cause:** `scripts/05_forensic_analysis.py` (lines 220-243) looped over all 24 `sweep_creator_fee` event rows across 8 multi-pool crank transactions (re-processing multi-instruction txs 2-4x) and summed ALL positive WSOL/SOL account balance deltas in each transaction (sweeping in unrelated pools and protocol fee recipients), inflating creator fees to `6.856958609 SOL` (`$410.92`).
- **Corrected SANTARALLY-Only Creator Fees (`1,009,635,623 lamports` = `1.009635623 SOL`, `$60.44`):**
  1. **PumpSwap `SweepCreatorFee` from SANTARALLY Pool (`2h5bB7R3..`) -> Creator Vault ATA (`BtGu9prR..`)** — `752,838,843 lamports` (`0.752838843 SOL`, `$45.07`, 4 unique txs):
     - `2jUq7jiEqjuZuivWiLJ5g6jXLPZego2rSq23KYUQ3uCdQGd5A1pUjYyu6tVZ4rJHZfg2m1MvupwLXJHds2K2YV49` (`19:19:50Z`, ix 5): `0.328906623 SOL`
     - `5ByUvoWA2LmW1WUguK5YdJtgcWxC3NpkQztiZYDPzzjtYQkCcYjACDGizGNLT76yq4vwyvPPsUrCTMrtwb2SkEkN` (`19:24:54Z`, ix 2): `0.422415070 SOL`
     - `2QBgSt2var8CymJNxfVYU9o8QTbvBtGSML7XwSSa7mz5JHeWgqxnRGeqUh8qHPY3QCgPWJdJesaBTrRjZBapHB5o` (`19:33:41Z`, ix 2): `0.001347874 SOL`
     - `3hhJEi2onfo8yxbW9LzdrtjgGNjHfPJL4EXMCyAAaFvDEswCrfE5oqVKYpzHADf7Y8Y4ankUqqihU3yEBmgh2tu9` (`19:51:03Z`, ix 2): `0.000169276 SOL`
  2. **Pump.fun Bonding Curve `SweepCreatorFee` from SANTARALLY BC (`2tM6b7DD..`) -> PF Vault (`4MwyhDLm..`)** — `92,376,696 lamports` (`0.092376696 SOL`, `$5.54`, 1 tx):
     - `2DmdvgvPQdvHXUm9ndGQrHzoyJF1AvBHnsCXSu97BsXJ4NDAyvHU647ET1b42YTAgtxa6eaeAt5WtVwvT9tETe5g` (`19:20:04Z`, ix 5): `0.092376696 SOL`
  3. **Pump.fun Bonding Curve direct trade creator fee inflows** (15 SANTARALLY BC txs) — `164,420,084 lamports` (`0.164420084 SOL`, `$9.83`).
- **Excluded Non-SANTARALLY Crank Txs:** `54so9fnP..`, `4MdVcV4K..`, `5ekbLM6U..` (zero SANTARALLY creator fees; only protocol fee sweeps from SANTARALLY pool and unrelated pools' creator fees).
- **Corrected Creator Realized PnL:** `89.162753346 + 1.009635623 - 29.999999999 - 0.000750 = 60.171638970 SOL` (`$3,606.30`).
- **Corrected SANTARALLY-Only Protocol Fee Sweeps:** `0.174434947 SOL` (down from `7.649485173 SOL`).

### 3. `04-RUCKUS` — Streamflow Lock Expense & Fee Attribution
- **Streamflow Lock Transaction (`5Wp8qAMVqPfjVgpM6Eh9CHfctTPmA76A3PPtZ6TsJygMaXKbbHtyrJVmLG9RwyU72JM5KeZgNGo27dpwkrp1WHhQ`, `18:56:27Z`, slot `483509672`):**
  - Exact creator wallet outflow: **`-215,115,225 lamports` (`-0.215115225 SOL`)** to lock `17,085,000` RUCKUS.
  - Breakdown: `213,172,400 lamports` (`0.213172400 SOL`) Streamflow protocol/stream account `D9gBf2..` + `754,475 lamports` (`0.000754475 SOL`) escrow ATA rent `DLdUya..` + `767,350 lamports` (`0.000767350 SOL`) metadata/fee account `7NvRtF..` + `421,000 lamports` (`0.000421000 SOL`) tx fee = `215,115,225 lamports` exact.
- **Creator Fee Attribution Audit:**
  - All 7 `CollectCreatorFee`/`CollectCoinCreatorFee` claims totaled `4.298170197 SOL` net (`4.298205197 SOL` gross minus `0.000035 SOL` claim tx fees): `2.569839137 SOL` from Pump.fun vault `BdevdsVh7h..` + `1.728366060 SOL` from PumpSwap vault ATA `FmdqPeSn..`.
  - Strictly RUCKUS-only inflows observed on-chain <= cutoff:
    - RUCKUS Bonding Curve (`87sgSNfL..`) -> `BdevdsVh7h..`: **`0.485343147 SOL`** (52 txs, incl. `0.402820938 SOL` swept in `CYsNdwa4..`).
    - RUCKUS PumpSwap Pool (`81sjhRP2..`) -> `FmdqPeSn..`: **`1.734284799 SOL`** (284 transfers; `1.728366060 SOL` claimed across the 7 claims, leaving `0.005918739 SOL` unclaimed post-last-claim <= cutoff).
    - **Strictly RUCKUS-only claimed net:** **`2.213674207 SOL`** (`$132.46`); **total RUCKUS-only accrued <= cutoff:** **`2.219627946 SOL`** (`$132.81`).
    - **Non-RUCKUS / prior-launch balance inside the 7 claims:** **`2.084495990 SOL`** (pre-existing Pump.fun vault balance from prior launches, incl. `102 lamports` from mint `A5i3ZkWw..` in `CYsNdwa4..` IX[1]).
- **Lamport-Exact Cashflow Reconciliation (zero double-counting of tx fees):**
  - `5 Sells (+4.389094585) + 7 Buys (-4.052724840) + Streamflow Lock (-0.215115225) + 3M Direct Transfer (-0.000847348) = +0.120407172 SOL`
  - `+ Strictly RUCKUS-only claimed fees (+2.213674207 SOL)` = **`+2.334081379 SOL` (`$139.67`)**
  - `+ All 7 multi-token vault claims (+4.298170197 SOL)` = **`+4.418577369 SOL` (`$264.38`)**

### 4. `05-CATILITY` — Exact Reconciliation to `45.027240309 SOL`
- **Independently Observed Net Buy/Sell Wallet Change:** **`45,027,240,309 lamports` = `45.027240309 SOL` (`$2,702.05`)** across 1 buy + 14 sells:
  - **1 Buy (`koRRKNVU..`):** `-22.053820400 SOL` (`-$1,320.58`) = `-21.897650173` bonding curve deposit `-0.103209877` Pump.fun buy protocol fee `-0.050000000` Jito priority tip (`DfXygSm4..`) `-0.002930350` mint/BC/ATA rent `-0.000030000` tx fee (`-0.053820400 SOL` vs old nominal `22.00 SOL`).
  - **14 Sells:** `+67.081060709 SOL` (`+$4,022.63`) = `+67.803518370` gross swap output `-0.486407770` PumpSwap creator fee (to `BUaauxyz..`) `-0.236597241` Pump.fun/PumpSwap protocol fees `-0.000220000` tx fees `+0.000767350` ATA close rent refund (`-0.722457661 SOL` vs old gross `67.803518370 SOL`).
  - **Check:** `+67.081060709 - 22.053820400 = +45.027240309 SOL` (**0 lamports diff**).
- **Additional Revenues & Expenses Separately Itemized:**
  - `SweepCreatorFee` tx (`3Z7NUfXW..`) paid by creator: **`-0.000005000 SOL`** (`-5,000 lamports` tx fee).
  - `CollectCreatorFee`/`CollectCoinCreatorFee` claim tx (`mvfxmi9g..`): **`+0.000010000 SOL`** (`+10,000 lamports` net to creator wallet `CznPgJ..`), while **`+4.828236068 SOL`** was claimed from vaults `64pMeh4N..` (`0.607919654 SOL`) and `BUaauxyz..` (`4.220331414 SOL`) directly to the creator's master funder wallet `DUcZCJLj8mbqLV58TzdfFrVAdeNoTKwAu5ykRt3RysRZ`!
  - Strictly **CATILITY-attributed creator fees** accrued into those vaults <= cutoff: **`2.725133239 SOL`** (`$163.29` = `0.340438879 SOL` Pump.fun BC across 22 txs + `2.384694360 SOL` PumpSwap pool across 672 txs).
- **Exact Reconciliation Equation:**
  - **Creator-Wallet-Only Net PnL:** `45.027240309 - 0.000005000 = 45.027235309 SOL` (`$2,702.05`)
  - **Creator + Funder Combined CATILITY Net PnL:** `45.027240309 + 2.725133239 - 0.000005000 + 0.000010000 = 47.752378548 SOL` (`$2,865.34`)
