#!/usr/bin/env python3
"""Phase 05 Solana daily token census pipeline.

Reusable stages: ingest, qc, enrich, export.
Resume skips completed mints. Existing raw responses are reused.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
RAW = ROOT / "raw"
DB_PATH = ROOT / "MARKET_CENSUS.sqlite"
CHECKPOINT = ROOT / "checkpoint.json"
TEHRAN = timezone(timedelta(hours=3, minutes=30))
START = datetime(2026, 12, 21, 0, 0, tzinfo=TEHRAN)
END = datetime(2026, 12, 21, 17, 49, tzinfo=TEHRAN)
START_UNIX = int(START.timestamp())
END_UNIX = int(END.timestamp())
UA = "phase05-census/1"
PUMP_HEADERS = {"User-Agent": UA, "Accept": "application/json", "Origin": "https://pump.fun"}
HORIZONS = [
    ("10s", 10),
    ("30s", 30),
    ("1m", 60),
    ("5m", 300),
    ("15m", 900),
    ("30m", 1800),
    ("1h", 3600),
    ("2h", 7200),
    ("3h", 10800),
    ("4h", 14400),
    ("6h", 21600),
    ("8h", 28800),
    ("12h", 43200),
    ("18h", 64800),
    ("24h", 86400),
    ("48h", 172800),
    ("72h", 259200),
    ("7d", 604800),
]


def utc_iso(ts):
    if ts in (None, "", "UNKNOWN"):
        return "UNKNOWN"
    return datetime.fromtimestamp(int(ts), timezone.utc).isoformat()


def tehran_iso(ts):
    if ts in (None, "", "UNKNOWN"):
        return "UNKNOWN"
    return datetime.fromtimestamp(int(ts), TEHRAN).isoformat()


def load_env():
    for path in (REPO / ".env", REPO / "tools" / "solana-extractor" / ".env"):
        if not path.exists():
            continue
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def connect():
    RAW.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=60)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def init_db(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tokens (
            mint TEXT PRIMARY KEY,
            created_unix INTEGER,
            creator TEXT,
            deployer_launches_before INTEGER,
            deployer_graduations_before INTEGER,
            deployer_gap_s INTEGER,
            deployer_launches_last_day INTEGER,
            buyers_first_10s INTEGER,
            bundle_supply_share REAL,
            migrated_at INTEGER,
            launch_source TEXT,
            name TEXT,
            symbol TEXT,
            create_tx TEXT,
            pump_created_ms INTEGER,
            pump_creator TEXT,
            bonding_curve TEXT,
            associated_bonding_curve TEXT,
            complete INTEGER,
            pump_swap_pool TEXT,
            raydium_pool TEXT,
            last_trade_ms INTEGER,
            usd_market_cap REAL,
            market_cap REAL,
            price_usd REAL,
            fdv_usd REAL,
            total_supply TEXT,
            virtual_sol_reserves TEXT,
            virtual_token_reserves TEXT,
            real_sol_reserves TEXT,
            real_token_reserves TEXT,
            volume_1h_usd REAL,
            volume_24h_usd REAL,
            ath_market_cap REAL,
            ath_market_cap_timestamp INTEGER,
            pump_fetched_at TEXT,
            pump_status TEXT,
            dex_pair_count INTEGER,
            dex_liquidity_usd REAL,
            dex_market_cap REAL,
            dex_fdv REAL,
            dex_volume_h24 REAL,
            dex_txns_h24 INTEGER,
            dex_price_usd REAL,
            dex_fetched_at TEXT,
            dex_status TEXT
        );
        CREATE TABLE IF NOT EXISTS dex_pairs (
            mint TEXT NOT NULL,
            pair_address TEXT NOT NULL,
            dex_id TEXT,
            pair_created_ms INTEGER,
            liquidity_usd REAL,
            market_cap REAL,
            fdv REAL,
            volume_h24 REAL,
            txns_h24 INTEGER,
            price_usd REAL,
            raw_json TEXT,
            PRIMARY KEY (mint, pair_address)
        );
        CREATE TABLE IF NOT EXISTS qc_samples (
            mint TEXT PRIMARY KEY,
            pump_found INTEGER,
            creator_match INTEGER,
            created_delta_s INTEGER,
            pump_created_unix INTEGER,
            launch_created_unix INTEGER,
            last_trade_present INTEGER,
            note TEXT
        );
        CREATE TABLE IF NOT EXISTS api_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            service TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            status INTEGER,
            credits REAL,
            cache_hit INTEGER,
            note TEXT
        );
        CREATE TABLE IF NOT EXISTS errors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            stage TEXT NOT NULL,
            item TEXT,
            message TEXT
        );
        """
    )
    conn.commit()


def log_usage(conn, service, endpoint, status, credits=0, cache_hit=0, note=""):
    conn.execute(
        "INSERT INTO api_usage(ts, service, endpoint, status, credits, cache_hit, note) VALUES (?,?,?,?,?,?,?)",
        (datetime.now(timezone.utc).isoformat(), service, endpoint, status, credits, cache_hit, note),
    )


def log_error(conn, stage, item, message):
    conn.execute(
        "INSERT INTO errors(ts, stage, item, message) VALUES (?,?,?,?)",
        (datetime.now(timezone.utc).isoformat(), stage, item, str(message)[:500]),
    )


def save_checkpoint(stage, extra=None):
    payload = {"stage": stage, "updated_at": datetime.now(timezone.utc).isoformat()}
    if extra:
        payload.update(extra)
    CHECKPOINT.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def http_json(conn, service, endpoint, url, headers=None, body=None, cache_name=None, timeout=90, credits=0, min_interval=0.0):
    cache_path = RAW / cache_name if cache_name else None
    if cache_path and cache_path.exists():
        log_usage(conn, service, endpoint, 200, 0, 1, "cache")
        return json.loads(cache_path.read_text(encoding="utf-8")), 200
    if min_interval:
        time.sleep(min_interval)
    data = None if body is None else json.dumps(body).encode()
    req_headers = dict(headers or {"User-Agent": UA, "Accept": "application/json"})
    if body is not None:
        req_headers.setdefault("Content-Type", "application/json")
    last_error = None
    for attempt in range(5):
        req = Request(url, data=data, headers=req_headers, method="GET" if body is None else "POST")
        try:
            with urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                payload = json.loads(raw.decode("utf-8", "replace")) if raw else None
                if cache_path:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    cache_path.write_text(json.dumps(payload), encoding="utf-8")
                log_usage(conn, service, endpoint, resp.status, credits, 0, "")
                conn.commit()
                return payload, resp.status
        except HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            log_usage(conn, service, endpoint, exc.code, credits if exc.code < 500 else 0, 0, raw[:120])
            conn.commit()
            last_error = f"HTTP {exc.code}: {raw[:180]}"
            if exc.code in (401, 403, 404):
                return {"_error": last_error, "_status": exc.code}, exc.code
            if exc.code == 429:
                wait = 15 + attempt * 15
                try:
                    parsed = json.loads(raw)
                    if parsed.get("retryAfterMs"):
                        wait = max(wait, parsed["retryAfterMs"] / 1000)
                except json.JSONDecodeError:
                    pass
                if "1015" in raw or "rate limited" in raw.lower():
                    wait = max(wait, 60)
                time.sleep(wait)
                continue
            if exc.code >= 500:
                time.sleep(1.5 * (attempt + 1))
                continue
            return {"_error": last_error, "_status": exc.code}, exc.code
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = str(exc)
            log_usage(conn, service, endpoint, None, 0, 0, last_error[:120])
            conn.commit()
            time.sleep(1.5 * (attempt + 1))
    log_error(conn, service, endpoint, last_error)
    conn.commit()
    return {"_error": last_error}, None


def rows_from_launch_payload(payload):
    columns = payload.get("columns") or []
    idx = {name: i for i, name in enumerate(columns)}
    out = []
    for row in payload.get("launches") or []:
        if not isinstance(row, list):
            continue
        item = {name: row[idx[name]] if name in idx and idx[name] < len(row) else None for name in columns}
        out.append(item)
    return out


def upsert_launch(conn, item, source):
    created = item.get("created")
    if created is None or not (START_UNIX <= int(created) < END_UNIX):
        return False
    conn.execute(
        """
        INSERT INTO tokens(
            mint, created_unix, creator, deployer_launches_before, deployer_graduations_before,
            deployer_gap_s, deployer_launches_last_day, buyers_first_10s, bundle_supply_share,
            migrated_at, launch_source
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(mint) DO UPDATE SET
            created_unix=excluded.created_unix,
            creator=excluded.creator,
            deployer_launches_before=excluded.deployer_launches_before,
            deployer_graduations_before=excluded.deployer_graduations_before,
            deployer_gap_s=excluded.deployer_gap_s,
            deployer_launches_last_day=excluded.deployer_launches_last_day,
            buyers_first_10s=COALESCE(excluded.buyers_first_10s, tokens.buyers_first_10s),
            bundle_supply_share=COALESCE(excluded.bundle_supply_share, tokens.bundle_supply_share),
            migrated_at=COALESCE(excluded.migrated_at, tokens.migrated_at),
            launch_source=excluded.launch_source
        """,
        (
            item.get("mint"),
            int(created),
            item.get("creator"),
            item.get("deployer_launches_before"),
            item.get("deployer_graduations_before"),
            item.get("deployer_gap_s"),
            item.get("deployer_launches_last_day"),
            item.get("buyers_first_10s"),
            item.get("bundle_supply_share"),
            item.get("migrated_at"),
            source,
        ),
    )
    return True


def stage_ingest(conn):
    print("INGEST start", flush=True)
    kept = 0
    for day in ("2026-12-20", "2026-12-21"):
        payload, status = http_json(
            conn,
            "pumpdata",
            f"/launches/{day}.json",
            f"https://pumpdata.fun/launches/{day}.json",
            cache_name=f"pumpdata_launches_{day}.json",
            timeout=180,
        )
        if status != 200 or not isinstance(payload, dict):
            raise SystemExit(f"launch file failed for {day}: {status}")
        (RAW / f"pumpdata_launches_{day}.meta.json").write_text(
            json.dumps({k: payload.get(k) for k in ("day", "complete", "complete_to", "count", "recorder_filled_to", "tables_as_of")}, indent=2),
            encoding="utf-8",
        )
        for item in rows_from_launch_payload(payload):
            if upsert_launch(conn, item, f"pumpdata_daily_{day}"):
                kept += 1
        conn.commit()
        print(f"INGEST daily {day} count={payload.get('count')} complete={payload.get('complete')} complete_to={payload.get('complete_to')}", flush=True)

        grads, gstatus = http_json(
            conn,
            "pumpdata",
            f"/graduations/{day}.json",
            f"https://pumpdata.fun/graduations/{day}.json",
            cache_name=f"pumpdata_graduations_{day}.json",
            timeout=120,
        )
        if gstatus == 200 and isinstance(grads, dict):
            columns = grads.get("columns") or []
            idx = {name: i for i, name in enumerate(columns)}
            for row in grads.get("graduations") or []:
                if not isinstance(row, list) or "mint" not in idx:
                    continue
                mint = row[idx["mint"]]
                migrated = None
                if "migrated_at" in idx:
                    migrated = row[idx["migrated_at"]]
                elif "graduated_at" in idx:
                    migrated = row[idx["graduated_at"]]
                if migrated:
                    conn.execute("UPDATE tokens SET migrated_at=COALESCE(migrated_at, ?) WHERE mint=?", (migrated, mint))
            conn.commit()
            print(f"INGEST graduations {day} count={grads.get('count')} complete_to={grads.get('complete_to')}", flush=True)

    since = START_UNIX
    pages = 0
    while since < END_UNIX:
        payload, status = http_json(
            conn,
            "pumpdata",
            "/launches/since.json",
            f"https://pumpdata.fun/launches/since.json?t={since}",
            cache_name=f"pumpdata_since_{since}.json",
            timeout=90,
            min_interval=0.2,
        )
        pages += 1
        if status != 200 or not isinstance(payload, dict):
            log_error(conn, "ingest_since", str(since), payload)
            break
        added = 0
        for item in rows_from_launch_payload(payload):
            if upsert_launch(conn, item, "pumpdata_since"):
                added += 1
                kept += 1
        conn.commit()
        nxt = payload.get("next_since")
        print(f"INGEST since {since} rows={payload.get('count')} added_in_window={added} next={nxt} more={payload.get('more')}", flush=True)
        if not payload.get("more") or not nxt or int(nxt) <= since:
            break
        since = int(nxt)
        if pages > 400:
            log_error(conn, "ingest_since", str(since), "page cap")
            break
    total = conn.execute("SELECT COUNT(*) FROM tokens").fetchone()[0]
    save_checkpoint("ingest", {"tokens": total, "since_pages": pages})
    print(f"INGEST done tokens={total}", flush=True)


def stage_qc(conn):
    print("QC start", flush=True)
    sample = conn.execute(
        """
        SELECT mint, created_unix, creator, buyers_first_10s FROM tokens
        ORDER BY created_unix
        """
    ).fetchall()
    if not sample:
        raise SystemExit("no tokens to QC")
    picks = []
    step = max(1, len(sample) // 20)
    picks.extend(sample[::step][:20])
    zero = [row for row in sample if row["buyers_first_10s"] == 0][:8]
    picks.extend(zero)
    seen = set()
    checked = 0
    matched = 0
    for row in picks:
        mint = row["mint"]
        if mint in seen:
            continue
        seen.add(mint)
        payload, status = http_json(
            conn,
            "pumpfun",
            "coins/search-unrestricted",
            f"https://frontend-api-v3.pump.fun/coins/search-unrestricted?searchTerm={mint}&offset=0&limit=10&includeNsfw=true",
            headers=PUMP_HEADERS,
            cache_name=f"pumpfun_mint/{mint}.json",
            min_interval=0.2,
        )
        found = 0
        creator_match = None
        delta = None
        pump_created = None
        last_trade = None
        note = ""
        if status == 200 and isinstance(payload, list):
            hit = next((item for item in payload if item.get("mint") == mint), None)
            if hit:
                found = 1
                checked += 1
                pump_created_ms = hit.get("created_timestamp")
                if pump_created_ms:
                    pump_created = int(pump_created_ms / 1000) if pump_created_ms > 10_000_000_000 else int(pump_created_ms)
                    delta = pump_created - int(row["created_unix"])
                creator_match = int((hit.get("creator") or "") == (row["creator"] or ""))
                last_trade = 1 if hit.get("last_trade_timestamp") else 0
                if creator_match and delta is not None and abs(delta) <= 2:
                    matched += 1
                apply_pump_snapshot(conn, hit)
            else:
                note = "mint_not_in_search_hits"
        else:
            note = f"lookup_status_{status}"
        conn.execute(
            """
            INSERT INTO qc_samples(mint, pump_found, creator_match, created_delta_s, pump_created_unix, launch_created_unix, last_trade_present, note)
            VALUES (?,?,?,?,?,?,?,?)
            ON CONFLICT(mint) DO UPDATE SET
                pump_found=excluded.pump_found,
                creator_match=excluded.creator_match,
                created_delta_s=excluded.created_delta_s,
                pump_created_unix=excluded.pump_created_unix,
                last_trade_present=excluded.last_trade_present,
                note=excluded.note
            """,
            (mint, found, creator_match, delta, pump_created, row["created_unix"], last_trade, note),
        )
    conn.commit()

    helius_key = os.environ.get("HELIUS_API_KEY", "")
    helius_note = "helius_key_missing"
    if helius_key:
        create_tx = conn.execute("SELECT create_tx, mint FROM tokens WHERE create_tx IS NOT NULL LIMIT 1").fetchone()
        if create_tx:
            body = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getTransaction",
                "params": [create_tx["create_tx"], {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1}],
            }
            payload, status = http_json(
                conn,
                "helius",
                "getTransaction",
                f"https://mainnet.helius-rpc.com/?api-key={helius_key}",
                headers={"Content-Type": "application/json", "User-Agent": UA},
                body=body,
                cache_name=f"helius_create_{create_tx['mint']}.json",
                credits=1,
            )
            result = payload.get("result") if isinstance(payload, dict) else None
            slot = result.get("slot") if isinstance(result, dict) else None
            helius_note = f"sample_create_tx_slot={slot}" if slot else f"sample_create_tx_status={status}"
            conn.execute(
                "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
                ("helius_sample_create", json.dumps({"mint": create_tx["mint"], "slot": slot, "status": status})),
            )
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('qc_checked', ?)", (str(checked),))
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('qc_matched', ?)", (str(matched),))
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('helius_qc_note', ?)", (helius_note,))
    conn.commit()
    save_checkpoint("qc", {"checked": checked, "matched": matched})
    print(f"QC done checked={checked} matched={matched} {helius_note}", flush=True)


def apply_pump_snapshot(conn, hit):
    mint = hit.get("mint")
    if not mint:
        return
    conn.execute(
        """
        UPDATE tokens SET
            name=?, symbol=?, create_tx=?, pump_created_ms=?, pump_creator=?,
            bonding_curve=?, associated_bonding_curve=?, complete=?, pump_swap_pool=?, raydium_pool=?,
            last_trade_ms=?, usd_market_cap=?, market_cap=?, price_usd=?, fdv_usd=?, total_supply=?,
            virtual_sol_reserves=?, virtual_token_reserves=?, real_sol_reserves=?, real_token_reserves=?,
            volume_1h_usd=?, volume_24h_usd=?, ath_market_cap=?, ath_market_cap_timestamp=?,
            pump_fetched_at=?, pump_status=?
        WHERE mint=?
        """,
        (
            hit.get("name"),
            hit.get("symbol"),
            hit.get("create_tx"),
            hit.get("created_timestamp"),
            hit.get("creator"),
            hit.get("bonding_curve"),
            hit.get("associated_bonding_curve"),
            1 if hit.get("complete") else 0,
            hit.get("pump_swap_pool"),
            hit.get("raydium_pool"),
            hit.get("last_trade_timestamp"),
            hit.get("usd_market_cap"),
            hit.get("market_cap"),
            float(hit["price_usd"]) if hit.get("price_usd") not in (None, "") else None,
            hit.get("fdv_usd"),
            str(hit.get("total_supply_str") or hit.get("total_supply") or ""),
            str(hit.get("virtual_sol_reserves") or hit.get("virtual_quote_reserves") or ""),
            str(hit.get("virtual_token_reserves") or ""),
            str(hit.get("real_sol_reserves") or hit.get("real_quote_reserves") or ""),
            str(hit.get("real_token_reserves") or ""),
            hit.get("volume_1h_usd"),
            hit.get("volume_24h_usd"),
            hit.get("ath_market_cap"),
            hit.get("ath_market_cap_timestamp"),
            datetime.now(timezone.utc).isoformat(),
            "FETCHED",
            mint,
        ),
    )


def stage_enrich_pump(conn, limit=0):
    print("ENRICH pump.fun start", flush=True)
    query = "SELECT mint FROM tokens WHERE pump_status IS NULL OR pump_status != 'FETCHED' ORDER BY created_unix"
    mints = [row["mint"] for row in conn.execute(query)]
    if limit:
        mints = mints[:limit]
    done = 0
    for mint in mints:
        payload, status = http_json(
            conn,
            "pumpfun",
            "coins/search-unrestricted",
            f"https://frontend-api-v3.pump.fun/coins/search-unrestricted?searchTerm={mint}&offset=0&limit=10&includeNsfw=true",
            headers=PUMP_HEADERS,
            cache_name=f"pumpfun_mint/{mint}.json",
            min_interval=1.25,
        )
        if status == 200 and isinstance(payload, list):
            hit = next((item for item in payload if item.get("mint") == mint), None)
            if hit:
                apply_pump_snapshot(conn, hit)
            else:
                conn.execute("UPDATE tokens SET pump_status=?, pump_fetched_at=? WHERE mint=?", ("NOT_FOUND", datetime.now(timezone.utc).isoformat(), mint))
        else:
            conn.execute("UPDATE tokens SET pump_status=?, pump_fetched_at=? WHERE mint=?", (f"HTTP_{status}", datetime.now(timezone.utc).isoformat(), mint))
            log_error(conn, "enrich_pump", mint, payload)
            if status == 429:
                time.sleep(90)
        done += 1
        if done % 50 == 0:
            conn.commit()
            save_checkpoint("enrich_pump", {"done_this_run": done, "remaining_before": len(mints)})
            print(f"ENRICH pump {done}/{len(mints)}", flush=True)
    conn.commit()
    fetched = conn.execute("SELECT COUNT(*) FROM tokens WHERE pump_status='FETCHED'").fetchone()[0]
    save_checkpoint("enrich_pump", {"fetched": fetched})
    print(f"ENRICH pump done fetched={fetched}", flush=True)


def stage_enrich_dex(conn):
    print("ENRICH dexscreener start", flush=True)
    mints = [row["mint"] for row in conn.execute("SELECT mint FROM tokens WHERE dex_status IS NULL OR dex_status != 'FETCHED' ORDER BY created_unix")]
    done = 0
    for i in range(0, len(mints), 30):
        batch = mints[i : i + 30]
        joined = ",".join(batch)
        cache_name = "dex_batch/" + hashlib.sha256(joined.encode()).hexdigest()[:24] + ".json"
        payload, status = http_json(
            conn,
            "dexscreener",
            "tokens/v1/solana",
            f"https://api.dexscreener.com/tokens/v1/solana/{joined}",
            cache_name=cache_name,
            min_interval=0.25,
        )
        fetched_at = datetime.now(timezone.utc).isoformat()
        by_mint = {mint: [] for mint in batch}
        if status == 200 and isinstance(payload, list):
            for pair in payload:
                base = ((pair.get("baseToken") or {}).get("address"))
                quote = ((pair.get("quoteToken") or {}).get("address"))
                mint = base if base in by_mint else quote if quote in by_mint else None
                if not mint:
                    continue
                by_mint[mint].append(pair)
                txns = pair.get("txns") or {}
                h24 = txns.get("h24") or {}
                tx_count = None
                if isinstance(h24, dict) and ("buys" in h24 or "sells" in h24):
                    tx_count = int(h24.get("buys") or 0) + int(h24.get("sells") or 0)
                liq = pair.get("liquidity") or {}
                liq_usd = liq.get("usd") if isinstance(liq, dict) else None
                conn.execute(
                    """
                    INSERT INTO dex_pairs(mint, pair_address, dex_id, pair_created_ms, liquidity_usd, market_cap, fdv, volume_h24, txns_h24, price_usd, raw_json)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(mint, pair_address) DO UPDATE SET
                        dex_id=excluded.dex_id,
                        liquidity_usd=excluded.liquidity_usd,
                        market_cap=excluded.market_cap,
                        fdv=excluded.fdv,
                        volume_h24=excluded.volume_h24,
                        txns_h24=excluded.txns_h24,
                        price_usd=excluded.price_usd,
                        raw_json=excluded.raw_json
                    """,
                    (
                        mint,
                        pair.get("pairAddress"),
                        pair.get("dexId"),
                        pair.get("pairCreatedAt"),
                        liq_usd,
                        pair.get("marketCap"),
                        pair.get("fdv"),
                        (pair.get("volume") or {}).get("h24") if isinstance(pair.get("volume"), dict) else None,
                        tx_count,
                        float(pair["priceUsd"]) if pair.get("priceUsd") not in (None, "") else None,
                        json.dumps(pair),
                    ),
                )
            for mint, pairs in by_mint.items():
                liq_values = []
                vol = 0.0
                txns = 0
                seen_pairs = set()
                for pair in pairs:
                    addr = pair.get("pairAddress")
                    if addr in seen_pairs:
                        continue
                    seen_pairs.add(addr)
                    liq = pair.get("liquidity") or {}
                    if isinstance(liq, dict) and liq.get("usd") is not None:
                        liq_values.append(float(liq["usd"]))
                    volume = pair.get("volume") or {}
                    if isinstance(volume, dict) and volume.get("h24") is not None:
                        vol += float(volume["h24"])
                    h24 = ((pair.get("txns") or {}).get("h24") or {})
                    if isinstance(h24, dict):
                        txns += int(h24.get("buys") or 0) + int(h24.get("sells") or 0)
                best = pairs[0] if pairs else {}
                conn.execute(
                    """
                    UPDATE tokens SET
                        dex_pair_count=?, dex_liquidity_usd=?, dex_market_cap=?, dex_fdv=?,
                        dex_volume_h24=?, dex_txns_h24=?, dex_price_usd=?, dex_fetched_at=?, dex_status=?
                    WHERE mint=?
                    """,
                    (
                        len(seen_pairs),
                        sum(liq_values) if liq_values else None,
                        best.get("marketCap"),
                        best.get("fdv"),
                        vol if pairs else None,
                        txns if pairs else None,
                        float(best["priceUsd"]) if best.get("priceUsd") not in (None, "") else None,
                        fetched_at,
                        "FETCHED",
                        mint,
                    ),
                )
        else:
            for mint in batch:
                conn.execute("UPDATE tokens SET dex_status=?, dex_fetched_at=? WHERE mint=?", (f"HTTP_{status}", fetched_at, mint))
            log_error(conn, "enrich_dex", joined[:80], payload)
        done += len(batch)
        conn.commit()
        if done % 300 == 0 or done == len(mints):
            save_checkpoint("enrich_dex", {"done": done, "total": len(mints)})
            print(f"ENRICH dex {done}/{len(mints)}", flush=True)
    print("ENRICH dexscreener done", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["ingest", "qc", "enrich-pump", "enrich-dex", "all"], default="all")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    load_env()
    conn = connect()
    init_db(conn)
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('census_start_unix', ?)", (str(START_UNIX),))
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('census_end_unix', ?)", (str(END_UNIX),))
    conn.commit()
    if args.stage in ("ingest", "all"):
        stage_ingest(conn)
    if args.stage in ("qc", "all"):
        stage_qc(conn)
    if args.stage in ("enrich-dex", "all"):
        stage_enrich_dex(conn)
    if args.stage in ("enrich-pump", "all"):
        stage_enrich_pump(conn, args.limit)
    conn.close()


if __name__ == "__main__":
    main()
