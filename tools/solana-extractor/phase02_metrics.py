#!/usr/bin/env python3
"""Compute Phase 02 comparative metrics from extracted first-hour files."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "research" / "phase-02"
TOKENS = ROOT / "tokens"
OUT = ROOT / "comparative"
SUPPLY = Decimal("1000000000")
WINDOWS = (1, 3, 5, 10, 15, 30, 60)
SUSPECT = "ARu4n5mFdZogZAravu7CcizaojWnS6oqka37gdLT5SZn"
FIRST_RUN_COSTS = {
    "Rattle_Client": {"runtime_seconds": "113.034", "birdeye": "191", "helius": "151", "note": "phase-01 extract reused; not rerun in phase 02"},
    "CATILITY": {"runtime_seconds": "177.803+25.672", "birdeye": "496", "helius": "261", "note": "496/261 are the tracked counters after the pilot and dense-transfer resume; the later cache resume overwrote coverage credits to 1/110"},
    "AppuBot": {"runtime_seconds": "119.941", "birdeye": "300", "helius": "61", "note": "first run"},
    "Rae": {"runtime_seconds": "449.709+7.848", "birdeye": "997", "helius": "421", "note": "Birdeye and Helius are account/tracker deltas around the first run; later creator-fix resume overwrote coverage credits"},
    "RUCKUS": {"runtime_seconds": "139.93", "birdeye": "348", "helius": "111", "note": "first run"},
    "SANTARALLY": {"runtime_seconds": "639.5", "birdeye": "1752", "helius": "331", "note": "first run"},
    "CHIPS": {"runtime_seconds": "630.771", "birdeye": "1692", "helius": "331", "note": "first run"},
}


def cost_row(token):
    if token["name"] in FIRST_RUN_COSTS:
        known = FIRST_RUN_COSTS[token["name"]]
        return {
            "token": token["name"],
            "extract_status": "EXTRACTED" if token["name"] != "Rattle_Client" else "REUSED_PHASE_01",
            "runtime_seconds": known["runtime_seconds"],
            "birdeye_used": known["birdeye"],
            "helius_used": known["helius"],
            "financial_cost_usd": 0,
            "note": known["note"],
        }
    credits = token["coverage"].get("credits") or {}
    return {
        "token": token["name"],
        "extract_status": "EXTRACTED",
        "runtime_seconds": token["coverage"].get("runtime_seconds"),
        "birdeye_used": credits.get("birdeye_used_cumulative", credits.get("birdeye_used_reported")),
        "helius_used": credits.get("helius_used_cumulative", credits.get("helius_tracked_credits_uncached")),
        "financial_cost_usd": 0,
        "note": "cumulative counters; resume does not reset them",
    }


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def D(value):
    if value in (None, "", "UNKNOWN"):
        return None
    return Decimal(str(value))


def S(value):
    if value is None:
        return "UNKNOWN"
    if isinstance(value, Decimal):
        return format(value, "f")
    return str(value)


def load_token(name):
    folder = TOKENS / name
    if not (folder / "trades.csv").exists():
        return None
    return {
        "name": name,
        "info": json.loads((folder / "token_info.json").read_text(encoding="utf-8")),
        "coverage": json.loads((folder / "coverage.json").read_text(encoding="utf-8")),
        "trades": read_csv(folder / "trades.csv"),
        "transfers": read_csv(folder / "transfers.csv"),
        "wallets": read_csv(folder / "wallets.csv"),
        "failed": read_csv(folder / "failed_transactions.csv"),
        "minutes": read_csv(folder / "minute_analysis.csv"),
    }


def creator_metrics(token):
    info = token["info"]
    creator = info["creator"]
    trades = [t for t in token["trades"] if t["wallet"] == creator]
    buys = [t for t in trades if t["side"] == "buy"]
    sells = [t for t in trades if t["side"] == "sell"]
    first = token["trades"][0] if token["trades"] else {}
    initial = first if first.get("wallet") == creator and first.get("side") == "buy" and first.get("signature") == info.get("creation_signature") else None
    later_buys = [t for t in buys if initial is None or t is not initial and t["signature"] != info.get("creation_signature")]
    transfers = [t for t in token["transfers"] if creator in (t.get("source_wallet"), t.get("destination_wallet")) and t.get("related_to_trade") == "False"]
    wallet = next((w for w in token["wallets"] if w["wallet"] == creator), {})
    sol_paid = sum((D(t["sol_amount"]) or Decimal(0)) for t in buys)
    sol_recv = sum((D(t["sol_amount"]) or Decimal(0)) for t in sells)
    init_tokens = D(initial["token_amount"]) if initial else None
    return {
        "token": token["name"],
        "symbol": info.get("symbol"),
        "creator_wallet": creator,
        "create_event_creator": info.get("create_event_creator") or (token["coverage"].get("creation") or {}).get("create_event_creator") or "UNKNOWN",
        "initial_buy_tokens": S(init_tokens),
        "initial_buy_supply_pct": S((init_tokens / SUPPLY * 100) if init_tokens is not None else None),
        "initial_buy_sol": initial["sol_amount"] if initial else "UNKNOWN",
        "later_buy_count": len(later_buys),
        "sell_count": len(sells),
        "first_sell_seconds": sells[0]["seconds_since_creation"] if sells else "UNKNOWN",
        "sol_paid": S(sol_paid),
        "sol_received": S(sol_recv),
        "independent_transfer_count": len(transfers),
        "closing_balance_observed_reconstructed": wallet.get("closing_token_balance") or "UNKNOWN",
        "balance_basis": wallet.get("balance_basis") or "OBSERVED_RECONSTRUCTED_BALANCE",
        "net_cash_flow_sol": S(sol_recv - sol_paid),
        "pnl_status": "CASH_FLOW_ONLY_NOT_REALIZED_PNL",
        "suspect_bot_excluded_from_creator_view": "True",
    }


def wallet_metrics(token):
    traders = [w for w in token["wallets"] if int(w.get("buy_count") or 0) + int(w.get("sell_count") or 0) > 0]
    transfer_only = [w for w in token["wallets"] if (w.get("wallet_role") or "") == "transfer_only"]
    buyers = [w for w in traders if int(w.get("buy_count") or 0) > 0]
    sellers = [w for w in traders if int(w.get("sell_count") or 0) > 0]
    both = [w for w in traders if int(w.get("buy_count") or 0) > 0 and int(w.get("sell_count") or 0) > 0]
    repeated = [w for w in traders if int(w.get("total_trades") or 0) > 1]
    vol = sum((D(w.get("total_trading_volume_sol")) or Decimal(0)) for w in traders)
    repeated_vol = sum((D(w.get("total_trading_volume_sol")) or Decimal(0)) for w in repeated)
    ranked = sorted(traders, key=lambda w: D(w.get("total_trading_volume_sol")) or Decimal(0), reverse=True)

    def share(n):
        if not vol:
            return None
        return sum((D(w.get("total_trading_volume_sol")) or Decimal(0)) for w in ranked[:n]) / vol

    gaps = []
    by_wallet = defaultdict(list)
    for trade in token["trades"]:
        by_wallet[trade["wallet"]].append(trade)
    for rows in by_wallet.values():
        buys = [int(r["seconds_since_creation"]) for r in rows if r["side"] == "buy" and r.get("seconds_since_creation") != ""]
        sells = [int(r["seconds_since_creation"]) for r in rows if r["side"] == "sell" and r.get("seconds_since_creation") != ""]
        if buys and sells:
            gaps.append(min(sells) - min(buys))
    same_slot = sum(1 for w in traders if str(w.get("same_slot_trading")) == "True")
    suspect = next((w for w in token["wallets"] if w["wallet"] == SUSPECT), None)
    return {
        "token": token["name"],
        "unique_traders": len(traders),
        "transfer_only_wallets": len(transfer_only),
        "unique_buyers": len(buyers),
        "unique_sellers": len(sellers),
        "wallets_bought_and_sold": len(both),
        "repeated_wallets": len(repeated),
        "repeated_volume_share": S(repeated_vol / vol if vol else None),
        "top5_volume_share": S(share(5)),
        "top10_volume_share": S(share(10)),
        "top20_volume_share": S(share(20)),
        "median_first_buy_to_first_sell_seconds": S(sorted(gaps)[len(gaps) // 2] if gaps else None),
        "same_slot_wallets": same_slot,
        "transfer_participant_wallets": token["coverage"]["counts"].get("transfer_participant_wallets", "UNKNOWN"),
        "suspect_bot_present": "True" if suspect else "False",
        "suspect_bot_role": (suspect.get("wallet_role") or "UNKNOWN") if suspect else "",
        "suspect_bot_trades": suspect.get("total_trades") if suspect else "UNKNOWN",
        "suspect_bot_volume_sol": suspect.get("total_trading_volume_sol") if suspect else "UNKNOWN",
        "suspect_bot_tag": "CROSS_TOKEN_BOT_SUSPECTED" if suspect else "",
        "suspect_bot_shown_separately": "True",
        "cash_flow_note": "wallet net cash flow is not realized PnL",
        "balance_basis": "OBSERVED_RECONSTRUCTED_BALANCE",
    }


def window_metrics(token):
    start = int(token["info"]["creation_block_time"])
    creator = token["info"]["creator"]
    rows = []
    seen = set()
    for minutes in WINDOWS:
        end = start + minutes * 60
        bucket = [t for t in token["trades"] if start <= int(t.get("block_unix_time") or 0) < end or (
            t.get("seconds_since_creation") != "" and 0 <= int(float(t["seconds_since_creation"])) < minutes * 60
        )]
        # seconds_since_creation is the reliable window key
        bucket = [t for t in token["trades"] if t.get("seconds_since_creation") != "" and 0 <= int(float(t["seconds_since_creation"])) < minutes * 60]
        buys = [t for t in bucket if t["side"] == "buy"]
        sells = [t for t in bucket if t["side"] == "sell"]
        buy_vol = sum((D(t["sol_amount"]) or Decimal(0)) for t in buys)
        sell_vol = sum((D(t["sol_amount"]) or Decimal(0)) for t in sells)
        traders = {t["wallet"] for t in bucket}
        new_traders = traders - seen
        seen |= traders
        prices = [D(t["execution_price_sol"]) for t in bucket if t.get("execution_price_sol")]
        price_change = None
        if prices and prices[0]:
            price_change = (prices[-1] - prices[0]) / prices[0] * 100
        failed = [f for f in token["failed"] if f.get("seconds_since_creation") != "" and 0 <= int(float(f["seconds_since_creation"])) < minutes * 60]
        wallet_vol = defaultdict(lambda: Decimal(0))
        repeated_vol = Decimal(0)
        counts = defaultdict(int)
        for t in bucket:
            wallet_vol[t["wallet"]] += D(t["sol_amount"]) or Decimal(0)
            counts[t["wallet"]] += 1
        total = sum(wallet_vol.values())
        repeated_vol = sum(v for w, v in wallet_vol.items() if counts[w] > 1)
        top = sorted(wallet_vol.values(), reverse=True)
        rows.append({
            "token": token["name"],
            "window_minutes": minutes,
            "buy_count": len(buys),
            "sell_count": len(sells),
            "buy_volume_sol": S(buy_vol),
            "sell_volume_sol": S(sell_vol),
            "net_buy_sell_sol": S(buy_vol - sell_vol),
            "net_flow_note": "net buy-sell flow is not new capital inflow",
            "new_traders": len(new_traders),
            "unique_traders": len(traders),
            "price_change_pct": S(price_change),
            "creator_trades": sum(1 for t in bucket if t["wallet"] == creator),
            "failed_transactions": len(failed),
            "top5_volume_share": S((sum(top[:5]) / total) if total else None),
            "repeated_trade_volume_share": S((repeated_vol / total) if total else None),
        })
    return rows


def main():
    selection_rows = read_csv(ROOT / "token_selection.csv")
    selection = {("Rattle_Client" if r["symbol"] == "RATTLE" else r["symbol"]): r for r in selection_rows}
    loaded = []
    missing = []
    for name in ["Rattle_Client", "CHIPS", "RUCKUS", "SANTARALLY", "CATILITY", "Rae", "AppuBot", "SixM", "RatX", "BarkLM"]:
        token = load_token(name)
        if token is None:
            missing.append(name)
        else:
            loaded.append(token)

    comparison = []
    creators = []
    wallets = []
    windows = []
    coverage_rows = []
    costs = []
    wallet_tokens = defaultdict(set)
    wallet_stats = defaultdict(lambda: {"tokens": set(), "transfer_tokens": set(), "roles": set(), "trades": 0, "buy_sol": Decimal(0), "sell_sol": Decimal(0), "repeated": False, "creator_link": set()})

    for token in loaded:
        info = token["info"]
        cov = token["coverage"]
        creators.append(creator_metrics(token))
        wallets.append(wallet_metrics(token))
        windows.extend(window_metrics(token))
        comparison.append({
            "token": token["name"],
            "symbol": info.get("symbol"),
            "mint": info.get("mint"),
            "trades": cov["counts"]["trades"],
            "buys": cov["counts"]["buys"],
            "sells": cov["counts"]["sells"],
            "transfers": cov["counts"]["transfers"],
            "wallets_involved": cov["counts"]["wallets"],
            "unique_trader_wallets": cov["counts"].get("unique_trader_wallets", "UNKNOWN"),
            "transfer_participant_wallets": cov["counts"].get("transfer_participant_wallets", "UNKNOWN"),
            "failed": cov["counts"]["failed"],
            "volume_sol": cov.get("volume_sol"),
            "volume_usd": cov.get("volume_usd"),
            "protocols": "|".join(sorted({t["protocol"] for t in token["trades"]})),
            "coverage_trades": cov["coverage"].get("trades"),
            "coverage_transfers": cov["coverage"].get("transfers"),
        })
        coverage_rows.append({
            "token": token["name"],
            **{f"coverage_{k}": v for k, v in cov["coverage"].items()},
            "transfer_total_match": cov.get("transfer_total_match"),
            "trade_coverage_reason": cov.get("trade_coverage_reason"),
            "balance_basis": cov.get("balance_basis") or "OBSERVED_RECONSTRUCTED_BALANCE",
            "gecko_utc_mismatch_count": ((cov.get("gecko_utc_comparison") or {}).get("mismatch_count")),
            "gecko_legacy_creation_relative_mismatch_count": cov.get("gecko_creation_relative_mismatch_count", cov.get("gecko_mismatch_count")),
        })
        costs.append(cost_row(token))
        creator = info["creator"]
        for row in token["wallets"]:
            wallet = row["wallet"]
            stats = wallet_stats[wallet]
            stats["tokens"].add(token["name"])
            stats["roles"].add(row.get("wallet_role") or "UNKNOWN")
            if str(row.get("repeated_trading")) == "True":
                stats["repeated"] = True
        for trade in token["trades"]:
            wallet = trade["wallet"]
            stats = wallet_stats[wallet]
            stats["tokens"].add(token["name"])
            stats["trades"] += 1
            if trade["side"] == "buy":
                stats["buy_sol"] += D(trade["sol_amount"]) or Decimal(0)
            else:
                stats["sell_sol"] += D(trade["sol_amount"]) or Decimal(0)
        for tr in token["transfers"]:
            for addr in (tr.get("source_wallet"), tr.get("destination_wallet")):
                if addr:
                    wallet_stats[addr]["tokens"].add(token["name"])
                    wallet_stats[addr]["transfer_tokens"].add(token["name"])
            if tr.get("related_to_trade") == "False" and creator in (tr.get("source_wallet"), tr.get("destination_wallet")):
                other = tr.get("destination_wallet") if tr.get("source_wallet") == creator else tr.get("source_wallet")
                if other:
                    wallet_stats[other]["creator_link"].add(token["name"])

    cross = []
    for wallet, stats in wallet_stats.items():
        tokens = sorted(stats["tokens"])
        net = stats["sell_sol"] - stats["buy_sol"]
        cross.append({
            "wallet": wallet,
            "token_count": len(tokens),
            "tokens": "|".join(tokens),
            "activity_scope": "single_token" if len(tokens) == 1 else "cross_token",
            "trade_count": stats["trades"],
            "repeated_trading": str(stats["repeated"] or stats["trades"] > 1),
            "buy_sol": S(stats["buy_sol"]),
            "sell_sol": S(stats["sell_sol"]),
            "net_cash_flow_sol": S(net),
            "cash_flow_sign": "positive" if net > 0 else "negative" if net < 0 else "flat",
            "balanced_buy_sell": str(stats["buy_sol"] > 0 and stats["sell_sol"] > 0 and abs(stats["buy_sol"] - stats["sell_sol"]) <= (stats["buy_sol"] + stats["sell_sol"]) * Decimal("0.1")),
            "transfer_token_count": len(stats["transfer_tokens"]),
            "wallet_roles": "|".join(sorted(stats["roles"])) or "UNKNOWN",
            "trader_on_any_token": str("trader" in stats["roles"]),
            "transfer_only_on_all_seen_tokens": str(stats["roles"] == {"transfer_only"}),
            "creator_independent_transfer_tokens": "|".join(sorted(stats["creator_link"])) or "",
            "tag": "CROSS_TOKEN_BOT_SUSPECTED" if wallet == SUSPECT else "",
            "shown_separately": "True" if wallet == SUSPECT else "False",
            "note": "shared or repeated activity is not proof of market manipulation or common ownership",
        })
    cross.sort(key=lambda r: (-int(r["token_count"]), -int(r["trade_count"]), r["wallet"]))

    for name in missing:
        comparison.append({
            "token": name,
            "symbol": name,
            "mint": (selection.get(name) or {}).get("mint_address") or "UNKNOWN",
            "trades": "UNKNOWN",
            "buys": "UNKNOWN",
            "sells": "UNKNOWN",
            "transfers": "UNKNOWN",
            "wallets_involved": "UNKNOWN",
            "unique_trader_wallets": "UNKNOWN",
            "transfer_participant_wallets": "UNKNOWN",
            "failed": "UNKNOWN",
            "volume_sol": "UNKNOWN",
            "volume_usd": "UNKNOWN",
            "protocols": "UNKNOWN",
            "coverage_trades": "NOT_EXTRACTED_BIRDEYE_CAP",
            "coverage_transfers": "NOT_EXTRACTED_BIRDEYE_CAP",
        })
        costs.append({
            "token": name,
            "extract_status": "NOT_EXTRACTED_BIRDEYE_CAP",
            "runtime_seconds": "818.744",
            "birdeye_used": "UNKNOWN",
            "helius_used": "UNKNOWN",
            "financial_cost_usd": 0,
            "note": "first-hour extract started and stopped at the phase Birdeye cap of 15000 before standard outputs were written; runner elapsed 818.744s; token credit counters were not written",
        })
        sel = selection.get(name) or {}
        creators.append({
            "token": name,
            "symbol": sel.get("symbol") or name,
            "creator_wallet": sel.get("creator_wallet") or "UNKNOWN",
            "create_event_creator": "UNKNOWN",
            "initial_buy_tokens": "UNKNOWN",
            "initial_buy_supply_pct": "UNKNOWN",
            "initial_buy_sol": "UNKNOWN",
            "later_buy_count": "UNKNOWN",
            "sell_count": "UNKNOWN",
            "first_sell_seconds": "UNKNOWN",
            "sol_paid": "UNKNOWN",
            "sol_received": "UNKNOWN",
            "independent_transfer_count": "UNKNOWN",
            "closing_balance_observed_reconstructed": "UNKNOWN",
            "balance_basis": "UNKNOWN",
            "net_cash_flow_sol": "UNKNOWN",
            "pnl_status": "NOT_EXTRACTED_BIRDEYE_CAP",
            "suspect_bot_excluded_from_creator_view": "UNKNOWN",
        })
        wallets.append({
            "token": name,
            "unique_traders": "UNKNOWN",
            "transfer_only_wallets": "UNKNOWN",
            "unique_buyers": "UNKNOWN",
            "unique_sellers": "UNKNOWN",
            "wallets_bought_and_sold": "UNKNOWN",
            "repeated_wallets": "UNKNOWN",
            "repeated_volume_share": "UNKNOWN",
            "top5_volume_share": "UNKNOWN",
            "top10_volume_share": "UNKNOWN",
            "top20_volume_share": "UNKNOWN",
            "median_first_buy_to_first_sell_seconds": "UNKNOWN",
            "same_slot_wallets": "UNKNOWN",
            "transfer_participant_wallets": "UNKNOWN",
            "suspect_bot_present": "UNKNOWN",
            "suspect_bot_role": "UNKNOWN",
            "suspect_bot_trades": "UNKNOWN",
            "suspect_bot_volume_sol": "UNKNOWN",
            "suspect_bot_tag": "UNKNOWN",
            "suspect_bot_shown_separately": "UNKNOWN",
            "cash_flow_note": "first-hour extract stopped before standard outputs were written",
            "balance_basis": "UNKNOWN",
        })
        for minutes in WINDOWS:
            windows.append({
                "token": name,
                "window_minutes": minutes,
                "buy_count": "UNKNOWN",
                "sell_count": "UNKNOWN",
                "buy_volume_sol": "UNKNOWN",
                "sell_volume_sol": "UNKNOWN",
                "net_buy_sell_sol": "UNKNOWN",
                "net_flow_note": "first-hour extract stopped before standard outputs were written",
                "new_traders": "UNKNOWN",
                "unique_traders": "UNKNOWN",
                "price_change_pct": "UNKNOWN",
                "creator_trades": "UNKNOWN",
                "failed_transactions": "UNKNOWN",
                "top5_volume_share": "UNKNOWN",
                "repeated_trade_volume_share": "UNKNOWN",
            })
        coverage_rows.append({
            "token": name,
            "coverage_token_info": "NOT_EXTRACTED_BIRDEYE_CAP",
            "coverage_trades": "NOT_EXTRACTED_BIRDEYE_CAP",
            "coverage_transfers": "NOT_EXTRACTED_BIRDEYE_CAP",
            "coverage_wallets": "NOT_EXTRACTED_BIRDEYE_CAP",
            "coverage_creator": "NOT_EXTRACTED_BIRDEYE_CAP",
            "coverage_liquidity": "NOT_EXTRACTED_BIRDEYE_CAP",
            "coverage_minute_analysis": "NOT_EXTRACTED_BIRDEYE_CAP",
            "coverage_failed_transactions": "NOT_EXTRACTED_BIRDEYE_CAP",
            "transfer_total_match": "UNKNOWN",
            "trade_coverage_reason": "first-hour extract stopped at the Birdeye phase cap before standard outputs were written",
            "balance_basis": "UNKNOWN",
            "gecko_utc_mismatch_count": "UNKNOWN",
            "gecko_legacy_creation_relative_mismatch_count": "UNKNOWN",
        })

    write_csv(OUT / "token_comparison.csv", comparison, list(comparison[0]))
    write_csv(OUT / "creator_comparison.csv", creators, list(creators[0]))
    write_csv(OUT / "wallet_behavior_comparison.csv", wallets, list(wallets[0]))
    write_csv(OUT / "cross_token_wallets.csv", cross, list(cross[0]))
    write_csv(OUT / "time_window_comparison.csv", windows, list(windows[0]))
    write_csv(OUT / "data_coverage_comparison.csv", coverage_rows, list(coverage_rows[0]))
    write_csv(OUT / "extraction_costs.csv", costs, list(costs[0]))
    summary = {
        "extracted": [t["name"] for t in loaded],
        "missing_due_to_birdeye_cap": missing,
        "cross_token_wallets": sum(1 for r in cross if r["activity_scope"] == "cross_token"),
        "single_token_wallets": sum(1 for r in cross if r["activity_scope"] == "single_token"),
        "suspect_rows": sum(1 for r in cross if r["tag"]),
    }
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
