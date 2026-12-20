#!/usr/bin/env python3
"""Validate file integrity and internal coverage counts; not a completeness proof."""
import csv
import json
import sys
from collections import Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path


def read_csv(directory, name):
    path = directory / name
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def run(directory):
    directory = Path(directory)
    summary = json.loads((directory / "coverage.json").read_text(encoding="utf-8"))
    token = json.loads((directory / "token_info.json").read_text(encoding="utf-8"))
    start = datetime.fromisoformat(summary["start_utc"])
    end = datetime.fromisoformat(summary["end_exclusive_utc"])
    counts = summary["counts"]
    audit = read_csv(directory, "transactions_audit.csv")
    seen = {r["signature"]: r for r in audit}
    assert len(seen) == len(audit) == counts["unique_signatures"]
    trades = read_csv(directory, "trades.csv")
    transfers = read_csv(directory, "transfers.csv")
    wallets = read_csv(directory, "wallets.csv")
    minutes = read_csv(directory, "minute_analysis.csv")
    failed = read_csv(directory, "failed_transactions.csv")
    liquidity = read_csv(directory, "liquidity.csv")
    assert len(trades) == counts["trades"]
    assert len(transfers) == counts["transfers"]
    assert len(wallets) == counts["wallets"]
    assert len(failed) == counts["failed"]
    assert len({(r["signature"], r["event_index"], r["wallet"], r["side"], r["token_amount"]) for r in trades}) == len(trades)
    assert len({r["wallet"] for r in wallets}) == len(wallets)
    sources = {"birdeye", "helius", "rpc_cache"}
    for row in trades:
        ts = datetime.fromisoformat(row["block_time_utc"])
        assert start <= ts < end
        assert seen[row["signature"]]["category"] in ("trade", "creation")
        assert row["side"] in ("buy", "sell")
        assert row.get("source") in sources
        if row["usd_estimate"] and row["historical_sol_usd"] and row["sol_amount"]:
            expected = Decimal(row["sol_amount"]) * Decimal(row["historical_sol_usd"])
            assert abs(Decimal(row["usd_estimate"]) - expected) <= Decimal("0.00000002")
    for row in transfers:
        ts = datetime.fromisoformat(row["block_time_utc"])
        assert start <= ts < end
        assert seen[row["signature"]]["category"] not in ("failed", "missing_tx", "fetch_error")
        assert row["related_to_trade"] in ("True", "False", "true", "false")
        assert row.get("source") in sources
    for row in liquidity:
        if str(row.get("in_first_window")).lower() == "true":
            ts = datetime.fromisoformat(row["block_time_utc"])
            assert start <= ts < end
    assert abs((end - start).total_seconds() - summary["window_seconds"]) < 1e-6
    assert len(minutes) == int(summary["window_seconds"] // 60)
    assert all(r.get("new_traders") not in ("", None) for r in minutes)
    def order_key(row):
        event = str(row.get("event_index") or "")
        if event.startswith("cpi:"):
            event = event[4:]
        parts = event.split(".")
        ins = int(parts[0]) if parts and parts[0].isdigit() else 0
        inner = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
        return (int(row["slot"]), int(row.get("transaction_index") or 0), ins, inner)
    assert trades == sorted(trades, key=order_key)
    buys = sum(1 for r in trades if r["side"] == "buy")
    sells = sum(1 for r in trades if r["side"] == "sell")
    assert buys == counts["buys"] and sells == counts["sells"]
    assert sum(int(r["buy_count"]) for r in wallets) == buys
    assert sum(int(r["sell_count"]) for r in wallets) == sells
    cats = Counter(r["category"] for r in audit)
    assert sum(cats.values()) == counts["unique_signatures"]
    assert token["mint"] == summary["mint"]
    for row in audit:
        assert row.get("source") in sources
    print("CSV integrity and reconciliation: PASS (not a chain completeness check)")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
