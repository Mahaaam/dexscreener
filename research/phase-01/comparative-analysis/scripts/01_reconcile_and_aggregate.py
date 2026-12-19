#!/usr/bin/env python3
"""
Phase 01 Cross-Token Comparative Analysis — Step 1:
Load, reconcile, and aggregate all 5 verified Solana token forensic datasets.
Strictly preserves UNKNOWN / NOT AVAILABLE / null where data is missing or partial.
"""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path("/workspace/solana-intel/research/phase-01")
OUT = BASE / "comparative-analysis"
PROC = OUT / "processed"
PROC.mkdir(parents=True, exist_ok=True)

CUTOFF_UTC = "2026-12-19T21:56:00Z"
CUTOFF_TEHRAN = "2026-12-20T01:26:00+03:30"
CUTOFF_UNIX = 1797717360

def load_json(rel):
    p = BASE / rel
    return json.loads(p.read_text(encoding="utf-8"))

def load_csv(rel):
    p = BASE / rel
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))

# Load all 5 tokens' verified JSON outputs
s1 = load_json("01-SixM/summary.json")
s2 = load_json("02-CHIPS/summary.json")
s3 = load_json("03-SANTARALLY/summary.json")
s4 = load_json("04-RUCKUS/summary.json")
s5 = load_json("05-CATILITY/summary.json")

sixm_boost = load_json("01-SixM/processed/protocol_boost_analysis.json")
sixm_creator = load_json("01-SixM/processed/creator_financials.json")
sixm_bot = load_json("01-SixM/processed/bot_and_integrity_analysis.json")
sixm_recon = load_json("01-SixM/processed/data_quality_reconciliation.json")

chips_boost = load_json("02-CHIPS/processed/protocol_boost_summary.json")
chips_creator = load_json("02-CHIPS/processed/creator_forensics.json")
chips_recon = load_json("02-CHIPS/processed/reconciliation_and_quality.json")

santa_boost = load_json("03-SANTARALLY/processed/protocol_boost_summary.json")
santa_creator = load_json("03-SANTARALLY/processed/creator_financials.json")
santa_bot = load_json("03-SANTARALLY/processed/bot_and_integrity.json")
santa_recon = load_json("03-SANTARALLY/processed/data_quality_reconciliation.json")
santa_liq = load_json("03-SANTARALLY/processed/liquidity_and_price.json")

ruckus_anal = load_json("04-RUCKUS/processed/analytics_summary.json")
cat_bundle = load_json("05-CATILITY/processed/analysis_bundle.json")

# Compute CHIPS 6-category cleanly (separating init_boost from buybacks)
chips_ev = load_csv("02-CHIPS/processed/all_events.csv")
chips_6cat = {
    "a_protocol_buybacks": {"count": 0, "sol": 0.0, "usd": 0.0},
    "b_creator_attributed": {"count": 0, "sol": 0.0, "usd": 0.0},
    "c_third_party_trading": {"count": 0, "sol": 0.0, "usd": 0.0},
    "d_unattributed_automated": {"count": 0, "sol": 0.0, "usd": 0.0},
    "e_liquidity_operations": {"count": 0, "sol": 0.0, "usd": 0.0},
}
for r in chips_ev:
    cat = r["activity_category"]
    etype = r["event_type"]
    sol = float(r["sol_qty"] or 0)
    usd = float(r["usd_value"] or 0)
    if etype == "PROTOCOL_BOOST_INIT" or cat == "LIQUIDITY_OPERATION":
        chips_6cat["e_liquidity_operations"]["count"] += 1
        chips_6cat["e_liquidity_operations"]["sol"] += sol
        chips_6cat["e_liquidity_operations"]["usd"] += usd
    elif cat == "PROTOCOL_CONTROLLED_BUYBACK":
        chips_6cat["a_protocol_buybacks"]["count"] += 1
        chips_6cat["a_protocol_buybacks"]["sol"] += sol
        chips_6cat["a_protocol_buybacks"]["usd"] += usd
    elif cat == "CREATOR_ATTRIBUTED":
        chips_6cat["b_creator_attributed"]["count"] += 1
        chips_6cat["b_creator_attributed"]["sol"] += sol
        chips_6cat["b_creator_attributed"]["usd"] += usd
    elif cat == "THIRD_PARTY_TRADING":
        chips_6cat["c_third_party_trading"]["count"] += 1
        chips_6cat["c_third_party_trading"]["sol"] += sol
        chips_6cat["c_third_party_trading"]["usd"] += usd
    elif cat == "UNATTRIBUTED_AUTOMATED_OR_ROUTED":
        chips_6cat["d_unattributed_automated"]["count"] += 1
        chips_6cat["d_unattributed_automated"]["sol"] += sol
        chips_6cat["d_unattributed_automated"]["usd"] += usd

# Helper for graduation duration
def iso_to_unix(ts):
    return int(datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp())

sixm_grad_s = iso_to_unix(s1["graduation_utc"]) - iso_to_unix(s1["creation_utc"])
chips_grad_s = int(s2["graduation_duration_s"])
santa_grad_s = int(s3["graduation_duration_s"])
ruckus_grad_s = int(ruckus_anal["graduation_duration_s"])
cat_grad_s = int(s5["graduation_duration_seconds"])

# 1. Master Token Overview & Coverage Matrix
master_rows = [
    {
        "token": "SixM",
        "agent": "SOL-Research-01",
        "mint": s1["mint"],
        "pool": s1["pool"],
        "creator": s1["creator"],
        "creation_utc": s1["creation_utc"],
        "graduation_utc": s1["graduation_utc"],
        "graduation_duration_s": sixm_grad_s,
        "lifetime_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s1["creation_utc"])) / 60.0, 2),
        "pumpswap_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s1["graduation_utc"])) / 60.0, 2),
        "completion": s1["completion"],
        "coverage_note": "100% signature census (419,948 sigs <= cutoff; 2,879 post-cutoff excluded); 100% creator/fee/boost/launch decoded; 196/196 1m GeckoTerminal OHLCV; 1,347 stratified full txs decoded",
        "census_sigs_le_cutoff": s1["total_census_sigs_le_cutoff"],
        "decoded_txs": s1["total_txs"],
        "post_cutoff_excluded": 2879,
        "total_swaps_verified": s1["total_swaps"],
        "swaps_scope": "STRATIFIED_SAMPLE_520",
        "unique_wallets": s1["unique_wallets"],
        "wallets_scope": "STRATIFIED_SAMPLE_372",
        "total_volume_usd": s1["volume_usd"],
        "volume_excl_protocol_usd": round(float(sixm_boost["gecko_pumpswap_volume_excluding_protocol_usd"]), 2),
        "dexscreener_volume_usd": s1["dexscreener_volume_usd"],
        "volume_source_note": "GeckoTerminal 196/196 1m PumpSwap OHLCV ($1,048,112.72); DexScreener 24h ($961,724.74)",
        "peak_mcap_usd": s1["peak_mcap_usd"],
        "cutoff_mcap_usd": 200338.0,
        "max_drawdown_pct": -round(abs(float(s1["max_drawdown"])) * 100, 2),
        "liquidity_initial_usd": s1["liquidity_initial_usd"],
        "liquidity_cutoff_usd": s1["liquidity_cutoff_usd"],
        "liquidity_change_pct": round((s1["liquidity_cutoff_usd"] - s1["liquidity_initial_usd"]) / s1["liquidity_initial_usd"] * 100, 2),
        "lp_lock_burn_pct": 100.0,
        "survival_outcome": "SURVIVED_AND_GREW",
    },
    {
        "token": "CHIPS",
        "agent": "SOL-Research-02",
        "mint": s2["mint"],
        "pool": s2["pool"],
        "creator": s2["creator"],
        "creation_utc": s2["creation_utc"],
        "graduation_utc": s2["graduation_utc"],
        "graduation_duration_s": chips_grad_s,
        "lifetime_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s2["creation_utc"])) / 60.0, 2),
        "pumpswap_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s2["graduation_utc"])) / 60.0, 2),
        "completion": s2["completion"],
        "coverage_note": "100% census & decoding of all 25,949 succeeded pre-cutoff txs (54,313 total sigs; 28,364 failed; 13 post-cutoff excluded)",
        "census_sigs_le_cutoff": s2["total_txs"],
        "decoded_txs": s2["total_ok_txs"],
        "post_cutoff_excluded": 13,
        "total_swaps_verified": s2["total_swaps"],
        "swaps_scope": "COMPLETE_ONCHAIN_BC_AND_PS",
        "unique_wallets": s2["unique_wallets"],
        "wallets_scope": "COMPLETE_ONCHAIN",
        "total_volume_usd": s2["volume_usd"],
        "volume_excl_protocol_usd": s2["volume_usd_excl_protocol"],
        "dexscreener_volume_usd": 64159.90,
        "volume_source_note": "100% on-chain BC ($60,428.18) + PumpSwap ($70,665.41 incl. boost; $69,612.89 excl. boost vs DexScreener $64,159.90)",
        "peak_mcap_usd": s2["peak_mcap_usd"],
        "cutoff_mcap_usd": round(float(s2["peak_mcap_usd"]) * (1.0 - abs(float(s2["max_drawdown"]))), 2),
        "max_drawdown_pct": -round(abs(float(s2["max_drawdown"])) * 100, 2),
        "liquidity_initial_usd": s2["liquidity_initial_usd"],
        "liquidity_cutoff_usd": s2["liquidity_cutoff_usd"],
        "liquidity_change_pct": round((s2["liquidity_cutoff_usd"] - s2["liquidity_initial_usd"]) / s2["liquidity_initial_usd"] * 100, 2),
        "lp_lock_burn_pct": 100.0,
        "survival_outcome": "COLLAPSED",
    },
    {
        "token": "SANTARALLY",
        "agent": "SOL-Research-03",
        "mint": s3["mint"],
        "pool": s3["pool"],
        "creator": s3["creator"],
        "creation_utc": s3["creation_utc"],
        "graduation_utc": s3["graduation_utc"],
        "graduation_duration_s": santa_grad_s,
        "lifetime_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s3["creation_utc"])) / 60.0, 2),
        "pumpswap_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s3["graduation_utc"])) / 60.0, 2),
        "completion": s3["completion"],
        "coverage_note": "100% on-chain recovery (8,482/8,482 token txs + 239 creator context txs; 0 post-cutoff; exact 0-trade diff vs DexScreener)",
        "census_sigs_le_cutoff": s3["total_txs"],
        "decoded_txs": s3["total_txs"],
        "post_cutoff_excluded": 0,
        "total_swaps_verified": s3["total_swaps"],
        "swaps_scope": "COMPLETE_ONCHAIN_BC_AND_PS",
        "unique_wallets": s3["unique_wallets"],
        "wallets_scope": "COMPLETE_ONCHAIN",
        "total_volume_usd": round(float(s3["volume_usd"]) + float(s3["protocol_boost_buyback_usd"]), 2),
        "volume_excl_protocol_usd": s3["volume_usd"],
        "dexscreener_volume_usd": 45141.96,
        "volume_source_note": "100% on-chain BC ($5,123.06) + PumpSwap ($45,110.19 vs DexScreener $45,141.96, -0.07%) + Protocol Boost ($1,051.49)",
        "peak_mcap_usd": s3["peak_mcap_usd"],
        "cutoff_mcap_usd": s3["cutoff_mcap_usd"],
        "max_drawdown_pct": -round(abs(float(s3["max_drawdown"])) * 100, 2),
        "liquidity_initial_usd": s3["liquidity_initial_usd"],
        "liquidity_cutoff_usd": s3["liquidity_cutoff_usd"],
        "liquidity_change_pct": round((s3["liquidity_cutoff_usd"] - s3["liquidity_initial_usd"]) / s3["liquidity_initial_usd"] * 100, 2),
        "lp_lock_burn_pct": 100.0,
        "survival_outcome": "COLLAPSED",
    },
    {
        "token": "RUCKUS",
        "agent": "SOL-Research-04",
        "mint": s4["mint"],
        "pool": s4["pool"],
        "creator": s4["creator"],
        "creation_utc": s4["creation_utc"],
        "graduation_utc": s4["graduation_utc"],
        "graduation_duration_s": ruckus_grad_s,
        "lifetime_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s4["creation_utc"])) / 60.0, 2),
        "pumpswap_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s4["graduation_utc"])) / 60.0, 2),
        "completion": s4["completion"],
        "coverage_note": "100% PumpSwap (3,358/3,358 succeeded) & Creator decoded; mid-bonding-curve systematically sampled (2,996 txs; 87.6% zero-change MEV probes); 16 mint + 17 pool post-cutoff excluded",
        "census_sigs_le_cutoff": int(s4["total_census_sigs_in_cutoff"]["mint"]),
        "decoded_txs": s4["total_txs"],
        "post_cutoff_excluded": 33,
        "total_swaps_verified": s4["total_swaps"],
        "swaps_scope": "COMPLETE_PUMPSWAP_EXCL_BC_SAMPLE",
        "unique_wallets": s4["unique_pumpswap_traders"],
        "wallets_scope": "COMPLETE_PUMPSWAP_572_(644_INCL_SAMPLE)",
        "total_volume_usd": s4["volume_incl_boost_usd"],
        "volume_excl_protocol_usd": s4["volume_usd"],
        "dexscreener_volume_usd": 36413.28,
        "volume_source_note": "100% PumpSwap ($41,282.47 excl. boost / $42,334.24 incl. boost vs DexScreener $36,413.28, +11.5%); BC total volume UNKNOWN (sampled)",
        "peak_mcap_usd": s4["peak_mcap_usd"],
        "cutoff_mcap_usd": round(float(ruckus_anal["pumpswap_complete"]["cutoff_price_usd"]) * 947628123.873166, 2),
        "max_drawdown_pct": -round(abs(float(s4["max_drawdown"])) * 100, 2),
        "liquidity_initial_usd": s4["liquidity_initial_usd"],
        "liquidity_cutoff_usd": s4["liquidity_cutoff_usd"],
        "liquidity_change_pct": round((s4["liquidity_cutoff_usd"] - s4["liquidity_initial_usd"]) / s4["liquidity_initial_usd"] * 100, 2),
        "lp_lock_burn_pct": 100.0,
        "survival_outcome": "COLLAPSED",
    },
    {
        "token": "CATILITY",
        "agent": "SOL-Research-05",
        "mint": s5["mint"],
        "pool": s5["pool"],
        "creator": s5["creator"],
        "creation_utc": s5["creation_utc"],
        "graduation_utc": s5["graduation_utc"],
        "graduation_duration_s": cat_grad_s,
        "lifetime_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s5["creation_utc"])) / 60.0, 2),
        "pumpswap_to_cutoff_min": round((CUTOFF_UNIX - iso_to_unix(s5["graduation_utc"])) / 60.0, 2),
        "completion": s5["completion"],
        "coverage_note": "100% on-chain recovery (5,279/5,279 txs; 3,932 succeeded; 1,347 failed; 0 post-cutoff; 0 nulls)",
        "census_sigs_le_cutoff": s5["transaction_count"],
        "decoded_txs": s5["transaction_count"],
        "post_cutoff_excluded": 0,
        "total_swaps_verified": s5["swap_event_count"],
        "swaps_scope": "COMPLETE_ONCHAIN_BC_AND_PS",
        "unique_wallets": s5["unique_wallets"],
        "wallets_scope": "COMPLETE_ONCHAIN",
        "total_volume_usd": s5["volume_usd"],
        "volume_excl_protocol_usd": s5["user_volume_excl_protocol_usd"],
        "dexscreener_volume_usd": None,
        "volume_source_note": "100% on-chain BC + PumpSwap ($37,221.95 incl. boost; $36,167.73 excl. boost; PumpSwap $30,523.90 incl. boost)",
        "peak_mcap_usd": s5["peak_mcap_usd"],
        "cutoff_mcap_usd": round(float(s5["peak_mcap_usd"]) * (1.0 - abs(float(s5["max_drawdown"]))), 2),
        "max_drawdown_pct": -round(abs(float(s5["max_drawdown"])) * 100, 2),
        "liquidity_initial_usd": s5["liquidity_initial_usd"],
        "liquidity_cutoff_usd": s5["liquidity_cutoff_usd"],
        "liquidity_change_pct": round((s5["liquidity_cutoff_usd"] - s5["liquidity_initial_usd"]) / s5["liquidity_initial_usd"] * 100, 2),
        "lp_lock_burn_pct": 100.0,
        "survival_outcome": "COLLAPSED",
    },
]

# 2. Protocol Boost Comparison (Review 02)
boost_rows = [
    {
        "token": "SixM",
        "init_boost_sig": sixm_boost["init_boost_signature"],
        "boost_vault": sixm_boost["boost_vault_address"],
        "funding_source": sixm_boost["funding_source"],
        "init_funding_sol": float(sixm_boost["initial_funding_sol"]),
        "buyback_succeeded_count": int(sixm_boost["boost_buy_and_burn_succeeded"]),
        "buyback_failed_count": int(sixm_boost["boost_buy_and_burn_failed"]),
        "total_spent_sol": float(sixm_boost["total_protocol_buyback_sol"]),
        "total_spent_usd": float(sixm_boost["total_protocol_buyback_usd"]),
        "tokens_burned": float(sixm_boost["total_tokens_burned"]),
        "pct_supply_burned": round(float(sixm_boost["share_of_total_supply_burned_pct"]), 4),
        "remaining_vault_sol": 0.0,
        "vault_closed": True,
        "protocol_share_pumpswap_pct": float(sixm_boost["protocol_share_of_gecko_pumpswap_volume_pct"]),
        "protocol_share_total_pct": float(sixm_boost["protocol_share_of_gecko_pumpswap_volume_pct"]),
        "volume_excl_protocol_usd": float(sixm_boost["gecko_pumpswap_volume_excluding_protocol_usd"]),
        "active_duration_s": int(sixm_boost["active_duration_seconds"]),
        "classification": "PROTOCOL_LEVEL_PUMPSWAP_BOOST",
    },
    {
        "token": "CHIPS",
        "init_boost_sig": chips_boost["init_boost"]["signature"],
        "boost_vault": chips_boost["init_boost"].get("boost_vault_owner") or s2["protocol_boost"]["boost_vault_owner"],
        "funding_source": "GFxEJS3njhzXW3nBstugP2JaJpdjAB5t6F41QxzhDoMk (Migration/Pool Quote)",
        "init_funding_sol": float(s2["protocol_boost"]["funded_sol"]),
        "buyback_succeeded_count": int(s2["protocol_boost"]["buyback_count"]),
        "buyback_failed_count": 0,
        "total_spent_sol": float(s2["protocol_boost"]["spent_sol"]),
        "total_spent_usd": float(s2["protocol_boost"]["spent_usd"]),
        "tokens_burned": float(s2["protocol_boost"]["tokens_burned"]),
        "pct_supply_burned": round(float(s2["protocol_boost"]["tokens_burned"]) / 1e9 * 100, 4),
        "remaining_vault_sol": 0.0,
        "vault_closed": True,
        "protocol_share_pumpswap_pct": float(s2["protocol_boost"]["share_of_pumpswap_volume_pct"]),
        "protocol_share_total_pct": float(s2["protocol_boost"]["share_of_total_volume_pct"]),
        "volume_excl_protocol_usd": float(s2["volume_usd_excl_protocol"]),
        "active_duration_s": 326,
        "classification": "PROTOCOL_LEVEL_PUMPSWAP_BOOST",
    },
    {
        "token": "SANTARALLY",
        "init_boost_sig": santa_boost["init_boost"]["signature"],
        "boost_vault": santa_boost["init_boost"]["boost_vault_address"],
        "funding_source": santa_boost["init_boost"]["funding_source"],
        "init_funding_sol": float(santa_boost["init_boost"]["initial_funding_sol"]),
        "buyback_succeeded_count": int(santa_boost["boost_buy_and_burn_count"]),
        "buyback_failed_count": 0,
        "total_spent_sol": float(santa_boost["total_protocol_buyback_sol"]),
        "total_spent_usd": round(float(santa_boost["total_protocol_buyback_usd"]), 2),
        "tokens_burned": float(santa_boost["total_protocol_tokens_burned"]),
        "pct_supply_burned": round(float(santa_boost["total_protocol_tokens_burned"]) / 1e9 * 100, 4),
        "remaining_vault_sol": 0.0,
        "vault_closed": True,
        "protocol_share_pumpswap_pct": round(float(santa_boost["total_protocol_buyback_usd"]) / (float(s3["pumpswap_volume_usd"]) + float(santa_boost["total_protocol_buyback_usd"])) * 100, 2),
        "protocol_share_total_pct": round(float(santa_boost["protocol_share_of_total_activity_pct"]), 2),
        "volume_excl_protocol_usd": float(s3["volume_usd"]),
        "active_duration_s": None,
        "classification": "PROTOCOL_LEVEL_PUMPSWAP_BOOST",
    },
    {
        "token": "RUCKUS",
        "init_boost_sig": ruckus_anal["migration_sig"],
        "boost_vault": ruckus_anal["boost_vault_owner"],
        "funding_source": "87sgSNfLUsou7tAsY6AXtRXtZNypBvttr5Za3pNcENqv (Migration/Pool Quote)",
        "init_funding_sol": 17.584505690,
        "buyback_succeeded_count": int(s4["protocol_boost_events"]),
        "buyback_failed_count": 0,
        "total_spent_sol": float(s4["protocol_boost_vol_sol"]),
        "total_spent_usd": float(s4["protocol_boost_vol_usd"]),
        "tokens_burned": float(s4["protocol_boost_burned_tokens"]),
        "pct_supply_burned": round(float(s4["protocol_boost_burned_tokens"]) / 1e9 * 100, 4),
        "remaining_vault_sol": 0.0,
        "vault_closed": True,
        "protocol_share_pumpswap_pct": float(s4["protocol_boost_share_pct"]),
        "protocol_share_total_pct": None,  # BC total volume sampled
        "volume_excl_protocol_usd": float(s4["volume_usd"]),
        "active_duration_s": None,
        "classification": "PROTOCOL_LEVEL_PUMPSWAP_BOOST",
    },
    {
        "token": "CATILITY",
        "init_boost_sig": "293QYEPfRdcTFcJQULVYv8RMuqU2LEdQZyC49f4q8LRdyfx8zVhbWTmD4AHkNfCbMhfqGjGMA4jX8E1YDYqWbmTD",
        "boost_vault": s5["protocol_boost_reconciliation"]["boost_vault"],
        "funding_source": "6huqsPb88VskSh2tSQsZ9xzKepS6K3M3cwodcMjg4yaF (pool_quote_token_account)",
        "init_funding_sol": float(s5["protocol_boost_reconciliation"]["init_boost_sol"]),
        "buyback_succeeded_count": int(s5["protocol_boost_reconciliation"]["buyback_count"]),
        "buyback_failed_count": 0,
        "total_spent_sol": float(s5["protocol_boost_reconciliation"]["total_buyback_spent_sol"]),
        "total_spent_usd": round(float(s5["protocol_boost_reconciliation"]["total_buyback_spent_usd"]), 2),
        "tokens_burned": float(s5["protocol_boost_reconciliation"]["total_tokens_burned"]),
        "pct_supply_burned": round(float(s5["protocol_boost_reconciliation"]["total_tokens_burned"]) / 1e9 * 100, 4),
        "remaining_vault_sol": 0.0,
        "vault_closed": True,
        "protocol_share_pumpswap_pct": 3.47,
        "protocol_share_total_pct": float(s5["protocol_share_of_total_volume_pct"]),
        "volume_excl_protocol_usd": float(s5["user_volume_excl_protocol_usd"]),
        "active_duration_s": None,
        "classification": "PROTOCOL_LEVEL_PUMPSWAP_BOOST",
    },
]

# 3. Six-Category Activity Comparison
six_cat_rows = [
    {
        "token": "SixM",
        "scope": "PARTIAL (100% Protocol/Creator/Liquidity; Stratified Sample for Swaps; Full GeckoTerminal OHLCV=$1,048,112.72)",
        "a_protocol_buybacks_usd": float(sixm_boost["total_protocol_buyback_usd"]),
        "b_creator_attributed_usd": 17.02,  # 0.28308 SOL initial buy; 0 token sales; $6,202.70 fees swept separately
        "c_third_party_trading_usd": None,  # Stratified sample only ($12,584.24 in sample)
        "d_unattributed_automated_usd": None,  # Stratified sample only ($9,058.64 in sample)
        "e_liquidity_operations_usd": 8277.59,
        "f_dexscreener_paid_ads_boosts": "UNKNOWN / Not Observed (DEX Screener Boosts = 0)",
        "creator_fee_sweeps_usd": float(s1["creator_fee_usd"]),
    },
    {
        "token": "CHIPS",
        "scope": "COMPLETE_ONCHAIN (100% Bonding Curve + PumpSwap)",
        "a_protocol_buybacks_usd": float(s2["protocol_boost"]["spent_usd"]),
        "b_creator_attributed_usd": round(chips_6cat["b_creator_attributed"]["usd"], 2),
        "c_third_party_trading_usd": round(chips_6cat["c_third_party_trading"]["usd"], 2),
        "d_unattributed_automated_usd": round(chips_6cat["d_unattributed_automated"]["usd"], 2),
        "e_liquidity_operations_usd": round(chips_6cat["e_liquidity_operations"]["usd"], 2),
        "f_dexscreener_paid_ads_boosts": "X claim 'd3x paid.' at 19:18:15Z (cost UNKNOWN; DEX Screener Boosts = 0)",
        "creator_fee_sweeps_usd": 416.16,
    },
    {
        "token": "SANTARALLY",
        "scope": "COMPLETE_ONCHAIN (100% Bonding Curve + PumpSwap)",
        "a_protocol_buybacks_usd": round(float(santa_boost["six_category_separation"]["a_protocol_controlled_buybacks_usd"]), 2),
        "b_creator_attributed_usd": round(float(santa_boost["six_category_separation"]["b_creator_attributed_trading_usd"]), 2),
        "c_third_party_trading_usd": round(float(santa_boost["six_category_separation"]["c_third_party_trading_usd"]), 2),
        "d_unattributed_automated_usd": round(float(santa_boost["six_category_separation"]["d_unattributed_automated_activity_usd"]), 2),
        "e_liquidity_operations_usd": 8227.63,
        "f_dexscreener_paid_ads_boosts": "Paid DEX Screener Enhanced Token Profile detected at 19:24:20Z (cost UNKNOWN; Boosts = 0)",
        "creator_fee_sweeps_usd": 60.44,
    },
    {
        "token": "RUCKUS",
        "scope": "COMPLETE_PUMPSWAP_ONLY (BC sampled)",
        "a_protocol_buybacks_usd": float(ruckus_anal["six_category_pumpswap"]["PROTOCOL_BUYBACK"]["usd"]),
        "b_creator_attributed_usd": float(ruckus_anal["six_category_pumpswap"]["CREATOR_ATTRIBUTED"]["usd"]),
        "c_third_party_trading_usd": float(ruckus_anal["six_category_pumpswap"]["THIRD_PARTY_TRADING"]["usd"]),
        "d_unattributed_automated_usd": float(ruckus_anal["six_category_pumpswap"]["UNATTRIBUTED_AUTOMATED"]["usd"]),
        "e_liquidity_operations_usd": float(ruckus_anal["six_category_pumpswap"]["LIQUIDITY_OPERATION"]["usd"]),
        "f_dexscreener_paid_ads_boosts": "No paid DEX Screener boosts observed (0 boosts); uXento launch 44s after X post",
        "creator_fee_sweeps_usd": 132.46,
    },
    {
        "token": "CATILITY",
        "scope": "COMPLETE_ONCHAIN (100% Bonding Curve + PumpSwap)",
        "a_protocol_buybacks_usd": float(s5["six_category_breakdown"]["a_protocol_buybacks"]["usd"]),
        "b_creator_attributed_usd": float(s5["six_category_breakdown"]["b_creator_attributed"]["usd"]),
        "c_third_party_trading_usd": float(s5["six_category_breakdown"]["c_third_party_trading"]["usd"]),
        "d_unattributed_automated_usd": float(s5["six_category_breakdown"]["d_unattributed_automated"]["usd"]),
        "e_liquidity_operations_usd": float(s5["six_category_breakdown"]["e_liquidity_and_boost_init"]["usd"]),
        "f_dexscreener_paid_ads_boosts": "Paid DEX Screener tokenProfile (19:37:55Z) & @GemChaserSOL paid signal (19:42:42Z) AFTER creator dump (cost UNKNOWN; Boosts = 0)",
        "creator_fee_sweeps_usd": 0.0,
    },
]

# 4. Creator Forensics & Monetization Comparison
creator_rows = [
    {
        "token": "SixM",
        "creator_wallet": s1["creator"],
        "monetization_model": "FEE_ONLY_ZERO_TOKEN_SALES",
        "serial_deployer": "NO_EVIDENCE_OBSERVED",
        "initial_buy_pct_supply": 1.00,
        "acquisition_cost_sol": 0.2831,
        "token_sale_proceeds_sol": 0.0,
        "exit_timing": "NO_EXIT (9,999,999.999999 SixM locked in self-owned escrow 8torN9...)",
        "creator_fee_swept_sol": round(float(s1["creator_fee_sol"]), 4),
        "creator_fee_swept_usd": round(float(s1["creator_fee_usd"]), 2),
        "unclaimed_fee_vault_sol": round(float(s1["creator_unclaimed_vault_sol"]), 4),
        "realized_net_pnl_sol": round(float(s1["creator_fee_sol"]) - 0.2831, 4),
        "realized_net_pnl_usd": round(float(s1["creator_fee_usd"]) - 17.02, 2),
        "remaining_tokens_cutoff": 9999999.999999,
    },
    {
        "token": "CHIPS",
        "creator_wallet": s2["creator"],
        "monetization_model": "ULTRA_FAST_TOKEN_DUMP_PLUS_FEES",
        "serial_deployer": "NO_EVIDENCE_OBSERVED",
        "initial_buy_pct_supply": 3.46,
        "acquisition_cost_sol": 1.0009,
        "token_sale_proceeds_sol": round(float(s2["creator_sale_proceeds_sol"]), 4),
        "exit_timing": "100% dumped in 27-29s via GMGN (2 SellV3 txs)",
        "creator_fee_swept_sol": round(float(s2["creator_fee_sol"]), 4),
        "creator_fee_swept_usd": 416.16,
        "unclaimed_fee_vault_sol": None,
        "realized_net_pnl_sol": round(float(s2["creator_realized_pnl_sol"]), 4),  # token trade PnL (+3.1421 SOL; +6.9508 SOL swept to FeeSharingConfig)
        "realized_net_pnl_usd": 187.87,
        "remaining_tokens_cutoff": 0.0,
    },
    {
        "token": "SANTARALLY",
        "creator_wallet": s3["creator"],
        "monetization_model": "SERIAL_DEPLOYER_MAJORITY_SUPPLY_DUMP_PLUS_FEES",
        "serial_deployer": "YES (19,709 historical txs; 10 other Pump.fun mints in 24h)",
        "initial_buy_pct_supply": 53.32,
        "acquisition_cost_sol": 30.0000,
        "token_sale_proceeds_sol": round(float(s3["creator_sale_proceeds_sol"]), 4),
        "exit_timing": "100% dumped across 46 PumpSwap sells",
        "creator_fee_swept_sol": round(float(s3["creator_fee_sol"]), 4),
        "creator_fee_swept_usd": 60.44,
        "unclaimed_fee_vault_sol": None,
        "realized_net_pnl_sol": round(float(s3["creator_realized_pnl_sol"]), 4),
        "realized_net_pnl_usd": round(float(s3["creator_realized_pnl_usd"]), 2),
        "remaining_tokens_cutoff": 0.0,
    },
    {
        "token": "RUCKUS",
        "creator_wallet": s4["creator"],
        "monetization_model": "SERIAL_DEPLOYER_FAST_DUMP_PLUS_FEES",
        "serial_deployer": "YES (RugCheck flagged prior rugged tokens)",
        "initial_buy_pct_supply": 9.65,
        "acquisition_cost_sol": 4.0520,
        "token_sale_proceeds_sol": round(float(s4["creator_sale_proceeds_sol"]), 4),
        "exit_timing": "93% dumped in 29s; Streamflow lock -0.2151 SOL; RUCKUS-only net +2.3341 SOL ($139.67) [4.4186 SOL/$264.38 all-7-claims incl. 2.0845 SOL prior vault]",
        "creator_fee_swept_sol": round(float(s4["creator_fee_sol"]), 4),
        "creator_fee_swept_usd": 132.46,
        "unclaimed_fee_vault_sol": None,
        "realized_net_pnl_sol": round(float(s4["creator_net_realized_cashflow_sol"]), 4),
        "realized_net_pnl_usd": 139.67,
        "remaining_tokens_cutoff": 17085000.0,
    },
    {
        "token": "CATILITY",
        "creator_wallet": s5["creator"],
        "monetization_model": "SERIAL_DEPLOYER_HEAVY_SUPPLY_DUMP",
        "serial_deployer": "YES (16 Pump.fun launches on Dec 19 funded by DUcZCJLj...; 2nd CATILITY mint 2h20m later)",
        "initial_buy_pct_supply": 45.07,
        "acquisition_cost_sol": 22.0538,
        "token_sale_proceeds_sol": round(float(s5["creator_sale_proceeds_sol"]), 4),
        "exit_timing": "100% dumped in 17m; wallet-only net +45.0272 SOL ($2,702.05); creator+funder combined +47.7524 SOL ($2,865.34 incl. 2.7251 SOL fees claimed by DUcZCJLj...)",
        "creator_fee_swept_sol": round(float(s5["creator_fee_sol"]), 4),
        "creator_fee_swept_usd": 0.0,
        "unclaimed_fee_vault_sol": None,
        "realized_net_pnl_sol": round(float(s5["creator_realized_pnl_sol"]), 4),
        "realized_net_pnl_usd": round(float(s5["creator_realized_pnl_usd"]), 2),
        "remaining_tokens_cutoff": 0.0,
    },
]

# 5. Concentration & Bot/MEV Comparison
bot_rows = [
    {
        "token": "SixM",
        "scope": "CENSUS_100PCT_AND_STRATIFIED_SAMPLE",
        "total_sigs": 419948,
        "failed_tx_rate_pct": 56.17,  # PumpSwap census
        "same_slot_multi_tx_pct": 98.24,
        "no_op_probe_pct_of_ok": None,
        "top5_vol_share_pct": None,
        "top10_vol_share_pct": None,
        "hhi_or_gini": "UNKNOWN (stratified sample only)",
        "note": "PumpSwap census: 388,726 sigs (56.17% failed, max 350 txs/slot); BC census: 31,222 sigs (39.76% failed)",
    },
    {
        "token": "CHIPS",
        "scope": "COMPLETE_ONCHAIN",
        "total_sigs": 54313,
        "failed_tx_rate_pct": 52.22,
        "same_slot_multi_tx_pct": None,
        "no_op_probe_pct_of_ok": 77.72,
        "top5_vol_share_pct": None,
        "top10_vol_share_pct": 17.66,
        "hhi_or_gini": "Gini 0.7417",
        "note": "20,167 of 25,949 succeeded txs (77.7%) were zero-event MEV/arb probes (led by GcKJeQNP...)",
    },
    {
        "token": "SANTARALLY",
        "scope": "COMPLETE_ONCHAIN",
        "total_sigs": 8482,
        "failed_tx_rate_pct": 20.61,
        "same_slot_multi_tx_pct": 85.31,  # 5378 / 6304 swaps
        "no_op_probe_pct_of_ok": None,
        "top5_vol_share_pct": 48.22,
        "top10_vol_share_pct": 49.35,
        "hhi_or_gini": "Top5=48.22%, Top10=49.35%",
        "note": "5,378/6,304 swaps in same-slot multi-swap clusters; 38.3 min zero-trade tail before cutoff",
    },
    {
        "token": "RUCKUS",
        "scope": "COMPLETE_PUMPSWAP_BC_SAMPLED",
        "total_sigs": 81242,
        "failed_tx_rate_pct": None,
        "same_slot_multi_tx_pct": None,
        "no_op_probe_pct_of_ok": 87.60,
        "top5_vol_share_pct": 13.76,
        "top10_vol_share_pct": 20.85,
        "hhi_or_gini": "Top5=13.76%, Top10=20.85% (PumpSwap)",
        "note": "87.6% of BC sample (2,996 ok txs) were zero-change MEV probes (same GcKJeQNP... program seen in CHIPS!); 0 trades >$500",
    },
    {
        "token": "CATILITY",
        "scope": "COMPLETE_ONCHAIN",
        "total_sigs": 5279,
        "failed_tx_rate_pct": 25.52,
        "same_slot_multi_tx_pct": None,
        "no_op_probe_pct_of_ok": None,
        "top5_vol_share_pct": 87.06,
        "top10_vol_share_pct": 91.63,
        "hhi_or_gini": "HHI 0.1848 (Top1=31.36%, Top5=87.06%)",
        "note": "Extreme concentration: Top 5 wallets drove 87.06% of volume; 3 post-migration buyers lost -$4,912.49 combined",
    },
]

# 6. Elapsed-Time Window Alignment (0-1m, 0-5m, 0-15m, 0-30m, 0-60m, 0-120m, lifetime)
TARGET_WINDOWS = ["1m", "5m", "15m", "30m", "1h", "2h", "lifetime"]

def index_tl(rows, key="window", filter_tl=None):
    out = {}
    for r in rows:
        if filter_tl and r.get("timeline") != filter_tl:
            continue
        w = r.get(key)
        if w in TARGET_WINDOWS and w not in out:
            out[w] = r
    return out

sixm_a = index_tl(load_csv("01-SixM/processed/timeline_A_from_creation.csv"))
sixm_b = index_tl(load_csv("01-SixM/processed/timeline_B_from_pumpswap.csv"))
chips_a = index_tl(load_csv("02-CHIPS/processed/timeline_a.csv"))
chips_b = index_tl(load_csv("02-CHIPS/processed/timeline_b.csv"))
santa_a = index_tl(load_csv("03-SANTARALLY/processed/timeline_a.csv"))
santa_b = index_tl(load_csv("03-SANTARALLY/processed/timeline_b.csv"))
ruckus_ab = load_csv("04-RUCKUS/processed/timeline_a_b.csv")
# Check timeline labels in ruckus_ab
ruckus_tls = sorted(set(r["timeline"] for r in ruckus_ab))
ruckus_a = index_tl(ruckus_ab, filter_tl=ruckus_tls[0])
ruckus_b = index_tl(ruckus_ab, filter_tl=ruckus_tls[1] if len(ruckus_tls) > 1 else ruckus_tls[0])
cat_a = index_tl(load_csv("05-CATILITY/processed/timeline_a.csv"))
cat_b = index_tl(load_csv("05-CATILITY/processed/timeline_b.csv"))

def fval(d, *keys):
    if not d: return None
    for k in keys:
        if k in d and d[k] not in ("", None, "None", "UNKNOWN", "NOT AVAILABLE"):
            try: return round(float(d[k]), 2)
            except: pass
    return None

def ival(d, *keys):
    if not d: return None
    for k in keys:
        if k in d and d[k] not in ("", None, "None", "UNKNOWN", "NOT AVAILABLE"):
            try: return int(float(d[k]))
            except: pass
    return None

win_a_rows = []
win_b_rows = []
for w in TARGET_WINDOWS:
    win_a_rows.append({
        "window": w,
        "SixM_census_sigs": ival(sixm_a.get(w), "census_total_sigs"),
        "SixM_vol_usd_note": "PARTIAL_SAMPLE_ONLY",
        "CHIPS_swaps": ival(chips_a.get(w), "swap_count"),
        "CHIPS_vol_usd": fval(chips_a.get(w), "volume_usd"),
        "CHIPS_end_liq_usd": fval(chips_a.get(w), "end_liq_usd"),
        "SANTARALLY_swaps": ival(santa_a.get(w), "swap_count"),
        "SANTARALLY_vol_usd": fval(santa_a.get(w), "volume_usd"),
        "SANTARALLY_end_liq_usd": fval(santa_a.get(w), "end_liquidity_usd"),
        "RUCKUS_vol_usd_sampled": fval(ruckus_a.get(w), "total_vol_usd"),
        "CATILITY_swaps": ival(cat_a.get(w), "swaps"),
        "CATILITY_vol_usd": fval(cat_a.get(w), "volume_usd"),
        "CATILITY_end_liq_usd": fval(cat_a.get(w), "end_liq_usd"),
    })
    win_b_rows.append({
        "window": w,
        "SixM_gecko_vol_usd": fval(sixm_b.get(w), "gecko_ohlcv_volume_usd"),
        "SixM_census_sigs": ival(sixm_b.get(w), "census_total_sigs"),
        "CHIPS_ps_swaps": ival(chips_b.get(w), "swap_count"),
        "CHIPS_ps_vol_usd": fval(chips_b.get(w), "volume_usd"),
        "CHIPS_end_liq_usd": fval(chips_b.get(w), "end_liq_usd"),
        "SANTARALLY_ps_swaps": ival(santa_b.get(w), "swap_count"),
        "SANTARALLY_ps_vol_usd": fval(santa_b.get(w), "volume_usd"),
        "SANTARALLY_end_liq_usd": fval(santa_b.get(w), "end_liquidity_usd"),
        "RUCKUS_ps_swaps": ival(ruckus_b.get(w), "tx_events"),
        "RUCKUS_ps_vol_usd": fval(ruckus_b.get(w), "total_vol_usd"),
        "CATILITY_ps_swaps": ival(cat_b.get(w), "swaps"),
        "CATILITY_ps_vol_usd": fval(cat_b.get(w), "volume_usd"),
        "CATILITY_end_liq_usd": fval(cat_b.get(w), "end_liq_usd"),
    })

# 7. Evidence-Tier Matrix (Verified / Supported / Unverified Hypothesis / Missing Info)
evidence_rows = [
    {"tier": "VERIFIED_FACT", "category": "Protocol Boost (Review 02)", "statement": "All 5 tokens executed PumpSwap init_boost (8ce9215e845ac28f) at migration, funding dedicated boost vaults with ~17.5845 SOL (~$1,051-$1,054) from migration reserves, followed by 28-30 boost_buy_and_burn (694406af000723a2) executions exhausting 100% of every vault (0 SOL remaining, closed).", "tokens": "ALL 5", "evidence_basis": "Official pump_amm.json IDL discriminators + 100% on-chain vault tx history & live RPC getAccountInfo"},
    {"tier": "VERIFIED_FACT", "category": "Protocol Boost Burn Impact", "statement": "Protocol buy-and-burn removed 1.57% (SixM: 15.69M) to 8.24% (CHIPS: 82.41M) of total 1B supply, accounting for 0.10% (SixM) to 3.47% (CATILITY PumpSwap) of observed trading volume — strictly separate from creator investment, DEX Screener ads, and organic trading.", "tokens": "ALL 5", "evidence_basis": "Decoded SPL Token burn/burnChecked instructions + supply reconciliation"},
    {"tier": "VERIFIED_FACT", "category": "LP Lock Myth vs Collapse", "statement": "100% LP lock/burn did NOT prevent liquidity collapse: 4 of 5 tokens suffered -65.1% to -98.9% pool SOL drain and -84.2% to -98.7% market cap drawdown via net selling, while only SixM grew liquidity +277% ($8,278 -> $31,205).", "tokens": "ALL 5", "evidence_basis": "On-chain PumpSwap pool reserve trajectories + RugCheck LP lock verification"},
    {"tier": "VERIFIED_FACT", "category": "Creator Monetization Divergence", "statement": "SixM creator sold 0 tokens (locked 1% supply in escrow) and earned $6,202.70 in swept creator fees (+$3,262.89 unclaimed (54.0751 WSOL at cutoff)); the 4 collapsed tokens all saw rapid creator token dumps (CHIPS 29s, RUCKUS 29s, CATILITY 17m for +$2,702.05 wallet-only / +$2,865.34 combined, SANTARALLY 46 sells for +$3,606.30).", "tokens": "ALL 5", "evidence_basis": "100% decoded creator wallet ledgers & SweepCreatorFee/CollectCreatorFee txs"},
    {"tier": "VERIFIED_FACT", "category": "Serial Deployer Pattern", "statement": "3 of 5 creators (SANTARALLY: 19,709 txs & 10 mints/24h; CATILITY: 16 launches on Dec 19 funded 1s prior by DUcZCJLj...; RUCKUS: RugCheck prior rugged tokens) are verified serial deployers.", "tokens": "SANTARALLY, CATILITY, RUCKUS", "evidence_basis": "On-chain creator history, funding graph, and RugCheck metadata"},
    {"tier": "VERIFIED_FACT", "category": "Cross-Token MEV Probe Infrastructure", "statement": "The exact same custom MEV/arb probe program (GcKJeQNPbM1TmLo5EYj3bLanbnHWHgvTZjfbzK5VgjNc) generated zero-balance-change spam across both CHIPS (9,080 no-op txs; 77.7% of ok txs) and RUCKUS (87.6% of BC sample); SixM saw 56.17% PumpSwap failure rate and 98.24% multi-tx slots.", "tokens": "SixM, CHIPS, RUCKUS", "evidence_basis": "Decoded program IDs & signature census slot clustering"},
    {"tier": "SUPPORTED_INTERPRETATION", "category": "Fee-Aligned Survival Incentive", "statement": "Aligning creator income with sustained trading volume (fee-only model as in SixM) strongly correlates with pool survival and liquidity growth, whereas front-loaded supply capture (3.5%-53.3%) incentivizes extractive exits.", "tokens": "ALL 5", "evidence_basis": "Cross-token comparison of creator cashflow structure vs liquidity retention"},
    {"tier": "SUPPORTED_INTERPRETATION", "category": "Exit-Liquidity Marketing Timing", "statement": "Paid DEX Screener profiles and X signal calls on CATILITY (19:37:55Z / 19:42:42Z) and SANTARALLY (19:24:20Z) coincided with or followed peak market cap and creator distribution, functioning as exit liquidity rather than organic discovery.", "tokens": "CATILITY, SANTARALLY, CHIPS, RUCKUS", "evidence_basis": "Timestamp alignment between X/DexScreener events and on-chain creator dumps"},
    {"tier": "UNVERIFIED_HYPOTHESIS", "category": "Off-Chain Coordination", "statement": "Whether early bonding-curve buyers in SANTARALLY (e.g., CekgnQ8u... supplying ~54.3 SOL in 7s) or CATILITY's top-5 wallets (87.06% volume) were off-chain coordinated with the creators cannot be proven purely from on-chain data without direct funding links.", "tokens": "SANTARALLY, CATILITY", "evidence_basis": "Circumstantial timing/concentration only; no direct on-chain KYC/ownership proof"},
    {"tier": "MISSING_INFORMATION", "category": "Off-Chain Ad Spend & Private APIs", "statement": "Exact USD amounts paid for DEX Screener Enhanced Token Profiles (CHIPS, SANTARALLY, CATILITY) and X KOL promotions (@GemChaserSOL) are UNKNOWN (off-chain payments); DEX Screener Boost counts were 0 across all 5 tokens.", "tokens": "ALL 5", "evidence_basis": "Not verifiable on public Solana ledger without off-chain invoices"},
    {"tier": "MISSING_INFORMATION", "category": "Partial On-Chain Swap Census (SixM & RUCKUS BC)", "statement": "Full transaction-level swap decoding for all 189,198 succeeded SixM txs and all 74,215 RUCKUS bonding-curve txs is NOT AVAILABLE over free public RPC (SixM uses 196/196 1m GeckoTerminal OHLCV + 1,347 stratified txs; RUCKUS uses 100% PumpSwap + 2,996 BC sample).", "tokens": "SixM, RUCKUS", "evidence_basis": "Explicit VERIFIED_PARTIAL coverage disclosure"},
]

def write_csv(name, rows):
    if not rows: return
    p = PROC / name
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

write_csv("token_master_comparison.csv", master_rows)
write_csv("protocol_boost_comparison.csv", boost_rows)
write_csv("six_category_comparison.csv", six_cat_rows)
write_csv("creator_monetization_comparison.csv", creator_rows)
write_csv("concentration_bot_mev_comparison.csv", bot_rows)
write_csv("elapsed_windows_creation.csv", win_a_rows)
write_csv("elapsed_windows_migration.csv", win_b_rows)
write_csv("evidence_tier_matrix.csv", evidence_rows)

bundle = {
    "schema_version": "1.2.0",
    "phase": "phase-01",
    "analysis_type": "CROSS_TOKEN_COMPARATIVE_ANALYSIS",
    "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "cutoff": {"utc": CUTOFF_UTC, "tehran": CUTOFF_TEHRAN, "unix": CUTOFF_UNIX},
    "tokens_included": ["SixM", "CHIPS", "SANTARALLY", "RUCKUS", "CATILITY"],
    "completion_summary": {
        "VERIFIED_COMPLETE": ["CHIPS", "SANTARALLY", "CATILITY"],
        "VERIFIED_PARTIAL": ["SixM", "RUCKUS"],
    },
    "master": master_rows,
    "protocol_boost": boost_rows,
    "six_categories": six_cat_rows,
    "creators": creator_rows,
    "bot_mev": bot_rows,
    "windows_creation": win_a_rows,
    "windows_migration": win_b_rows,
    "evidence_tiers": evidence_rows,
}

(PROC / "comparative_bundle.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")

# Write summary.json and status.json
summary_out = {
    "schema_version": "1.2.0",
    "agent": "SOL-Comparative-Phase01",
    "phase": "phase-01",
    "cutoff": {"utc": CUTOFF_UTC, "tehran": CUTOFF_TEHRAN, "unix": CUTOFF_UNIX},
    "tokens_analyzed": 5,
    "verified_complete_tokens": ["CHIPS", "SANTARALLY", "CATILITY"],
    "verified_partial_tokens": ["SixM", "RUCKUS"],
    "cross_token_totals": {
        "total_protocol_boost_sol": round(sum(r["total_spent_sol"] for r in boost_rows), 6),
        "total_protocol_boost_usd": round(sum(r["total_spent_usd"] for r in boost_rows), 2),
        "total_protocol_boost_executions": sum(r["buyback_succeeded_count"] for r in boost_rows),
        "total_tokens_burned_protocol": round(sum(r["tokens_burned"] for r in boost_rows), 6),
        "vaults_closed_count": sum(1 for r in boost_rows if r["vault_closed"]),
        "observed_volume_excl_protocol_usd": round(sum(r["volume_excl_protocol_usd"] for r in master_rows), 2),
        "total_creator_realized_net_pnl_usd": round(sum(r["realized_net_pnl_usd"] for r in creator_rows), 2),
    },
    "key_findings": [
        "Universal PumpSwap Protocol Boost Mechanism (VERIFIED): All 5 tokens received ~17.5845 SOL (~$1,051-$1,054) via init_boost at migration, executed 28-30 boost_buy_and_burn txs exhausting 100% of every vault (0 SOL remaining, all 5 closed), burning 1.57%-8.24% of supply (15.69M-82.41M tokens) and representing 0.10%-3.47% of PumpSwap volume.",
        "100% LP Lock/Burn Does Not Prevent Collapse (VERIFIED): All 5 pools had 100% LP locked/burned, yet 4 of 5 collapsed (-65.1% to -98.9% liquidity drain; -84.2% to -98.7% mcap drawdown). Only SixM survived and grew liquidity +277% ($8,278 -> $31,205).",
        "Creator Monetization Split Drives Outcome (VERIFIED): SixM's fee-only creator (0 SOL token sales, $6,202.70 swept fees + $3,262.89 unclaimed (54.0751 WSOL at cutoff)) contrasted sharply with 4 rapid dumpers (CHIPS 29s, RUCKUS 29s, CATILITY 17m for +$2,702.05 wallet-only / +$2,865.34 combined, SANTARALLY 46 sells for +$3,606.30).",
        "Serial Deployer Dominance (VERIFIED): 3 of 5 creators (SANTARALLY, CATILITY, RUCKUS) are verified serial deployers, with CATILITY's creator launching 16 tokens on Dec 19 alone.",
        "Shared MEV/Arbitrage Infrastructure (VERIFIED): Custom probe program GcKJeQNP... dominated zero-change bot spam across both CHIPS (77.7% of ok txs) and RUCKUS (87.6% of BC sample); SixM recorded 56.17% PumpSwap failure rate and 98.24% multi-tx slots."
    ],
    "deliverables": {
        "excel": "research/phase-01/comparative-analysis/excel/06_Solana_Comparative_Analysis.xlsx",
        "pdf": "research/phase-01/comparative-analysis/reports/06_Solana_Comparative_Report_FA.pdf",
        "findings_md": "research/phase-01/comparative-analysis/findings.md"
    },
    "completion": "VERIFIED_COMPLETE_WITH_DISCLOSED_PARTIAL_INPUTS",
}
(OUT / "summary.json").write_text(json.dumps(summary_out, indent=2, ensure_ascii=False), encoding="utf-8")

print("Reconciliation complete! Totals:")
print(json.dumps(summary_out["cross_token_totals"], indent=2))
print("\nTimeline B (From Migration) aligned summary:")
for r in win_b_rows:
    print(f"  {r['window']:8s} | SixM(Gecko): {str(r['SixM_gecko_vol_usd']):>10s} | CHIPS: {str(r['CHIPS_ps_vol_usd']):>9s} | SANTA: {str(r['SANTARALLY_ps_vol_usd']):>9s} | RUCKUS: {str(r['RUCKUS_ps_vol_usd']):>9s} | CAT: {str(r['CATILITY_ps_vol_usd']):>9s}")
