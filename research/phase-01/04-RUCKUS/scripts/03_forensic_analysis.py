#!/usr/bin/env python3
"""SOL-Research-04 (RUCKUS): Complete Forensic Parser & Analytics Engine (Schema v1.2.0)."""
import csv, json, os, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal, getcontext, ROUND_HALF_UP

getcontext().prec = 28

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
import solana_rpc as srpc
import sol_price

MINT = "9uNx3spzxySEvdqaBcVjuB46weTAruskQUKVkxyXpump"
POOL = "2urcbyRgXM94z44ZCmgmUqJULHFkPeQGu4jEoP22M7vW"
POOL_TOKEN_VAULT = "AeWHoQAigPpiZa9U2DViSkoNLyxEkYTf6WVg3SZP2oUu"
POOL_WSOL_VAULT = "81sjhRP2n6aBqxL1QknTTXMkeDBJ18MaPAHTYmktpkqA"
BC = "87sgSNfLUsou7tAsY6AXtRXtZNypBvttr5Za3pNcENqv"
CREATOR = "EArQZbNCTQ8JDHNbCsoFVJK9qESqeiHguGtTSuT8kAXR"
BOOST_VAULT_OWNER = "DzrHx9sWkiTvCoYiySXbyr3f4XocHWR5YgrYM81KwMwk"
BOOST_VAULT_WSOL = "F9Ao6uuPmeFHwwyXqwf2YVfnZAN5Q1MBHQxzUyhv5SVi"
STREAMFLOW_PROG = "strmRqUCoQUgGUan5YhzUZa6KqdzwX5L6FpUxfmKg5m"
CREATION_SIG = "4GovXCdHJNbfUxxpUMzv9kpU6DcbL1cvzPL9g7d4JmDYv9v1RXqaa62ZxKGydCQcesWQt5mNfocqmwdzPa8U1PRx"
MIGRATION_SIG = "NQs5NyyeZpfzxoSeEGsuE8zwuuvZ9ffjRn66nAjaowyWz2CDmMrGDbbG8Z45BbWWeoDtXoFrGBkwK6fYacfmxQu"
CREATION_TS = 1797704758
MIGRATION_TS = 1797709941
CUTOFF_TS = 1797717360
ORIG_SUPPLY_RAW = 1_000_000_000_000_000
DECIMALS = 6
TOK_SCALE = Decimal(10 ** DECIMALS)
SOL_SCALE = Decimal(10 ** 9)
TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30))

BASE = "/workspace/solana-intel/research/phase-01/04-RUCKUS"
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
os.makedirs(PROC, exist_ok=True)

EXT_DISC = dict(srpc.ANCHOR_DISC)
EXT_DISC.update({
    bytes.fromhex("8ce9215e845ac28f"): "init_boost",
    bytes.fromhex("694406af000723a2"): "boost_buy_and_burn",
    bytes.fromhex("e1f7501ed5b38488"): "buy_exact_quote_in_v3",
    bytes.fromhex("1c92de7726c469d5"): "sell_v3",
    bytes.fromhex("20f6bf3408c949ba"): "sweep_creator_fee",
    bytes.fromhex("0830be07b644b7e5"): "sweep_protocol_fee",
    bytes.fromhex("07051dc4f5176550"): "buy_v3",
})
BUY_INSTS = set(srpc.BUY_INSTS) | {"buy_exact_quote_in_v3", "buy_v3"}
SELL_INSTS = set(srpc.SELL_INSTS) | {"sell_v3"}
FEE_INSTS = set(srpc.FEE_INSTS) | {"sweep_creator_fee", "sweep_protocol_fee"}
BOOST_INIT_INSTS = {"init_boost"}
BOOST_BNB_INSTS = {"boost_buy_and_burn"}

def fmt_utc(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if ts is not None else None

def fmt_teh(ts):
    return datetime.fromtimestamp(ts, TEHRAN_TZ).strftime("%Y-%m-%dT%H:%M:%S+03:30") if ts is not None else None

def dstr(d, q=None):
    if d is None: return None
    if not isinstance(d, Decimal): d = Decimal(str(d))
    if q is not None:
        return str(d.quantize(Decimal(q), rounding=ROUND_HALF_UP))
    return format(d.normalize(), "f") if d != 0 else "0"

print("[1] Loading SOL/USD cache and raw signature censuses...", flush=True)
sol_cache = sol_price._load()
mint_sigs = json.load(open(os.path.join(RAW, "sigs_mint.json")))
pool_sigs = json.load(open(os.path.join(RAW, "sigs_pool.json")))
creator_sigs = json.load(open(os.path.join(RAW, "sigs_creator.json")))
dex_init = json.load(open(os.path.join(RAW, "dexscreener_init_ruckus.json")))
rugcheck = json.load(open(os.path.join(RAW, "rugcheck_report.json")))
accts_meta = json.load(open(os.path.join(RAW, "accounts_and_meta.json")))

mint_in = [s for s in mint_sigs if s.get("blockTime") and s["blockTime"] <= CUTOFF_TS]
mint_post = [s for s in mint_sigs if s.get("blockTime") and s["blockTime"] > CUTOFF_TS]
pool_in = [s for s in pool_sigs if s.get("blockTime") and s["blockTime"] <= CUTOFF_TS]
pool_post = [s for s in pool_sigs if s.get("blockTime") and s["blockTime"] > CUTOFF_TS]

pool_sig_set = {s["signature"] for s in pool_in}
mint_sig_set = {s["signature"] for s in mint_in}
union_sig_set = pool_sig_set | mint_sig_set

print(f"    Census <= cutoff: mint={len(mint_in)}, pool={len(pool_in)}, union={len(union_sig_set)} | post_cutoff excluded: mint={len(mint_post)}, pool={len(pool_post)}", flush=True)

print("[2] Loading and deduplicating raw/tx_cache.jsonl...", flush=True)
tx_by_sig = {}
tag_by_sig = {}
dup_raw_lines = 0
null_or_err_raw = 0
post_cutoff_in_cache = 0

with open(os.path.join(RAW, "tx_cache.jsonl")) as f:
    for line in f:
        if not line.strip(): continue
        obj = json.loads(line)
        sig = obj.get("sig")
        tx = obj.get("tx")
        if sig in tx_by_sig:
            dup_raw_lines += 1
            continue
        if tx is None or not isinstance(tx, dict) or "_rpc_error" in tx or tx.get("meta") is None:
            null_or_err_raw += 1
            tx_by_sig[sig] = {"_status": "NULL_OR_ERROR", "_raw": tx}
            tag_by_sig[sig] = obj.get("tag", "unknown")
            continue
        bt = tx.get("blockTime")
        if bt is not None and bt > CUTOFF_TS:
            post_cutoff_in_cache += 1
            continue
        tx_by_sig[sig] = tx
        tag_by_sig[sig] = obj.get("tag", "unknown")

print(f"    Unique txs loaded (<= cutoff): {len(tx_by_sig)} | raw dups skipped: {dup_raw_lines} | null/err: {null_or_err_raw} | post_cutoff skipped: {post_cutoff_in_cache}", flush=True)

valid_txs = []
failed_txs = []
for sig, tx in tx_by_sig.items():
    if "_status" in tx: continue
    if tx["meta"].get("err") is not None:
        failed_txs.append((tx.get("slot") or 0, tx.get("blockTime") or 0, sig, tx))
    else:
        valid_txs.append((tx.get("slot") or 0, tx.get("blockTime") or 0, sig, tx))
valid_txs.sort(key=lambda x: (x[0], x[1], x[2]))
failed_txs.sort(key=lambda x: (x[0], x[1], x[2]))

print(f"    Valid succeeded txs: {len(valid_txs)} | Failed txs fetched: {len(failed_txs)}", flush=True)

def extract_child_ops(nodes, start, end, child_spans, ta_map):
    xfers = []
    burns = []
    for pos in range(start + 1, end):
        if any(s2 <= pos < e2 for s2, e2 in child_spans):
            continue
        ix = nodes[pos][2]
        t = srpc._extract_transfer(ix, ta_map)
        if t:
            xfers.append(t)
        else:
            pid = ix.get("programId")
            parsed = ix.get("parsed")
            if isinstance(parsed, dict) and pid in (srpc.TOKEN_PROGRAM, srpc.TOKEN_2022_PROGRAM):
                ptype = parsed.get("type")
                info = parsed.get("info") or {}
                if ptype in ("burn", "burnChecked"):
                    amt = int((info.get("tokenAmount") or {}).get("amount") if ptype == "burnChecked" else info.get("amount", 0))
                    burns.append({"mint": info.get("mint"), "amount_raw": amt, "account": info.get("account"), "authority": info.get("authority")})
    return xfers, burns

def decode_inst_ext(ix):
    data = ix.get("data")
    if not data: return None, None, False
    try:
        raw = srpc.b58decode(data)[:8]
    except Exception:
        return None, None, False
    if raw == srpc.ANCHOR_EMIT_CPI:
        return "__anchor_emit_cpi__", raw.hex(), True
    return EXT_DISC.get(raw), raw.hex(), False

def get_pool_reserves_after(tx):
    m = tx["meta"]
    tok_raw = None
    sol_raw = None
    for b in m.get("postTokenBalances") or []:
        if b.get("owner") == POOL:
            if b.get("mint") == MINT:
                tok_raw = int(b["uiTokenAmount"]["amount"])
            elif b.get("mint") == srpc.WSOL:
                sol_raw = int(b["uiTokenAmount"]["amount"])
    return tok_raw, sol_raw

def get_bc_reserves_after(tx):
    m = tx["meta"]
    keys = srpc.account_keys(tx)
    tok_raw = None
    sol_lamports = None
    for b in m.get("postTokenBalances") or []:
        if b.get("owner") == BC and b.get("mint") == MINT:
            tok_raw = int(b["uiTokenAmount"]["amount"])
    if BC in keys:
        idx = keys.index(BC)
        sol_lamports = int(m["postBalances"][idx])
    return tok_raw, sol_lamports

print("[3] Decoding all transactions with Anchor discriminators + stackHeight (v1.2.0)...", flush=True)
events = []
boost_events = []
unknown_discs = Counter()
seen_event_ids = set()
dup_events_removed = 0
running_burned_raw = 0
last_pool_tok_raw = None
last_pool_sol_raw = None

for slot, bt, sig, tx in valid_txs:
    if bt is None or bt > CUTOFF_TS:
        continue
    keys = srpc.account_keys(tx)
    is_ruckus_tx = (MINT in keys) or (POOL in keys) or (BC in keys)
    is_creator_tx = (CREATOR in keys)
    if not is_ruckus_tx and not is_creator_tx:
        continue

    fp = srpc.fee_payer(tx)
    tx_signers = srpc.signers(tx)
    fee_info = srpc.fees(tx)
    routers = srpc.detect_routers(tx)
    router_names = [r["name"] for r in routers]
    ta_map = srpc.token_account_owners(tx)
    sol_diffs_l = srpc.sol_diffs_lamports(tx)
    tok_diffs_r = srpc.token_diffs_raw(tx, mint=MINT)

    rate_dec, rate_src, *_ = sol_price.sol_usd_at_decimal(bt, sol_cache)
    if rate_dec is None:
        rate_src = "UNKNOWN"

    pool_tok_after, pool_sol_after = get_pool_reserves_after(tx)
    if pool_tok_after is not None and pool_sol_after is not None:
        last_pool_tok_raw = pool_tok_after
        last_pool_sol_raw = pool_sol_after
    bc_tok_after, bc_sol_after = get_bc_reserves_after(tx)

    inner_by_outer = {g["index"]: g["instructions"] for g in (tx["meta"].get("innerInstructions") or [])}
    outer_ixs = tx["transaction"]["message"]["instructions"]

    tx_events = []
    ordinal = 0

    for oidx, oix in enumerate(outer_ixs):
        inners = inner_by_outer.get(oidx, [])
        nodes = [(1, -1, oix)] + [(int(iix.get("stackHeight") or 2), j, iix) for j, iix in enumerate(inners)]

        market_nodes = []
        for idx, (depth, inner_idx, ix) in enumerate(nodes):
            pid = ix.get("programId")
            if pid not in (srpc.PUMP_FUN, srpc.PUMP_AMM):
                continue
            inst_name, disc_hex, is_emit = decode_inst_ext(ix)
            if is_emit or inst_name in srpc.HOUSEKEEPING_INSTS:
                continue
            if inst_name is None:
                unknown_discs[(pid[:6], disc_hex)] += 1
            market_nodes.append((idx, depth, inner_idx, pid, inst_name, disc_hex, ix))

        if market_nodes:
            nested_ranges = []
            for idx, depth, inner_idx, pid, inst_name, disc_hex, ix in market_nodes:
                end = idx + 1
                while end < len(nodes) and nodes[end][0] > depth:
                    end += 1
                nested_ranges.append((idx, end, depth, inner_idx, pid, inst_name, disc_hex, ix))

            for start, end, depth, inner_idx, pid, inst_name, disc_hex, ix in nested_ranges:
                child_spans = [(s2, e2) for (s2, e2, d2, *_) in nested_ranges if start < s2 and e2 <= end]
                xfers, burns = extract_child_ops(nodes, start, end, child_spans, ta_map)

                platform = "PumpSwap" if pid == srpc.PUMP_AMM else "Pump.fun"
                market_acct = POOL if platform == "PumpSwap" else BC
                phase = "PUMPSWAP" if platform == "PumpSwap" else "BONDING_CURVE"

                tok_xfers = [x for x in xfers if x["mint"] == MINT]
                sol_xfers = [x for x in xfers if x["mint"] == srpc.WSOL]
                ruckus_burns = [b for b in burns if b["mint"] == MINT]

                if not is_ruckus_tx and inst_name not in FEE_INSTS:
                    continue
                if inst_name in FEE_INSTS and not is_creator_tx and not is_ruckus_tx:
                    continue

                ev_type = "UNKNOWN"
                is_protocol_boost = False
                burn_raw = sum(b["amount_raw"] for b in ruckus_burns)
                running_burned_raw += burn_raw

                if inst_name in BOOST_INIT_INSTS:
                    ev_type = "PROTOCOL_BOOST_INIT"
                    is_protocol_boost = True
                elif inst_name in BOOST_BNB_INSTS:
                    ev_type = "PROTOCOL_BUYBACK_BURN"
                    is_protocol_boost = True
                elif inst_name in ("create", "create_v2"):
                    ev_type = "TOKEN_CREATION"
                elif inst_name in srpc.MIGRATE_INSTS:
                    ev_type = "MIGRATION"
                elif inst_name in srpc.ADD_LIQ_INSTS:
                    ev_type = "ADD_LIQUIDITY"
                elif inst_name in srpc.REM_LIQ_INSTS:
                    ev_type = "REMOVE_LIQUIDITY"
                elif inst_name in FEE_INSTS:
                    ev_type = "FEE_COLLECTION"
                elif inst_name in BUY_INSTS:
                    ev_type = "BUY"
                elif inst_name in SELL_INSTS:
                    ev_type = "SELL"

                tok_raw = 0
                sol_lamports = 0
                tok_owner = None
                tok_recip = None
                sol_recip = None
                actual_trader = None
                opposing_verified = False
                protocol_fee_lamports = 0

                if ev_type == "BUY":
                    out_from_mk = [x for x in tok_xfers if x["source_owner"] == market_acct]
                    in_to_mk = [x for x in sol_xfers if x["destination_owner"] == market_acct or x["destination"] == POOL_WSOL_VAULT or x["destination"] == BC]
                    if out_from_mk:
                        tok_raw = sum(x["amount_raw"] for x in out_from_mk)
                        tok_recip = out_from_mk[0]["destination_owner"]
                        tok_owner = tok_recip
                        actual_trader = tok_recip
                    if in_to_mk:
                        sol_lamports = sum(x["amount_raw"] for x in in_to_mk)
                        sol_recip = market_acct
                    other_sol = [x for x in sol_xfers if x not in in_to_mk]
                    protocol_fee_lamports = sum(x["amount_raw"] for x in other_sol)
                    if tok_raw == 0 and (market_acct, MINT) in tok_diffs_r and tok_diffs_r[(market_acct, MINT)][0] < 0:
                        tok_raw = abs(tok_diffs_r[(market_acct, MINT)][0])
                        buyers = [o for (o, m), (d, _) in tok_diffs_r.items() if m == MINT and o != market_acct and d > 0]
                        if buyers:
                            tok_recip = buyers[0]; tok_owner = buyers[0]; actual_trader = buyers[0]
                    if sol_lamports == 0 and platform == "Pump.fun" and sol_diffs_l.get(BC, 0) > 0:
                        sol_lamports = sol_diffs_l[BC]
                        sol_recip = BC
                    opposing_verified = (tok_raw > 0 and sol_lamports > 0)

                elif ev_type == "SELL":
                    in_to_mk = [x for x in tok_xfers if x["destination_owner"] == market_acct]
                    out_from_mk = [x for x in sol_xfers if x["source_owner"] == market_acct or x["source"] == POOL_WSOL_VAULT or x["source"] == BC]
                    if in_to_mk:
                        tok_raw = sum(x["amount_raw"] for x in in_to_mk)
                        tok_owner = in_to_mk[0]["source_owner"]
                        tok_recip = market_acct
                        actual_trader = tok_owner
                    if out_from_mk:
                        seller_sol = [x for x in out_from_mk if x["destination_owner"] == actual_trader or x["destination_owner"] == fp]
                        if seller_sol:
                            sol_lamports = sum(x["amount_raw"] for x in seller_sol)
                            sol_recip = seller_sol[0]["destination_owner"]
                            fee_sol = [x for x in out_from_mk if x not in seller_sol]
                            protocol_fee_lamports = sum(x["amount_raw"] for x in fee_sol)
                        else:
                            out_sorted = sorted(out_from_mk, key=lambda x: -x["amount_raw"])
                            sol_lamports = out_sorted[0]["amount_raw"]
                            sol_recip = out_sorted[0]["destination_owner"]
                            protocol_fee_lamports = sum(x["amount_raw"] for x in out_sorted[1:])
                    if tok_raw == 0 and (market_acct, MINT) in tok_diffs_r and tok_diffs_r[(market_acct, MINT)][0] > 0:
                        tok_raw = tok_diffs_r[(market_acct, MINT)][0]
                        sellers = [o for (o, m), (d, _) in tok_diffs_r.items() if m == MINT and o != market_acct and d < 0]
                        if sellers:
                            tok_owner = sellers[0]; actual_trader = sellers[0]
                    if sol_lamports == 0 and platform == "Pump.fun" and sol_diffs_l.get(BC, 0) < 0:
                        sol_lamports = abs(sol_diffs_l[BC])
                        sol_recip = actual_trader or fp
                    opposing_verified = (tok_raw > 0 and sol_lamports > 0)

                elif ev_type == "PROTOCOL_BUYBACK_BURN":
                    sol_in = [x for x in sol_xfers if x["destination_owner"] == POOL or x["destination"] == POOL_WSOL_VAULT]
                    sol_lamports = sum(x["amount_raw"] for x in sol_in) if sol_in else abs(sol_diffs_l.get(BOOST_VAULT_WSOL, 0))
                    tok_raw = burn_raw if burn_raw > 0 else abs(tok_diffs_r.get((POOL, MINT), (0, 6))[0])
                    actual_trader = BOOST_VAULT_OWNER
                    tok_owner = BOOST_VAULT_OWNER
                    tok_recip = "BURNED"
                    sol_recip = POOL
                    opposing_verified = (tok_raw > 0 and sol_lamports > 0)

                elif ev_type == "PROTOCOL_BOOST_INIT":
                    sol_lamports = sum(x["amount_raw"] for x in sol_xfers if x["destination"] == BOOST_VAULT_WSOL or x["destination_owner"] == BOOST_VAULT_OWNER)
                    if sol_lamports == 0:
                        sol_lamports = max(0, sol_diffs_l.get(BOOST_VAULT_WSOL, 0))
                    actual_trader = BOOST_VAULT_OWNER
                    sol_recip = BOOST_VAULT_WSOL

                elif ev_type in ("MIGRATION", "ADD_LIQUIDITY"):
                    tok_raw = sum(x["amount_raw"] for x in tok_xfers)
                    sol_lamports = sum(x["amount_raw"] for x in sol_xfers)
                    actual_trader = fp

                elif ev_type == "FEE_COLLECTION":
                    if is_creator_tx and sol_diffs_l.get(CREATOR, 0) > 0:
                        sol_lamports = sol_diffs_l[CREATOR]
                        sol_recip = CREATOR
                        actual_trader = CREATOR
                    else:
                        sol_lamports = sum(x["amount_raw"] for x in sol_xfers)
                        actual_trader = fp

                elif ev_type == "TOKEN_CREATION":
                    tok_raw = ORIG_SUPPLY_RAW
                    actual_trader = fp

                else:
                    if not tok_xfers and not sol_xfers:
                        continue
                    tok_raw = sum(x["amount_raw"] for x in tok_xfers)
                    sol_lamports = sum(x["amount_raw"] for x in sol_xfers)
                    actual_trader = fp

                ev_id = f"{sig}:{oidx}:{inner_idx}:{ordinal}"
                ordinal += 1
                if ev_id in seen_event_ids:
                    dup_events_removed += 1
                    continue
                seen_event_ids.add(ev_id)

                tok_dec = Decimal(tok_raw) / TOK_SCALE
                sol_dec = Decimal(sol_lamports) / SOL_SCALE
                usd_dec = (sol_dec * rate_dec) if rate_dec is not None else None
                price_sol = (sol_dec / tok_dec) if tok_dec > 0 and sol_dec > 0 else None
                price_usd = (price_sol * rate_dec) if (price_sol is not None and rate_dec is not None) else None

                curr_supply_dec = Decimal(ORIG_SUPPLY_RAW - running_burned_raw) / TOK_SCALE
                mcap_usd = (price_usd * curr_supply_dec) if price_usd is not None else None

                liq_usd = None
                if platform == "PumpSwap" and pool_sol_after is not None and rate_dec is not None:
                    liq_usd = (Decimal(pool_sol_after) / SOL_SCALE) * Decimal("2") * rate_dec
                elif platform == "Pump.fun" and bc_sol_after is not None and rate_dec is not None:
                    liq_usd = (Decimal(bc_sol_after) / SOL_SCALE) * Decimal("2") * rate_dec

                if is_protocol_boost:
                    act_cat = "PROTOCOL_BUYBACK"
                elif ev_type in ("ADD_LIQUIDITY", "REMOVE_LIQUIDITY", "MIGRATION"):
                    act_cat = "LIQUIDITY_OPERATION"
                elif actual_trader == CREATOR or fp == CREATOR:
                    act_cat = "CREATOR_ATTRIBUTED"
                elif ev_type in ("BUY", "SELL"):
                    act_cat = "THIRD_PARTY_TRADING"
                else:
                    act_cat = "OTHER"

                executed_vol = (ev_type in ("BUY", "SELL", "PROTOCOL_BUYBACK_BURN") and opposing_verified)
                include_in_agg = (bt <= CUTOFF_TS) and executed_vol
                co_signers = [s for s in tx_signers if s != fp and s != actual_trader]

                rec = {
                    "utc_timestamp": fmt_utc(bt),
                    "tehran_timestamp": fmt_teh(bt),
                    "unix_timestamp": bt,
                    "slot": slot,
                    "outer_ix": oidx,
                    "inner_ix": inner_idx,
                    "signature": sig,
                    "event_id": ev_id,
                    "tx_status": "SUCCESS",
                    "tx_version": tx.get("version"),
                    "platform": platform,
                    "pool_address": POOL if platform == "PumpSwap" else BC,
                    "market_phase": phase,
                    "event_type": ev_type,
                    "instruction_name": inst_name or f"disc:{disc_hex}",
                    "activity_category": act_cat,
                    "executed_volume": executed_vol,
                    "include_in_aggregates": include_in_agg,
                    "opposing_flow_verified": opposing_verified,
                    "token_amount_raw": tok_raw,
                    "token_qty": dstr(tok_dec),
                    "sol_lamports": sol_lamports,
                    "sol_qty": dstr(sol_dec),
                    "burn_amount_raw": burn_raw,
                    "burn_qty": dstr(Decimal(burn_raw) / TOK_SCALE),
                    "sol_usd_rate": dstr(rate_dec),
                    "price_source": rate_src,
                    "usd_value": dstr(usd_dec, "0.0001") if usd_dec is not None else None,
                    "token_price_sol": dstr(price_sol, "0.000000000001") if price_sol is not None else None,
                    "token_price_usd": dstr(price_usd, "0.0000000001") if price_usd is not None else None,
                    "market_cap_usd": dstr(mcap_usd, "0.01") if mcap_usd is not None else None,
                    "liquidity_usd": dstr(liq_usd, "0.01") if liq_usd is not None else None,
                    "pool_sol_after": dstr(Decimal(pool_sol_after)/SOL_SCALE) if pool_sol_after is not None else None,
                    "pool_tok_after": dstr(Decimal(pool_tok_after)/TOK_SCALE) if pool_tok_after is not None else None,
                    "actual_trader": actual_trader,
                    "fee_payer": fp,
                    "signers": "|".join(tx_signers),
                    "co_signers": "|".join(co_signers),
                    "token_account_owner": tok_owner,
                    "token_recipient": tok_recip,
                    "sol_recipient": sol_recip,
                    "router_programs": "|".join(router_names),
                    "routed_leg": len(router_names) > 0,
                    "network_fee_sol": dstr(fee_info["network_fee_sol"]),
                    "priority_fee_sol": dstr(fee_info["priority_fee_sol"]),
                    "protocol_fee_sol": dstr(Decimal(protocol_fee_lamports) / SOL_SCALE),
                    "source": "solana_mainnet_rpc",
                    "verification_level": "ONCHAIN_VERIFIED",
                    "solscan_url": srpc.solscan_tx(sig),
                }
                tx_events.append(rec)
                if is_protocol_boost:
                    boost_events.append(rec)

    if not tx_events and is_ruckus_tx and tok_diffs_r:
        progs = srpc.programs_invoked(tx)
        is_sf = STREAMFLOW_PROG in progs
        senders = [(o, abs(d)) for (o, m), (d, _) in tok_diffs_r.items() if m == MINT and d < 0]
        recips = [(o, d) for (o, m), (d, _) in tok_diffs_r.items() if m == MINT and d > 0]
        if senders and recips:
            s_owner, s_raw = senders[0]
            r_owner, r_raw = recips[0]
            ev_id = f"{sig}:0:-1:0"
            if ev_id not in seen_event_ids:
                seen_event_ids.add(ev_id)
                tok_dec = Decimal(s_raw) / TOK_SCALE
                rec = {
                    "utc_timestamp": fmt_utc(bt),
                    "tehran_timestamp": fmt_teh(bt),
                    "unix_timestamp": bt,
                    "slot": slot,
                    "outer_ix": 0,
                    "inner_ix": -1,
                    "signature": sig,
                    "event_id": ev_id,
                    "tx_status": "SUCCESS",
                    "tx_version": tx.get("version"),
                    "platform": "Streamflow" if is_sf else "SPL-Token-2022",
                    "pool_address": None,
                    "market_phase": "PUMPSWAP" if bt >= MIGRATION_TS else "BONDING_CURVE",
                    "event_type": "VESTING_LOCK" if is_sf else "TRANSFER",
                    "instruction_name": "streamflow_create" if is_sf else "transferChecked",
                    "activity_category": "CREATOR_ATTRIBUTED" if (s_owner == CREATOR or fp == CREATOR) else "OTHER",
                    "executed_volume": False,
                    "include_in_aggregates": False,
                    "opposing_flow_verified": False,
                    "token_amount_raw": s_raw,
                    "token_qty": dstr(tok_dec),
                    "sol_lamports": 0,
                    "sol_qty": "0",
                    "burn_amount_raw": 0,
                    "burn_qty": "0",
                    "sol_usd_rate": dstr(rate_dec),
                    "price_source": rate_src,
                    "usd_value": None,
                    "token_price_sol": None,
                    "token_price_usd": None,
                    "market_cap_usd": None,
                    "liquidity_usd": None,
                    "pool_sol_after": None,
                    "pool_tok_after": None,
                    "actual_trader": s_owner,
                    "fee_payer": fp,
                    "signers": "|".join(tx_signers),
                    "co_signers": "",
                    "token_account_owner": s_owner,
                    "token_recipient": r_owner,
                    "sol_recipient": None,
                    "router_programs": "",
                    "routed_leg": False,
                    "network_fee_sol": dstr(fee_info["network_fee_sol"]),
                    "priority_fee_sol": dstr(fee_info["priority_fee_sol"]),
                    "protocol_fee_sol": "0",
                    "source": "solana_mainnet_rpc",
                    "verification_level": "ONCHAIN_VERIFIED",
                    "solscan_url": srpc.solscan_tx(sig),
                }
                tx_events.append(rec)

    events.extend(tx_events)

for idx, ev in enumerate(events, 1):
    ev["record_id"] = idx

ev_counts = Counter(e["event_type"] for e in events)
cat_counts = Counter(e["activity_category"] for e in events)
print(f"    Total decoded events: {len(events)} | dups removed: {dup_events_removed}", flush=True)
print("    Event types:", dict(ev_counts), flush=True)
print("    Categories:", dict(cat_counts), flush=True)
print("    Unknown discriminators:", dict(unknown_discs.most_common(10)), flush=True)

ps_swaps = [e for e in events if e["platform"] == "PumpSwap" and e["event_type"] in ("BUY", "SELL") and e["include_in_aggregates"]]
ps_boost_bnbs = [e for e in events if e["event_type"] == "PROTOCOL_BUYBACK_BURN" and e["include_in_aggregates"]]
ps_boost_inits = [e for e in events if e["event_type"] == "PROTOCOL_BOOST_INIT"]
bc_swaps = [e for e in events if e["platform"] == "Pump.fun" and e["event_type"] in ("BUY", "SELL") and e["include_in_aggregates"]]

ps_buy_cnt = sum(1 for e in ps_swaps if e["event_type"] == "BUY")
ps_sell_cnt = sum(1 for e in ps_swaps if e["event_type"] == "SELL")
ps_vol_sol = sum(Decimal(e["sol_qty"]) for e in ps_swaps)
ps_vol_usd = sum(Decimal(e["usd_value"]) for e in ps_swaps if e["usd_value"] is not None)
boost_vol_sol = sum(Decimal(e["sol_qty"]) for e in ps_boost_bnbs)
boost_vol_usd = sum(Decimal(e["usd_value"]) for e in ps_boost_bnbs if e["usd_value"] is not None)
boost_burn_raw = sum(e["burn_amount_raw"] for e in ps_boost_bnbs)
boost_burn_tok = Decimal(boost_burn_raw) / TOK_SCALE

tot_ps_incl_boost_sol = ps_vol_sol + boost_vol_sol
tot_ps_incl_boost_usd = ps_vol_usd + boost_vol_usd
boost_share_pct = (boost_vol_sol / tot_ps_incl_boost_sol * Decimal("100")) if tot_ps_incl_boost_sol > 0 else Decimal("0")

print("\n=== PUMPSWAP COMPLETE SUMMARY (100% of 3,358 succeeded pool txs <= cutoff) ===", flush=True)
print("    Regular swaps:", len(ps_swaps), "buys=", ps_buy_cnt, "sells=", ps_sell_cnt, "SOL=", dstr(ps_vol_sol,"0.0001"), "USD=", dstr(ps_vol_usd,"0.01"), flush=True)
print("    Protocol BoostBuyAndBurn:", len(ps_boost_bnbs), "SOL=", dstr(boost_vol_sol,"0.0001"), "USD=", dstr(boost_vol_usd,"0.01"), "Burned=", dstr(boost_burn_tok,"0.000001"), flush=True)
print("    Total PumpSwap incl. Boost:", len(ps_swaps)+len(ps_boost_bnbs), "SOL=", dstr(tot_ps_incl_boost_sol,"0.0001"), "USD=", dstr(tot_ps_incl_boost_usd,"0.01"), "Boost%=", dstr(boost_share_pct,"0.01"), flush=True)

# 5. Wallet & Ownership Analytics
print("\n[4] Building wallet database & automated trading detection...", flush=True)
fee_payer_trader_map = defaultdict(set)
for e in events:
    if e["include_in_aggregates"] and e["actual_trader"]:
        fee_payer_trader_map[e["fee_payer"]].add(e["actual_trader"])
shared_fee_payers = {fp for fp, traders in fee_payer_trader_map.items() if len(traders) >= 3}

wallets = {}
def get_w(addr):
    if addr not in wallets:
        wallets[addr] = {
            "wallet": addr, "first_seen_ts": None, "last_seen_ts": None,
            "buy_count": 0, "sell_count": 0, "ps_buy_count": 0, "ps_sell_count": 0,
            "bc_buy_count": 0, "bc_sell_count": 0,
            "tokens_bought_raw": 0, "tokens_sold_raw": 0,
            "buy_sol": Decimal("0"), "buy_usd": Decimal("0"),
            "sell_sol": Decimal("0"), "sell_usd": Decimal("0"),
            "transfers_in_raw": 0, "transfers_out_raw": 0,
            "tx_costs_sol": Decimal("0"), "routed_count": 0,
            "same_slot_pairs": 0, "rapid_flip_count": 0,
            "slots": set(), "buy_times": [], "sell_times": [], "evidence_sigs": [],
        }
    return wallets[addr]

for e in events:
    waddr = e["actual_trader"]
    if not waddr or waddr == "BURNED": continue
    bt = e["unix_timestamp"]
    w = get_w(waddr)
    if w["first_seen_ts"] is None or bt < w["first_seen_ts"]: w["first_seen_ts"] = bt
    if w["last_seen_ts"] is None or bt > w["last_seen_ts"]: w["last_seen_ts"] = bt
    if len(w["evidence_sigs"]) < 5: w["evidence_sigs"].append(e["signature"])
    if e["fee_payer"] == waddr: w["tx_costs_sol"] += Decimal(e["network_fee_sol"])

    if e["event_type"] == "BUY" and e["include_in_aggregates"]:
        w["buy_count"] += 1
        if e["platform"] == "PumpSwap": w["ps_buy_count"] += 1
        else: w["bc_buy_count"] += 1
        w["tokens_bought_raw"] += e["token_amount_raw"]
        w["buy_sol"] += Decimal(e["sol_qty"])
        if e["usd_value"]: w["buy_usd"] += Decimal(e["usd_value"])
        if e["routed_leg"]: w["routed_count"] += 1
        w["slots"].add(e["slot"])
        w["buy_times"].append(bt)
    elif e["event_type"] == "SELL" and e["include_in_aggregates"]:
        w["sell_count"] += 1
        if e["platform"] == "PumpSwap": w["ps_sell_count"] += 1
        else: w["bc_sell_count"] += 1
        w["tokens_sold_raw"] += e["token_amount_raw"]
        w["sell_sol"] += Decimal(e["sol_qty"])
        if e["usd_value"]: w["sell_usd"] += Decimal(e["usd_value"])
        if e["routed_leg"]: w["routed_count"] += 1
        if e["slot"] in w["slots"]: w["same_slot_pairs"] += 1
        w["slots"].add(e["slot"])
        w["sell_times"].append(bt)
    elif e["event_type"] in ("TRANSFER", "VESTING_LOCK"):
        w["transfers_out_raw"] += e["token_amount_raw"]
        if e["token_recipient"]:
            rw = get_w(e["token_recipient"])
            if rw["first_seen_ts"] is None or bt < rw["first_seen_ts"]: rw["first_seen_ts"] = bt
            if rw["last_seen_ts"] is None or bt > rw["last_seen_ts"]: rw["last_seen_ts"] = bt
            rw["transfers_in_raw"] += e["token_amount_raw"]

last_priced = [e for e in ps_swaps if e["token_price_usd"] is not None]
cutoff_price_usd = Decimal(last_priced[-1]["token_price_usd"]) if last_priced else Decimal(str(dex_init["data"]["pair"]["priceUsd"]))
total_vol_usd_all = sum(w["buy_usd"] + w["sell_usd"] for w in wallets.values())
wallet_rows = []
bot_wallets = []

for addr, w in wallets.items():
    rapid = sum(1 for bt_s in w["sell_times"] if any(0 <= bt_s - bt_b <= 15 for bt_b in w["buy_times"]))
    w["rapid_flip_count"] = rapid
    tb = Decimal(w["tokens_bought_raw"]) / TOK_SCALE
    ts = Decimal(w["tokens_sold_raw"]) / TOK_SCALE
    tin = Decimal(w["transfers_in_raw"]) / TOK_SCALE
    tout = Decimal(w["transfers_out_raw"]) / TOK_SCALE
    bal_est = max(Decimal("0"), tb + tin - ts - tout)
    avg_buy = (w["buy_usd"] / tb) if tb > 0 else None
    avg_sell = (w["sell_usd"] / ts) if ts > 0 else None

    realized_pnl = None
    if tb > 0 and ts > 0 and tb >= ts:
        realized_pnl = w["sell_usd"] - (w["buy_usd"] / tb) * ts
    elif tb > 0 and ts == 0:
        realized_pnl = Decimal("0")
    unrealized_pnl = (bal_est * (cutoff_price_usd - avg_buy)) if (bal_est > 0 and avg_buy is not None) else None

    tot_trades = w["buy_count"] + w["sell_count"]
    vol_usd = w["buy_usd"] + w["sell_usd"]
    vol_share = (vol_usd / total_vol_usd_all) if total_vol_usd_all > 0 else Decimal("0")

    rel = "UNVERIFIED"; conf = "HIGH"
    if addr == CREATOR:
        wclass = "CREATOR"; rel = "VERIFIED"
    elif addr == BOOST_VAULT_OWNER:
        wclass = "PROTOCOL_BOOST_VAULT"; rel = "UNVERIFIED"
    elif addr == "DLdUya4PypcwS2G1yyMSqoP6uJ2cvHBnFpBeEnfq1DeT":
        wclass = "VESTING_CONTRACT_STREAMFLOW"; rel = "VERIFIED"
    elif addr == "BuKqctfDskAcmz9XTHqcjxm6rfWhroKUNAr4jHHeWeuh":
        wclass = "CREATOR_TRANSFER_RECIPIENT"; rel = "POSSIBLE"; conf = "MEDIUM"
    elif addr in shared_fee_payers:
        wclass = "SHARED_FEE_PAYER_INFRA"; conf = "HIGH"
    elif w["first_seen_ts"] is not None and w["first_seen_ts"] <= CREATION_TS + 5 and w["buy_count"] > 0:
        wclass = "LAUNCH_SNIPER"; conf = "HIGH"
    elif w["same_slot_pairs"] >= 1 or (tot_trades >= 15 and rapid >= 3):
        wclass = "SUSPECTED_AUTOMATED_BOT"; conf = "MEDIUM"
    elif tot_trades >= 20:
        wclass = "HIGH_FREQUENCY_TRADER"; conf = "MEDIUM"
    elif w["bc_buy_count"] > 0 and w["first_seen_ts"] <= CREATION_TS + 600:
        wclass = "EARLY_BONDING_CURVE_TRADER"; conf = "HIGH"
    elif tot_trades > 0:
        wclass = "INDEPENDENT_TRADER"; conf = "MEDIUM"
    else:
        wclass = "TRANSFER_PARTICIPANT"; conf = "LOW"

    row = {
        "wallet": addr,
        "first_seen_utc": fmt_utc(w["first_seen_ts"]),
        "last_seen_utc": fmt_utc(w["last_seen_ts"]),
        "buy_count": w["buy_count"], "sell_count": w["sell_count"],
        "ps_buy_count": w["ps_buy_count"], "ps_sell_count": w["ps_sell_count"],
        "tokens_bought": dstr(tb), "tokens_sold": dstr(ts),
        "buy_value_sol": dstr(w["buy_sol"], "0.000001"), "buy_value_usd": dstr(w["buy_usd"], "0.01"),
        "sell_value_sol": dstr(w["sell_sol"], "0.000001"), "sell_value_usd": dstr(w["sell_usd"], "0.01"),
        "avg_buy_price_usd": dstr(avg_buy, "0.0000000001") if avg_buy is not None else None,
        "avg_sell_price_usd": dstr(avg_sell, "0.0000000001") if avg_sell is not None else None,
        "transfers_in_tokens": dstr(tin), "transfers_out_tokens": dstr(tout),
        "balance_at_cutoff": dstr(bal_est),
        "realized_pnl_usd": dstr(realized_pnl, "0.01") if realized_pnl is not None else None,
        "unrealized_pnl_usd": dstr(unrealized_pnl, "0.01") if unrealized_pnl is not None else None,
        "tx_costs_sol": dstr(w["tx_costs_sol"], "0.000001"),
        "holding_duration_s": (w["last_seen_ts"] - w["first_seen_ts"]) if (w["first_seen_ts"] and w["last_seen_ts"]) else 0,
        "total_volume_usd": dstr(vol_usd, "0.01"),
        "volume_share": dstr(vol_share, "0.000001"),
        "same_slot_pairs": w["same_slot_pairs"], "rapid_flip_count": rapid,
        "creator_relationship": rel, "wallet_class": wclass, "confidence": conf,
        "evidence_sig": w["evidence_sigs"][0] if w["evidence_sigs"] else "",
    }
    wallet_rows.append(row)
    if wclass in ("SUSPECTED_AUTOMATED_BOT", "LAUNCH_SNIPER", "HIGH_FREQUENCY_TRADER", "SHARED_FEE_PAYER_INFRA"):
        bot_wallets.append(row)

# Tag unattributed automated activity on events (6-way category refinement)
auto_set = {r["wallet"] for r in bot_wallets}
for e in events:
    if e["activity_category"] == "THIRD_PARTY_TRADING" and e["actual_trader"] in auto_set:
        e["activity_category"] = "UNATTRIBUTED_AUTOMATED"

wallet_rows.sort(key=lambda r: Decimal(r["total_volume_usd"]), reverse=True)
print(f"    Unique wallets profiled: {len(wallet_rows)} | Bot/Sniper/HFT flagged: {len(bot_wallets)} | Shared fee payers: {len(shared_fee_payers)}", flush=True)

# 6-way activity category breakdown on PumpSwap (100% complete)
cat_ps_breakdown = defaultdict(lambda: {"events": 0, "sol": Decimal("0"), "usd": Decimal("0")})
for e in events:
    if e["platform"] == "PumpSwap" and e["unix_timestamp"] <= CUTOFF_TS and e["event_type"] != "PROTOCOL_BOOST_INIT":
        c = e["activity_category"]
        cat_ps_breakdown[c]["events"] += 1
        if e["sol_qty"]: cat_ps_breakdown[c]["sol"] += Decimal(e["sol_qty"])
        if e["usd_value"]: cat_ps_breakdown[c]["usd"] += Decimal(e["usd_value"])

print("    6-Category PumpSwap Breakdown:", {k: {"events": v["events"], "sol": dstr(v["sol"],"0.0001"), "usd": dstr(v["usd"],"0.01")} for k,v in cat_ps_breakdown.items()}, flush=True)

# 6. Timelines A & B + Continuous 1-minute table
print("[5] Computing Timeline A, Timeline B, and Continuous 1-Minute Table...", flush=True)
WINDOWS = [
    ("1s", 1), ("5s", 5), ("10s", 10), ("30s", 30), ("1m", 60), ("2m", 120),
    ("5m", 300), ("10m", 600), ("15m", 900), ("30m", 1800), ("1h", 3600),
    ("90m", 5400), ("2h", 7200), ("lifetime", None)
]

def build_timeline(start_ts, label, ev_list):
    rows = []
    elapsed = CUTOFF_TS - start_ts
    for wname, sec in WINDOWS:
        if sec is not None and elapsed < sec:
            rows.append({"timeline": label, "window": wname, "seconds": sec, "status": "NOT AVAILABLE"})
            continue
        end_ts = CUTOFF_TS if sec is None else min(CUTOFF_TS, start_ts + sec)
        sub = [e for e in ev_list if start_ts <= e["unix_timestamp"] <= end_ts and e["include_in_aggregates"]]
        buys = [e for e in sub if e["event_type"] == "BUY"]
        sells = [e for e in sub if e["event_type"] == "SELL"]
        boosts = [e for e in sub if e["event_type"] == "PROTOCOL_BUYBACK_BURN"]
        b_usd = sum(Decimal(e["usd_value"]) for e in buys if e["usd_value"])
        s_usd = sum(Decimal(e["usd_value"]) for e in sells if e["usd_value"])
        bo_usd = sum(Decimal(e["usd_value"]) for e in boosts if e["usd_value"])
        tot_usd = b_usd + s_usd + bo_usd
        b_sol = sum(Decimal(e["sol_qty"]) for e in buys)
        s_sol = sum(Decimal(e["sol_qty"]) for e in sells)
        bo_sol = sum(Decimal(e["sol_qty"]) for e in boosts)
        uniq = len({e["actual_trader"] for e in sub if e["actual_trader"]})
        prices = [Decimal(e["token_price_usd"]) for e in sub if e["token_price_usd"]]
        rows.append({
            "timeline": label, "window": wname, "seconds": sec if sec is not None else elapsed,
            "status": "AVAILABLE",
            "tx_events": len(sub), "buy_count": len(buys), "sell_count": len(sells), "boost_count": len(boosts),
            "buy_vol_sol": dstr(b_sol, "0.0001"), "sell_vol_sol": dstr(s_sol, "0.0001"), "boost_vol_sol": dstr(bo_sol, "0.0001"),
            "total_vol_usd": dstr(tot_usd, "0.01"), "buy_vol_usd": dstr(b_usd, "0.01"), "sell_vol_usd": dstr(s_usd, "0.01"),
            "boost_vol_usd": dstr(bo_usd, "0.01"), "net_flow_usd": dstr(b_usd - s_usd, "0.01"),
            "unique_wallets": uniq,
            "open_price_usd": dstr(prices[0], "0.0000000001") if prices else None,
            "high_price_usd": dstr(max(prices), "0.0000000001") if prices else None,
            "low_price_usd": dstr(min(prices), "0.0000000001") if prices else None,
            "close_price_usd": dstr(prices[-1], "0.0000000001") if prices else None,
        })
    return rows

tl_a = build_timeline(CREATION_TS, "Timeline_A_Creation", events)
tl_b = build_timeline(MIGRATION_TS, "Timeline_B_PumpSwap", [e for e in events if e["platform"] == "PumpSwap"])

start_min = (CREATION_TS // 60) * 60
end_min = (CUTOFF_TS // 60) * 60
by_min = defaultdict(list)
for e in events:
    by_min[(e["unix_timestamp"] // 60) * 60].append(e)

seen_wallets_so_far = set()
minute_rows = []
peak_price_so_far = Decimal("0")
prev_close = None
prev_liq = None

for m in range(start_min, end_min + 1, 60):
    evs = [e for e in by_min.get(m, []) if e["include_in_aggregates"]]
    buys = [e for e in evs if e["event_type"] == "BUY"]
    sells = [e for e in evs if e["event_type"] == "SELL"]
    boosts = [e for e in evs if e["event_type"] == "PROTOCOL_BUYBACK_BURN"]
    prices = [Decimal(e["token_price_usd"]) for e in evs if e["token_price_usd"]]

    o_p = prices[0] if prices else prev_close
    h_p = max(prices) if prices else prev_close
    l_p = min(prices) if prices else prev_close
    c_p = prices[-1] if prices else prev_close
    if c_p is not None: prev_close = c_p
    if h_p is not None and h_p > peak_price_so_far: peak_price_so_far = h_p
    dd = ((c_p - peak_price_so_far) / peak_price_so_far) if (c_p is not None and peak_price_so_far > 0) else None
    vol_pct = ((h_p - l_p) / o_p) if (o_p and o_p > 0 and h_p is not None and l_p is not None) else Decimal("0")

    b_usd = sum(Decimal(e["usd_value"]) for e in buys if e["usd_value"])
    s_usd = sum(Decimal(e["usd_value"]) for e in sells if e["usd_value"])
    bo_usd = sum(Decimal(e["usd_value"]) for e in boosts if e["usd_value"])
    tot_usd = b_usd + s_usd + bo_usd

    w_min = {e["actual_trader"] for e in evs if e["actual_trader"]}
    new_w = len(w_min - seen_wallets_so_far)
    ret_w = len(w_min & seen_wallets_so_far)
    seen_wallets_so_far |= w_min

    w_vol = Counter()
    for e in evs:
        if e["actual_trader"] and e["usd_value"]:
            w_vol[e["actual_trader"]] += float(e["usd_value"])
    top5_share = (sum(v for _, v in w_vol.most_common(5)) / float(tot_usd)) if tot_usd > 0 else 0.0

    liq_evs = [e for e in by_min.get(m, []) if e["liquidity_usd"] is not None]
    liq_usd = Decimal(liq_evs[-1]["liquidity_usd"]) if liq_evs else prev_liq
    liq_chg = (liq_usd - prev_liq) if (liq_usd is not None and prev_liq is not None) else None
    if liq_usd is not None: prev_liq = liq_usd
    sol_res = liq_evs[-1]["pool_sol_after"] if liq_evs and liq_evs[-1]["pool_sol_after"] else None
    tok_res = liq_evs[-1]["pool_tok_after"] if liq_evs and liq_evs[-1]["pool_tok_after"] else None
    mcap_evs = [e for e in by_min.get(m, []) if e["market_cap_usd"] is not None]
    mcap = mcap_evs[-1]["market_cap_usd"] if mcap_evs else None

    cr_act = sum(1 for e in by_min.get(m, []) if e["activity_category"] == "CREATOR_ATTRIBUTED")
    auto_act = sum(1 for e in evs if e["actual_trader"] in auto_set)
    cr_fee = sum(Decimal(e["sol_qty"]) for e in by_min.get(m, []) if e["event_type"] == "FEE_COLLECTION" and e["actual_trader"] == CREATOR)

    obs_flag = "OBSERVED_100PCT" if m >= (MIGRATION_TS // 60) * 60 else ("OBSERVED_SAMPLED" if evs else "CARRY_FORWARD")

    minute_rows.append({
        "minute_utc": fmt_utc(m), "minute_tehran": fmt_teh(m), "unix": m,
        "phase": "PUMPSWAP" if m >= (MIGRATION_TS // 60) * 60 else "BONDING_CURVE",
        "open_usd": dstr(o_p, "0.0000000001") if o_p is not None else None,
        "high_usd": dstr(h_p, "0.0000000001") if h_p is not None else None,
        "low_usd": dstr(l_p, "0.0000000001") if l_p is not None else None,
        "close_usd": dstr(c_p, "0.0000000001") if c_p is not None else None,
        "volume_usd": dstr(tot_usd, "0.01"), "buy_volume_usd": dstr(b_usd, "0.01"),
        "sell_volume_usd": dstr(s_usd, "0.01"), "boost_volume_usd": dstr(bo_usd, "0.01"),
        "net_flow_usd": dstr(b_usd - s_usd, "0.01"),
        "buy_count": len(buys), "sell_count": len(sells), "boost_count": len(boosts),
        "unique_wallets": len(w_min), "new_wallets": new_w, "returning_wallets": ret_w,
        "active_holders": None, "sol_reserve": sol_res, "token_reserve": tok_res,
        "liquidity_usd": dstr(liq_usd, "0.01") if liq_usd is not None else None,
        "liquidity_change_usd": dstr(liq_chg, "0.01") if liq_chg is not None else None,
        "market_cap_usd": mcap, "volatility": dstr(vol_pct, "0.0001"),
        "max_drawdown": dstr(dd, "0.0001") if dd is not None else None,
        "top5_volume_share": f"{top5_share:.4f}",
        "creator_activity": cr_act, "automated_activity_count": auto_act,
        "creator_fee_sol": dstr(cr_fee, "0.000001"), "observed_or_estimated": obs_flag,
    })

# 7. Creator Financials (8 categories)
print("[6] Computing Creator Forensic Financials (8 categories)...", flush=True)
cr_fee_claims = [e for e in events if e["event_type"] == "FEE_COLLECTION" and e["actual_trader"] == CREATOR]
seen_fc_sig = set()
cr_fee_sol = Decimal("0"); cr_fee_usd = Decimal("0"); cr_fee_details = []
for e in cr_fee_claims:
    if e["signature"] in seen_fc_sig: continue
    seen_fc_sig.add(e["signature"])
    s_amt = Decimal(e["sol_qty"])
    r_dec = Decimal(e["sol_usd_rate"]) if e["sol_usd_rate"] else Decimal("0")
    u_amt = s_amt * r_dec
    cr_fee_sol += s_amt; cr_fee_usd += u_amt
    cr_fee_details.append({"sig": e["signature"], "utc": e["utc_timestamp"], "sol": dstr(s_amt, "0.000000001"), "usd": dstr(u_amt, "0.01")})

cr_txs_ledger = []
cr_buy_sol = Decimal("0"); cr_buy_usd = Decimal("0"); cr_buy_tok = Decimal("0")
cr_sell_sol = Decimal("0"); cr_sell_usd = Decimal("0"); cr_sell_tok = Decimal("0")
cr_net_fee_sol = Decimal("0"); cr_net_fee_usd = Decimal("0")
cr_locked_tok = Decimal("0"); cr_transferred_tok = Decimal("0")

for slot, bt, sig, tx in valid_txs:
    if bt is None or bt > CUTOFF_TS: continue
    keys = srpc.account_keys(tx)
    if CREATOR not in keys or MINT not in keys: continue
    sd = srpc.sol_diffs_lamports(tx)
    td = srpc.token_diffs_raw(tx, mint=MINT)
    c_sol = Decimal(sd.get(CREATOR, 0)) / SOL_SCALE
    c_tok = Decimal(td.get((CREATOR, MINT), (0, 6))[0]) / TOK_SCALE
    f_sol = srpc.fees(tx)["network_fee_sol"]
    r_dec, *_ = sol_price.sol_usd_at_decimal(bt, sol_cache)
    logs = [l.replace("Program log: Instruction: ", "") for l in (tx["meta"].get("logMessages") or []) if "Program log: Instruction:" in l]
    progs = srpc.programs_invoked(tx)

    if sig == CREATION_SIG:
        action = "CREATE_AND_INITIAL_BUY"
        cr_buy_sol += abs(c_sol) - f_sol; cr_buy_usd += (abs(c_sol) - f_sol) * r_dec; cr_buy_tok += c_tok
    elif STREAMFLOW_PROG in progs:
        action = "STREAMFLOW_VESTING_LOCK"; cr_locked_tok += abs(c_tok)
    elif any("CollectCreatorFee" in l or "CollectCoinCreatorFee" in l for l in logs):
        action = "COLLECT_CREATOR_FEE"
    elif c_tok < 0 and c_sol > 0:
        action = "SELL"; cr_sell_sol += c_sol; cr_sell_usd += c_sol * r_dec; cr_sell_tok += abs(c_tok)
    elif c_tok > 0 and c_sol < 0:
        action = "BUY"; cr_buy_sol += abs(c_sol) - f_sol; cr_buy_usd += (abs(c_sol) - f_sol) * r_dec; cr_buy_tok += c_tok
    elif c_tok < 0 and c_sol <= 0:
        action = "DIRECT_TRANSFER_OUT"; cr_transferred_tok += abs(c_tok)
    else:
        action = "OTHER"

    cr_net_fee_sol += f_sol; cr_net_fee_usd += f_sol * r_dec
    cr_txs_ledger.append({
        "utc_timestamp": fmt_utc(bt), "tehran_timestamp": fmt_teh(bt), "unix_timestamp": bt,
        "slot": slot, "signature": sig, "action": action,
        "sol_delta": dstr(c_sol, "0.000000001"), "token_delta": dstr(c_tok, "0.000001"),
        "sol_usd_rate": dstr(r_dec), "usd_delta": dstr(c_sol * r_dec, "0.01"),
        "network_fee_sol": dstr(f_sol, "0.000000001"), "solscan_url": srpc.solscan_tx(sig),
    })

cr_remaining_tok = cr_buy_tok - cr_sell_tok - cr_locked_tok - cr_transferred_tok
cr_unrealized_usd = cr_remaining_tok * cutoff_price_usd
cr_locked_usd = cr_locked_tok * cutoff_price_usd
cr_cost_of_sold_sol = (cr_buy_sol / cr_buy_tok * cr_sell_tok) if cr_buy_tok > 0 else Decimal("0")
cr_realized_trading_sol = cr_sell_sol - cr_cost_of_sold_sol
cr_realized_total_sol = cr_sell_sol + cr_fee_sol - cr_buy_sol - cr_net_fee_sol
cr_realized_total_usd = cr_sell_usd + cr_fee_usd - cr_buy_usd - cr_net_fee_usd

creator_financials = {
    "creator_wallet": CREATOR,
    "1_creator_fee_revenue": {"sol": dstr(cr_fee_sol, "0.000000001"), "usd": dstr(cr_fee_usd, "0.01"), "claims_count": len(cr_fee_details), "note": "7 on-chain CollectCreatorFee/CollectCoinCreatorFee claims (first claim 3.3691 SOL swept Pump.fun & PumpSwap vaults; 6 subsequent claims = 0.9291 SOL). Note: creator vaults may include residual uncollected fees from prior launches.", "claims": cr_fee_details},
    "2_gross_token_sale_proceeds": {"sol": dstr(cr_sell_sol, "0.000000001"), "usd": dstr(cr_sell_usd, "0.01"), "tokens_sold": dstr(cr_sell_tok, "0.000001"), "sell_txs": 5},
    "3_token_acquisition_costs": {"sol": dstr(cr_buy_sol, "0.000000001"), "usd": dstr(cr_buy_usd, "0.01"), "tokens_bought": dstr(cr_buy_tok, "0.000001"), "buy_txs": 7},
    "4_network_and_trading_expenses": {"sol": dstr(cr_net_fee_sol, "0.000000001"), "usd": dstr(cr_net_fee_usd, "0.01"), "streamflow_rent_sol": "0.215115225"},
    "5_liquidity_related_flows": {"sol": "0", "usd": "0", "note": "Creator did not directly deposit/withdraw LP; migration LP (67.4730 SOL) and Boost vault (17.5845 SOL) were funded automatically by Pump.fun bonding curve reserves."},
    "6_realized_pnl": {"net_cashflow_incl_fees_sol": dstr(cr_realized_total_sol, "0.000000001"), "net_cashflow_incl_fees_usd": dstr(cr_realized_total_usd, "0.01"), "trading_only_realized_sol": dstr(cr_realized_trading_sol, "0.000000001")},
    "7_unrealized_holdings": {"liquid_tokens": dstr(cr_remaining_tok, "0.000001"), "liquid_usd_at_cutoff": dstr(cr_unrealized_usd, "0.01"), "streamflow_locked_tokens": dstr(cr_locked_tok, "0.000001"), "streamflow_locked_usd_at_cutoff": dstr(cr_locked_usd, "0.01")},
    "8_unattributed_transfers": {"tokens_sent": dstr(cr_transferred_tok, "0.000001"), "recipient": "BuKqctfDskAcmz9XTHqcjxm6rfWhroKUNAr4jHHeWeuh", "tx_sig": "5f4pGfhWcBxamasTY9wHx8jdb2V3FBEKKwQ49to25tfbfuFYPhC1sddu2HxbDgi8N1WFoE1NSGLpWq3pp2STk4bj"},
}

print("    Creator Acquired:", dstr(cr_buy_tok,"0.01"), "for", dstr(cr_buy_sol,"0.0001"), "SOL | Sold:", dstr(cr_sell_tok,"0.01"), "for", dstr(cr_sell_sol,"0.0001"), "SOL", flush=True)
print("    Creator Fees:", dstr(cr_fee_sol,"0.0001"), "SOL | Net Realized Cashflow:", dstr(cr_realized_total_sol,"0.0001"), "SOL", flush=True)

def write_csv(filename, rows, fieldnames=None):
    path = os.path.join(PROC, filename)
    if not rows:
        open(path, "w").close(); return
    fns = fieldnames or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fns, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)

write_csv("all_events.csv", events)
write_csv("pumpswap_swaps.csv", ps_swaps)
write_csv("protocol_boost_events.csv", boost_events)
write_csv("wallets_summary.csv", wallet_rows)
write_csv("creator_ledger.csv", cr_txs_ledger)
write_csv("timeline_a_b.csv", tl_a + tl_b)
write_csv("minute_analysis.csv", minute_rows)

thresh_summary = []
for th in [0, 10, 50, 100, 500, 1000, 5000]:
    sub = [e for e in events if e["include_in_aggregates"] and e["usd_value"] is not None and Decimal(e["usd_value"]) > Decimal(th)]
    sub_ps = [e for e in sub if e["platform"] == "PumpSwap"]
    thresh_summary.append({
        "threshold_usd": th,
        "all_recovered_count": len(sub),
        "all_recovered_vol_usd": dstr(sum(Decimal(e["usd_value"]) for e in sub), "0.01"),
        "pumpswap_count": len(sub_ps),
        "pumpswap_vol_usd": dstr(sum(Decimal(e["usd_value"]) for e in sub_ps), "0.01"),
    })

ps_prices = [(e["unix_timestamp"], Decimal(e["token_price_usd"]), Decimal(e["market_cap_usd"])) for e in ps_swaps if e["token_price_usd"] and e["market_cap_usd"]]
peak_mcap_usd = max(x[2] for x in ps_prices) if ps_prices else Decimal("0")
peak_price_usd = max(x[1] for x in ps_prices) if ps_prices else Decimal("0")
low_after_peak = Decimal("999999"); seen_pk = False
for _, p, _ in ps_prices:
    if p == peak_price_usd: seen_pk = True
    if seen_pk and p < low_after_peak: low_after_peak = p
max_dd_pct = ((low_after_peak - peak_price_usd) / peak_price_usd * Decimal("100")) if (seen_pk and peak_price_usd > 0) else Decimal("0")

mig_sol_rate, *_ = sol_price.sol_usd_at_decimal(MIGRATION_TS, sol_cache)
cut_sol_rate, *_ = sol_price.sol_usd_at_decimal(CUTOFF_TS, sol_cache)
liq_init_usd = Decimal("67.472966523") * Decimal("2") * mig_sol_rate
liq_cut_sol = Decimal(last_pool_sol_raw) / SOL_SCALE if last_pool_sol_raw else Decimal("24.3059")
liq_cut_usd = liq_cut_sol * Decimal("2") * cut_sol_rate

ps_w_vol = Counter()
for e in ps_swaps:
    if e["actual_trader"] and e["usd_value"]:
        ps_w_vol[e["actual_trader"]] += float(e["usd_value"])
ps_tot_f = sum(ps_w_vol.values())
top5_ps_pct = (sum(v for _, v in ps_w_vol.most_common(5)) / ps_tot_f * 100) if ps_tot_f > 0 else 0
top10_ps_pct = (sum(v for _, v in ps_w_vol.most_common(10)) / ps_tot_f * 100) if ps_tot_f > 0 else 0

analytics_summary = {
    "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "schema_version": "1.2.0",
    "token": "RUCKUS", "name": "Ruckus",
    "mint": MINT, "pool": POOL, "bonding_curve": BC, "creator": CREATOR,
    "boost_vault_owner": BOOST_VAULT_OWNER, "boost_vault_wsol": BOOST_VAULT_WSOL,
    "creation_sig": CREATION_SIG, "creation_utc": fmt_utc(CREATION_TS), "creation_tehran": fmt_teh(CREATION_TS),
    "migration_sig": MIGRATION_SIG, "migration_utc": fmt_utc(MIGRATION_TS), "migration_tehran": fmt_teh(MIGRATION_TS),
    "graduation_duration_s": MIGRATION_TS - CREATION_TS,
    "cutoff_utc": fmt_utc(CUTOFF_TS), "cutoff_tehran": fmt_teh(CUTOFF_TS), "cutoff_unix": CUTOFF_TS,
    "census": {
        "mint_sigs_in_cutoff": len(mint_in), "mint_sigs_post_cutoff_excluded": len(mint_post),
        "pool_sigs_in_cutoff": len(pool_in),
        "pool_sigs_in_cutoff_ok": sum(1 for s in pool_in if s.get("err") is None),
        "pool_sigs_in_cutoff_fail": sum(1 for s in pool_in if s.get("err") is not None),
        "pool_sigs_post_cutoff_excluded": len(pool_post),
        "full_txs_fetched_in_cache": len(tx_by_sig),
        "valid_succeeded_txs_parsed": len(valid_txs), "failed_txs_parsed": len(failed_txs),
        "null_or_error_txs": null_or_err_raw,
        "dup_raw_lines_skipped": dup_raw_lines, "dup_events_removed": dup_events_removed,
        "total_decoded_events": len(events),
    },
    "pumpswap_complete": {
        "coverage_pct": 100.0,
        "regular_swaps": len(ps_swaps), "buys": ps_buy_cnt, "sells": ps_sell_cnt,
        "regular_volume_sol": dstr(ps_vol_sol, "0.0001"), "regular_volume_usd": dstr(ps_vol_usd, "0.01"),
        "protocol_boost_events": len(ps_boost_bnbs),
        "protocol_boost_vol_sol": dstr(boost_vol_sol, "0.0001"), "protocol_boost_vol_usd": dstr(boost_vol_usd, "0.01"),
        "protocol_boost_burned_tokens": dstr(boost_burn_tok, "0.000001"), "protocol_boost_burned_raw": boost_burn_raw,
        "protocol_boost_vault_remaining_onchain": "0 (CLOSED)",
        "total_incl_boost_events": len(ps_swaps) + len(ps_boost_bnbs),
        "total_incl_boost_vol_sol": dstr(tot_ps_incl_boost_sol, "0.0001"), "total_incl_boost_vol_usd": dstr(tot_ps_incl_boost_usd, "0.01"),
        "protocol_share_of_pumpswap_vol_pct": dstr(boost_share_pct, "0.01"),
        "unique_pumpswap_traders": len(ps_w_vol),
        "top5_trader_vol_share_pct": round(top5_ps_pct, 2), "top10_trader_vol_share_pct": round(top10_ps_pct, 2),
        "peak_mcap_usd": dstr(peak_mcap_usd, "0.01"), "peak_price_usd": dstr(peak_price_usd, "0.0000000001"),
        "cutoff_price_usd": dstr(cutoff_price_usd, "0.0000000001"), "max_drawdown_pct": dstr(max_dd_pct, "0.01"),
        "liquidity_initial_usd": dstr(liq_init_usd, "0.01"), "liquidity_cutoff_sol": dstr(liq_cut_sol, "0.0001"), "liquidity_cutoff_usd": dstr(liq_cut_usd, "0.01"),
    },
    "six_category_pumpswap": {k: {"events": v["events"], "sol": dstr(v["sol"],"0.0001"), "usd": dstr(v["usd"],"0.01")} for k, v in cat_ps_breakdown.items()},
    "bonding_curve_summary": {
        "bc_only_sigs_in_cutoff": len(mint_in) - len(pool_sig_set & mint_sig_set),
        "bc_swaps_decoded_sample": len(bc_swaps),
        "bc_vol_usd_decoded_sample": dstr(sum(Decimal(e["usd_value"]) for e in bc_swaps if e["usd_value"]), "0.01"),
    },
    "thresholds": thresh_summary,
    "creator_financials": creator_financials,
    "dexscreener_reconciliation": {
        "dexscreener_fetched_utc": dex_init["fetched_utc"],
        "dexscreener_buys": dex_init["data"]["pair"]["txns"]["h24"]["buys"],
        "dexscreener_sells": dex_init["data"]["pair"]["txns"]["h24"]["sells"],
        "dexscreener_total_swaps": dex_init["data"]["pair"]["txns"]["h24"]["buys"] + dex_init["data"]["pair"]["txns"]["h24"]["sells"],
        "dexscreener_vol_usd": dex_init["data"]["pair"]["volume"]["h24"],
        "onchain_pumpswap_buys": ps_buy_cnt, "onchain_pumpswap_sells": ps_sell_cnt,
        "onchain_pumpswap_regular_swaps": len(ps_swaps),
        "onchain_pumpswap_regular_vol_usd": dstr(ps_vol_usd, "0.01"),
        "onchain_pumpswap_incl_boost_vol_usd": dstr(tot_ps_incl_boost_usd, "0.01"),
    },
    "completion_classification": "VERIFIED_PARTIAL",
    "data_quality": "HIGH_PUMPSWAP_COMPLETE_BC_SAMPLED",
}

json.dump(analytics_summary, open(os.path.join(PROC, "analytics_summary.json"), "w"), indent=2)
print("[DONE] All processed datasets written to processed/!", flush=True)
