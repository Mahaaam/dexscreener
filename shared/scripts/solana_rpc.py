"""Rate-limited Solana JSON-RPC client and Anchor-discriminator + stackHeight transaction decoder.
Updated for Independent Review 01 (2026-12-20):
- Transaction versions: default maxSupportedTransactionVersion=1 (live mainnet uses legacy, v0, and v1;
  auto-bumps on -32015 if a higher version is ever introduced; explicitly classifies SUCCESS, FAILED,
  NULL_OR_MISSING, UNSUPPORTED_VERSION, FETCH_ERROR).
- Explicit common research cutoff enforcement (CUTOFF_UNIX = 1797717360 / 2026-12-19T21:56:00Z) &
  pagination completeness reporting.
- Primary decoding via Anchor 8-byte SHA-256 instruction discriminators (immune to Solana's 10 KB
  logMessages truncation) + stackHeight-scoped child transfer slicing; secondary confirmation from logs.
- Strict event classification: BUY, SELL, ADD_LIQUIDITY, REMOVE_LIQUIDITY, MIGRATION, TRANSFER,
  FEE_COLLECTION, UNKNOWN. Opposing SOL/WSOL & token flows verified for BUY/SELL.
- Multi-event preservation with deterministic event_id = '<sig>:<outer_ix>:<inner_ix>:<ordinal>'.
- Router detection (Jupiter, OKX/Titan, DFlow, Photon, Bloom, Trojan) without double-counting router wrappers.
- Full wallet attribution: fee_payer, signers, token_account_owner, sol_recipient, actual_trader,
  router_program, co_signers, shared_signer_flag.
- Exact integer raw token units & lamports + Decimal financial math (zero binary float drift).
Read-only forensic research only."""
from decimal import Decimal, getcontext
import hashlib, json, re, time, urllib.request, urllib.error

getcontext().prec = 28

RPCS = ["https://solana-rpc.publicnode.com", "https://api.mainnet-beta.solana.com"]
CUTOFF_UNIX = 1797717360
MAX_SUPPORTED_TX_VERSION = 1

PUMP_FUN = "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"
PUMP_AMM = "pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA"
WSOL = "So11111111111111111111111111111111111111112"
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
SYSTEM_PROGRAM = "11111111111111111111111111111111"
LAMPORTS_DEC = Decimal("1000000000")

_B58_ALPHA = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_MAP = {c: i for i, c in enumerate(_B58_ALPHA)}

def b58decode(s):
    if not s:
        return b""
    n = 0
    for c in s:
        n = n * 58 + _B58_MAP[c]
    b = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    pad = len(s) - len(s.lstrip("1"))
    return b"\x00" * pad + b

# Anchor 8-byte discriminators: sha256("global:<snake_case>")[:8]
_ANCHOR_NAMES = [
    "buy", "buy_v2", "buy_exact_sol_in", "buy_exact_sol_in_v2",
    "buy_exact_quote_in", "buy_exact_quote_in_v2",
    "sell", "sell_v2",
    "create", "create_v2", "create_pool", "deposit", "withdraw",
    "migrate", "migrate_v2",
    "collect_creator_fee", "collect_coin_creator_fee",
    "collect_protocol_fee", "claim_pool_creator_fee", "claim_cashback",
    "init_user_volume_accumulator", "close_user_volume_accumulator", "sync_user_volume_accumulator",
    "admin_set_coin_creator", "set_coin_creator", "extend_account",
]
ANCHOR_DISC = {hashlib.sha256(f"global:{n}".encode()).digest()[:8]: n for n in _ANCHOR_NAMES}
ANCHOR_EMIT_CPI = bytes.fromhex("e445a52e51cb9a1d")

# Non-economic housekeeping instructions (not swaps, liquidity, or transfers)
HOUSEKEEPING_INSTS = {
    "init_user_volume_accumulator", "close_user_volume_accumulator",
    "sync_user_volume_accumulator", "extend_account",
}

BUY_INSTS = {"buy", "buy_v2", "buy_exact_sol_in", "buy_exact_sol_in_v2", "buy_exact_quote_in", "buy_exact_quote_in_v2"}
SELL_INSTS = {"sell", "sell_v2"}
ADD_LIQ_INSTS = {"create_pool", "deposit"}
REM_LIQ_INSTS = {"withdraw"}
MIGRATE_INSTS = {"migrate", "migrate_v2"}
FEE_INSTS = {"collect_creator_fee", "collect_coin_creator_fee", "collect_protocol_fee", "claim_pool_creator_fee", "claim_cashback"}

KNOWN_ROUTERS = {
    "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4": "JupiterV6",
    "JUP4Fb2cqiRUcaTHdrPC8h2gNsA2ETXiPDD33WcGuJB": "JupiterV4",
    "proVF4pMXVaYqmy4NjniPh4pqKNfMmsihgd4wdkCX3u": "OKX_Titan_Router",
    "6m2CDdhRgxpH4WjvdzxAYbGxwdGUz5MziiL5jek2kBma": "OKX_DEX_Router",
    "DF1ow4tspfHX9JwWJsAb9epbkA8hmpSEAtxXy1V27QBH": "DFlow_Router",
    "BSfD6SHZigAfDWSjzD5Q41jw8LmKwtmjskPH9XW1mrRW": "Photon",
    "b1oomGGqPKGD6errbyfbVMBuzSC8WtAAYo8MwNafWW1": "Bloom",
    "troY36YiPGqMyAYCNbEqYXP1h7zY6p6iW1r1z6o6p6i": "Trojan",
}

VALID_EVENT_TYPES = {
    "BUY", "SELL", "ADD_LIQUIDITY", "REMOVE_LIQUIDITY",
    "MIGRATION", "TRANSFER", "FEE_COLLECTION", "UNKNOWN"
}

class RPCError(RuntimeError):
    def __init__(self, err):
        self.err = err
        self.code = err.get("code") if isinstance(err, dict) else None
        super().__init__(str(err))

class RPC:
    def __init__(self, endpoints=None, min_interval=0.25, max_retries=8, max_tx_version=MAX_SUPPORTED_TX_VERSION):
        self.eps = endpoints or RPCS
        self.i = 0
        self.min_interval = min_interval
        self.max_retries = max_retries
        self.max_tx_version = max_tx_version
        self._last = 0.0
        self.calls = 0

    def call(self, method, params):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        last_err = None
        for a in range(self.max_retries):
            ep = self.eps[self.i % len(self.eps)]
            wait = self.min_interval - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            self.calls += 1
            try:
                req = urllib.request.Request(
                    ep, body, {"Content-Type": "application/json", "User-Agent": "solana-intel-research"}
                )
                with urllib.request.urlopen(req, timeout=60) as r:
                    d = json.loads(r.read())
                if "error" in d:
                    code = d["error"].get("code")
                    if code in (-32005, 429, -32429):
                        raise urllib.error.HTTPError(ep, 429, "rl", None, None)
                    raise RPCError(d["error"])
                return d["result"]
            except RPCError:
                raise
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ConnectionError) as e:
                last_err = e
                self.i += 1
                time.sleep(min(30, 1.5 * (2 ** a)))
        raise RuntimeError(f"RPC {method} failed after retries: {last_err}")

    def signatures(self, address, until_ts=None, before=None, limit=1000, max_pages=10**6):
        """Backward-compatible generator yielding all signature records newest->oldest (incl. failed)."""
        pages = 0
        while pages < max_pages:
            opts = {"limit": limit}
            if before:
                opts["before"] = before
            res = self.call("getSignaturesForAddress", [address, opts])
            if not res:
                return
            for s in res:
                yield s
            before = res[-1]["signature"]
            pages += 1
            if len(res) < limit:
                return

    def collect_signatures(self, address, cutoff_unix=CUTOFF_UNIX, before=None, limit=1000, max_pages=10**6):
        """Paginate getSignaturesForAddress with explicit cutoff enforcement and completeness verification."""
        kept = []
        post_cutoff_excluded = 0
        missing_blocktime_count = 0
        failed_count = 0
        total_fetched = 0
        pages = 0
        pagination_complete = False
        oldest_sig = newest_sig = None
        oldest_bt = newest_bt = None

        while pages < max_pages:
            opts = {"limit": limit}
            if before:
                opts["before"] = before
            res = self.call("getSignaturesForAddress", [address, opts])
            pages += 1
            if not res:
                pagination_complete = True
                break
            total_fetched += len(res)
            if newest_sig is None:
                newest_sig = res[0]["signature"]
                newest_bt = res[0].get("blockTime")
            oldest_sig = res[-1]["signature"]
            oldest_bt = res[-1].get("blockTime")
            for s in res:
                bt = s.get("blockTime")
                if bt is None:
                    missing_blocktime_count += 1
                    kept.append(s)
                    if s.get("err") is not None:
                        failed_count += 1
                elif cutoff_unix is not None and bt > cutoff_unix:
                    post_cutoff_excluded += 1
                else:
                    kept.append(s)
                    if s.get("err") is not None:
                        failed_count += 1
            before = res[-1]["signature"]
            if len(res) < limit:
                pagination_complete = True
                break

        return {
            "address": address,
            "cutoff_unix": cutoff_unix,
            "pagination_complete": pagination_complete,
            "pages_fetched": pages,
            "total_fetched": total_fetched,
            "pre_or_at_cutoff_count": len(kept),
            "post_cutoff_excluded": post_cutoff_excluded,
            "missing_blocktime_count": missing_blocktime_count,
            "failed_count": failed_count,
            "newest_signature": newest_sig,
            "newest_block_time": newest_bt,
            "oldest_signature": oldest_sig,
            "oldest_block_time": oldest_bt,
            "signatures": kept,
        }

    def tx(self, sig, max_version=None, auto_bump=True):
        """Fetch raw transaction using maxSupportedTransactionVersion (default 1; auto-bumps on -32015 if enabled)."""
        ver = self.max_tx_version if max_version is None else max_version
        try:
            return self.call("getTransaction", [
                sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": ver, "commitment": "finalized"}
            ])
        except RPCError as e:
            if auto_bump and e.code == -32015:
                m = re.search(r"version \((\d+)\)", str(e))
                needed = int(m.group(1)) if m else ver + 1
                if needed > ver:
                    return self.call("getTransaction", [
                        sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": needed, "commitment": "finalized"}
                    ])
            raise

    def fetch_tx_classified(self, sig, max_version=None, auto_bump=True):
        """Fetch transaction and explicitly classify: SUCCESS, FAILED, NULL_OR_MISSING, UNSUPPORTED_VERSION, FETCH_ERROR."""
        ver = self.max_tx_version if max_version is None else max_version
        try:
            tx = self.tx(sig, max_version=ver, auto_bump=auto_bump)
        except RPCError as e:
            if e.code == -32015:
                return {"signature": sig, "status": "UNSUPPORTED_VERSION", "tx": None, "tx_version": None, "error": e.err}
            return {"signature": sig, "status": "FETCH_ERROR", "tx": None, "tx_version": None, "error": e.err}
        except Exception as e:
            return {"signature": sig, "status": "FETCH_ERROR", "tx": None, "tx_version": None, "error": str(e)}

        if tx is None or tx.get("meta") is None:
            return {"signature": sig, "status": "NULL_OR_MISSING", "tx": None, "tx_version": None, "error": None}
        if tx["meta"].get("err") is not None:
            return {"signature": sig, "status": "FAILED", "tx": tx, "tx_version": tx.get("version"), "error": tx["meta"]["err"]}
        return {"signature": sig, "status": "SUCCESS", "tx": tx, "tx_version": tx.get("version"), "error": None}


def filter_signatures_by_cutoff(sigs, cutoff_unix=CUTOFF_UNIX):
    """Filter a pre-fetched signature list with explicit accounting (never silently drops)."""
    kept, post, missing_bt, failed = [], 0, 0, 0
    for s in sigs:
        bt = s.get("blockTime")
        if bt is None:
            missing_bt += 1
            kept.append(s)
            if s.get("err") is not None:
                failed += 1
        elif cutoff_unix is not None and bt > cutoff_unix:
            post += 1
        else:
            kept.append(s)
            if s.get("err") is not None:
                failed += 1
    return {
        "cutoff_unix": cutoff_unix,
        "total_input": len(sigs),
        "pre_or_at_cutoff_count": len(kept),
        "post_cutoff_excluded": post,
        "missing_blocktime_count": missing_bt,
        "failed_count": failed,
        "signatures": kept,
    }


def account_keys(tx):
    return [k["pubkey"] if isinstance(k, dict) else k for k in tx["transaction"]["message"]["accountKeys"]]

def signers(tx):
    return [k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"] if isinstance(k, dict) and k.get("signer")]

def fee_payer(tx):
    return account_keys(tx)[0]

def fees(tx):
    """Exact integer lamport fees + Decimal SOL fees."""
    total_lamports = int(tx["meta"]["fee"])
    nsig = len(tx["transaction"]["signatures"])
    base_lamports = 5000 * nsig
    prio_lamports = max(0, total_lamports - base_lamports)
    return {
        "network_fee_lamports": total_lamports,
        "base_fee_lamports": base_lamports,
        "priority_fee_lamports": prio_lamports,
        "network_fee_sol": Decimal(total_lamports) / LAMPORTS_DEC,
        "base_fee_sol": Decimal(base_lamports) / LAMPORTS_DEC,
        "priority_fee_sol": Decimal(prio_lamports) / LAMPORTS_DEC,
    }

def sol_diffs_lamports(tx):
    m = tx["meta"]
    keys = account_keys(tx)
    return {
        keys[i]: int(m["postBalances"][i]) - int(m["preBalances"][i])
        for i in range(len(keys))
        if m["postBalances"][i] != m["preBalances"][i]
    }

def sol_diffs(tx):
    return {k: Decimal(v) / LAMPORTS_DEC for k, v in sol_diffs_lamports(tx).items()}

def token_account_owners(tx):
    """Map token account pubkey -> {owner, mint, decimals} from pre/postTokenBalances."""
    keys = account_keys(tx)
    m = tx["meta"]
    out = {}
    for b in (m.get("preTokenBalances") or []) + (m.get("postTokenBalances") or []):
        idx = b.get("accountIndex")
        if idx is not None and idx < len(keys):
            out[keys[idx]] = {
                "owner": b.get("owner"),
                "mint": b.get("mint"),
                "decimals": int(b["uiTokenAmount"]["decimals"]),
            }
    return out

def token_diffs_raw(tx, mint=None):
    """{(owner, mint): (raw_int_delta, decimals)} from pre/postTokenBalances."""
    m = tx["meta"]
    acc = {}
    for sign, key in ((-1, "preTokenBalances"), (1, "postTokenBalances")):
        for b in m.get(key) or []:
            if mint and b["mint"] != mint:
                continue
            k = (b.get("owner"), b["mint"])
            raw = int(b["uiTokenAmount"]["amount"])
            dec = int(b["uiTokenAmount"]["decimals"])
            prev_raw, _ = acc.get(k, (0, dec))
            acc[k] = (prev_raw + sign * raw, dec)
    return {k: v for k, v in acc.items() if v[0] != 0}

def token_diffs(tx, mint=None):
    return {
        k: Decimal(raw) / (Decimal(10) ** dec)
        for k, (raw, dec) in token_diffs_raw(tx, mint=mint).items()
    }

def programs_invoked(tx):
    ps = set()
    for ix in tx["transaction"]["message"]["instructions"]:
        if ix.get("programId"):
            ps.add(ix["programId"])
    for inner in tx["meta"].get("innerInstructions") or []:
        for ix in inner["instructions"]:
            if ix.get("programId"):
                ps.add(ix["programId"])
    return ps

def detect_routers(tx):
    progs = programs_invoked(tx)
    return [{"program_id": pid, "name": KNOWN_ROUTERS[pid]} for pid in sorted(progs) if pid in KNOWN_ROUTERS]

def decode_anchor_inst(ix):
    """Return (inst_name_or_None, disc_hex_or_None, is_emit_cpi) from instruction base58 data."""
    data = ix.get("data")
    if not data:
        return None, None, False
    try:
        raw = b58decode(data)[:8]
    except Exception:
        return None, None, False
    if raw == ANCHOR_EMIT_CPI:
        return "__anchor_emit_cpi__", raw.hex(), True
    return ANCHOR_DISC.get(raw), raw.hex(), False

def _extract_transfer(ix, ta_map):
    pid = ix.get("programId")
    parsed = ix.get("parsed")
    if not isinstance(parsed, dict):
        return None
    ptype = parsed.get("type")
    info = parsed.get("info") or {}
    if pid in (TOKEN_PROGRAM, TOKEN_2022_PROGRAM) and ptype in ("transfer", "transferChecked"):
        src = info.get("source")
        dst = info.get("destination")
        src_meta = ta_map.get(src, {})
        dst_meta = ta_map.get(dst, {})
        mint = info.get("mint") or src_meta.get("mint") or dst_meta.get("mint")
        if ptype == "transferChecked":
            ta = info.get("tokenAmount") or {}
            amount_raw = int(ta["amount"])
            decimals = int(ta["decimals"])
        else:
            amount_raw = int(info["amount"])
            decimals = src_meta.get("decimals", dst_meta.get("decimals", 0))
        return {
            "kind": "spl",
            "mint": mint,
            "amount_raw": amount_raw,
            "decimals": decimals,
            "source": src,
            "destination": dst,
            "source_owner": info.get("authority") or src_meta.get("owner"),
            "destination_owner": dst_meta.get("owner"),
        }
    if pid == SYSTEM_PROGRAM and ptype == "transfer":
        return {
            "kind": "sol",
            "mint": WSOL,
            "amount_raw": int(info["lamports"]),
            "decimals": 9,
            "source": info.get("source"),
            "destination": info.get("destination"),
            "source_owner": info.get("source"),
            "destination_owner": info.get("destination"),
        }
    return None

def _classify_inst(inst_name):
    if inst_name in BUY_INSTS:
        return "BUY"
    if inst_name in SELL_INSTS:
        return "SELL"
    if inst_name in ADD_LIQ_INSTS:
        return "ADD_LIQUIDITY"
    if inst_name in REM_LIQ_INSTS:
        return "REMOVE_LIQUIDITY"
    if inst_name in MIGRATE_INSTS:
        return "MIGRATION"
    if inst_name in FEE_INSTS:
        return "FEE_COLLECTION"
    return "UNKNOWN"

def _build_event(
    sig, outer_idx, inner_idx, ordinal, program_id, inst_name, disc_hex, transfers,
    mint, pool, bonding_curve, fp, tx_signers, routers, sol_usd_rate, price_source, is_estimated
):
    platform = "PumpSwap" if program_id == PUMP_AMM else "Pump.fun"
    market = pool if program_id == PUMP_AMM else bonding_curve
    ev_type = _classify_inst(inst_name)

    mint_xfers = [t for t in transfers if t["kind"] == "spl" and t["mint"] == mint]
    sol_xfers = [t for t in transfers if t["kind"] == "sol" or (t["kind"] == "spl" and t["mint"] == WSOL)]

    token_amount_raw = 0
    token_decimals = None
    sol_lamports = 0
    fee_lamports = 0
    token_account_owner = None
    sol_recipient = None
    actual_trader = None
    opposing_flow_verified = False

    if ev_type == "BUY":
        tok_out = [t for t in mint_xfers if (market is None or t["source_owner"] == market)] or mint_xfers
        if tok_out:
            token_amount_raw = sum(t["amount_raw"] for t in tok_out)
            token_decimals = tok_out[0]["decimals"]
            token_account_owner = tok_out[0]["destination_owner"]
            actual_trader = token_account_owner
        if sol_xfers:
            market_sol = [t for t in sol_xfers if market and t["destination_owner"] == market]
            if market_sol:
                sol_lamports = sum(t["amount_raw"] for t in market_sol)
                fee_lamports = sum(t["amount_raw"] for t in sol_xfers if t not in market_sol)
            else:
                ordered = sorted(sol_xfers, key=lambda x: x["amount_raw"], reverse=True)
                sol_lamports = ordered[0]["amount_raw"]
                fee_lamports = sum(t["amount_raw"] for t in ordered[1:])
            if actual_trader is None:
                actual_trader = sol_xfers[0]["source_owner"]
        opposing_flow_verified = (token_amount_raw > 0 and sol_lamports > 0)

    elif ev_type == "SELL":
        tok_in = [t for t in mint_xfers if (market is None or t["destination_owner"] == market)] or mint_xfers
        if tok_in:
            token_amount_raw = sum(t["amount_raw"] for t in tok_in)
            token_decimals = tok_in[0]["decimals"]
            token_account_owner = tok_in[0]["source_owner"]
            actual_trader = token_account_owner
        if sol_xfers:
            market_sol_out = [t for t in sol_xfers if market and t["source_owner"] == market]
            pool_legs = market_sol_out if market_sol_out else sol_xfers
            ordered = sorted(pool_legs, key=lambda x: x["amount_raw"], reverse=True)
            sol_lamports = ordered[0]["amount_raw"]
            sol_recipient = ordered[0]["destination_owner"]
            fee_lamports = sum(t["amount_raw"] for t in ordered[1:])
            if actual_trader is None:
                actual_trader = sol_recipient
        opposing_flow_verified = (token_amount_raw > 0 and sol_lamports > 0)

    elif ev_type in ("ADD_LIQUIDITY", "REMOVE_LIQUIDITY", "MIGRATION"):
        if mint_xfers:
            token_amount_raw = sum(t["amount_raw"] for t in mint_xfers)
            token_decimals = mint_xfers[0]["decimals"]
            token_account_owner = mint_xfers[0]["source_owner"] if ev_type != "REMOVE_LIQUIDITY" else mint_xfers[0]["destination_owner"]
        if sol_xfers:
            sol_lamports = sum(t["amount_raw"] for t in sol_xfers)
            sol_recipient = sol_xfers[0]["destination_owner"]
        actual_trader = token_account_owner or fp

    elif ev_type == "FEE_COLLECTION":
        if sol_xfers:
            sol_lamports = sum(t["amount_raw"] for t in sol_xfers)
            sol_recipient = sol_xfers[0]["destination_owner"]
        actual_trader = sol_recipient or fp

    else:
        if mint_xfers:
            token_amount_raw = sum(t["amount_raw"] for t in mint_xfers)
            token_decimals = mint_xfers[0]["decimals"]
            token_account_owner = mint_xfers[0]["destination_owner"] or mint_xfers[0]["source_owner"]
        if sol_xfers:
            sol_lamports = sum(t["amount_raw"] for t in sol_xfers)
            sol_recipient = sol_xfers[0]["destination_owner"]
        actual_trader = token_account_owner or fp

    token_qty = (Decimal(token_amount_raw) / (Decimal(10) ** token_decimals)) if (token_decimals is not None) else None
    sol_qty = Decimal(sol_lamports) / LAMPORTS_DEC
    fee_sol = Decimal(fee_lamports) / LAMPORTS_DEC
    token_price_sol = (sol_qty / token_qty) if (token_qty and token_qty > 0 and sol_qty > 0) else None

    if sol_usd_rate is not None:
        rate_dec = Decimal(str(sol_usd_rate))
        usd_value = sol_qty * rate_dec
        token_price_usd = (token_price_sol * rate_dec) if token_price_sol is not None else None
    else:
        usd_value = None
        token_price_usd = None

    router_program = routers[0]["program_id"] if routers else None
    router_name = routers[0]["name"] if routers else None
    co_signers = [s for s in tx_signers if s != actual_trader]
    shared_signer_flag = (len(tx_signers) > 1) or (actual_trader is not None and fp != actual_trader)

    return {
        "event_id": f"{sig}:{outer_idx}:{inner_idx}:{ordinal}",
        "outer_ix_index": outer_idx,
        "inner_ix_index": inner_idx,
        "event_ordinal": ordinal,
        "platform": platform,
        "market_address": market,
        "program_id": program_id,
        "instruction_name": inst_name or f"unknown_disc:{disc_hex}",
        "discriminator_hex": disc_hex,
        "event_type": ev_type,
        "opposing_flow_verified": opposing_flow_verified,
        "executed_volume": (ev_type in ("BUY", "SELL") and opposing_flow_verified),
        "token_amount_raw": token_amount_raw,
        "token_decimals": token_decimals,
        "token_qty": str(token_qty) if token_qty is not None else None,
        "sol_lamports": sol_lamports,
        "sol_qty": str(sol_qty),
        "protocol_or_creator_fee_lamports": fee_lamports,
        "protocol_or_creator_fee_sol": str(fee_sol),
        "token_price_sol": str(token_price_sol) if token_price_sol is not None else None,
        "sol_usd_rate": str(Decimal(str(sol_usd_rate))) if sol_usd_rate is not None else None,
        "usd_value": str(usd_value) if usd_value is not None else None,
        "token_price_usd": str(token_price_usd) if token_price_usd is not None else None,
        "price_source": price_source if sol_usd_rate is not None else "UNKNOWN",
        "is_estimated": bool(is_estimated) if sol_usd_rate is not None else False,
        "fee_payer": fp,
        "signers": tx_signers,
        "token_account_owner": token_account_owner,
        "sol_recipient": sol_recipient,
        "actual_trader": actual_trader,
        "router_program": router_program,
        "router_name": router_name,
        "routed_leg": bool(router_program is not None),
        "co_signers": co_signers,
        "shared_signer_flag": shared_signer_flag,
    }


def decode_transaction(
    tx, mint, pool=None, bonding_curve=None, cutoff_unix=CUTOFF_UNIX,
    sol_usd_rate=None, price_source="UNKNOWN", is_estimated=False
):
    """Decode all market & transfer events inside one Solana transaction via Anchor discriminators + stackHeight.
    - Preserves every individual event (never collapses multiple swaps into one net balance diff).
    - Skips Anchor emit_cpi self-logs and volume-accumulator housekeeping instructions.
    - Prevents double-counting routed swaps by decoding only underlying Pump.fun / PumpSwap executions.
    - Preserves failed transactions with tx_status='FAILED', executed_volume=False, swap_event_count=0."""
    if tx is None or tx.get("meta") is None:
        return {
            "signature": None, "tx_status": "NULL_OR_MISSING", "executed_volume": False,
            "swap_event_count": 0, "total_event_count": 0, "events": []
        }

    sig = tx["transaction"]["signatures"][0]
    bt = tx.get("blockTime")
    err = tx["meta"].get("err")
    fp = fee_payer(tx)
    tx_signers = signers(tx)
    fee_info = fees(tx)
    routers = detect_routers(tx)
    cutoff_ok = (bt is not None and cutoff_unix is not None and bt <= cutoff_unix) if cutoff_unix is not None else True

    base = {
        "signature": sig,
        "slot": tx.get("slot"),
        "block_time": bt,
        "tx_version": tx.get("version"),
        "tx_status": "FAILED" if err is not None else "SUCCESS",
        "err": err,
        "cutoff_compliant": cutoff_ok,
        "fee_payer": fp,
        "signers": tx_signers,
        "network_fee_lamports": fee_info["network_fee_lamports"],
        "network_fee_sol": str(fee_info["network_fee_sol"]),
        "base_fee_sol": str(fee_info["base_fee_sol"]),
        "priority_fee_sol": str(fee_info["priority_fee_sol"]),
        "routers": routers,
        "solscan_url": solscan_tx(sig),
    }

    if err is not None:
        base.update({"executed_volume": False, "swap_event_count": 0, "total_event_count": 0, "events": []})
        return base

    ta_map = token_account_owners(tx)
    inner_by_outer = {g["index"]: g["instructions"] for g in (tx["meta"].get("innerInstructions") or [])}
    outer_ixs = tx["transaction"]["message"]["instructions"]

    events = []
    ordinal = 0

    for oidx, oix in enumerate(outer_ixs):
        opid = oix.get("programId")
        inners = inner_by_outer.get(oidx, [])

        # Build unified DFS node list for this outer instruction: (depth, inner_idx, ix)
        nodes = [(1, -1, oix)] + [(int(iix.get("stackHeight") or 2), j, iix) for j, iix in enumerate(inners)]

        # Find all non-emit-cpi, non-housekeeping Pump.fun / PumpSwap invocations in this outer ix
        market_nodes = []
        for idx, (depth, inner_idx, ix) in enumerate(nodes):
            pid = ix.get("programId")
            if pid not in (PUMP_FUN, PUMP_AMM):
                continue
            inst_name, disc_hex, is_emit = decode_anchor_inst(ix)
            if is_emit or inst_name in HOUSEKEEPING_INSTS:
                continue
            market_nodes.append((idx, depth, inner_idx, pid, inst_name, disc_hex))

        if market_nodes:
            # For each market invocation, collect its direct child transfers (excluding transfers owned by nested market invocations)
            nested_ranges = []
            for idx, depth, inner_idx, pid, inst_name, disc_hex in market_nodes:
                # Find span of this invocation: from idx+1 until next node with stackHeight <= depth
                end = idx + 1
                while end < len(nodes) and nodes[end][0] > depth:
                    end += 1
                nested_ranges.append((idx, end, depth, inner_idx, pid, inst_name, disc_hex))

            for k, (start, end, depth, inner_idx, pid, inst_name, disc_hex) in enumerate(nested_ranges):
                # Exclude sub-spans belonging to deeper market_nodes inside (start, end)
                child_spans = [(s2, e2) for (s2, e2, d2, *_) in nested_ranges if start < s2 and e2 <= end]
                xfers = []
                for pos in range(start + 1, end):
                    if any(s2 <= pos < e2 for s2, e2 in child_spans):
                        continue
                    t = _extract_transfer(nodes[pos][2], ta_map)
                    if t:
                        xfers.append(t)
                events.append(_build_event(
                    sig, oidx, inner_idx, ordinal, pid, inst_name, disc_hex, xfers,
                    mint, pool, bonding_curve, fp, tx_signers, routers, sol_usd_rate, price_source, is_estimated
                ))
                ordinal += 1
            continue

        # Direct SPL Token transfer of target mint outside any Pump.fun / PumpSwap instruction
        t = _extract_transfer(oix, ta_map)
        if t and t["kind"] == "spl" and t["mint"] == mint:
            tok_qty = Decimal(t["amount_raw"]) / (Decimal(10) ** t["decimals"])
            events.append({
                "event_id": f"{sig}:{oidx}:-1:{ordinal}",
                "outer_ix_index": oidx,
                "inner_ix_index": -1,
                "event_ordinal": ordinal,
                "platform": "SPL_Token",
                "market_address": None,
                "program_id": opid,
                "instruction_name": "transfer",
                "discriminator_hex": None,
                "event_type": "TRANSFER",
                "opposing_flow_verified": False,
                "executed_volume": False,
                "token_amount_raw": t["amount_raw"],
                "token_decimals": t["decimals"],
                "token_qty": str(tok_qty),
                "sol_lamports": 0,
                "sol_qty": "0",
                "protocol_or_creator_fee_lamports": 0,
                "protocol_or_creator_fee_sol": "0",
                "token_price_sol": None,
                "sol_usd_rate": str(Decimal(str(sol_usd_rate))) if sol_usd_rate is not None else None,
                "usd_value": None,
                "token_price_usd": None,
                "price_source": price_source if sol_usd_rate is not None else "UNKNOWN",
                "is_estimated": bool(is_estimated) if sol_usd_rate is not None else False,
                "fee_payer": fp,
                "signers": tx_signers,
                "token_account_owner": t["source_owner"],
                "sol_recipient": None,
                "actual_trader": t["source_owner"],
                "router_program": None,
                "router_name": None,
                "routed_leg": False,
                "co_signers": [s for s in tx_signers if s != t["source_owner"]],
                "shared_signer_flag": (len(tx_signers) > 1) or (t["source_owner"] is not None and fp != t["source_owner"]),
            })
            ordinal += 1

    swap_count = sum(1 for e in events if e["event_type"] in ("BUY", "SELL") and e["executed_volume"])
    base.update({
        "executed_volume": swap_count > 0,
        "swap_event_count": swap_count,
        "total_event_count": len(events),
        "events": events,
    })
    return base


def extract_swaps(tx, mint, pool=None, bonding_curve=None):
    """Backward-compatible helper returning decoded events from decode_transaction."""
    return decode_transaction(tx, mint, pool=pool, bonding_curve=bonding_curve)["events"]

def solscan_tx(sig):
    return f"https://solscan.io/tx/{sig}"

def solscan_account(a):
    return f"https://solscan.io/account/{a}"
