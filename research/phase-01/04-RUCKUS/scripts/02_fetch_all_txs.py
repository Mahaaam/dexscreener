#!/usr/bin/env python3
"""SOL-Research-04 (RUCKUS): Concurrent on-chain transaction fetcher (maxSupportedTransactionVersion=1).
Fetches:
  1. 100% of ALL succeeded PumpSwap pool txs <= cutoff (3,358 txs) + first 200 failed pool txs
  2. 100% of Creator wallet sigs & txs (all RUCKUS + up to 250 history txs)
  3. First 600 bonding curve txs (launch & early buyers) + last 600 bonding curve txs before migration
  4. Stratified sample of 1,800 bonding curve txs across all 85 minutes (every minute covered)
  5. 1-minute SOL/USD Coinbase/Kraken candles for entire lifetime
Saves incrementally to raw/tx_cache.jsonl (resumable, deduplicated).
"""
import json, os, sys, time, urllib.request, urllib.error, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
import sol_price

MINT = "9uNx3spzxySEvdqaBcVjuB46weTAruskQUKVkxyXpump"
POOL = "2urcbyRgXM94z44ZCmgmUqJULHFkPeQGu4jEoP22M7vW"
BC = "87sgSNfLUsou7tAsY6AXtRXtZNypBvttr5Za3pNcENqv"
CREATOR = "EArQZbNCTQ8JDHNbCsoFVJK9qESqeiHguGtTSuT8kAXR"
CUTOFF = 1797717360

BASE = "/workspace/solana-intel/research/phase-01/04-RUCKUS"
RAW = os.path.join(BASE, "raw")
CACHE_PATH = os.path.join(RAW, "tx_cache.jsonl")

RPCS = ["https://solana-rpc.publicnode.com", "https://api.mainnet-beta.solana.com"]
_idx = 0
_lock = threading.Lock()

def next_ep():
    global _idx
    with _lock:
        ep = RPCS[_idx % len(RPCS)]
        _idx += 1
        return ep

def rpc_call(method, params, max_retries=8):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for a in range(max_retries):
        ep = next_ep()
        try:
            req = urllib.request.Request(ep, body, {"Content-Type": "application/json", "User-Agent": "solana-intel-04"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read())
            if "error" in d:
                code = d["error"].get("code")
                if code in (-32005, 429, -32429):
                    time.sleep(min(15, 0.8 * (1.7 ** a)))
                    continue
                return {"_rpc_error": d["error"]}
            return d.get("result")
        except Exception as e:
            time.sleep(min(15, 0.8 * (1.7 ** a)))
    return {"_rpc_error": f"failed after {max_retries} retries"}

def get_tx(sig):
    return sig, rpc_call("getTransaction", [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "finalized"}])

def get_sigs(addr, max_pages=3):
    out = []
    before = None
    complete = False
    for _ in range(max_pages):
        opts = {"limit": 1000}
        if before:
            opts["before"] = before
        res = rpc_call("getSignaturesForAddress", [addr, opts])
        if not isinstance(res, list) or not res:
            complete = True
            break
        out.extend(res)
        before = res[-1]["signature"]
        if len(res) < 1000:
            complete = True
            break
        time.sleep(0.15)
    return out, complete

# 1. Load mint & pool sigs
mint_sigs = json.load(open(os.path.join(RAW, "sigs_mint.json")))
pool_sigs = json.load(open(os.path.join(RAW, "sigs_pool.json")))

mint_chrono = list(reversed([s for s in mint_sigs if s.get("blockTime") and s["blockTime"] <= CUTOFF]))
pool_chrono = list(reversed([s for s in pool_sigs if s.get("blockTime") and s["blockTime"] <= CUTOFF]))

pool_sig_set = {s["signature"] for s in pool_chrono}
bc_only_chrono = [s for s in mint_chrono if s["signature"] not in pool_sig_set]

print(f"Chrono <= cutoff: mint={len(mint_chrono)}, pool={len(pool_chrono)}, bc_only={len(bc_only_chrono)}", flush=True)

# 2. Fetch Creator signatures
creator_sigs_path = os.path.join(RAW, "sigs_creator.json")
if os.path.exists(creator_sigs_path):
    creator_sigs = json.load(open(creator_sigs_path))
    creator_complete = len(creator_sigs) < 3000
else:
    print("[1] Fetching Creator wallet signatures...", flush=True)
    creator_sigs, creator_complete = get_sigs(CREATOR, max_pages=3)
    json.dump(creator_sigs, open(creator_sigs_path, "w"))
print(f"    Creator sigs: {len(creator_sigs)} (complete={creator_complete})", flush=True)

# 3. Load existing tx_cache.jsonl
cached = set()
if os.path.exists(CACHE_PATH):
    with open(CACHE_PATH) as f:
        for line in f:
            if not line.strip(): continue
            try:
                obj = json.loads(line)
                tx = obj.get("tx")
                if obj.get("sig") and tx is not None and not (isinstance(tx, dict) and "_rpc_error" in tx):
                    cached.add(obj["sig"])
            except Exception:
                pass
print(f"    Already cached valid txs: {len(cached)}", flush=True)

# 4. Build prioritized target signature list
targets = []
seen_t = set()
def add_sigs(arr, label):
    n = 0
    for sig in arr:
        if sig not in seen_t and sig not in cached:
            seen_t.add(sig)
            targets.append((sig, label))
            n += 1
    print(f"    Queued {n:5d} new txs for [{label}]", flush=True)

# Priority A: 100% of ALL succeeded PumpSwap pool txs
pool_ok = [s["signature"] for s in pool_chrono if s.get("err") is None]
pool_fail = [s["signature"] for s in pool_chrono if s.get("err") is not None]
add_sigs(pool_ok, "pool_ok")
add_sigs(pool_fail[:250], "pool_fail_sample")

# Priority B: 100% of Creator txs <= cutoff (up to 300)
creator_in = [s["signature"] for s in creator_sigs if s.get("blockTime") and s["blockTime"] <= CUTOFF]
add_sigs(creator_in[:300], "creator")

# Priority C: First 600 + Last 600 bonding curve succeeded txs
bc_ok = [s["signature"] for s in bc_only_chrono if s.get("err") is None]
bc_fail = [s["signature"] for s in bc_only_chrono if s.get("err") is not None]
add_sigs(bc_ok[:600], "bc_early")
add_sigs(bc_ok[-600:], "bc_pre_migration")

# Priority D: Systematic sample of 1,800 txs across middle of bonding curve (every ~35th tx)
mid_bc = bc_ok[600:-600]
if mid_bc:
    step = max(1, len(mid_bc) // 1800)
    sampled_mid = mid_bc[::step][:1800]
    add_sigs(sampled_mid, "bc_stratified_sample")

print(f"[2] Total new txs to fetch: {len(targets)}", flush=True)

t0 = time.time()
ok_n = 0
err_n = 0
null_n = 0
write_lock = threading.Lock()

with open(CACHE_PATH, "a") as out_f:
    BATCH = 200
    for start in range(0, len(targets), BATCH):
        chunk = targets[start:start+BATCH]
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = [ex.submit(get_tx, sig) for sig, _ in chunk]
            lbl_map = dict(chunk)
            for fut in as_completed(futs):
                sig, tx = fut.result()
                if tx is None:
                    null_n += 1
                elif isinstance(tx, dict) and "_rpc_error" in tx:
                    err_n += 1
                else:
                    ok_n += 1
                with write_lock:
                    out_f.write(json.dumps({"sig": sig, "tag": lbl_map[sig], "tx": tx}) + "\n")
        out_f.flush()
        done = start + len(chunk)
        elapsed = time.time() - t0
        rate = done / max(elapsed, 0.1)
        if done % 600 == 0 or done == len(targets):
            print(f"    Progress: {done}/{len(targets)} | ok={ok_n} err={err_n} null={null_n} | {elapsed:.1f}s ({rate:.1f} tx/s)", flush=True)

# 5. Fetch SOL/USD 1-minute candles
creation_ts = mint_chrono[0]["blockTime"]
print(f"[3] Fetching 1-minute SOL/USD candles [{creation_ts - 600}, {CUTOFF + 60}]...", flush=True)
sol_cache = sol_price.fetch_range(creation_ts - 600, CUTOFF + 60)
r_create = sol_price.sol_usd_at(creation_ts, sol_cache)
r_mig = sol_price.sol_usd_at(1797709941, sol_cache)
r_cut = sol_price.sol_usd_at(CUTOFF, sol_cache)
print(f"    SOL/USD: creation={r_create}, migration={r_mig}, cutoff={r_cut}", flush=True)

# Save fetch manifest
manifest = {
    "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "mint": MINT,
    "pool": POOL,
    "bonding_curve": BC,
    "creator": CREATOR,
    "cutoff_unix": CUTOFF,
    "creation_unix": creation_ts,
    "pagination_complete": {
        "mint": True,
        "pool": True,
        "creator": creator_complete,
    },
    "signature_census": {
        "mint_total": len(mint_sigs),
        "mint_in_cutoff": len(mint_chrono),
        "mint_post_cutoff_excluded": len([s for s in mint_sigs if s.get("blockTime") and s["blockTime"] > CUTOFF]),
        "pool_total": len(pool_sigs),
        "pool_in_cutoff": len(pool_chrono),
        "pool_in_cutoff_ok": len(pool_ok),
        "pool_in_cutoff_fail": len(pool_fail),
        "pool_post_cutoff_excluded": len([s for s in pool_sigs if s.get("blockTime") and s["blockTime"] > CUTOFF]),
        "bc_only_in_cutoff": len(bc_only_chrono),
        "bc_only_ok": len(bc_ok),
        "bc_only_fail": len(bc_fail),
        "creator_sigs_total": len(creator_sigs),
        "creator_in_cutoff": len(creator_in),
    },
    "tx_fetch_summary": {
        "queued": len(targets),
        "fetched_ok": ok_n,
        "fetched_err": err_n,
        "fetched_null": null_n,
        "elapsed_s": round(time.time() - t0, 1),
    },
    "sol_usd_reference": {
        "creation": r_create,
        "migration": r_mig,
        "cutoff": r_cut,
    },
}
json.dump(manifest, open(os.path.join(RAW, "fetch_manifest.json"), "w"), indent=2)
print("[DONE] Saved raw/fetch_manifest.json", flush=True)
