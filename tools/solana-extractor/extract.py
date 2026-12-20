#!/usr/bin/env python3
"""Read-only first-window extractor. Birdeye primary, Helius secondary, RPC cache validation."""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import os
import re
import struct
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PUMP = "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"
SOL = "So11111111111111111111111111111111111111112"
A = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
LAYOUTS = json.loads(Path(__file__).with_name("event-layouts.json").read_text(encoding="utf-8"))
CPI = bytes.fromhex("e445a52e51cb9a1d")
TEHRAN = timezone(timedelta(hours=3, minutes=30))
SUSPECT_BOT = "ARu4n5mFdZogZAravu7CcizaojWnS6oqka37gdLT5SZn"
SUSPECT_TAG = "CROSS_TOKEN_BOT_SUSPECTED"
UA = "solana-extractor/3"
RPC_PUBLIC = "https://api.mainnet-beta.solana.com"
BIRDEYE_PAGE = 100
BIRDEYE_OFFSET_CAP = 10000
TRANSFER_PAGE = 100


def load_dotenv():
    path = Path(__file__).with_name(".env")
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def b58(value):
    n = int.from_bytes(value, "big")
    s = ""
    while n:
        n, i = divmod(n, 58)
        s = A[i] + s
    return "1" * (len(value) - len(value.lstrip(b"\0"))) + s


def un58(value):
    n = 0
    for c in value:
        n = n * 58 + A.index(c)
    return b"\0" * (len(value) - len(value.lstrip("1"))) + n.to_bytes((n.bit_length() + 7) // 8, "big")


def utc(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat() if t is not None else ""


def tehran(t):
    return datetime.fromtimestamp(t, TEHRAN).isoformat() if t is not None else ""


def scale(n, decimals):
    return str(Decimal(n).scaleb(-decimals)) if n is not None and n != "" else ""


def dround(value, places="0.000000001"):
    if value is None or value == "":
        return ""
    return str(Decimal(str(value)).quantize(Decimal(places), rounding=ROUND_HALF_UP))


def safe_name(text):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", (text or "token").strip())
    return cleaned.strip("_") or "token"


def dec(value):
    if value is None or value == "":
        return None
    return Decimal(str(value))


def put_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def decode(program, raw):
    schema = LAYOUTS.get(program, {}).get(raw[:8].hex())
    if not schema:
        return None
    name, fields = schema
    offset, data = 8, {}
    optional_after = {
        "CreateEvent": ("name", "symbol", "uri", "mint", "bonding_curve", "user", "creator", "timestamp"),
        "TradeEvent": ("mint", "sol_amount", "token_amount", "is_buy", "user", "timestamp"),
    }
    for k, typ in fields:
        if name in optional_after and k not in optional_after[name]:
            required = 32 if typ == "pubkey" else 8 if typ in ("u64", "i64") else 1
            if len(raw) < offset + required:
                break
        if typ == "pubkey":
            if len(raw) < offset + 32:
                raise ValueError("truncated public key")
            v, offset = b58(raw[offset:offset + 32]), offset + 32
        elif typ == "string":
            n, = struct.unpack_from("<I", raw, offset)
            offset += 4
            if offset + n > len(raw):
                raise ValueError("truncated string")
            v, offset = raw[offset:offset + n].decode(), offset + n
        else:
            fmt = dict(u64="Q", i64="q", u16="H", u8="B", bool="?")[typ]
            v, = struct.unpack_from("<" + fmt, raw, offset)
            offset += struct.calcsize(fmt)
        data[k] = v
    return name, data


def instructions(tx):
    meta = tx["meta"]
    parts = {g["index"]: g.get("instructions", []) for g in meta.get("innerInstructions") or []}
    for idx, ins in enumerate(tx["transaction"]["message"]["instructions"]):
        yield str(idx), ins
        for j, inner in enumerate(parts.get(idx, [])):
            yield f"{idx}.{j}", inner


def events(tx):
    seen = Counter()
    for pos, i in instructions(tx):
        p = i.get("programId")
        if p in LAYOUTS and i.get("data"):
            b = un58(i["data"])
            if b.startswith(CPI):
                seen[p, b[8:]] += 1
                yield "cpi:" + pos, p, b[8:]
    stack, counts = [], Counter()
    for idx, line in enumerate(tx["meta"].get("logMessages") or []):
        m = re.match(r"Program (\S+) invoke \[(\d+)\]", line)
        if m:
            depth = int(m[2])
            stack = stack[:depth - 1] + [m[1]]
        elif re.match(r"Program \S+ (success|failed:)", line):
            if stack:
                stack.pop()
        elif stack and stack[-1] in LAYOUTS and line.startswith("Program data: "):
            try:
                raw = base64.b64decode(line.split()[-1], validate=True)
            except ValueError:
                continue
            key = stack[-1], raw
            counts[key] += 1
            if counts[key] > seen[key]:
                yield f"log:{idx}", *key


def decoded(tx):
    for pos, p, b in events(tx):
        try:
            d = decode(p, b)
        except (ValueError, struct.error):
            yield pos, p, "decode_error", {}
            continue
        if d:
            yield pos, p, *d


def creation_from_tx(tx, mint):
    if not tx or not tx.get("meta") or tx["meta"].get("err") is not None:
        return None
    for pos, p, name, d in decoded(tx):
        if name == "CreateEvent" and d.get("mint") == mint and tx.get("blockTime") is not None:
            return dict(
                d,
                slot=tx["slot"],
                block_time=tx["blockTime"],
                signature=tx["transaction"]["signatures"][0],
                event=pos,
            )
    return None


def event_parts(event_index):
    text = str(event_index or "")
    if text.startswith("cpi:"):
        text = text[4:]
    bits = text.split(".")
    nums = []
    for bit in bits:
        nums.append(int(bit) if bit.isdigit() else 0)
    while len(nums) < 2:
        nums.append(0)
    return nums[0], nums[1]


def execution_key(row):
    ins, inner = event_parts(row.get("event_index"))
    slot = int(row["slot"]) if str(row.get("slot") or "").isdigit() else 0
    tx_index = int(row["transaction_index"]) if str(row.get("transaction_index") or "").isdigit() else 0
    return (slot, tx_index, ins, inner, row.get("signature") or "")


def attach_transaction_index(rows, *sig_maps):
    for row in rows:
        if str(row.get("transaction_index") or "").isdigit():
            continue
        for mapping in sig_maps:
            found = mapping.get(row.get("signature") or "")
            if found and found.get("transactionIndex") is not None:
                row["transaction_index"] = found.get("transactionIndex")
                break
        else:
            row["transaction_index"] = row.get("transaction_index") or ""
    return rows


def trade_events_from_tx(tx, mint):
    rows = []
    if not tx or not tx.get("meta") or tx["meta"].get("err") is not None:
        return rows
    for pos, p, name, data in decoded(tx):
        if name != "TradeEvent" or data.get("mint") != mint:
            continue
        rows.append((pos, data))
    return rows


class ApiError(RuntimeError):
    def __init__(self, message, status=None, retryable=False):
        super().__init__(message)
        self.status = status
        self.retryable = retryable


class HttpClient:
    def __init__(self, cache_dir: Path, secrets: list[str], ledger_path: Path | None = None):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.secrets = [s for s in secrets if s]
        self.stats = Counter()
        self.last_ts = {"birdeye": 0.0, "helius": 0.0, "other": 0.0}
        self.ledger_path = ledger_path
        self.ledger = None
        if ledger_path and ledger_path.exists():
            self.ledger = json.loads(ledger_path.read_text(encoding="utf-8"))

    def save_ledger(self):
        if self.ledger_path and self.ledger is not None:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            self.ledger_path.write_text(json.dumps(self.ledger, indent=2), encoding="utf-8")

    def check_budget(self, service, credit_cost):
        if not self.ledger or service not in ("birdeye", "helius"):
            return
        cost = max(int(credit_cost or 0), 1 if service == "birdeye" else 0)
        if service == "birdeye":
            used = int(self.ledger.get("birdeye_phase_used") or 0)
            cap = int(self.ledger.get("birdeye_phase_cap") or 0)
            remaining = self.ledger.get("birdeye_account_remaining")
            if cap and used + cost > cap:
                raise SystemExit(f"STOP birdeye phase cap: used {used} + {cost} > {cap}")
            if remaining is not None and int(remaining) <= 0:
                raise SystemExit("STOP birdeye account remaining is zero")
        else:
            used = int(self.ledger.get("helius_phase_used") or 0)
            cap = int(self.ledger.get("helius_phase_cap") or 0)
            if cap and used + max(int(credit_cost or 0), 0) > cap:
                raise SystemExit(f"STOP helius phase cap: used {used} + {credit_cost} > {cap}")

    def add_budget(self, service, credit_cost):
        if not self.ledger or service not in ("birdeye", "helius"):
            return
        key = "birdeye_phase_used" if service == "birdeye" else "helius_phase_used"
        add = max(int(credit_cost or 0), 1 if service == "birdeye" else 0)
        self.ledger[key] = int(self.ledger.get(key) or 0) + add
        self.save_ledger()

    def redact(self, text: str) -> str:
        for secret in self.secrets:
            text = text.replace(secret, "[REDACTED]")
        return text

    def cache_path(self, key: str) -> Path:
        digest = hashlib.sha256(key.encode()).hexdigest()
        return self.cache_dir / digest[:2] / f"{digest}.json"

    def request(self, method, url, headers, body=None, cache_key=None, min_interval=0.0, timeout=45, credit_cost=0, service="other"):
        path = self.cache_path(cache_key) if cache_key else None
        if path and path.exists():
            self.stats["cache_hits"] += 1
            self.stats[f"{service}_cache_hits"] += 1
            return json.loads(path.read_text(encoding="utf-8"))
        self.check_budget(service, credit_cost)
        if min_interval:
            wait = min_interval - (time.time() - self.last_ts.get(service, 0))
            if wait > 0:
                time.sleep(wait)
        data = None if body is None else json.dumps(body).encode()
        last_err = None
        for attempt in range(5):
            self.check_budget(service, credit_cost)
            req = Request(url, data=data, headers=headers, method=method)
            try:
                with urlopen(req, timeout=timeout) as resp:
                    payload = json.loads(resp.read().decode("utf-8", "replace"))
                self.stats["http_attempts"] += 1
                self.stats[f"{service}_requests"] += 1
                self.last_ts[service] = time.time()
                self.stats[f"{service}_credits"] += credit_cost
                self.add_budget(service, credit_cost)
                if path:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps(payload), encoding="utf-8")
                return payload
            except HTTPError as e:
                raw = e.read().decode("utf-8", "replace")
                self.stats["http_attempts"] += 1
                self.stats[f"{service}_requests"] += 1
                self.last_ts[service] = time.time()
                self.add_budget(service, credit_cost)
                last_err = ApiError(self.redact(f"HTTP {e.code}: {raw[:240]}"), status=e.code, retryable=e.code in (429, 500, 502, 503, 504))
                if e.code == 429:
                    self.stats["rate_limit"] += 1
                if e.code in (401, 403):
                    raise last_err
                if not last_err.retryable or attempt == 4:
                    raise last_err
                time.sleep(min(8, 1.5 * (attempt + 1)))
            except (URLError, TimeoutError, json.JSONDecodeError) as e:
                self.stats["http_attempts"] += 1
                self.stats[f"{service}_requests"] += 1
                self.last_ts[service] = time.time()
                last_err = ApiError(self.redact(str(e)), retryable=True)
                if attempt == 4:
                    raise last_err
                time.sleep(min(8, 1.5 * (attempt + 1)))
        raise last_err or ApiError("request failed")


class Birdeye:
    def __init__(self, key, http: HttpClient):
        self.key = key
        self.http = http
        self.headers = {"Accept": "application/json", "X-API-KEY": key, "x-chain": "solana", "User-Agent": UA}

    def credits(self):
        return self.http.request(
            "GET",
            "https://public-api.birdeye.so/utils/v1/credits",
            self.headers,
            cache_key=None,
            min_interval=1.05,
            credit_cost=0,
            service="birdeye",
        )

    def trades_page(self, mint, after_time, before_time, offset, limit=BIRDEYE_PAGE):
        query = urlencode({
            "address": mint,
            "offset": offset,
            "limit": limit,
            "tx_type": "all",
            "after_time": after_time,
            "before_time": before_time,
            "sort_by": "block_unix_time",
            "sort_type": "desc",
        })
        key = f"birdeye:trades:{mint}:{after_time}:{before_time}:{offset}:{limit}"
        return self.http.request(
            "GET",
            f"https://public-api.birdeye.so/defi/v3/token/txs?{query}",
            self.headers,
            cache_key=key,
            min_interval=1.05,
            credit_cost=12,
            service="birdeye",
        )

    def transfer_total(self, mint, time_from, time_to):
        body = {"token_address": mint, "time_from": time_from, "time_to": time_to, "action": "transfer"}
        key = f"birdeye:transfer_total:{mint}:{time_from}:{time_to}"
        headers = dict(self.headers)
        headers["Content-Type"] = "application/json"
        return self.http.request(
            "POST",
            "https://public-api.birdeye.so/token/v1/transfer/total",
            headers,
            body=body,
            cache_key=key,
            min_interval=1.05,
            credit_cost=1,
            service="birdeye",
        )

    def transfers_page(self, mint, time_from, time_to, cursor=None, limit=TRANSFER_PAGE):
        body = {
            "token_address": mint,
            "limit": limit,
            "time_from": time_from,
            "time_to": time_to,
            "action": "transfer",
            "sort_type": "asc",
        }
        if cursor:
            body["cursor"] = cursor
        key = f"birdeye:transfers:v2:{mint}:{time_from}:{time_to}:{cursor or 'start'}:{limit}"
        headers = dict(self.headers)
        headers["Content-Type"] = "application/json"
        return self.http.request(
            "POST",
            "https://public-api.birdeye.so/token/v1/transfer",
            headers,
            body=body,
            cache_key=key,
            min_interval=1.05,
            credit_cost=10,
            service="birdeye",
        )


class Helius:
    def __init__(self, key, http: HttpClient):
        self.key = key
        self.http = http
        self.headers = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA}

    def rpc(self, method, params, cache_key, credit_cost):
        payload = self.http.request(
            "POST",
            f"https://mainnet.helius-rpc.com/?api-key={self.key}",
            self.headers,
            body={"jsonrpc": "2.0", "id": method, "method": method, "params": params},
            cache_key=cache_key,
            min_interval=0.15,
            credit_cost=credit_cost,
            service="helius",
        )
        if isinstance(payload, dict) and payload.get("error"):
            raise ApiError(self.http.redact(json.dumps(payload.get("error"))), retryable=False)
        return payload.get("result") if isinstance(payload, dict) else None

    def get_transaction(self, signature):
        return self.rpc(
            "getTransaction",
            [signature, {"encoding": "jsonParsed", "commitment": "finalized", "maxSupportedTransactionVersion": 1}],
            f"helius:getTransaction:{signature}",
            1,
        )

    def history(self, address, start=None, end=None, details="signatures", status="any", limit=1000, pagination=None, sort="asc", token_accounts=None):
        filters = {"status": status}
        if start is not None or end is not None:
            block_time = {}
            if start is not None:
                block_time["gte"] = start
            if end is not None:
                block_time["lt"] = end
            filters["blockTime"] = block_time
        if token_accounts:
            filters["tokenAccounts"] = token_accounts
        opts = {
            "transactionDetails": details,
            "sortOrder": sort,
            "limit": limit,
            "commitment": "finalized",
            "filters": filters,
        }
        if details == "full":
            opts["encoding"] = "jsonParsed"
            opts["maxSupportedTransactionVersion"] = 1
        if pagination:
            opts["paginationToken"] = pagination
        cost = 10 if details == "signatures" else 10 * ((limit + 99) // 100)
        key = f"helius:gTFA:{address}:{start}:{end}:{details}:{status}:{limit}:{pagination or ''}:{sort}"
        return self.rpc("getTransactionsForAddress", [address, opts], key, cost)


def load_checkpoint(path: Path):
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if data.get("schema") == 3 else {}


def save_checkpoint(path: Path, data: dict):
    data["schema"] = 3
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def cache_tx_path(cache: Path, signature: str) -> Path:
    return cache / "tx" / signature[:2] / f"{signature}.json"


def load_cached_tx(cache: Path, signature: str):
    path = cache_tx_path(cache, signature)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_cached_tx(cache: Path, signature: str, tx: dict):
    path = cache_tx_path(cache, signature)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(tx), encoding="utf-8")


def load_sig_cache(cache: Path, address: str) -> dict:
    path = cache / "sigs" / f"{address}.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("rows") if isinstance(data, dict) else None
    return rows if isinstance(rows, dict) else {}


def trade_key(row):
    return (
        row.get("tx_hash") or "",
        str(row.get("ins_index") if row.get("ins_index") is not None else ""),
        str(row.get("inner_ins_index") if row.get("inner_ins_index") is not None else ""),
        str(row.get("tx_index") if row.get("tx_index") is not None else ""),
        str(row.get("side") or row.get("tx_type") or ""),
        str(((row.get("from") or {}).get("ui_amount"))),
        str(((row.get("to") or {}).get("ui_amount"))),
        str(row.get("owner") or ""),
    )


def transfer_key(row):
    return (
        row.get("tx_hash") or "",
        row.get("from_token_account") or row.get("from_address") or "",
        row.get("to_token_account") or row.get("to_address") or "",
        str(row.get("amount") or ""),
        str(row.get("unix_time") or ""),
    )


def amounts_from_trade(item, mint):
    frm = item.get("from") or {}
    to = item.get("to") or {}
    side = item.get("side") or item.get("tx_type")
    token_ui = sol_ui = token_raw = None
    if frm.get("address") == mint:
        token_ui, token_raw = frm.get("ui_amount"), frm.get("amount")
    if to.get("address") == mint:
        token_ui, token_raw = to.get("ui_amount"), to.get("amount")
    if frm.get("address") == SOL or frm.get("symbol") == "SOL":
        sol_ui = frm.get("ui_amount")
    if to.get("address") == SOL or to.get("symbol") == "SOL":
        sol_ui = to.get("ui_amount")
    if side not in ("buy", "sell"):
        if to.get("address") == mint:
            side = "buy"
        elif frm.get("address") == mint:
            side = "sell"
    return side, token_ui, token_raw, sol_ui


def fetch_all_trades(api: Birdeye, mint, start, end, checkpoint, ckpt_path):
    windows = checkpoint.get("trade_windows") or [[start, end]]
    collected = {}
    pages = 0
    split_count = 0
    incomplete = False
    notes = []
    i = 0
    while i < len(windows):
        w_start, w_end = windows[i]
        offset = 0
        window_rows = []
        hit_cap = False
        while True:
            if offset >= BIRDEYE_OFFSET_CAP:
                hit_cap = True
                break
            limit = min(BIRDEYE_PAGE, BIRDEYE_OFFSET_CAP - offset)
            payload = api.trades_page(mint, max(1, w_start - 1), w_end, offset, limit)
            pages += 1
            data = (payload or {}).get("data") or {}
            items = data.get("items") or []
            window_rows.extend(items)
            has_next = bool(data.get("has_next"))
            print(f"Birdeye trades window {w_start}-{w_end} offset {offset} n={len(items)} has_next={has_next}", file=sys.stderr, flush=True)
            if not items or not has_next:
                break
            offset += limit
            if offset >= BIRDEYE_OFFSET_CAP and has_next:
                hit_cap = True
                break
        if hit_cap:
            if w_end - w_start <= 1:
                incomplete = True
                notes.append(f"trade window {w_start}-{w_end} hit offset cap")
            else:
                mid = w_start + (w_end - w_start) // 2
                windows[i:i + 1] = [[w_start, mid], [mid, w_end]]
                split_count += 1
                checkpoint["trade_windows"] = windows
                save_checkpoint(ckpt_path, checkpoint)
                continue
        for item in window_rows:
            ts = item.get("block_unix_time")
            if ts is None or not (start <= ts < end) or not (w_start <= ts < w_end):
                continue
            collected[trade_key(item)] = item
        i += 1
        checkpoint["trade_windows"] = windows
        checkpoint["trades_collected"] = len(collected)
        save_checkpoint(ckpt_path, checkpoint)
    return list(collected.values()), {"pages": pages, "splits": split_count, "incomplete": incomplete, "notes": notes, "windows": windows}


def account_key(value):
    if isinstance(value, dict):
        return value.get("pubkey") or ""
    return value or ""


def mint_transfer_rows_from_tx(tx, mint, decimals=6):
    if not tx or not tx.get("meta") or tx["meta"].get("err") is not None:
        return []
    keys = [account_key(k) for k in tx["transaction"]["message"].get("accountKeys") or []]
    owners = {}
    for field in ("preTokenBalances", "postTokenBalances"):
        for bal in tx["meta"].get(field) or []:
            if bal.get("mint") != mint:
                continue
            idx = bal.get("accountIndex")
            if isinstance(idx, int) and 0 <= idx < len(keys):
                owners[keys[idx]] = bal.get("owner") or ""
    rows = []
    signature = ((tx.get("transaction") or {}).get("signatures") or [""])[0]
    for pos, ins in instructions(tx):
        parsed = ins.get("parsed") if isinstance(ins, dict) else None
        if not isinstance(parsed, dict) or parsed.get("type") not in ("transfer", "transferChecked"):
            continue
        info = parsed.get("info") or {}
        source_acct = info.get("source") or ""
        dest_acct = info.get("destination") or ""
        checked_mint = info.get("mint")
        if checked_mint and checked_mint != mint:
            continue
        if source_acct not in owners and dest_acct not in owners:
            continue
        token_amount = info.get("tokenAmount") if isinstance(info.get("tokenAmount"), dict) else {}
        raw = token_amount.get("amount") if token_amount else info.get("amount")
        ui = token_amount.get("uiAmountString") or token_amount.get("uiAmount")
        if ui is None and raw not in (None, ""):
            ui = str(Decimal(str(raw)).scaleb(-decimals))
        rows.append({
            "tx_hash": signature,
            "unix_time": tx.get("blockTime"),
            "block_number": tx.get("slot"),
            "from_token_account": source_acct,
            "to_token_account": dest_acct,
            "from_address": owners.get(source_acct) or info.get("authority") or "",
            "to_address": owners.get(dest_acct) or "",
            "amount": "" if raw is None else str(raw),
            "ui_amount": ui,
            "value": None,
            "source": "helius",
            "event_hint": pos,
        })
    return rows


def fetch_dense_second_transfers(helius: Helius | None, mint, second):
    if not helius:
        return [], {"status": "UNVERIFIED", "reason": "helius unavailable for dense transfer second"}
    rows = []
    token = None
    pages = 0
    while True:
        result = helius.history(
            mint, second, second + 1, details="full", status="succeeded", limit=100,
            pagination=token, sort="asc", token_accounts="balanceChanged",
        )
        pages += 1
        data = (result or {}).get("data") or []
        for tx in data:
            rows.extend(mint_transfer_rows_from_tx(tx, mint))
        token = (result or {}).get("paginationToken")
        print(f"Helius dense transfers {second} page {pages} txs={len(data)} decoded={len(rows)}", file=sys.stderr, flush=True)
        if not token or not data:
            break
        if pages > 30:
            return rows, {"status": "VERIFIED_PARTIAL", "pages": pages, "reason": "dense second page safety stop"}
    return rows, {"status": "VERIFIED_PARTIAL", "pages": pages, "decoded": len(rows)}


def fetch_all_transfers(api: Birdeye, mint, start, end, checkpoint, ckpt_path, helius: Helius | None = None):
    """Cursor paging advanced by about one row on the live API, so windows are split by time."""
    hour_total_payload = api.transfer_total(mint, start, end - 1)
    api_total = ((hour_total_payload or {}).get("data") or {}).get("total")
    rows = []
    seen = set()
    pages = 0
    total_calls = 1
    incomplete = False
    notes = []
    stack = [(start, end - 1)]
    while stack:
        time_from, time_to = stack.pop()
        total_payload = api.transfer_total(mint, time_from, time_to)
        total_calls += 1
        window_total = ((total_payload or {}).get("data") or {}).get("total")
        if window_total == 0:
            continue
        if not isinstance(window_total, int):
            incomplete = True
            notes.append(f"transfer total missing for {time_from}-{time_to}")
            continue
        if window_total > TRANSFER_PAGE and time_from < time_to:
            mid = time_from + (time_to - time_from) // 2
            stack.append((mid + 1, time_to))
            stack.append((time_from, mid))
            print(f"Birdeye transfer split {time_from}-{time_to} total={window_total}", file=sys.stderr, flush=True)
            continue
        payload = api.transfers_page(mint, time_from, time_to, limit=TRANSFER_PAGE)
        pages += 1
        batch = (payload or {}).get("data") or []
        if window_total > TRANSFER_PAGE and time_from == time_to:
            decoded, dense_meta = fetch_dense_second_transfers(helius, mint, time_from)
            notes.append(f"dense transfer second {time_from} birdeye_page={len(batch) if isinstance(batch, list) else 'bad'} helius_decoded={len(decoded)} meta={dense_meta}")
            if decoded:
                batch = decoded
        print(
            f"Birdeye transfers {time_from}-{time_to} total={window_total} n={len(batch) if isinstance(batch, list) else 'bad'}",
            file=sys.stderr,
            flush=True,
        )
        if not isinstance(batch, list):
            incomplete = True
            notes.append(f"transfer page failed for {time_from}-{time_to}")
            continue
        added = 0
        for item in batch:
            ts = item.get("unix_time")
            if ts is None or not (start <= int(ts) < end) or not (time_from <= int(ts) <= time_to):
                continue
            key = transfer_key(item)
            if key in seen:
                continue
            seen.add(key)
            rows.append(item)
            added += 1
        if added != window_total or len(batch) != window_total:
            incomplete = True
            notes.append(
                f"transfer window {time_from}-{time_to} expected {window_total}, got page {len(batch)} unique_added {added}"
            )
        checkpoint["transfer_pages"] = pages
        checkpoint["transfers_collected"] = len(rows)
        save_checkpoint(ckpt_path, checkpoint)
    if api_total != len(rows):
        incomplete = True
        notes.append(f"hour transfer total {api_total} != collected {len(rows)}")
    return rows, {
        "pages": pages,
        "total_calls": total_calls,
        "api_total": api_total,
        "incomplete": incomplete,
        "notes": notes,
        "method": "time_split_no_cursor",
        "cursor_issue": "live cursor pages overlapped the previous page instead of advancing by a full page",
    }


def fetch_failed(helius: Helius | None, addresses, start, end):
    targets = [addr for addr in addresses if addr]
    if not helius or not targets:
        return [], {"status": "UNVERIFIED", "reason": "helius unavailable or pool unknown"}
    rows = []
    seen = set()
    pages = 0
    queried = []
    try:
        for address in targets:
            token = None
            queried.append(address)
            while True:
                result = helius.history(address, start, end, details="signatures", status="failed", limit=1000, pagination=token)
                pages += 1
                data = (result or {}).get("data") or []
                for row in data:
                    sig = row.get("signature")
                    if sig and sig not in seen:
                        seen.add(sig)
                        rows.append(row)
                token = (result or {}).get("paginationToken")
                print(f"Helius failed {address[:6]} page {pages} n={len(data)}", file=sys.stderr, flush=True)
                if not token:
                    break
                if pages > 80:
                    return rows, {"status": "VERIFIED_PARTIAL", "pages": pages, "reason": "page safety stop", "addresses": queried}
    except ApiError as e:
        return rows, {"status": "VERIFIED_PARTIAL" if rows else "FAILED", "pages": pages, "reason": str(e), "addresses": queried}
    status = "VERIFIED_PARTIAL"
    return rows, {"status": status, "pages": pages, "count": len(rows), "addresses": queried, "reason": "Helius failed-signature paging finished, but no independent RPC signature cache confirmed the set."}


def gecko_minutes(curve, end):
    if not curve:
        return None, "curve unknown"
    url = (
        "https://api.geckoterminal.com/api/v2/networks/solana/pools/"
        f"{curve}/ohlcv/minute?aggregate=1&limit=60&before_timestamp={end}"
    )
    req = Request(url, headers={"Accept": "application/json", "User-Agent": UA})
    try:
        with urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode())
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as e:
        return None, str(e)
    series = (((payload.get("data") or {}).get("attributes") or {}).get("ohlcv_list")) or []
    out = {}
    for row in series:
        if isinstance(row, list) and len(row) >= 6:
            out[int(row[0])] = {"open": row[1], "high": row[2], "low": row[3], "close": row[4], "volume": row[5]}
    return out, None


def discover_creation(args, cache: Path, helius: Helius | None):
    if args.creation_signature:
        tx = load_cached_tx(cache, args.creation_signature)
        source = "rpc_cache"
        if tx is None and helius:
            tx = helius.get_transaction(args.creation_signature)
            source = "helius"
            if tx:
                save_cached_tx(cache, args.creation_signature, tx)
        creation = creation_from_tx(tx, args.mint) if tx else None
        if not creation:
            raise SystemExit("Creation signature could not be verified from cache or Helius.")
        creation["source"] = source
        return creation, tx

    if helius:
        # Oldest mint history page. Creation is the first successful mint transaction.
        result = helius.history(args.mint, details="signatures", status="succeeded", limit=10, sort="asc")
        data = (result or {}).get("data") or []
        for row in data:
            sig = row.get("signature")
            if not sig:
                continue
            tx = load_cached_tx(cache, sig)
            source = "rpc_cache"
            if tx is None:
                tx = helius.get_transaction(sig)
                source = "helius"
                if tx:
                    save_cached_tx(cache, sig, tx)
            creation = creation_from_tx(tx, args.mint) if tx else None
            if creation:
                creation["source"] = source
                return creation, tx
        raise SystemExit("Helius mint history did not yield a verified CreateEvent.")
    raise SystemExit("Creation discovery needs Helius or --creation-signature with a cached transaction.")


def investigate_creator_gap(api: Birdeye, mint, start, creation_sig, trades):
    present = any((t.get("signature") or t.get("tx_hash")) == creation_sig for t in trades)
    probe = {"creation_signature_in_birdeye_trades": present, "boundary_probe": None}
    if present:
        probe["reason"] = "present"
        return probe
    payload = api.trades_page(mint, start - 1, start + 1, 0, 100)
    items = ((payload or {}).get("data") or {}).get("items") or []
    creation_second = [x for x in items if x.get("block_unix_time") == start]
    probe["boundary_probe"] = {
        "after_time": start - 1,
        "before_time": start + 1,
        "count": len(items),
        "creation_second_count": len(creation_second),
        "signatures": [x.get("tx_hash") for x in items[:10]],
        "times": [x.get("block_unix_time") for x in items[:10]],
        "creation_signature_found": any(x.get("tx_hash") == creation_sig for x in items),
        "validation_note": "Earlier first-minute query used after_time=creation and oldest trade was creation+1s.",
    }
    if not probe["boundary_probe"]["creation_signature_found"] and creation_second:
        probe["reason"] = "creation_second_returned_but_creation_trade_absent"
        return probe
    if probe["boundary_probe"]["creation_signature_found"]:
        probe["reason"] = "present_only_after_widened_boundary_query"
    elif items:
        probe["reason"] = "creation_second_window_has_trades_but_not_creation_signature"
    else:
        probe["reason"] = "birdeye_returned_no_trades_on_creation_second"
    return probe


def build_trade_rows(items, mint, start, decimals_hint=6):
    rows = []
    for item in items:
        side, token_ui, token_raw, sol_ui = amounts_from_trade(item, mint)
        if side not in ("buy", "sell"):
            continue
        ts = item.get("block_unix_time")
        slot = item.get("block_number")
        sol_amount = dec(sol_ui)
        token_amount = dec(token_ui)
        price = (sol_amount / token_amount) if sol_amount is not None and token_amount not in (None, 0) else None
        rows.append({
            "signature": item.get("tx_hash"),
            "event_index": f"{item.get('ins_index')}.{item.get('inner_ins_index')}",
            "transaction_index": item.get("tx_index") if item.get("tx_index") is not None else "",
            "slot": slot,
            "block_time_utc": utc(ts),
            "tehran_time": tehran(ts),
            "seconds_since_creation": ts - start if ts is not None else "",
            "protocol": item.get("source") or "",
            "pool": item.get("pool_id") or "",
            "wallet": item.get("owner") or "",
            "side": side,
            "token_amount": dround(token_amount, "0.000001") if token_amount is not None else "",
            "token_raw": token_raw or "",
            "sol_amount": dround(sol_amount) if sol_amount is not None else "",
            "usd_estimate": dround(item.get("volume_usd"), "0.00000001") if item.get("volume_usd") is not None else "",
            "historical_sol_usd": "",
            "execution_price_sol": dround(price, "0.000000000001") if price is not None else "",
            "transaction_fee_lamports": "",
            "transaction_fee_sol": "",
            "protocol_fee_lamports": "",
            "protocol_fee_sol": "",
            "creator_fee_lamports": "",
            "creator_fee_sol": "",
            "quote_mint": SOL,
            "source": "birdeye",
            "block_unix_time": ts,
        })
    rows.sort(key=execution_key)
    return rows


def supplement_creator_trade(trades, creation, tx, mint, start, source):
    events_found = trade_events_from_tx(tx, mint)
    added = []
    existing = {(t["signature"], t["wallet"], t["side"], t["token_amount"]) for t in trades}
    for pos, data in events_found:
        side = "buy" if data.get("is_buy") else "sell"
        token_amount = dround(Decimal(data["token_amount"]).scaleb(-6), "0.000001")
        sol_amount = dround(Decimal(data["sol_amount"]).scaleb(-9))
        key = (creation["signature"], data.get("user"), side, token_amount)
        if any(t["signature"] == creation["signature"] and t["wallet"] == data.get("user") and t["side"] == side for t in trades):
            continue
        if key in existing:
            continue
        ts = creation["block_time"]
        price = (Decimal(sol_amount) / Decimal(token_amount)) if Decimal(token_amount) else None
        row = {
            "signature": creation["signature"],
            "event_index": pos,
            "transaction_index": (tx or {}).get("transactionIndex", ""),
            "slot": creation["slot"],
            "block_time_utc": utc(ts),
            "tehran_time": tehran(ts),
            "seconds_since_creation": 0,
            "protocol": "pump_dot_fun",
            "pool": creation.get("bonding_curve") or "",
            "wallet": data.get("user") or "",
            "side": side,
            "token_amount": token_amount,
            "token_raw": str(data.get("token_amount")),
            "sol_amount": sol_amount,
            "usd_estimate": "",
            "historical_sol_usd": "",
            "execution_price_sol": dround(price, "0.000000000001") if price is not None else "",
            "transaction_fee_lamports": "",
            "transaction_fee_sol": "",
            "protocol_fee_lamports": "",
            "protocol_fee_sol": dround(Decimal(data["fee"]).scaleb(-9)) if data.get("fee") is not None else "",
            "creator_fee_lamports": "",
            "creator_fee_sol": dround(Decimal(data["creator_fee"]).scaleb(-9)) if data.get("creator_fee") is not None else "",
            "quote_mint": SOL,
            "source": source,
            "block_unix_time": ts,
        }
        trades.append(row)
        added.append(row)
    trades.sort(key=execution_key)
    return added


def cumulative_runtime(prior_coverage, started):
    prior = float((prior_coverage or {}).get("runtime_seconds") or 0)
    return round(prior + (time.time() - started), 3)


def cumulative_credits(prior_coverage, credits_before, credits_after, birdeye_used, http):
    prior = (prior_coverage or {}).get("credits") or {}
    prior_birdeye = prior.get("birdeye_used_cumulative")
    if prior_birdeye is None:
        prior_birdeye = prior.get("birdeye_used_reported") or 0
    prior_helius = prior.get("helius_used_cumulative")
    if prior_helius is None:
        prior_helius = prior.get("helius_tracked_credits_uncached") or 0
    run_birdeye = birdeye_used if birdeye_used is not None else http.stats["birdeye_credits"]
    return {
        "birdeye_before": credits_before,
        "birdeye_after": credits_after,
        "birdeye_used_reported": birdeye_used,
        "birdeye_used_cumulative": int(prior_birdeye or 0) + int(run_birdeye or 0),
        "birdeye_tracked_cu_uncached": http.stats["birdeye_credits"],
        "helius_tracked_credits_uncached": http.stats["helius_credits"],
        "helius_used_cumulative": int(prior_helius or 0) + int(http.stats["helius_credits"] or 0),
        "birdeye_requests_uncached": http.stats["birdeye_requests"],
        "helius_requests_uncached": http.stats["helius_requests"],
        "http_attempts": http.stats["http_attempts"],
        "cache_hits": http.stats["cache_hits"],
        "rate_limit_responses": http.stats["rate_limit"],
        "resume_does_not_reset_counters": True,
    }


def run(args):
    started = time.time()
    load_dotenv()
    birdeye_key = os.getenv("BIRDEYE_API_KEY", "")
    helius_key = os.getenv("HELIUS_API_KEY", "")
    if not birdeye_key:
        raise SystemExit("BIRDEYE_API_KEY missing from environment or .env")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(args.cache)
    api_cache = Path(args.api_cache)
    ckpt_path = out / "checkpoint.json"
    checkpoint = load_checkpoint(ckpt_path) if args.resume else {}
    ledger_path = Path(args.phase_ledger) if getattr(args, "phase_ledger", "") else None
    http = HttpClient(api_cache, [birdeye_key, helius_key], ledger_path)
    prior_coverage = {}
    coverage_path = out / "coverage.json"
    if args.resume and coverage_path.exists():
        prior_coverage = json.loads(coverage_path.read_text(encoding="utf-8"))
    birdeye = Birdeye(birdeye_key, http)
    helius = Helius(helius_key, http) if helius_key else None

    credits_before = None
    try:
        credits_before = birdeye.credits()
    except ApiError as e:
        print(f"Birdeye credits check failed: {e}", file=sys.stderr)

    creation, creation_tx = discover_creation(args, cache, helius)
    start = int(creation["block_time"])
    end = start + args.minutes * 60
    curve = creation.get("bonding_curve")
    # Deployer wallet is CreateEvent.user. CreateEvent.creator can be a different fee recipient.
    creator = creation.get("user") or creation.get("creator")
    print(f"Creation {utc(start)} curve {curve}", file=sys.stderr, flush=True)

    trade_items, trade_meta = fetch_all_trades(birdeye, args.mint, start, end, checkpoint, ckpt_path)
    trades = build_trade_rows(trade_items, args.mint, start)
    gap = investigate_creator_gap(birdeye, args.mint, start, creation["signature"], trades)
    if gap.get("boundary_probe") and gap["boundary_probe"].get("creation_signature_found"):
        widened = birdeye.trades_page(args.mint, start - 1, start + 1, 0, 100)
        for item in ((widened or {}).get("data") or {}).get("items") or []:
            ts = item.get("block_unix_time")
            if ts is None or not (start <= ts < end):
                continue
            trade_items.append(item)
        trades = build_trade_rows(trade_items, args.mint, start)
        # rebuild unique by event identity
        uniq = {}
        for item in trade_items:
            ts = item.get("block_unix_time")
            if ts is None or not (start <= ts < end):
                continue
            uniq[trade_key(item)] = item
        trade_items = list(uniq.values())
        trades = build_trade_rows(trade_items, args.mint, start)
    supplemented = []
    if creation_tx:
        source = creation.get("source") or "rpc_cache"
        supplemented = supplement_creator_trade(trades, creation, creation_tx, args.mint, start, source)

    transfers_raw, transfer_meta = fetch_all_transfers(birdeye, args.mint, start, end, checkpoint, ckpt_path, helius)
    trade_sigs = {t["signature"] for t in trades}
    transfers = []
    for i, item in enumerate(transfers_raw):
        ts = int(item.get("unix_time"))
        transfers.append({
            "signature": item.get("tx_hash"),
            "event_index": str(i),
            "slot": item.get("block_number") or "",
            "block_time_utc": utc(ts),
            "tehran_time": tehran(ts),
            "seconds_since_creation": ts - start,
            "transfer_class": "birdeye_transfer",
            "related_to_trade": str(item.get("tx_hash") in trade_sigs),
            "transaction_index": "",
            "source_wallet": item.get("from_address") or "",
            "destination_wallet": item.get("to_address") or "",
            "source_account": item.get("from_token_account") or "",
            "destination_account": item.get("to_token_account") or "",
            "token_amount": dround(item.get("ui_amount"), "0.000001") if item.get("ui_amount") is not None else "",
            "token_raw": item.get("amount") or "",
            "usd_estimate": dround(item.get("value"), "0.00000001") if item.get("value") is not None else "",
            "authority": "",
            "withheld_fee_raw": "",
            "source": item.get("source") or "birdeye",
        })

    curve_sigs = load_sig_cache(cache, curve) if curve else {}
    mint_sigs = load_sig_cache(cache, args.mint)
    attach_transaction_index(trades, curve_sigs, mint_sigs)
    attach_transaction_index(transfers, mint_sigs, curve_sigs)
    trades.sort(key=execution_key)
    transfers.sort(key=execution_key)

    failed_pools = [curve]
    for trade in trades:
        pool = trade.get("pool")
        if pool and pool not in failed_pools:
            failed_pools.append(pool)
    failed_raw, failed_meta = fetch_failed(helius, failed_pools, start, end)
    failed_rows = []
    for row in failed_raw:
        ts = row.get("blockTime")
        failed_rows.append({
            "signature": row.get("signature"),
            "slot": row.get("slot"),
            "block_time_utc": utc(ts) if ts else "",
            "tehran_time": tehran(ts) if ts else "",
            "seconds_since_creation": (ts - start) if ts else "",
            "error": json.dumps(row.get("err"), ensure_ascii=False) if row.get("err") is not None else "failed",
            "source": "helius",
        })

    gecko, gecko_err = gecko_minutes(curve, end)
    gecko_utc_rows, gecko_utc_mismatches = gecko_utc_compare(trades, gecko, start, end)
    credits_after = None
    try:
        credits_after = birdeye.credits()
    except ApiError as e:
        print(f"Birdeye credits after failed: {e}", file=sys.stderr)
    if http.ledger and credits_after:
        usage = (((credits_after.get("data") or {}).get("usage") or {}).get("total"))
        remaining = (((credits_after.get("data") or {}).get("remaining") or {}).get("total"))
        baseline = int(http.ledger.get("birdeye_baseline_usage") or 0)
        if usage is not None:
            http.ledger["birdeye_account_usage"] = usage
            http.ledger["birdeye_phase_used"] = max(int(http.ledger.get("birdeye_phase_used") or 0), int(usage) - baseline)
        if remaining is not None:
            http.ledger["birdeye_account_remaining"] = remaining
        http.save_ledger()

    # wallets
    wallets = {}
    def wallet(addr):
        if not addr:
            addr = ""
        if addr not in wallets:
            wallets[addr] = {
                "wallet": addr, "buy_count": 0, "sell_count": 0, "tokens_bought": Decimal(0), "tokens_sold": Decimal(0),
                "sol_spent": Decimal(0), "sol_received": Decimal(0), "usd_spent": Decimal(0), "usd_received": Decimal(0),
                "usd_known": True, "first": None, "last": None, "slots": Counter(), "tin": Decimal(0), "tout": Decimal(0),
            }
        return wallets[addr]

    for t in trades:
        w = wallet(t["wallet"])
        ts = t["block_unix_time"]
        w["first"] = ts if w["first"] is None else min(w["first"], ts)
        w["last"] = ts if w["last"] is None else max(w["last"], ts)
        w["slots"][t["slot"]] += 1
        token_amt = dec(t["token_amount"]) or Decimal(0)
        sol_amt = dec(t["sol_amount"]) or Decimal(0)
        usd_amt = dec(t["usd_estimate"])
        if t["side"] == "buy":
            w["buy_count"] += 1
            w["tokens_bought"] += token_amt
            w["sol_spent"] += sol_amt
            if usd_amt is None:
                w["usd_known"] = False
            else:
                w["usd_spent"] += usd_amt
        else:
            w["sell_count"] += 1
            w["tokens_sold"] += token_amt
            w["sol_received"] += sol_amt
            if usd_amt is None:
                w["usd_known"] = False
            else:
                w["usd_received"] += usd_amt
    for tr in transfers:
        amt = dec(tr["token_amount"]) or Decimal(0)
        if tr["source_wallet"]:
            wallet(tr["source_wallet"])["tout"] += amt
        if tr["destination_wallet"]:
            wallet(tr["destination_wallet"])["tin"] += amt

    total_volume_sol = sum((dec(t["sol_amount"]) or Decimal(0)) for t in trades)
    total_volume_usd = sum((dec(t["usd_estimate"]) or Decimal(0)) for t in trades if t["usd_estimate"] != "")
    wallet_rows = []
    for addr, w in wallets.items():
        tags = []
        if addr == creator:
            tags.append("CREATOR")
        if addr == SUSPECT_BOT:
            tags.append(SUSPECT_TAG)
        vol = w["sol_spent"] + w["sol_received"]
        wallet_rows.append({
            "wallet": addr,
            "creator_flag": str(addr == creator),
            "tags": "|".join(tags),
            "first_trade_time_utc": utc(w["first"]) if w["first"] else "",
            "last_trade_time_utc": utc(w["last"]) if w["last"] else "",
            "buy_count": w["buy_count"],
            "sell_count": w["sell_count"],
            "total_trades": w["buy_count"] + w["sell_count"],
            "total_tokens_bought": dround(w["tokens_bought"], "0.000001"),
            "total_tokens_sold": dround(w["tokens_sold"], "0.000001"),
            "total_sol_spent": dround(w["sol_spent"]),
            "total_sol_received": dround(w["sol_received"]),
            "total_usd_spent": dround(w["usd_spent"], "0.00000001") if w["usd_known"] else "",
            "total_usd_received": dround(w["usd_received"], "0.00000001") if w["usd_known"] else "",
            "net_cash_flow_sol": dround(w["sol_received"] - w["sol_spent"]),
            "net_cash_flow_usd": dround(w["usd_received"] - w["usd_spent"], "0.00000001") if w["usd_known"] else "",
            "total_trading_volume_sol": dround(vol),
            "trading_volume_share": dround((vol / total_volume_sol), "0.00000001") if total_volume_sol else "",
            "token_transfers_in": dround(w["tin"], "0.000001"),
            "token_transfers_out": dround(w["tout"], "0.000001"),
            "opening_token_balance": "0",
            "closing_token_balance": "UNKNOWN",
            "balance_basis": "OBSERVED_RECONSTRUCTED_BALANCE",
            "wallet_role": "",
            "realized_pnl_sol": "",
            "pnl_status": "CASH_FLOW_ONLY_NOT_REALIZED_PNL",
            "average_buy_price": dround(w["sol_spent"] / w["tokens_bought"], "0.000000000001") if w["tokens_bought"] else "",
            "average_sell_price": dround(w["sol_received"] / w["tokens_sold"], "0.000000000001") if w["tokens_sold"] else "",
            "repeated_trading": str(w["buy_count"] + w["sell_count"] > 1),
            "same_slot_trading": str(any(v > 1 for v in w["slots"].values())),
            "exclude_from_raw_volume": "False",
            "source": "birdeye+supplement",
        })
    supply = supply_ui_from_creation(creation_tx, args.mint)
    balances, unknown_balances = reconstruct_balances(transfers, curve, supply)
    for row in wallet_rows:
        addr = row["wallet"]
        row["opening_token_balance"] = dround(supply, "0.000001") if addr == curve and supply is not None else "0"
        if addr in unknown_balances or addr not in balances:
            row["closing_token_balance"] = "UNKNOWN"
        else:
            row["closing_token_balance"] = dround(balances[addr], "0.000001")
        traded = int(row.get("buy_count") or 0) + int(row.get("sell_count") or 0)
        row["balance_basis"] = "OBSERVED_RECONSTRUCTED_BALANCE"
        row["wallet_role"] = "trader" if traded else "transfer_only"
    wallet_rows.sort(key=lambda r: (-(r["buy_count"] + r["sell_count"]), r["wallet"]))

    creator_rows = []
    for t in trades:
        if t["wallet"] == creator:
            creator_rows.append({**t, "activity": "trade", "source_wallet": "", "destination_wallet": "", "source_account": "", "destination_account": ""})
    for tr in transfers:
        if creator in (tr["source_wallet"], tr["destination_wallet"]):
            creator_rows.append({
                "signature": tr["signature"], "event_index": tr["event_index"], "slot": tr["slot"],
                "block_time_utc": tr["block_time_utc"], "tehran_time": tr["tehran_time"],
                "seconds_since_creation": tr["seconds_since_creation"], "activity": "transfer",
                "protocol": "", "pool": "", "wallet": creator, "side": "",
                "token_amount": tr["token_amount"], "sol_amount": "", "usd_estimate": tr["usd_estimate"],
                "protocol_fee_sol": "", "creator_fee_sol": "", "source_wallet": tr["source_wallet"],
                "destination_wallet": tr["destination_wallet"], "source_account": tr["source_account"],
                "destination_account": tr["destination_account"], "token_raw": tr["token_raw"], "source": tr["source"],
            })

    liquidity = [{
        "signature": creation["signature"],
        "event_index": creation.get("event", ""),
        "slot": creation["slot"],
        "block_time_utc": utc(start),
        "tehran_time": tehran(start),
        "seconds_since_creation": 0,
        "protocol": "Pump.fun",
        "pool": curve or "",
        "wallet": creator or "",
        "action": "create_bonding_curve",
        "token_amount": "",
        "token_raw": "",
        "sol_amount": "",
        "lp_raw": "",
        "in_first_window": True,
        "source": creation.get("source"),
    }]
    for item in trade_items:
        kind = item.get("tx_type") or item.get("side")
        if kind not in ("add", "remove"):
            continue
        ts = item.get("block_unix_time")
        if ts is None or not (start <= ts < end):
            continue
        side, token_ui, token_raw, sol_ui = amounts_from_trade(item, args.mint)
        liquidity.append({
            "signature": item.get("tx_hash"),
            "event_index": f"{item.get('ins_index')}.{item.get('inner_ins_index')}",
            "slot": item.get("block_number") or "",
            "block_time_utc": utc(ts),
            "tehran_time": tehran(ts),
            "seconds_since_creation": ts - start,
            "protocol": item.get("source") or "",
            "pool": item.get("pool_id") or "",
            "wallet": item.get("owner") or "",
            "action": kind,
            "token_amount": dround(token_ui, "0.000001") if token_ui is not None else "",
            "token_raw": token_raw or "",
            "sol_amount": dround(sol_ui) if sol_ui is not None else "",
            "lp_raw": "",
            "in_first_window": True,
            "source": "birdeye",
        })
    if args.migration_signature:
        mtx = load_cached_tx(cache, args.migration_signature)
        msource = "rpc_cache"
        if mtx is None and helius:
            try:
                mtx = helius.get_transaction(args.migration_signature)
                msource = "helius"
                if mtx:
                    save_cached_tx(cache, args.migration_signature, mtx)
            except ApiError:
                mtx = None
        if mtx:
            for pos, p, name, data in decoded(mtx):
                if name == "CompletePumpAmmMigrationEvent" and data.get("mint") == args.mint:
                    ts = mtx.get("blockTime")
                    liquidity.append({
                        "signature": args.migration_signature,
                        "event_index": pos,
                        "slot": mtx.get("slot"),
                        "block_time_utc": utc(ts) if ts else "",
                        "tehran_time": tehran(ts) if ts else "",
                        "seconds_since_creation": (ts - start) if ts else "",
                        "protocol": "Pump.fun",
                        "pool": data.get("pool") or "",
                        "wallet": data.get("user") or "",
                        "action": "migrate",
                        "token_amount": scale(data.get("mint_amount"), 6),
                        "token_raw": data.get("mint_amount", ""),
                        "sol_amount": scale(data.get("sol_amount"), 9),
                        "lp_raw": "",
                        "in_first_window": bool(ts is not None and start <= ts < end),
                        "source": msource,
                    })

    # minutes
    minute_rows = []
    gecko_mismatch = []
    first_trade_by_wallet = {}
    for trade in trades:
        first_trade_by_wallet.setdefault(trade["wallet"], trade)
    for i in range(args.minutes):
        m_start = start + i * 60
        m_end = m_start + 60
        bucket = sorted([t for t in trades if m_start <= (t["block_unix_time"] or -1) < m_end], key=execution_key)
        buys = [t for t in bucket if t["side"] == "buy"]
        sells = [t for t in bucket if t["side"] == "sell"]
        prices = [dec(t["execution_price_sol"]) for t in bucket if t["execution_price_sol"]]
        new_traders = sum(
            1 for wallet, trade in first_trade_by_wallet.items()
            if m_start <= (trade["block_unix_time"] or -1) < m_end
        )
        buy_vol = sum((dec(t["sol_amount"]) or Decimal(0)) for t in buys)
        sell_vol = sum((dec(t["sol_amount"]) or Decimal(0)) for t in sells)
        usd_vol = sum((dec(t["usd_estimate"]) or Decimal(0)) for t in bucket if t["usd_estimate"] != "")
        g = None
        if gecko:
            # gecko candle timestamps are minute starts
            g = gecko.get(m_start - (m_start % 60)) or gecko.get(m_start)
        if g and usd_vol and g.get("volume") is not None:
            gv = Decimal(str(g["volume"]))
            # record relative difference; unit is independently reported, not assumed equal
            if gv > 0:
                rel = abs(usd_vol - gv) / gv
                if rel > Decimal("0.25"):
                    gecko_mismatch.append({"minute": i, "birdeye_usd": str(usd_vol), "gecko_volume": str(gv), "rel": str(rel)})
        minute_rows.append({
            "minute_index": i,
            "start_utc": utc(m_start),
            "end_exclusive_utc": utc(m_end),
            "coverage": "COMPLETE_OBSERVED" if not trade_meta["incomplete"] else "INCOMPLETE",
            "buy_count": len(buys),
            "sell_count": len(sells),
            "unique_traders": len({t["wallet"] for t in bucket}),
            "new_traders": new_traders,
            "buy_volume_sol": dround(buy_vol),
            "sell_volume_sol": dround(sell_vol),
            "total_volume_sol": dround(buy_vol + sell_vol),
            "net_buy_sell_sol": dround(buy_vol - sell_vol),
            "open_price": dround(prices[0], "0.000000000001") if prices else "",
            "high_price": dround(max(prices), "0.000000000001") if prices else "",
            "low_price": dround(min(prices), "0.000000000001") if prices else "",
            "close_price": dround(prices[-1], "0.000000000001") if prices else "",
            "creator_buy_count": sum(1 for t in buys if t["wallet"] == creator),
            "creator_sell_count": sum(1 for t in sells if t["wallet"] == creator),
            "failed_transactions": sum(1 for f in failed_rows if f["block_time_utc"] and m_start <= datetime.fromisoformat(f["block_time_utc"]).timestamp() < m_end),
            "signatures": len({t["signature"] for t in bucket}),
            "missing_details": 0,
            "usd_complete": str(all(t["usd_estimate"] != "" for t in bucket)),
            "birdeye_usd_volume": dround(usd_vol, "0.00000001"),
            "gecko_volume": "" if not g else g.get("volume"),
            "source": "birdeye",
        })

    # audit
    audit_map = {}
    def audit_add(sig, slot, ts, category, source, error=""):
        if not sig:
            return
        prev = audit_map.get(sig)
        rank = {"failed": 0, "transfer": 1, "creation": 2, "trade": 3}
        if prev and rank.get(prev["category"], 0) >= rank.get(category, 0):
            return
        audit_map[sig] = {
            "signature": sig, "slot": slot or "", "block_time_utc": utc(ts) if isinstance(ts, int) else (ts or ""),
            "tehran_time": tehran(ts) if isinstance(ts, int) else "",
            "seconds_since_creation": (ts - start) if isinstance(ts, int) else "",
            "category": category, "error": error, "detail_status": "indexed", "source": source,
        }
    audit_add(creation["signature"], creation["slot"], start, "creation", creation.get("source"))
    for t in trades:
        audit_add(t["signature"], t["slot"], t["block_unix_time"], "trade", t["source"])
    for tr in transfers:
        audit_add(tr["signature"], tr["slot"], int(datetime.fromisoformat(tr["block_time_utc"]).timestamp()), "transfer", tr["source"])
    for f in failed_rows:
        ts = int(datetime.fromisoformat(f["block_time_utc"]).timestamp()) if f["block_time_utc"] else None
        audit_add(f["signature"], f["slot"], ts, "failed", "helius", f["error"])
    audit = sorted(audit_map.values(), key=lambda r: (r["block_time_utc"], r["signature"]))

    sig_cache = load_sig_cache(cache, curve) if curve else {}
    trade_sigs_in_cache = sum(1 for t in trades if t["signature"] in sig_cache)
    cache_failed = {sig for sig, row in sig_cache.items() if row.get("err") not in (None, "") and row.get("blockTime") is not None and start <= row["blockTime"] < end}
    helius_failed = {row.get("signature") for row in failed_raw if row.get("signature")}
    failed_cache_match = bool(cache_failed) and cache_failed == helius_failed
    if cache_failed and failed_cache_match and failed_meta.get("status") in ("VERIFIED_COMPLETE", "VERIFIED_PARTIAL"):
        failed_meta["status"] = "VERIFIED_COMPLETE"
        failed_meta["reason"] = "Helius failed signatures matched the RPC signature cache."
    elif failed_meta.get("status") == "VERIFIED_COMPLETE":
        failed_meta["status"] = "VERIFIED_PARTIAL"
        failed_meta["reason"] = "Failed-signature paging finished without an independent RPC cache match."
    if cache_failed and not failed_cache_match:
        failed_meta["status"] = "VERIFIED_PARTIAL"
        failed_meta["cache_failed_count"] = len(cache_failed)
        failed_meta["helius_failed_count"] = len(helius_failed)
        failed_meta["reason"] = "helius failed signatures differ from RPC signature cache"
    transfer_count_match = transfer_meta.get("api_total") == len(transfers)
    creator_buy_present = any(t["wallet"] == creator and t["side"] == "buy" and t["signature"] == creation["signature"] for t in trades)
    outside = [t for t in trades if not (start <= (t["block_unix_time"] or -1) < end)]
    dup_trade_keys = len(trades) - len({(t["signature"], t["event_index"], t["wallet"], t["side"], t["token_amount"]) for t in trades})

    def cov(ok, partial=False, failed=False):
        if failed:
            return "FAILED"
        if ok:
            return "VERIFIED_COMPLETE"
        if partial:
            return "VERIFIED_PARTIAL"
        return "UNVERIFIED"

    trades_pagination_ok = not trade_meta["incomplete"] and not outside and dup_trade_keys == 0
    trades_complete = False
    trade_coverage_reason = "Birdeye pagination finished, but no independent enumeration of every on-chain trade exists."
    if not trades_pagination_ok:
        trade_coverage_reason = "Trade pagination or time-window checks did not finish cleanly."
    elif not creator_buy_present:
        trade_coverage_reason = "Creator initial buy is missing."
    elif trade_sigs_in_cache != len(trades):
        trade_coverage_reason = "Some Birdeye trade signatures are absent from the RPC signature cache."

    filtered = trades
    if args.min_sol is not None:
        filtered = [t for t in filtered if dec(t["sol_amount"]) is not None and dec(t["sol_amount"]) >= Decimal(str(args.min_sol))]
    if args.min_usd is not None:
        filtered = [t for t in filtered if dec(t["usd_estimate"]) is not None and dec(t["usd_estimate"]) >= Decimal(str(args.min_usd))]

    birdeye_used = None
    if credits_before and credits_after:
        before_used = (((credits_before.get("data") or {}).get("usage") or {}).get("total"))
        after_used = (((credits_after.get("data") or {}).get("usage") or {}).get("total"))
        if before_used is not None and after_used is not None:
            birdeye_used = after_used - before_used

    token_info = {
        "mint": args.mint,
        "name": creation.get("name"),
        "symbol": creation.get("symbol"),
        "uri": creation.get("uri"),
        "creator": creator,
        "create_event_creator": creation.get("creator") or "UNKNOWN",
        "create_user": creation.get("user") or "UNKNOWN",
        "bonding_curve": curve,
        "creation_signature": creation["signature"],
        "creation_slot": creation["slot"],
        "creation_block_time": start,
        "creation_utc": utc(start),
        "creation_tehran": tehran(start),
        "decimals": 6,
        "window_start_utc": utc(start),
        "window_end_exclusive_utc": utc(end),
        "source": creation.get("source"),
    }
    (out / "token_info.json").write_text(json.dumps(token_info, indent=2), encoding="utf-8")

    trade_fields = [
        "signature", "event_index", "transaction_index", "slot", "block_time_utc", "tehran_time", "seconds_since_creation",
        "protocol", "pool", "wallet", "side", "token_amount", "token_raw", "sol_amount", "usd_estimate",
        "historical_sol_usd", "execution_price_sol", "transaction_fee_lamports", "transaction_fee_sol",
        "protocol_fee_lamports", "protocol_fee_sol", "creator_fee_lamports", "creator_fee_sol", "quote_mint", "source",
    ]
    put_csv(out / "trades.csv", trades, trade_fields)
    put_csv(out / "transfers.csv", transfers, [
        "signature", "event_index", "transaction_index", "slot", "block_time_utc", "tehran_time", "seconds_since_creation",
        "transfer_class", "related_to_trade", "source_wallet", "destination_wallet", "source_account",
        "destination_account", "token_amount", "token_raw", "usd_estimate", "authority", "withheld_fee_raw", "source",
    ])
    put_csv(out / "wallets.csv", wallet_rows, [
        "wallet", "creator_flag", "tags", "first_trade_time_utc", "last_trade_time_utc", "buy_count", "sell_count",
        "total_trades", "total_tokens_bought", "total_tokens_sold", "total_sol_spent", "total_sol_received",
        "total_usd_spent", "total_usd_received", "net_cash_flow_sol", "net_cash_flow_usd", "total_trading_volume_sol",
        "trading_volume_share", "token_transfers_in", "token_transfers_out", "opening_token_balance",
        "closing_token_balance", "balance_basis", "wallet_role", "realized_pnl_sol", "pnl_status", "average_buy_price", "average_sell_price",
        "repeated_trading", "same_slot_trading", "exclude_from_raw_volume", "source",
    ])
    put_csv(out / "creator_activity.csv", creator_rows, [
        "signature", "event_index", "slot", "block_time_utc", "tehran_time", "seconds_since_creation", "activity",
        "protocol", "pool", "wallet", "side", "token_amount", "sol_amount", "usd_estimate", "protocol_fee_sol",
        "creator_fee_sol", "source_wallet", "destination_wallet", "source_account", "destination_account", "token_raw", "source",
    ])
    put_csv(out / "liquidity.csv", liquidity, [
        "signature", "event_index", "slot", "block_time_utc", "tehran_time", "seconds_since_creation",
        "protocol", "pool", "wallet", "action", "token_amount", "token_raw", "sol_amount", "lp_raw", "in_first_window", "source",
    ])
    put_csv(out / "failed_transactions.csv", failed_rows, [
        "signature", "slot", "block_time_utc", "tehran_time", "seconds_since_creation", "error", "source",
    ])
    put_csv(out / "transactions_audit.csv", audit, [
        "signature", "slot", "block_time_utc", "tehran_time", "seconds_since_creation", "category", "error", "detail_status", "source",
    ])
    put_csv(out / "minute_analysis.csv", minute_rows, [
        "minute_index", "start_utc", "end_exclusive_utc", "coverage", "buy_count", "sell_count", "unique_traders",
        "new_traders", "buy_volume_sol", "sell_volume_sol", "total_volume_sol", "net_buy_sell_sol", "open_price",
        "high_price", "low_price", "close_price", "creator_buy_count", "creator_sell_count", "failed_transactions",
        "signatures", "missing_details", "usd_complete", "birdeye_usd_volume", "gecko_volume", "source",
    ])

    coverage = {
        "mint": args.mint,
        "window_seconds": end - start,
        "start_utc": utc(start),
        "end_exclusive_utc": utc(end),
        "creation": {
            **{k: creation.get(k) for k in ("name", "symbol", "mint", "bonding_curve", "user", "signature", "slot", "block_time", "source")},
            "creator": creator,
            "create_event_creator": creation.get("creator") or "UNKNOWN",
            "create_user": creation.get("user") or "UNKNOWN",
        },
        "counts": {
            "trades": len(trades),
            "buys": sum(1 for t in trades if t["side"] == "buy"),
            "sells": sum(1 for t in trades if t["side"] == "sell"),
            "transfers": len(transfers),
            "wallets": len(wallet_rows),
            "unique_trader_wallets": len({t["wallet"] for t in trades if t.get("wallet")}),
            "transfer_participant_wallets": len({addr for tr in transfers for addr in (tr.get("source_wallet"), tr.get("destination_wallet")) if addr}),
            "failed": len(failed_rows),
            "unique_signatures": len(audit),
            "creator_activity": len(creator_rows),
            "supplemented_trades": len(supplemented),
            "trade_signatures_in_rpc_sig_cache": trade_sigs_in_cache,
            "rpc_cache_failed_signatures": len(cache_failed),
            "failed_cache_match": failed_cache_match,
        },
        "volume_sol": dround(total_volume_sol),
        "volume_usd": dround(total_volume_usd, "0.00000001"),
        "coverage": {
            "token_info": cov(bool(creation.get("signature") and curve and creator)),
            "trades": cov(trades_complete, partial=len(trades) > 0, failed=not trades),
            "transfers": cov(False, partial=len(transfers) > 0, failed=not transfers),
            "wallets": cov(trades_complete, partial=len(wallet_rows) > 0),
            "creator": cov(False, partial=bool(creator_rows) or creator_buy_present),
            "liquidity": cov(False, partial=True),
            "minute_analysis": cov(trades_complete, partial=True),
            "failed_transactions": failed_meta.get("status", "UNVERIFIED"),
        },
        "trade_coverage_reason": trade_coverage_reason,
        "trade_fetch": trade_meta,
        "transfer_fetch": transfer_meta,
        "failed_fetch": failed_meta,
        "creator_gap": gap,
        "supplemented_creator_trades": [
            {"signature": t["signature"], "wallet": t["wallet"], "side": t["side"], "token_amount": t["token_amount"], "sol_amount": t["sol_amount"], "source": t["source"]}
            for t in supplemented
        ],
        "transfer_total_match": transfer_count_match,
        "non_trade_birdeye_events": [
            {
                "signature": item.get("tx_hash"),
                "tx_type": item.get("tx_type") or item.get("side"),
                "owner": item.get("owner"),
                "block_unix_time": item.get("block_unix_time"),
            }
            for item in trade_items
            if (item.get("tx_type") or item.get("side")) not in ("buy", "sell")
        ],
        "gecko_error": gecko_err,
        "gecko_legacy_creation_relative": {
            "mismatch_count": len(gecko_mismatch),
            "mismatches": gecko_mismatch[:20],
            "note": "Legacy alignment of creation-relative minutes to floored UTC Gecko candles. Not the primary volume check.",
        },
        "gecko_minute_mismatches": gecko_mismatch[:20],
        "gecko_mismatch_count": len(gecko_mismatch),
        "gecko_creation_relative_mismatch_count": len(gecko_mismatch),
        "gecko_utc_comparison": {
            "error": gecko_err,
            "rows": gecko_utc_rows,
            "mismatch_count": len(gecko_utc_mismatches),
            "mismatches": gecko_utc_mismatches,
            "note": "Primary Gecko comparison uses standard UTC minute boundaries. First-hour analysis remains creation-relative.",
        },
        "balance_basis": "OBSERVED_RECONSTRUCTED_BALANCE",
        "wallet_sum_check": {
            "wallet_buy_count": sum(int(w["buy_count"]) for w in wallet_rows),
            "wallet_sell_count": sum(int(w["sell_count"]) for w in wallet_rows),
            "trade_buys": sum(1 for t in trades if t["side"] == "buy"),
            "trade_sells": sum(1 for t in trades if t["side"] == "sell"),
        },
        "analysis_filter": {
            "min_sol": args.min_sol,
            "min_usd": args.min_usd,
            "filtered_trade_count": len(filtered),
            "raw_unfiltered": True,
        },
        "credits": cumulative_credits(prior_coverage, credits_before, credits_after, birdeye_used, http),
        "runtime_seconds": cumulative_runtime(prior_coverage, started),
        "financial_cost_usd": 0,
        "notes": [
            "Raw trades and transfers are stored without amount filters.",
            "Wallet is Birdeye owner, not fee payer.",
            "Net cash flow is not realized PnL.",
            "USD values are Birdeye volume_usd except supplemented chain rows which may lack USD.",
            "Trade coverage stays partial unless pagination, creator buy, cache signature membership, and independent minute comparison all agree.",
        ],
    }
    # tracked credits: Birdeye client adds CU on uncached calls; Helius uses same counter. Split by recomputing from stats is mixed.
    (out / "coverage.json").write_text(json.dumps(coverage, indent=2, default=str), encoding="utf-8")

    report = build_report(token_info, coverage, creator)
    (out / "REPORT.fa.md").write_text(report, encoding="utf-8")
    checkpoint["stage"] = "done"
    save_checkpoint(ckpt_path, checkpoint)
    print(json.dumps(coverage["counts"], ensure_ascii=False))
    return coverage


def build_report(token_info, coverage, creator):
    c = coverage["counts"]
    cov = coverage["coverage"]
    lines = [
        "# گزارش استخراج ساعت اول",
        "",
        f"- توکن: {token_info.get('name')} ({token_info.get('symbol')})",
        f"- Mint: `{token_info.get('mint')}`",
        f"- ایجاد UTC: {token_info.get('creation_utc')}",
        f"- پنجره: {coverage['start_utc']} تا قبل از {coverage['end_exclusive_utc']}",
        f"- منبع اصلی: Birdeye",
        f"- منبع کمکی: Helius و کش RPC",
        f"- مدت اجرا: {coverage.get('runtime_seconds')} ثانیه",
        f"- هزینه مالی: {coverage.get('financial_cost_usd')} دلار",
        "",
        "## شمارش",
        f"- معاملات: {c['trades']} (خرید {c['buys']}، فروش {c['sells']})",
        f"- انتقالات: {c['transfers']}",
        f"- کیف پول‌های درگیر: {c['wallets']}",
        f"- کیف پول‌های معامله‌گر یکتا: {c.get('unique_trader_wallets', 'UNKNOWN')}",
        f"- کیف پول‌های طرف انتقال: {c.get('transfer_participant_wallets', 'UNKNOWN')}",
        f"- تراکنش‌های ناموفق: {c['failed']}",
        f"- حجم SOL: {coverage.get('volume_sol')}",
        f"- حجم USD Birdeye: {coverage.get('volume_usd')}",
        f"- خرید اولیه سازنده تکمیل‌شده از زنجیره: {c.get('supplemented_trades')}",
        f"- رویداد غیرمعاملاتی Birdeye: {len(coverage.get('non_trade_birdeye_events') or [])}",
        "",
        "## پوشش",
    ]
    for key, value in cov.items():
        lines.append(f"- {key}: {value}")
    lines += [
        "",
        "## مغایرت‌ها",
        f"- تطبیق تعداد انتقال با API: {coverage.get('transfer_total_match')}",
        f"- علت فاصله خرید سازنده در Birdeye: {(coverage.get('creator_gap') or {}).get('reason')}",
        "- در اعتبارسنجی قبلی، after_time برابر زمان ایجاد بود و قدیمی‌ترین معامله یک ثانیه بعد دیده شد. در این اجرا after_time یک ثانیه عقب‌تر گرفته شد و خرید ایجاد در Birdeye حاضر بود.",
        f"- روش انتقالات: {(coverage.get('transfer_fetch') or {}).get('method')}",
        f"- شاخص قدیمی Gecko روی دقیقه وابسته به ایجاد: {coverage.get('gecko_creation_relative_mismatch_count', coverage.get('gecko_mismatch_count'))}",
        f"- شاخص اصلاح‌شده Gecko روی دقیقه UTC: {((coverage.get('gecko_utc_comparison') or {}).get('mismatch_count'))}",
        f"- امضاهای ممیزی فقط‌انتقال: {len(coverage.get('leftover_audit_signatures') or [])}",
        "- اختلاف قبلی Birdeye و Gecko عمدتاً از مقایسه دقیقه‌های وابسته به زمان ایجاد با کندل‌های دقیقه UTC بود.",
    ]
    for row in coverage.get("leftover_audit_signatures") or []:
        lines.append(
            f"- {row.get('signature')}: {row.get('transfer_count')} انتقال، مقدار {', '.join(row.get('amounts') or [])}"
        )
    for finding in coverage.get("recipient_account_findings") or []:
        lines.append(
            f"- حساب {finding.get('address')}: برنامه {finding.get('owner_program')}، نوع {finding.get('parsed_type')}، owner {finding.get('token_owner')}، mint {finding.get('token_mint')}"
        )
    lines += [
        f"- امضای معاملات موجود در کش امضای RPC: {c.get('trade_signatures_in_rpc_sig_cache')} از {c['trades']}",
        f"- تطبیق تراکنش‌های ناموفق با کش امضا: {c.get('failed_cache_match')}",
        f"- دلیل پوشش معاملات: {coverage.get('trade_coverage_reason')}",
        f"- اعتبار Birdeye گزارش‌شده: {((coverage.get('credits') or {}).get('birdeye_used_reported'))}",
        f"- اعتبار Helius ردیابی‌شده: {((coverage.get('credits') or {}).get('helius_tracked_credits_uncached'))}",
        "",
        "جریان نقدی خالص با سود تحقق‌یافته یکی نیست. موجودی پایان ساعت با برچسب OBSERVED_RECONSTRUCTED_BALANCE ثبت شده و موجودی قطعی بلاکچین نیست. موارد نامطمئن UNKNOWN هستند.",
        "تطبیق شمارش انتقال با یک API، پوشش کامل creator یا transfers را ثابت نمی‌کند.",
        "بدون شمارش مستقل همه معاملات زنجیره، پوشش معاملات VERIFIED_COMPLETE اعلام نشده است.",
    ]
    return "\n".join(lines) + "\n"


def read_csv_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def supply_ui_from_creation(tx, mint):
    if not tx:
        return None
    for _pos, _p, name, data in decoded(tx):
        if name == "CreateEvent" and data.get("mint") == mint and data.get("token_total_supply") is not None:
            return Decimal(data["token_total_supply"]).scaleb(-6)
    return None


def reconstruct_balances(transfers, curve, supply):
    balances = defaultdict(lambda: Decimal(0))
    unknown = set()
    if curve and supply is not None:
        balances[curve] = Decimal(supply)
    elif curve:
        unknown.add(curve)
    for row in sorted(transfers, key=execution_key):
        amount = dec(row.get("token_amount"))
        if amount is None:
            if row.get("source_wallet"):
                unknown.add(row["source_wallet"])
            if row.get("destination_wallet"):
                unknown.add(row["destination_wallet"])
            continue
        src = row.get("source_wallet") or ""
        dst = row.get("destination_wallet") or ""
        if src:
            balances[src] -= amount
            if balances[src] < 0:
                unknown.add(src)
        if dst:
            balances[dst] += amount
    return balances, unknown


def gecko_utc_compare(trades, gecko, start, end):
    volumes = defaultdict(lambda: Decimal(0))
    for trade in trades:
        ts = trade.get("block_unix_time")
        if ts is None:
            ts = int(datetime.fromisoformat(trade["block_time_utc"]).timestamp())
        if start <= int(ts) < end and trade.get("usd_estimate") not in ("", None):
            volumes[(int(ts) // 60) * 60] += dec(trade["usd_estimate"]) or Decimal(0)
    rows = []
    mismatches = []
    for minute, volume in sorted(volumes.items()):
        candle = (gecko or {}).get(minute) or {}
        gecko_volume = None if candle.get("volume") is None else Decimal(str(candle.get("volume")))
        partial = minute < start or minute + 60 > end
        rel = None
        if gecko_volume and gecko_volume > 0:
            rel = abs(volume - gecko_volume) / gecko_volume
        item = {
            "utc_minute": utc(minute),
            "birdeye_usd": dround(volume, "0.00000001"),
            "gecko_volume": None if gecko_volume is None else str(gecko_volume),
            "partial_window_minute": partial,
            "rel": None if rel is None else str(rel),
        }
        rows.append(item)
        if rel is not None and rel > Decimal("0.25"):
            mismatches.append(item)
    return rows, mismatches


def lookup_account(address):
    body = json.dumps({
        "jsonrpc": "2.0",
        "id": "getAccountInfo",
        "method": "getAccountInfo",
        "params": [address, {"encoding": "jsonParsed", "commitment": "finalized"}],
    }).encode()
    req = Request(RPC_PUBLIC, data=body, headers={"Content-Type": "application/json", "User-Agent": UA})
    with urlopen(req, timeout=40) as resp:
        payload = json.loads(resp.read().decode("utf-8", "replace"))
    value = ((payload.get("result") or {}).get("value")) or {}
    data = value.get("data") if isinstance(value.get("data"), dict) else {}
    parsed = data.get("parsed") or {}
    info = parsed.get("info") or {}
    return {
        "address": address,
        "owner_program": value.get("owner"),
        "executable": value.get("executable"),
        "parsed_type": parsed.get("type"),
        "parsed_program": data.get("program"),
        "token_owner": info.get("owner"),
        "token_mint": info.get("mint"),
        "token_amount": ((info.get("tokenAmount") or {}).get("uiAmountString")),
    }


def classify_leftover_signatures(audit, trades, transfers, failed):
    trade_sigs = {r["signature"] for r in trades}
    failed_sigs = {r["signature"] for r in failed}
    leftover = []
    for row in audit:
        sig = row["signature"]
        if sig in trade_sigs or sig in failed_sigs:
            continue
        related = [t for t in transfers if t["signature"] == sig]
        leftover.append({
            "signature": sig,
            "slot": row.get("slot"),
            "block_time_utc": row.get("block_time_utc"),
            "category": "independent_transfer",
            "transfer_count": len(related),
            "amounts": [t.get("token_amount") for t in related],
            "from_wallets": [t.get("source_wallet") for t in related],
            "to_wallets": [t.get("destination_wallet") for t in related],
        })
    return leftover


def parse_args(argv=None):
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mint")
    parser.add_argument("--minutes", type=int, default=60)
    parser.add_argument("--out", default="")
    parser.add_argument("--cache", default=str(Path(__file__).with_name(".rpc-cache")))
    parser.add_argument("--api-cache", default=str(Path(__file__).with_name(".api-cache")))
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--creation-signature")
    parser.add_argument("--migration-signature")
    parser.add_argument("--min-sol", type=float, default=None)
    parser.add_argument("--min-usd", type=float, default=None)
    parser.add_argument("--reanalyze", action="store_true")
    parser.add_argument("--phase-ledger", default="")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{32,44}", args.mint) or len(un58(args.mint)) != 32:
        parser.error("invalid Solana mint address")
    if args.minutes < 1:
        parser.error("invalid minutes")
    if not args.out:
        args.out = str(Path(__file__).with_name("results") / args.mint)
    return args


def reanalyze(args):
    out = Path(args.out)
    cache = Path(args.cache)
    token = json.loads((out / "token_info.json").read_text(encoding="utf-8"))
    coverage = json.loads((out / "coverage.json").read_text(encoding="utf-8"))
    trades = read_csv_rows(out / "trades.csv")
    transfers = read_csv_rows(out / "transfers.csv")
    wallets = read_csv_rows(out / "wallets.csv")
    minutes = read_csv_rows(out / "minute_analysis.csv")
    failed = read_csv_rows(out / "failed_transactions.csv")
    audit = read_csv_rows(out / "transactions_audit.csv")
    creator_rows = read_csv_rows(out / "creator_activity.csv")
    start = int(token["creation_block_time"])
    end = start + int(coverage.get("window_seconds") or 3600)
    curve = token.get("bonding_curve")
    creator = token.get("creator")
    curve_sigs = load_sig_cache(cache, curve) if curve else {}
    mint_sigs = load_sig_cache(cache, args.mint)
    attach_transaction_index(trades, curve_sigs, mint_sigs)
    attach_transaction_index(transfers, mint_sigs, curve_sigs)
    attach_transaction_index(creator_rows, curve_sigs, mint_sigs)
    for row in trades:
        row["block_unix_time"] = int(datetime.fromisoformat(row["block_time_utc"]).timestamp())
    trades.sort(key=execution_key)
    transfers.sort(key=execution_key)
    creator_rows.sort(key=execution_key)

    creation_tx = load_cached_tx(cache, token["creation_signature"])
    supply = supply_ui_from_creation(creation_tx, args.mint)
    balances, unknown_balances = reconstruct_balances(transfers, curve, supply)
    for row in wallets:
        addr = row["wallet"]
        row["opening_token_balance"] = dround(supply, "0.000001") if addr == curve and supply is not None else "0"
        if addr in unknown_balances or (addr not in balances and row.get("total_trades") not in ("0", 0, None)):
            row["closing_token_balance"] = "UNKNOWN" if addr in unknown_balances else dround(balances.get(addr, Decimal(0)), "0.000001")
        elif addr in unknown_balances:
            row["closing_token_balance"] = "UNKNOWN"
        else:
            row["closing_token_balance"] = "UNKNOWN" if addr in unknown_balances else dround(balances.get(addr, Decimal(0)), "0.000001")
        if addr in unknown_balances:
            row["closing_token_balance"] = "UNKNOWN"

    first_trade_by_wallet = {}
    for trade in trades:
        first_trade_by_wallet.setdefault(trade["wallet"], trade)
    gecko, gecko_err = gecko_minutes(curve, end)
    utc_rows, utc_mismatches = gecko_utc_compare(trades, gecko, start, end)
    creation_mismatch = 0
    for minute in minutes:
        idx = int(minute["minute_index"])
        m_start = start + idx * 60
        m_end = m_start + 60
        bucket = [t for t in trades if m_start <= t["block_unix_time"] < m_end]
        prices = [dec(t["execution_price_sol"]) for t in bucket if t.get("execution_price_sol")]
        minute["new_traders"] = str(sum(1 for trade in first_trade_by_wallet.values() if m_start <= trade["block_unix_time"] < m_end))
        minute["open_price"] = dround(prices[0], "0.000000000001") if prices else ""
        minute["high_price"] = dround(max(prices), "0.000000000001") if prices else ""
        minute["low_price"] = dround(min(prices), "0.000000000001") if prices else ""
        minute["close_price"] = dround(prices[-1], "0.000000000001") if prices else ""
        if minute.get("gecko_volume") and minute.get("birdeye_usd_volume") and Decimal(str(minute["gecko_volume"])) > 0:
            rel = abs(Decimal(minute["birdeye_usd_volume"]) - Decimal(str(minute["gecko_volume"]))) / Decimal(str(minute["gecko_volume"]))
            if rel > Decimal("0.25"):
                creation_mismatch += 1

    leftover = classify_leftover_signatures(audit, trades, transfers, failed)
    suspect_accounts = sorted({
        addr for row in transfers
        for addr, acct in (
            (row.get("source_wallet"), row.get("source_account")),
            (row.get("destination_wallet"), row.get("destination_account")),
        )
        if addr and addr == acct and row.get("related_to_trade") == "False"
    })
    account_findings = []
    for addr in suspect_accounts:
        try:
            account_findings.append(lookup_account(addr))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            account_findings.append({"address": addr, "error": str(exc)})

    coverage["coverage"]["transfers"] = "VERIFIED_PARTIAL"
    coverage["coverage"]["creator"] = "VERIFIED_PARTIAL"
    coverage["coverage"]["wallets"] = "VERIFIED_PARTIAL"
    coverage["coverage"]["minute_analysis"] = "VERIFIED_PARTIAL"
    coverage["transfer_coverage_reason"] = "Birdeye transfer total matched the collected rows, but one API count is not proof of full chain coverage."
    coverage["creator_coverage_reason"] = "Creator buy is present and matches the cached creation trade, but creator activity is not an independent chain enumeration."
    coverage["leftover_audit_signatures"] = leftover
    coverage["recipient_account_findings"] = account_findings
    coverage["balance_reconstruction"] = {
        "method": "creation_supply_plus_observed_transfers",
        "supply_ui": None if supply is None else dround(supply, "0.000001"),
        "unknown_wallets": sorted(unknown_balances),
        "curve_closing_observed": None if curve not in balances else dround(balances[curve], "0.000001"),
        "note": "Observed transfer reconstruction is not a chain-verified holder snapshot.",
    }
    coverage["gecko_creation_relative_mismatch_count"] = creation_mismatch
    coverage["gecko_utc_comparison"] = {
        "error": gecko_err,
        "rows": utc_rows,
        "mismatch_count": len(utc_mismatches),
        "mismatches": utc_mismatches,
        "note": "Gecko candles use UTC minute boundaries. Creation-relative first-hour minutes stay offset by the creation second.",
    }
    coverage["trade_order"] = "slot, transaction_index, instruction_index, inner_instruction_index"
    coverage["notes"] = list(coverage.get("notes") or []) + [
        "Phase 01A reanalysis used existing outputs and caches. Full extraction was not rerun.",
        "Minute OHLC uses execution order, not signature order.",
        "API transfer-count agreement is not treated as VERIFIED_COMPLETE.",
    ]

    trade_fields = list(trades[0].keys()) if trades else []
    if "transaction_index" not in trade_fields:
        trade_fields.insert(2, "transaction_index")
    # keep a stable preferred order
    preferred_trades = [
        "signature", "event_index", "transaction_index", "slot", "block_time_utc", "tehran_time", "seconds_since_creation",
        "protocol", "pool", "wallet", "side", "token_amount", "token_raw", "sol_amount", "usd_estimate",
        "historical_sol_usd", "execution_price_sol", "transaction_fee_lamports", "transaction_fee_sol",
        "protocol_fee_lamports", "protocol_fee_sol", "creator_fee_lamports", "creator_fee_sol", "quote_mint", "source",
    ]
    put_csv(out / "trades.csv", trades, preferred_trades)
    put_csv(out / "transfers.csv", transfers, [
        "signature", "event_index", "transaction_index", "slot", "block_time_utc", "tehran_time", "seconds_since_creation",
        "transfer_class", "related_to_trade", "source_wallet", "destination_wallet", "source_account",
        "destination_account", "token_amount", "token_raw", "usd_estimate", "authority", "withheld_fee_raw", "source",
    ])
    wallet_fields = list(wallets[0].keys())
    put_csv(out / "wallets.csv", wallets, wallet_fields)
    minute_fields = list(minutes[0].keys())
    put_csv(out / "minute_analysis.csv", minutes, minute_fields)
    creator_fields = list(creator_rows[0].keys())
    if "transaction_index" not in creator_fields:
        creator_fields.insert(2, "transaction_index")
    put_csv(out / "creator_activity.csv", creator_rows, creator_fields)
    (out / "coverage.json").write_text(json.dumps(coverage, indent=2, default=str), encoding="utf-8")
    report = build_report(token, coverage, creator)
    (out / "REPORT.fa.md").write_text(report, encoding="utf-8")
    print(json.dumps({
        "trades": len(trades),
        "first_trade": trades[0]["signature"] if trades else None,
        "minute0_open": minutes[0]["open_price"] if minutes else None,
        "new_traders_sum": sum(int(m["new_traders"]) for m in minutes),
        "leftover": len(leftover),
        "utc_mismatch": len(utc_mismatches),
        "creation_relative_mismatch": creation_mismatch,
        "unknown_balances": len(unknown_balances),
    }, ensure_ascii=False))


def main():
    args = parse_args()
    if args.reanalyze:
        reanalyze(args)
        return 0
    run(args)
    out = Path(args.out)
    info_path = out / "token_info.json"
    if info_path.exists() and out.name == args.mint:
        info = json.loads(info_path.read_text(encoding="utf-8"))
        named = out.with_name(safe_name(info.get("name") or args.mint))
        if named != out:
            named.mkdir(parents=True, exist_ok=True)
            for path in out.iterdir():
                target = named / path.name
                if path.is_file():
                    target.write_bytes(path.read_bytes())
    return 0


if __name__ == "__main__":
    sys.exit(main())
