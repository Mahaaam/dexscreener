#!/usr/bin/env python3
"""Export Phase 05 census tables, coverage, Excel dashboard, and manifest."""
from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "MARKET_CENSUS.sqlite"
TEHRAN = timezone(timedelta(hours=3, minutes=30))
HORIZONS = [
    ("10s", 10), ("30s", 30), ("1m", 60), ("5m", 300), ("15m", 900), ("30m", 1800),
    ("1h", 3600), ("2h", 7200), ("3h", 10800), ("4h", 14400), ("6h", 21600),
    ("8h", 28800), ("12h", 43200), ("18h", 64800), ("24h", 86400), ("48h", 172800),
    ("72h", 259200), ("7d", 604800),
]
CENSUS_END = int(datetime(2026, 12, 21, 17, 49, tzinfo=TEHRAN).timestamp())


def utc_iso(ts):
    if ts in (None, ""):
        return "UNKNOWN"
    return datetime.fromtimestamp(int(ts), timezone.utc).isoformat()


def tehran_iso(ts):
    if ts in (None, ""):
        return "UNKNOWN"
    return datetime.fromtimestamp(int(ts), TEHRAN).isoformat()


def ms_to_unix(value):
    if value in (None, "", 0):
        return None
    value = int(value)
    return value // 1000 if value > 10_000_000_000 else value


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def volume_bucket(value):
    if value is None:
        return "UNKNOWN"
    if value == 0:
        return "0"
    if value < 100:
        return "<100"
    if value < 1000:
        return "100-1000"
    if value < 10000:
        return "1000-10000"
    if value < 50000:
        return "10000-50000"
    if value < 100000:
        return "50000-100000"
    if value < 500000:
        return "100000-500000"
    if value < 1000000:
        return "500000-1000000"
    return ">1000000"


def mcap_bucket(value):
    return volume_bucket(value)


def price_bucket(value):
    if value is None:
        return "UNKNOWN"
    if value <= -90:
        return "down_gt_90"
    if value <= -50:
        return "down_50_90"
    if value < 0:
        return "down_lt_50"
    if value == 0:
        return "flat"
    if value < 100:
        return "up_lt_100"
    if value < 500:
        return "up_100_500"
    if value < 1000:
        return "up_500_1000"
    return "up_gt_1000"


def dex_price_change(conn, mint):
    row = conn.execute("SELECT raw_json FROM dex_pairs WHERE mint=? LIMIT 1", (mint,)).fetchone()
    if not row or not row["raw_json"]:
        return None
    try:
        pair = json.loads(row["raw_json"])
    except json.JSONDecodeError:
        return None
    change = (pair.get("priceChange") or {}).get("h24")
    if change is None:
        return None
    return float(change)


def trade_class(row, now_unix):
    last_trade = ms_to_unix(row["last_trade_ms"])
    migrated = bool(row["complete"]) or bool(row["migrated_at"]) or bool(row["pump_swap_pool"])
    dex_txns = row["dex_txns_h24"]
    if row["pump_status"] == "FETCHED" and last_trade is None and row["buyers_first_10s"] == 0 and (dex_txns in (None, 0)):
        return "NO_TRADE_CONFIRMED"
    if row["pump_status"] != "FETCHED" and not (dex_txns or 0) and not migrated:
        return "INSUFFICIENT_INFO"
    if not migrated:
        return "TRADED_NOT_MIGRATED_INDEPENDENCE_UNVERIFIED"
    if last_trade is None:
        return "MIGRATED_LOW_OR_INACTIVE"
    age = now_unix - last_trade
    if age <= 3600:
        return "MIGRATED_ACTIVE"
    return "MIGRATED_LOW_OR_INACTIVE"


def activity_status(last_trade, now_unix):
    if last_trade is None:
        return "UNKNOWN"
    age = now_unix - last_trade
    if age <= 900:
        return "ACTIVE_WITHIN_15M"
    if age <= 3600:
        return "ACTIVE_WITHIN_1H"
    if age <= 21600:
        return "ACTIVE_WITHIN_6H"
    if age <= 86400:
        return "ACTIVE_WITHIN_24H"
    return "INACTIVE_OVER_24H"


def main():
    conn = sqlite3.connect(DB_PATH, timeout=60)
    conn.row_factory = sqlite3.Row
    tokens = [dict(row) for row in conn.execute("SELECT * FROM tokens ORDER BY created_unix, mint")]
    now_unix = int(datetime.now(timezone.utc).timestamp())
    export_at = datetime.now(timezone.utc).isoformat()

    all_rows = []
    perf_rows = []
    life_rows = []
    liq_rows = []
    fee_rows = []
    creators = defaultdict(lambda: {
        "tokens": 0, "no_trade_confirmed": 0, "traded": 0, "migrated": 0,
        "volume_24h_usd_snapshot": 0.0, "volume_known": 0, "fee_real": "UNAVAILABLE",
    })

    for row in tokens:
        last_trade = ms_to_unix(row["last_trade_ms"])
        created = row["created_unix"]
        klass = trade_class(row, now_unix)
        migrated = bool(row["complete"]) or bool(row["migrated_at"]) or bool(row["pump_swap_pool"])
        vol = row["volume_24h_usd"] if row["pump_status"] == "FETCHED" else row["dex_volume_h24"]
        mcap = row["usd_market_cap"] if row["usd_market_cap"] is not None else row["dex_market_cap"]
        liq = row["dex_liquidity_usd"]
        price_change = dex_price_change(conn, row["mint"])
        all_rows.append({
            "mint": row["mint"],
            "name": row["name"] or "UNKNOWN",
            "symbol": row["symbol"] or "UNKNOWN",
            "platform": "pump.fun",
            "creator": row["creator"] or "UNKNOWN",
            "pump_creator": row["pump_creator"] or "UNKNOWN",
            "created_unix": created,
            "created_utc": utc_iso(created),
            "created_tehran": tehran_iso(created),
            "creation_slot": "UNKNOWN",
            "creation_signature": row["create_tx"] or "UNKNOWN",
            "trading_open_unix": "UNKNOWN",
            "first_trade_unix": "UNKNOWN",
            "create_to_first_trade_s": "UNKNOWN",
            "buyers_first_10s": row["buyers_first_10s"] if row["buyers_first_10s"] is not None else "UNKNOWN",
            "bundle_supply_share": row["bundle_supply_share"] if row["bundle_supply_share"] is not None else "UNKNOWN",
            "initial_supply": row["total_supply"] or "UNKNOWN",
            "current_supply": row["total_supply"] or "UNKNOWN",
            "initial_price": "UNKNOWN",
            "creator_initial_capital": "UNKNOWN",
            "creator_tokens_bought": "UNKNOWN",
            "creator_initial_ownership_pct": "UNKNOWN",
            "mint_authority": "UNKNOWN",
            "freeze_authority": "UNKNOWN",
            "bonding_curve": row["bonding_curve"] or "UNKNOWN",
            "pools": "|".join([p for p in (row["pump_swap_pool"], row["raydium_pool"]) if p]) or "UNKNOWN",
            "migrated": "YES" if migrated else ("NO" if row["pump_status"] == "FETCHED" or row["migrated_at"] is None else "UNKNOWN"),
            "migrated_at_unix": row["migrated_at"] if row["migrated_at"] else "UNKNOWN",
            "create_to_migration_s": (row["migrated_at"] - created) if row["migrated_at"] else "UNKNOWN",
            "liquidity_lock_or_burn": "UNKNOWN",
            "trade_class": klass,
            "pump_status": row["pump_status"] or "UNAVAILABLE",
            "dex_status": row["dex_status"] or "UNAVAILABLE",
            "last_trade_unix": last_trade if last_trade else "UNKNOWN",
            "snapshot_market_cap_usd": mcap if mcap is not None else "UNKNOWN",
            "snapshot_volume_24h_usd": vol if vol is not None else "UNKNOWN",
            "dex_txns_h24": row["dex_txns_h24"] if row["dex_txns_h24"] is not None else "UNKNOWN",
            "dex_liquidity_usd": row["dex_liquidity_usd"] if row["dex_liquidity_usd"] is not None else "UNKNOWN",
            "snapshot_price_change_h24_pct": price_change if price_change is not None else "UNKNOWN",
            "snapshot_note": "current snapshot, not a creation-horizon measurement",
        })
        if klass == "NO_TRADE_CONFIRMED":
            creators[row["creator"]]["no_trade_confirmed"] += 1
        elif klass != "INSUFFICIENT_INFO":
            creators[row["creator"]]["traded"] += 1
        creators[row["creator"]]["tokens"] += 1
        if migrated:
            creators[row["creator"]]["migrated"] += 1
        if vol is not None:
            creators[row["creator"]]["volume_24h_usd_snapshot"] += float(vol)
            creators[row["creator"]]["volume_known"] += 1

        for label, seconds in HORIZONS + [("last_observed_trade", None), ("latest_update", None)]:
            if seconds is None:
                status = "UNAVAILABLE"
                elapsed_census = "UNKNOWN"
                elapsed_now = "UNKNOWN"
            else:
                elapsed_census = "ELAPSED" if created + seconds <= CENSUS_END else "NOT_ELAPSED"
                elapsed_now = "ELAPSED" if created + seconds <= now_unix else "NOT_ELAPSED"
                status = "NOT_ELAPSED" if elapsed_now == "NOT_ELAPSED" else "UNAVAILABLE"
            perf_rows.append({
                "mint": row["mint"],
                "horizon": label,
                "horizon_seconds": seconds if seconds is not None else "UNKNOWN",
                "status_at_census_end": "NOT_ELAPSED" if elapsed_census == "NOT_ELAPSED" else ("UNAVAILABLE" if seconds is not None else "UNAVAILABLE"),
                "status_at_latest": status if seconds is not None else "UNAVAILABLE",
                "cumulative_trades": "UNAVAILABLE",
                "interval_trades": "UNAVAILABLE",
                "buys": "UNAVAILABLE",
                "sells": "UNAVAILABLE",
                "volume_sol": "UNAVAILABLE",
                "volume_usd": "UNAVAILABLE",
                "unique_traders": "UNAVAILABLE",
                "market_cap": "UNAVAILABLE",
                "fdv": "UNAVAILABLE",
                "liquidity": "UNAVAILABLE",
                "real_sol_reserve": "UNAVAILABLE",
                "virtual_sol_reserve": "UNAVAILABLE",
                "note": "trade-level history was not available at census scale from free sources",
            })

        life_rows.append({
            "mint": row["mint"],
            "first_trade_unix": "UNKNOWN",
            "last_trade_unix": last_trade if last_trade else "UNKNOWN",
            "trading_life_s": "UNKNOWN",
            "time_to_ath": "UNKNOWN",
            "ath_market_cap": row["ath_market_cap"] if row["ath_market_cap"] is not None else "UNKNOWN",
            "ath_market_cap_timestamp": row["ath_market_cap_timestamp"] if row["ath_market_cap_timestamp"] else "UNKNOWN",
            "time_to_max_liquidity": "UNKNOWN",
            "pause_count": "UNKNOWN",
            "last_valid_price": row["price_usd"] if row["price_usd"] is not None else (row["dex_price_usd"] if row["dex_price_usd"] is not None else "UNKNOWN"),
            "last_valid_market_cap": mcap if mcap is not None else "UNKNOWN",
            "remaining_pool_capital_usd": liq if liq is not None else "UNKNOWN",
            "liquidity_drawdown_from_peak": "UNKNOWN",
            "first_2h_volume_share": "UNKNOWN",
            "fee_revenue_observed": "UNAVAILABLE",
            "activity_status": activity_status(last_trade, now_unix),
            "right_censored": "RIGHT_CENSORED",
            "observation_note": "temporary pause is not treated as token death; later horizons remain updatable",
        })
        liq_rows.append({
            "mint": row["mint"],
            "dex_pair_count": row["dex_pair_count"] if row["dex_pair_count"] is not None else "UNKNOWN",
            "dex_liquidity_usd_snapshot": liq if liq is not None else "UNKNOWN",
            "real_sol_reserves": row["real_sol_reserves"] or "UNKNOWN",
            "real_token_reserves": row["real_token_reserves"] or "UNKNOWN",
            "virtual_sol_reserves": row["virtual_sol_reserves"] or "UNKNOWN",
            "virtual_token_reserves": row["virtual_token_reserves"] or "UNKNOWN",
            "market_cap_usd_snapshot": mcap if mcap is not None else "UNKNOWN",
            "fdv_usd_snapshot": row["fdv_usd"] if row["fdv_usd"] is not None else (row["dex_fdv"] if row["dex_fdv"] is not None else "UNKNOWN"),
            "reserve_note": "virtual reserves are not real pool capital; missing liquidity is UNKNOWN, not zero",
        })
        fee_rows.append({
            "mint": row["mint"],
            "creator": row["creator"] or "UNKNOWN",
            "creator_fee_earned_real": "UNAVAILABLE",
            "creator_fee_withdrawn": "UNAVAILABLE",
            "creator_fee_unclaimed": "UNAVAILABLE",
            "identifiable_launch_costs": "UNAVAILABLE",
            "fee_note": "real fee revenue requires trade-level fee records that free census sources did not provide",
        })

    creator_rows = []
    for creator, stats in sorted(creators.items(), key=lambda item: (-item[1]["tokens"], item[0] or "")):
        creator_rows.append({
            "creator": creator or "UNKNOWN",
            "tokens_created": stats["tokens"],
            "no_trade_confirmed": stats["no_trade_confirmed"],
            "traded_tokens": stats["traded"],
            "migrated_tokens": stats["migrated"],
            "snapshot_volume_24h_usd_sum": round(stats["volume_24h_usd_snapshot"], 6) if stats["volume_known"] else "UNKNOWN",
            "tokens_with_snapshot_volume": stats["volume_known"],
            "real_fee_revenue": "UNAVAILABLE",
            "provable_launch_cost": "UNAVAILABLE",
            "note": "creator is the launch-file creator field; public routers are not treated as common owners",
        })

    write_csv(ROOT / "ALL_TOKENS.csv", all_rows, list(all_rows[0]))
    write_csv(ROOT / "TOKEN_PERFORMANCE.csv", perf_rows, list(perf_rows[0]))
    write_csv(ROOT / "TOKEN_LIFECYCLE.csv", life_rows, list(life_rows[0]))
    write_csv(ROOT / "CREATOR_ANALYSIS.csv", creator_rows, list(creator_rows[0]))
    write_csv(ROOT / "LIQUIDITY_ANALYSIS.csv", liq_rows, list(liq_rows[0]))
    write_csv(ROOT / "FEE_REVENUE.csv", fee_rows, list(fee_rows[0]))

    fetched = sum(1 for row in tokens if row["pump_status"] == "FETCHED")
    dex_fetched = sum(1 for row in tokens if row["dex_status"] == "FETCHED")
    no_trade = sum(1 for row in all_rows if row["trade_class"] == "NO_TRADE_CONFIRMED")
    traded = sum(1 for row in all_rows if row["trade_class"] not in ("NO_TRADE_CONFIRMED", "INSUFFICIENT_INFO"))
    migrated_n = sum(1 for row in all_rows if row["migrated"] == "YES")
    classes = Counter(row["trade_class"] for row in all_rows)
    vol_buckets = Counter(volume_bucket(None if row["snapshot_volume_24h_usd"] == "UNKNOWN" else float(row["snapshot_volume_24h_usd"])) for row in all_rows)
    mcap_buckets = Counter(mcap_bucket(None if row["snapshot_market_cap_usd"] == "UNKNOWN" else float(row["snapshot_market_cap_usd"])) for row in all_rows)
    price_buckets = Counter(price_bucket(None if row["snapshot_price_change_h24_pct"] == "UNKNOWN" else float(row["snapshot_price_change_h24_pct"])) for row in all_rows)
    liq_buckets = Counter(volume_bucket(None if row["dex_liquidity_usd"] == "UNKNOWN" else float(row["dex_liquidity_usd"])) for row in all_rows)
    usage = [dict(row) for row in conn.execute("SELECT service, COUNT(*) AS requests, SUM(credits) AS credits, SUM(cache_hit) AS cache_hits FROM api_usage GROUP BY service")]
    qc = dict(conn.execute("SELECT COUNT(*) AS n, SUM(pump_found) AS found, SUM(creator_match) AS creator_match FROM qc_samples").fetchone())

    coverage = {
        "phase_status": "PHASE_05_PARTIAL",
        "census_start_tehran": "2026-12-21T00:00:00+03:30",
        "census_end_tehran": "2026-12-21T17:49:00+03:30",
        "exported_at_utc": export_at,
        "population": {
            "all_solana_new_mints": "UNAVAILABLE",
            "non_pump_launchpads": "UNAVAILABLE",
            "nft_and_non_fungible": "UNAVAILABLE",
            "pumpfun_launches_identified": len(tokens),
            "pumpfun_list_coverage": "VERIFIED_PARTIAL",
        },
        "fields": {
            "mint_created_creator": "VERIFIED_PARTIAL",
            "creation_slot": "UNAVAILABLE",
            "creation_signature": "VERIFIED_PARTIAL" if fetched else "UNAVAILABLE",
            "name_symbol": "VERIFIED_PARTIAL" if fetched else "UNAVAILABLE",
            "no_trade_status": "VERIFIED_PARTIAL" if fetched else "UNAVAILABLE",
            "independent_trader_wallets": "UNAVAILABLE",
            "historical_horizon_trades": "UNAVAILABLE",
            "historical_horizon_price": "UNAVAILABLE",
            "snapshot_market_cap": "VERIFIED_PARTIAL" if fetched or dex_fetched else "UNAVAILABLE",
            "snapshot_liquidity": "VERIFIED_PARTIAL" if dex_fetched else "UNAVAILABLE",
            "real_fee_revenue": "UNAVAILABLE",
            "mint_freeze_authority": "UNAVAILABLE",
            "horizons_not_yet_elapsed": "NOT_ELAPSED",
        },
        "counts": {
            "tokens": len(tokens),
            "pumpfun_snapshots": fetched,
            "dex_snapshots": dex_fetched,
            "no_trade_confirmed": no_trade,
            "traded_classified": traded,
            "migrated": migrated_n,
            "trade_classes": dict(classes),
            "snapshot_volume_buckets": dict(vol_buckets),
            "snapshot_market_cap_buckets": dict(mcap_buckets),
            "snapshot_price_change_h24_buckets": dict(price_buckets),
            "snapshot_liquidity_buckets": dict(liq_buckets),
            "named_tokens": sum(1 for row in all_rows if row["name"] != "UNKNOWN"),
            "creation_signatures": sum(1 for row in all_rows if row["creation_signature"] != "UNKNOWN"),
            "last_trade_known": sum(1 for row in all_rows if row["last_trade_unix"] != "UNKNOWN"),
        },
        "qc": qc,
        "notes": [
            "Pump.fun search pagination cannot enumerate the historical window.",
            "PumpData daily and since feeds were the census list and were sample-checked against Pump.fun.",
            "Zero first-10s buyers is not treated as confirmed no-trade unless the Pump.fun snapshot also has no last trade.",
            "Current 24h volume is not creation-horizon volume.",
            "Missing values are UNKNOWN or UNAVAILABLE, not zero.",
        ],
    }
    (ROOT / "DATA_COVERAGE.json").write_text(json.dumps(coverage, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "API_USAGE.json").write_text(json.dumps({"exported_at_utc": export_at, "by_service": usage, "financial_cost_usd": 0}, indent=2), encoding="utf-8")

    wb = openpyxl.Workbook()
    dash = wb.active
    dash.title = "dashboard"
    dash.sheet_view.rightToLeft = True
    dash["A1"] = "سرشماری توکن‌های Pump.fun"
    dash["A1"].font = Font(name="Tahoma", size=16, bold=True, color="FFFFFF")
    dash["A1"].fill = PatternFill("solid", fgColor="0B3D66")
    dash.merge_cells("A1:D1")
    summary = [
        ("وضعیت فاز", "PHASE_05_PARTIAL"),
        ("توکن‌های شناسایی‌شده Pump.fun", len(tokens)),
        ("اسنپ‌شات Pump.fun", fetched),
        ("اسنپ‌شات DexScreener", dex_fetched),
        ("بدون معامله تأییدشده", no_trade),
        ("دارای معامله طبقه‌بندی‌شده", traded),
        ("مهاجرت‌کرده", migrated_n),
        ("پوشش کل سولانا", "UNAVAILABLE"),
        ("درآمد کارمزد واقعی", "UNAVAILABLE"),
    ]
    for idx, (label, value) in enumerate(summary, start=3):
        dash.cell(idx, 1, label).font = Font(name="Tahoma", size=11)
        dash.cell(idx, 2, value).font = Font(name="Tahoma", size=11)
        dash.cell(idx, 1).alignment = Alignment(horizontal="right")
    dash.column_dimensions["A"].width = 42
    dash.column_dimensions["B"].width = 28

    chart_sheet = wb.create_sheet("classes")
    chart_sheet.sheet_view.rightToLeft = True
    chart_sheet["A1"] = "طبقه"
    chart_sheet["B1"] = "تعداد"
    for idx, (label, value) in enumerate(classes.items(), start=2):
        chart_sheet.cell(idx, 1, label)
        chart_sheet.cell(idx, 2, value)
    chart = BarChart()
    chart.title = "طبقه‌بندی معاملاتی"
    chart.y_axis.title = "تعداد"
    data = Reference(chart_sheet, min_col=2, min_row=1, max_row=1 + len(classes))
    cats = Reference(chart_sheet, min_col=1, min_row=2, max_row=1 + len(classes))
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.shape = 4
    chart_sheet.add_chart(chart, "D2")

    vol_sheet = wb.create_sheet("volume_buckets")
    vol_sheet.sheet_view.rightToLeft = True
    vol_sheet["A1"] = "بازه حجم اسنپ‌شات ۲۴ساعته"
    vol_sheet["B1"] = "تعداد"
    for idx, (label, value) in enumerate(vol_buckets.items(), start=2):
        vol_sheet.cell(idx, 1, label)
        vol_sheet.cell(idx, 2, value)
    vchart = BarChart()
    vchart.title = "توزیع حجم اسنپ‌شات"
    vdata = Reference(vol_sheet, min_col=2, min_row=1, max_row=1 + len(vol_buckets))
    vcats = Reference(vol_sheet, min_col=1, min_row=2, max_row=1 + len(vol_buckets))
    vchart.add_data(vdata, titles_from_data=True)
    vchart.set_categories(vcats)
    vol_sheet.add_chart(vchart, "D2")

    cov_sheet = wb.create_sheet("coverage")
    cov_sheet.sheet_view.rightToLeft = True
    cov_sheet["A1"] = "شاخص"
    cov_sheet["B1"] = "پوشش"
    for idx, (label, value) in enumerate(coverage["fields"].items(), start=2):
        cov_sheet.cell(idx, 1, label)
        cov_sheet.cell(idx, 2, value)
    for sheet in wb.worksheets:
        for col in range(1, 5):
            sheet.column_dimensions[get_column_letter(col)].width = 36
    wb.save(ROOT / "MARKET_REPORT.xlsx")

    manifest_files = []
    for path in sorted(ROOT.glob("*")):
        if path.is_file() and path.name not in {"checkpoint.json"} and not path.name.endswith(("-wal", "-shm")):
            rows = None
            if path.suffix == ".csv":
                with path.open(encoding="utf-8-sig", newline="") as handle:
                    rows = sum(1 for _ in handle) - 1
            manifest_files.append({
                "path": str(path.relative_to(ROOT.parents[1])).replace("\\", "/"),
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
                "records": rows,
                "local_only": path.stat().st_size > 100_000_000,
            })
    raw_bytes = sum(p.stat().st_size for p in (ROOT / "raw").rglob("*") if p.is_file()) if (ROOT / "raw").exists() else 0
    manifest = {
        "exported_at_utc": export_at,
        "files": manifest_files,
        "raw_cache_bytes": raw_bytes,
        "raw_cache_path": "research/phase-05/raw",
        "note": "Raw API cache stays local. Large files are listed with size and hash.",
    }
    (ROOT / "DATA_MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"tokens": len(tokens), "pump_snapshots": fetched, "dex_snapshots": dex_fetched, "no_trade_confirmed": no_trade, "migrated": migrated_n}, ensure_ascii=False))


if __name__ == "__main__":
    main()
