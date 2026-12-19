#!/usr/bin/env python3
"""Stage 2: Fetch bonding curve & creator sigs, off-chain metadata, SOL/USD candles, and 100% of txs."""
import json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

BASE = "/workspace/solana-intel/research/phase-01/05-CATILITY"
RAW = os.path.join(BASE, "raw")
MINT = "Ry9DXCANFh5kkdw2jTWg9fKngqYan1jLjQvqkAbpump"
POOL = "FGEePdKqn2D2b17imvubozte3LFAaLmxVwzPdbrhD664"
BONDING_CURVE = "E7YW4HGRnCdYFJEQSBfcbrijGfmZEs2EDEj7wmiDmvpj"
CREATOR = "CznPgJz4AzXm64D3seXvHUHymkFZzK4HkDhNivfbUMRV"
CUTOFF = 1797717360

RPCS = [
    "https://solana-rpc.publicnode.com",
    "https://api.mainnet-beta.solana.com",
]
UA = {"User-Agent": "Mozilla/5.0 solana-intel-research"}

rpc_idx = 0
def rpc_call(method, params, retries=10):
    global rpc_idx
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for a in range(retries):
        ep = RPCS[rpc_idx % len(RPCS)]
        try:
            req = urllib.request.Request(ep, body, {"Content-Type": "application/json", **UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                d = json.loads(r.read())
            if "error" in d:
                rpc_idx += 1
                time.sleep(min(20, 1.5 * (1.7 ** a)))
                continue
            time.sleep(0.25)
            return d["result"]
        except Exception as e:
            rpc_idx += 1
            time.sleep(min(20, 1.5 * (1.7 ** a)))
    raise RuntimeError(f"RPC {method} failed after retries")

def rpc_batch(calls, retries=10):
    """Send JSON-RPC batch request. Returns dict id -> result or error."""
    global rpc_idx
    body = json.dumps(calls).encode()
    for a in range(retries):
        ep = RPCS[rpc_idx % len(RPCS)]
        try:
            req = urllib.request.Request(ep, body, {"Content-Type": "application/json", **UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            if not isinstance(data, list):
                rpc_idx += 1
                time.sleep(min(20, 1.5 * (1.7 ** a)))
                continue
            # Check if batch got rate-limited
            rl = sum(1 for item in data if isinstance(item, dict) and "error" in item and item["error"].get("code") in (-32005, 429, -32429))
            if rl > 0:
                rpc_idx += 1
                time.sleep(min(25, 2.0 * (1.8 ** a)))
                continue
            return {item["id"]: item for item in data if isinstance(item, dict) and "id" in item}
        except urllib.error.HTTPError as e:
            rpc_idx += 1
            time.sleep(min(25, 2.0 * (1.8 ** a)))
        except Exception as e:
            rpc_idx += 1
            time.sleep(min(25, 1.8 * (1.7 ** a)))
    return None

def get_all_sigs(address, label, max_pages=50):
    all_sigs = []
    before = None
    page = 0
    complete = False
    while page < max_pages:
        opts = {"limit": 1000}
        if before:
            opts["before"] = before
        res = rpc_call("getSignaturesForAddress", [address, opts])
        if not res:
            complete = True
            break
        all_sigs.extend(res)
        page += 1
        before = res[-1]["signature"]
        print(f"  [{label}] page {page}: got {len(res)}, total={len(all_sigs)}, oldest_bt={res[-1].get('blockTime')}", flush=True)
        if len(res) < 1000:
            complete = True
            break
    return all_sigs, complete

# 1. Try alternate IPFS gateways for offchain metadata
cid = "bafkreibxg5wyvav4fnriign2cn5dwodzwhfns2bv7hshjbvxsgaxiwfxxq"
meta_path = os.path.join(RAW, "offchain_metadata.json")
gateways = [
    f"https://gateway.pinata.cloud/ipfs/{cid}",
    f"https://dweb.link/ipfs/{cid}",
    f"https://cloudflare-ipfs.com/ipfs/{cid}",
    f"https://w3s.link/ipfs/{cid}",
    f"https://ipfs.filebase.io/ipfs/{cid}",
]
meta_ok = False
for gw in gateways:
    try:
        req = urllib.request.Request(gw, headers=UA)
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
            with open(meta_path, "w") as f:
                json.dump({"uri": f"https://ipfs.io/ipfs/{cid}", "gateway_used": gw, "result": {"ok": True, "data": d}}, f, indent=2)
            print(f"1. IPFS metadata fetched via {gw}: {json.dumps(d)[:300]}", flush=True)
            meta_ok = True
            break
    except Exception as e:
        print(f"   IPFS {gw} failed: {e}", flush=True)
if not meta_ok:
    print("1. IPFS metadata unavailable from all gateways.", flush=True)

# 2. Fetch Bonding Curve & Creator signatures
print("2. Fetching BONDING_CURVE and CREATOR signatures...", flush=True)
bc_sigs, bc_complete = get_all_sigs(BONDING_CURVE, "BONDING_CURVE", max_pages=20)
with open(os.path.join(RAW, "sigs_bonding_curve.json"), "w") as f:
    json.dump({"pagination_complete": bc_complete, "signatures": bc_sigs}, f)

cr_sigs, cr_complete = get_all_sigs(CREATOR, "CREATOR", max_pages=10)
with open(os.path.join(RAW, "sigs_creator.json"), "w") as f:
    json.dump({"pagination_complete": cr_complete, "signatures": cr_sigs}, f)

# 3. Fetch 1-minute SOL/USD historical candles from Coinbase
print("3. Fetching 1-minute SOL/USD candles from Coinbase...", flush=True)
sol_cache_path = os.path.join(RAW, "sol_usd_cache.json")
sol_cache = json.load(open(sol_cache_path)) if os.path.exists(sol_cache_path) else {}
start_ts = 1797707400  # 19:10 UTC (well before creation 19:25 UTC)
end_ts = CUTOFF + 120
s = start_ts - start_ts % 60
while s <= end_ts:
    e = min(s + 299 * 60, end_ts)
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    url = f"https://api.exchange.coinbase.com/products/SOL-USD/candles?granularity=60&start={iso(s)}&end={iso(e)}"
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            rows = json.loads(r.read())
        for t, lo, hi, op, cl, v in rows:
            sol_cache[str(t)] = {"o": op, "h": hi, "l": lo, "c": cl, "v": v, "src": "coinbase"}
    except Exception as ex:
        print(f"   Coinbase error: {ex}", flush=True)
    time.sleep(0.4)
    s = e + 60
with open(sol_cache_path, "w") as f:
    json.dump(sol_cache, f)
print(f"   SOL/USD candles cached: {len(sol_cache)}", flush=True)

# 4. Build unified signature list (pre-cutoff)
mint_sigs = json.load(open(os.path.join(RAW, "sigs_mint.json")))
pool_sigs = json.load(open(os.path.join(RAW, "sigs_pool.json")))

sig_meta = {}
for src, lst in [("mint", mint_sigs), ("pool", pool_sigs), ("bonding_curve", bc_sigs)]:
    for s in lst:
        sig = s["signature"]
        bt = s.get("blockTime")
        if bt is not None and bt > CUTOFF:
            continue
        if sig not in sig_meta:
            sig_meta[sig] = {"signature": sig, "blockTime": bt, "slot": s.get("slot"), "err": s.get("err"), "sources": [src]}
        else:
            if src not in sig_meta[sig]["sources"]:
                sig_meta[sig]["sources"].append(src)

# Also include creator txs (pre-cutoff, up to 300 most relevant around launch)
creator_extra = []
for s in cr_sigs:
    bt = s.get("blockTime")
    if bt is not None and bt > CUTOFF:
        continue
    sig = s["signature"]
    if sig not in sig_meta:
        creator_extra.append(sig)
print(f"4. Token-related unique pre-cutoff sigs: {len(sig_meta)} (creator extra pre-cutoff: {len(creator_extra)})", flush=True)

# Save census summary
with open(os.path.join(RAW, "signature_census.json"), "w") as f:
    json.dump({
        "cutoff_unix": CUTOFF,
        "mint_count": len(mint_sigs),
        "pool_count": len(pool_sigs),
        "bonding_curve_count": len(bc_sigs),
        "bonding_curve_pagination_complete": bc_complete,
        "creator_count": len(cr_sigs),
        "creator_pagination_complete": cr_complete,
        "union_token_pre_cutoff": len(sig_meta),
        "union_succeeded": sum(1 for v in sig_meta.values() if v["err"] is None),
        "union_failed": sum(1 for v in sig_meta.values() if v["err"] is not None),
        "creator_extra_pre_cutoff": len(creator_extra),
    }, f, indent=2)

# 5. Fetch transactions incrementally into raw/tx_cache.jsonl
# Priority order:
#   (a) All succeeded token-related txs (chronological)
#   (b) Creator extra txs (up to 200 most recent pre-cutoff)
#   (c) Failed token-related txs (we already have their err/slot/blockTime in sig_meta, and we can fetch full tx too if fast!)
cache_path = os.path.join(RAW, "tx_cache.jsonl")
have = set()
if os.path.exists(cache_path):
    with open(cache_path) as f:
        for line in f:
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
                have.add(obj["signature"])
            except Exception:
                pass
print(f"5. Already cached txs: {len(have)}", flush=True)

succeeded_sigs = [v["signature"] for v in sorted(sig_meta.values(), key=lambda x: (x["slot"] or 0)) if v["err"] is None]
failed_sigs = [v["signature"] for v in sorted(sig_meta.values(), key=lambda x: (x["slot"] or 0)) if v["err"] is not None]
to_fetch = [s for s in succeeded_sigs if s not in have] + [s for s in creator_extra[:200] if s not in have]
print(f"   Fetching {len(to_fetch)} priority txs (succeeded token txs + up to 200 creator txs)...", flush=True)

BATCH_SIZE = 15
fetched = 0
errors = 0
t0 = time.time()

with open(cache_path, "a") as out_f:
    for i in range(0, len(to_fetch), BATCH_SIZE):
        batch_sigs = to_fetch[i:i+BATCH_SIZE]
        calls = [
            {"jsonrpc": "2.0", "id": idx, "method": "getTransaction",
             "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0, "commitment": "finalized"}]}
            for idx, sig in enumerate(batch_sigs)
        ]
        res_map = rpc_batch(calls)
        if res_map is None:
            # Fallback to single calls
            for sig in batch_sigs:
                try:
                    tx = rpc_call("getTransaction", [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0, "commitment": "finalized"}], retries=5)
                    out_f.write(json.dumps({"signature": sig, "tx": tx}) + "\n")
                    fetched += 1
                except Exception as ex:
                    out_f.write(json.dumps({"signature": sig, "tx": None, "fetch_error": str(ex)}) + "\n")
                    errors += 1
        else:
            for idx, sig in enumerate(batch_sigs):
                item = res_map.get(idx)
                if item and "result" in item:
                    out_f.write(json.dumps({"signature": sig, "tx": item["result"]}) + "\n")
                    fetched += 1
                else:
                    err = item.get("error") if item else "missing_in_batch"
                    out_f.write(json.dumps({"signature": sig, "tx": None, "fetch_error": err}) + "\n")
                    errors += 1
        out_f.flush()
        time.sleep(0.35)
        if (i // BATCH_SIZE) % 20 == 0 or i + BATCH_SIZE >= len(to_fetch):
            elapsed = time.time() - t0
            rate = fetched / max(elapsed, 0.1)
            print(f"   Progress: {min(i+BATCH_SIZE, len(to_fetch))}/{len(to_fetch)} fetched={fetched} errors={errors} ({rate:.1f} tx/s, {elapsed:.0f}s)", flush=True)

print(f"DONE Stage 2 priority fetch: fetched={fetched}, errors={errors}, total_elapsed={time.time()-t0:.1f}s", flush=True)
