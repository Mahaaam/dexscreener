# SixM (SOL-Research-01) — Independent Forensic Research Findings

- **Token**: SixM (`HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump`), Token-2022 (`TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`), 6 decimals
- **Canonical PumpSwap Pool**: `5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts` (100% LP locked/burned per RugCheck)
- **Locked Common Cutoff**: `2026-12-19T21:56:00Z` (`2026-12-20T01:26:00+03:30` Tehran | Unix `1797717360`)
- **Completion / Data Quality Classification**: `VERIFIED_PARTIAL`

## Key Verified Findings
1. **Verified Creator & Zero Creator Token Sales (`VERIFIED`)**:
   - Real creator wallet: `FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz` (creation tx `2p7uyEd4USsR3Ld1ceucgsvo2dC1PFFwFxu3p8xVG7FubYVDvmVwNgoYzJ19XdmAo63svKJ5Zti1j7KEzjPpKPsc`, slot `483501476`, `2026-12-19T18:26:50Z`). RugCheck erroneously displayed Fee Sharing Config PDA `G5qPNJkmgu4eKUTQuwgNicCxPBmKwk6uwMkpvobXrhCp` as creator.
   - Creator bought `10,000,000 SixM` (1.0% supply) for `0.283080182 SOL`, transferred `9,999,999.999999 SixM` to self-owned escrow/lock account `8torN9gKpYwwwmm9SShYCRUfyChhnWJLJVKTfesJ3eXj` (`5n9KwX1dJ13t3e3vzHv8ebPe17vuwRVHZSrK1xB4LzgYenPAAjGTH6mZm6kQW87b71sJZaM8hxAxAGmwF4VTUkuW`) at `18:33:05Z`, and executed **0 token sales** prior to cutoff.
2. **Verified Creator Fee Revenue (`VERIFIED`)**:
   - Same-slot `CreateFeeSharingConfig` (`3sMoY4YvH25BhQoqBnWCcucKPrNxftarrd2rjKsQtsBW8ecrRAMabaSzwmuvzj7a7jMENLhze3k1AcVLejUFETjH`) routed fees to shared Social Fee PDA `FL8qnATMjjXbjDeYxUE3DdSDsXhmwMwKgkCnJGrJvDNN`.
   - Strictly SixM-only fee sweeps (7 txs): **`103.841440889 SOL`** (**`USD 6,202.70`**), claimed by `De5f1AYp4Kj6JGvHf81RFXUCzwxrgYZbjmJTbhr5rEA5`. Excluded `8.915610653 SOL` from other tokens sharing the same PDA.
   - Additional **`57.099482445 SOL`** observed unclaimed in PumpSwap creator fee vault `HxAWP6nxrbEZyFBmGVKB44VCe83zCgx2i5AArGeipkCk` (slot `483565421`).
3. **Official PumpSwap Protocol Boost (`VERIFIED` — Independent Review 02)**:
   - Migration tx `5AUSdEKtwpZAoxhJ1SNfbY9Gc34wnthnbtSQcyYMZw5yQSGZQXDpFbraVkp7CXGgxmpXFdqTdE46nUs2DaWsgx8Q` (`18:41:06Z`, 856s post-creation) executed `MigrateV2` + `CreatePool` + `InitBoost`, sending `69.501142452 SOL` + `201,923,718.164176 SixM` to PumpSwap and **`17.585259958 SOL`** to Protocol Boost Vault `J8wnTWwbUnP2CAmPo7x1oe9jubA6KgyGBRGzEQ7jn9Ti`.
   - 28/33 `BoostBuyAndBurn` txs (`18:41:07Z`–`18:46:27Z`) spent **100%** of the vault (`17.585259958 SOL` / `USD 1,048.47`, `0.10%` of GeckoTerminal PumpSwap volume) and burned **`15,686,676.449562 SixM`** (`15,686,676,449,562` raw units = `99.9992%` of all burned supply). Remaining vault balance = `0 SOL` (account closed).
4. **Signature Census, MEV Competition & Market Sustainability (`VERIFIED` / `SUPPORTED`)**:
   - 100% complete signature census: `31,222` Bonding Curve sigs (`39.76%` failed) + `388,726` PumpSwap sigs <= cutoff (`56.17%` failed, `98.24%` in multi-tx slots, `2,879` post-cutoff excluded).
   - GeckoTerminal 196/196 1m OHLCV total volume: `USD 1,048,112.72` (DexScreener 24h: `USD 961,724.74`); peak mcap `USD 291,026.07`; max drawdown `80.46%`; cutoff liquidity `USD 31,204.80` (+277% vs initial `USD 8,277.59`).