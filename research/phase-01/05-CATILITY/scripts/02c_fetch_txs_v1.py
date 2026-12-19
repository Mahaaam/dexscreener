#!/usr/bin/env python3
"""Stage 2c: Polite, reliable single-request tx fetcher using maxSupportedTransactionVersion=1."""
import json, os, sys, time, urllib.request, urllib.error

BASE = "/workspace/solana-intel/research/phase-01/05-CATILITY"
RAW = os.path.join(BASE, "raw")
CUTOFF = 1797717360

EPS = [
    "https://solana-rpc.publicnode.com",
    "https://api.mainnet-beta.solana.com",
]
UA = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 solana-intel-research"}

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
            if not line.strip(): continue
            try:
                obj = json.loads(line)
                if obj.get("tx") is not None:
                    have.add(obj["signature"])
            except Exception:
                pass

succeeded_sigs = [v["signature"] for v in sorted(sig_meta.values(), key=lambda x: (x["slot"] or 0)) if v["err"] is None]
# Priority: (1) Creation + first 100 + migration + pool txs, (2) remaining succeeded token txs, (3) creator extra txs
to_fetch = [s for s in succeeded_sigs if s not in have] + [s for s in creator_extra if s not in have]
print(f"Have {len(have)} valid txs. Fetching {len(to_fetch)} txs with maxSupportedTransactionVersion=1...", flush=True)

ep_idx = 0
stats = {"ok": 0, "null": 0, "err": 0, "done": 0}
t0 = time.time()

def fetch_one(sig):
    global ep_idx
    body = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "getTransaction",
        "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "finalized"}]
    }).encode()
    last_err = None
    for a in range(8):
        ep = EPS[ep_idx % len(EPS)]
        try:
            req = urllib.request.Request(ep, body, UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.loads(r.read())
            if "error" in d:
                last_err = d["error"]
                code = d["error"].get("code")
                if code == -32015:
                    # Try version 2 just in case
                    body2 = json.dumps({
                        "jsonrpc": "2.0", "id": 1, "method": "getTransaction",
                        "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 2, "commitment": "finalized"}]
                    }).encode()
                    req2 = urllib.request.Request(ep, body2, UA)
                    with urllib.request.urlopen(req2, timeout=25) as r2:
                        d2 = json.loads(r2.read())
                    if "result" in d2:
                        return d2["result"], None
                ep_idx += 1
                time.sleep(min(12, 1.0 * (1.6 ** a)))
                continue
            return d.get("result"), None
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}: {e.reason}"
            ep_idx += 1
            time.sleep(min(12, 1.2 * (1.6 ** a)))
        except Exception as e:
            last_err = str(e)
            ep_idx += 1
            time.sleep(min(12, 1.0 * (1.6 ** a)))
    return None, last_err

with open(cache_path, "a") as out_f:
    for sig in to_fetch:
        tx, err = fetch_one(sig)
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
        time.sleep(0.12)
        if stats["done"] % 100 == 0 or stats["done"] == len(to_fetch):
            out_f.flush()
            el = time.time() - t0
            rate = stats["done"] / max(el, 0.1)
            print(f"  Progress: {stats['done']}/{len(to_fetch)} ok={stats['ok']} null={stats['null']} err={stats['err']} ({rate:.1f} tx/s, {el:.0f}s)", flush=True)

print(f"DONE: {stats}, elapsed={time.time()-t0:.1f}s", flush=True)
