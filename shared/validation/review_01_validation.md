# Independent Review 01 — Decoder & Coverage Validation

- **Validated (UTC):** `2026-12-19T22:16:22Z`
- **Common cutoff:** `2026-12-19T21:56:00Z` (unix `1797717360`)
- **Machine-readable output:** `shared/validation/review_01_validation.json`

## 1. Live Solana RPC Transaction Version & Missing-Tx Probe

- **Real Solana v1 test signature:** `2kaNkSuu7jDm6odv4BoLFwqRpzsFtFzYYQnejntgRQ8ngoKGhiii5ze1XJBHer8aKUUhSXAfGQMriz57XjibHYbt`
- `maxSupportedTransactionVersion: 0` (auto_bump=False): **`UNSUPPORTED_VERSION`** (`-32015`: Transaction version 1 not supported by client).
- `maxSupportedTransactionVersion: 1`: **`SUCCESS`** (`tx_version = 1`).
- Non-existent valid-size signature (`2kaNkSuu7jDm6odv4BoLFwqRpzsFtFzYYQnejntgRQ8ngoKGhiii5ze1XJBHer8aKUUhSXAfGQMriz57XjibHYb2`): **`NULL_OR_MISSING`**.
- **Action taken:** Default `MAX_SUPPORTED_TX_VERSION = 1` in `shared/scripts/solana_rpc.py` with automatic `-32015` version bump and explicit status classification (`SUCCESS`, `FAILED`, `NULL_OR_MISSING`, `UNSUPPORTED_VERSION`, `FETCH_ERROR`).

## 2. Cutoff & Failed-Tx Accounting (Cached CATILITY Pool Signatures)

- Input signatures: `2509` | Pre/at cutoff: `2509` | Post-cutoff excluded: `0` | Missing blockTime: `0` | Failed txs preserved (not dropped): `1031`.

## 3. Representative Mainnet Transaction Validation

| Case | Signature | Status / Ver | Cutoff OK | Swaps / Events | Decoded Events Summary | Pass |
|---|---|---|---|---|---|---|
| a_standard_buy | `4yAwBatEkuw2AqgHxeyXtC5K7ewRwNQJGhBEnAEk5QfVFvkhmuCVPE433HCiRf8pjsLeaYrr68aNgr7w4Smim1V1` | `SUCCESS` / `0` | `True` | `1` / `1` | `BUY` (buy_v2, raw=62340160698, lamports=26165414, opp=True, router=None, co_signers=0) | PASS |
| a_standard_sell | `5eHVpcrDXGcZoDSnfPmCYasCZbr57AzR7noz4atPu9aVFE817sxW6W1VHN4mLMH5BBLSV8T7A3DCyb47KmzLN2Hr` | `SUCCESS` / `legacy` | `True` | `1` / `1` | `SELL` (sell, raw=22816456335947, lamports=436474236, opp=True, router=None, co_signers=0) | PASS |
| bcd_migration_createpool_multievent | `293QYEPfRdcTFcJQULVYv8RMuqU2LEdQZyC49f4q8LRdyfx8zVhbWTmD4AHkNfCbMhfqGjGMA4jX8E1YDYqWbmTD` | `SUCCESS` / `0` | `True` | `1` / `4` | `MIGRATION` (migrate_v2, raw=206900000000000, lamports=10334101, opp=False, router=None, co_signers=1); `ADD_LIQUIDITY` (create_pool, raw=206900000000000, lamports=84990359103, opp=False, router=None, co_signers=1); `UNKNOWN` (unknown_disc:8ce9215e845ac28f, raw=0, lamports=17584505298, opp=False, router=None, co_signers=0); `BUY` (buy_exact_quote_in_v2, raw=599343663650, lamports=248851852, opp=True, router=None, co_signers=0) | PASS |
| e_routed_okx_titan | `66Qn5ZezbcwdSXq7aopSFY5Rv8pc4p77amKaVCPmowEvVdBg6AHeWJbEYTpaScoL7JVfqdTbpK8ZJXGJ2wba1TPP` | `SUCCESS` / `0` | `True` | `1` / `1` | `SELL` (sell_v2, raw=71755766713, lamports=1405316, opp=True, router=OKX_Titan_Router, co_signers=1) | PASS |
| e_shared_signer_dflow_v1 | `3evDe98k4k61oy8us4LNsgdnqxzkWni3sNUEdCo51VGJqDnHTbzmf7gUzYfRa67RCFksrqVMMYSqP8tS9om8zPaX` | `SUCCESS` / `1` | `False` | `1` / `1` | `BUY` (buy_v2, raw=25508227979, lamports=97766396, opp=True, router=DFlow_Router, co_signers=1) | PASS |
| f_failed_routed_sell | `41Ksxk8aA57utV6XJLKuzPRG4hSL5AZV8t2DZc6RWcKE3Gynym9NNRzLpJzTa5RWpEu7q8YyrnGrgdyXJ3MY8MpF` | `FAILED` / `1` | `True` | `0` / `0` | None (`executed_volume=False`) | PASS |

## 4. Key Findings from Validation
1. **Log truncation immunity:** In `293QYEPf...`, Solana truncated `logMessages` at 10 KB after `MigrateV2` + `CreatePool`, hiding the bundled `outer[4]` PumpSwap swap log. Primary decoding via Anchor 8-byte SHA-256 discriminators still decoded `outer[4]` accurately as `buy_exact_quote_in_v2` (`BUY`, `599343663650` raw tokens, `248851852` lamports).
2. **No multi-event collapse:** `293QYEPf...` preserved all 4 distinct market events (`MIGRATION`, `ADD_LIQUIDITY`, `UNKNOWN` disc `8ce9215e845ac28f`, and `BUY`) with deterministic `event_id`s (`<sig>:<outer>:<inner>:<ordinal>`).
3. **No router double-counting or self-CPI phantom events:** `66Qn5Zez...` (OKX/Titan) and `3evDe98k...` (DFlow v1 + 2 signers) decoded only the underlying PumpSwap execution, skipped Anchor `emit_cpi!` (`e445a52e51cb9a1d`) and volume-accumulator housekeeping, and cleanly separated `actual_trader` from `fee_payer` and `co_signers`.
4. **Failed transactions excluded from volume:** `41Ksxk8a...` (failed JupiterV6 -> PumpSwap SellV2, `Custom: 6001`) retained with `tx_status='FAILED'`, `executed_volume=False`, `swap_event_count=0`.
5. **Numeric precision:** All raw token amounts and lamports are stored as exact Python integers; human quantities, prices, and USD values are computed with `decimal.Decimal` (precision 28) using Coinbase 1-minute candle closes.
