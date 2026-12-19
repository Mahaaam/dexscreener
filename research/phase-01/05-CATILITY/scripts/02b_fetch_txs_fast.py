#!/usr/bin/env python3
"""Stage 2b: Fast polite single-request tx fetcher using PublicNode primary + Solana mainnet fallback."""
import json, os, sys, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request, urllib.error

BASE = "/workspace/solana-intel/research/phase-01/05-CATILITY"
RAW = os.path.join(BASE, "raw")
CUTOFF = 1797717360

PRIMARY = "https://solana-rpc.publicnode.com"
FALLBACK = "https://api.mainnet-beta.solana.com"
UA = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 solana-intel-research"}

# Load signature lists
mint_sigs = json.load(open(os.path.join(RAW, "sigs_mint.json")))
pool_sigs = json.load(open(os.path.join(RAW, "sigs_pool.json")))
bc_sigs = json.load(open(os.path.join(RAW, "sigs_bonding_curve.json")))["signatures"]
cr_sigs = json.load(open(os.path.join(RAW, "sigs_creator.json")))["signatures"]

sig_meta = {}
for src, lst in [("mint", mint_sigs), ("pool", pool_sigs), ("bonding_curve", bc_sigs)]:
    for s in lst:
        sig = s["signature"]
        bt = s.get("blockTime")
        if bt is not None and bt > CUTOFF:
            continue
        if sig not in sig_meta:
            sig_meta[sig] = {"signature": sig, "blockTime": bt, "slot": s.get("slot"), "err": s.get("err"), "sources": [src]}
        elif src not in sig_meta[sig]["sources"]:
            sig_meta[sig]["sources"].append(src)

creator_extra = []
for s in cr_sigs:
    bt = s.get("blockTime")
    if bt is not None and bt > CUTOFF:
        continue
    if s["signature"] not in sig_meta:
        creator_extra.append(s["signature"])

cache_path = os.path.join(RAW, "tx_cache.jsonl")
have = set()
if os.path.exists(cache_path):
    with open(cache_path) as f:
        for line in f:
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
                if obj.get("tx") is not None:
                    have.add(obj["signature"])
            except Exception:
                pass

succeeded_sigs = [v["signature"] for v in sorted(sig_meta.values(), key=lambda x: (x["slot"] or 0)) if v["err"] is None]
# Fetch ALL succeeded token txs (3,932) + ALL creator extra pre-cutoff txs (324) = 4,256 txs!
to_fetch = [s for s in succeeded_sigs if s not in have] + [s for s in creator_extra if s not in have]
print(f"Already have {len(have)} valid txs. Fetching {len(to_fetch)} txs (all {len(succeeded_sigs)} succeeded token txs + {len(creator_extra)} creator extra txs)...", flush=True)

lock = threading.Lock()
stats = {"ok": 0, "null": 0, "err": 0, "done": 0}
t0 = time.time()

def fetch_one(sig):
    body = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "getTransaction",
        "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0, "commitment": "finalized"}]
    }).encode()
    last_err = None
    for a in range(6):
        ep = PRIMARY if a % 2 == 0 else FALLBACK
        try:
            req = urllib.request.Request(ep, body, UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.loads(r.read())
            if "error" in d:
                last_err = d["error"]
                time.sleep(min(10, 0.8 * (1.8 ** a)))
                continue
            return sig, d.get("result"), None
        except Exception as e:
            last_err = str(e)
            time.sleep(min(10, 0.8 * (1.8 ** a)))
    return sig, None, last_err

with open(cache_path, "a") as out_f:
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_one, sig) for sig in to_fetch]
        for fut in as_completed(futs):
            sig, tx, err = fut.result()
            with lock:
                if tx is not None:
                    out_f.write(json.dumps({"signature": sig, "tx": tx}) + "\n")
                    stats["ok"] += 1
                else:
                    out_f.write(json.dumps({"signature": sig, "tx": None, "fetch_error": err}) + "\n")
                    if err is None:
                        stats["null"] += 1
                    else:
                        stats["err"] += 1
                stats["done"] += 1
                if stats["done"] % 250 == 0 or stats["done"] == len(to_fetch):
                    out_f.flush()
                    el = time.time() - t0
                    rate = stats["done"] / max(el, 0.1)
                    print(f"  Progress: {stats['done']}/{len(to_fetch)} ok={stats['ok']} null={stats['null']} err={stats['err']} ({rate:.1f} tx/s, {el:.0f}s)", flush=True)

print(f"DONE: {stats}, elapsed={time.time()-t0:.1f}s", flush=True)
