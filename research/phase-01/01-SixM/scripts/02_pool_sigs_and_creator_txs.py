#!/usr/bin/env python3
"""Step 02: Finish PumpSwap pool signature pagination to creation + fetch all 86 creator txs + census summary."""
import json, os, sys, time, urllib.request, urllib.error
from collections import Counter

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
from solana_rpc import RPC, RPCS

BASE = "/workspace/solana-intel/research/phase-01/01-SixM"
RAW = f"{BASE}/raw"
POOL = "5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts"
CUTOFF = 1797717360

rpc = RPC(min_interval=0.30, max_retries=8)

# 1. Finish paginating PumpSwap Pool signatures
pool_sigs = json.load(open(f"{RAW}/sigs_pumpswap_pool.json"))
pm = json.load(open(f"{RAW}/pagination_meta.json"))
if not pm.get("pool_pagination_complete"):
    before = pool_sigs[-1]["signature"]
    pages = pm.get("pool_pages", 0)
    complete = False
    while pages < 350:
        res = rpc.call("getSignaturesForAddress", [POOL, {"limit": 1000, "before": before}])
        if not res:
            complete = True
            break
        pool_sigs.extend(res)
        before = res[-1]["signature"]
        pages += 1
        if pages % 10 == 0:
            print(f"  POOL page {pages}: {len(pool_sigs)} sigs, oldest bt={res[-1].get('blockTime')}", flush=True)
        if len(res) < 1000:
            complete = True
            break
    with open(f"{RAW}/sigs_pumpswap_pool.json", "w") as f:
        json.dump(pool_sigs, f)
    pm["pool_pages"] = pages
    pm["pool_pagination_complete"] = complete
    pm["pool_total_sigs"] = len(pool_sigs)
    with open(f"{RAW}/pagination_meta.json", "w") as f:
        json.dump(pm, f, indent=2)
    print(f"POOL PAGINATION DONE: pages={pages}, complete={complete}, total={len(pool_sigs)}", flush=True)

# 2. Census breakdown
bc_sigs = json.load(open(f"{RAW}/sigs_bonding_curve.json"))
cr_sigs = json.load(open(f"{RAW}/sigs_creator.json"))

def summarize(name, sigs):
    inc = [s for s in sigs if (s.get("blockTime") or 0) <= CUTOFF]
    post = [s for s in sigs if (s.get("blockTime") or 0) > CUTOFF]
    ok = [s for s in inc if s.get("err") is None]
    err = [s for s in inc if s.get("err") is not None]
    bts = [s["blockTime"] for s in inc if s.get("blockTime")]
    print(f"=== {name} ===")
    print(f"  total={len(sigs)}, <=cutoff={len(inc)}, >cutoff={len(post)}, ok={len(ok)}, err={len(err)}")
    if bts:
        print(f"  time_range=[{min(bts)}, {max(bts)}] ({max(bts)-min(bts)}s)")
        # Show earliest 3 ok sigs
        ok_sorted = sorted(ok, key=lambda x: (x["slot"], x["signature"]))
        for s in ok_sorted[:3]:
            print(f"  earliest_ok: slot={s['slot']} bt={s['blockTime']} sig={s['signature']}")
        # Bucket by 10-min intervals
        b_ok = Counter((s["blockTime"] // 600) * 600 for s in ok if s.get("blockTime"))
        b_err = Counter((s["blockTime"] // 600) * 600 for s in err if s.get("blockTime"))
        for k in sorted(set(b_ok) | set(b_err))[:15]:
            print(f"    bin {k}: ok={b_ok[k]}, err={b_err[k]}")

summarize("BONDING_CURVE", bc_sigs)
summarize("PUMPSWAP_POOL", pool_sigs)
summarize("CREATOR", cr_sigs)

# Check bonding curve ok sigs <= 1797705670 (graduation)
bc_pre = [s for s in bc_sigs if (s.get("blockTime") or 0) <= 1797705670]
bc_pre_ok = [s for s in bc_pre if s.get("err") is None]
bc_post = [s for s in bc_sigs if 1797705670 < (s.get("blockTime") or 0) <= CUTOFF]
bc_post_ok = [s for s in bc_post if s.get("err") is None]
print(f"BC pre-grad (<=1797705670): total={len(bc_pre)}, ok={len(bc_pre_ok)}, err={len(bc_pre)-len(bc_pre_ok)}")
print(f"BC post-grad (>1797705670): total={len(bc_post)}, ok={len(bc_post_ok)}, err={len(bc_post)-len(bc_post_ok)}")

# 3. Fetch ALL 86 creator transactions via JSON-RPC batching
def batch_get_txs(sigs_list, out_jsonl, batch_size=10):
    existing = set()
    if os.path.exists(out_jsonl):
        with open(out_jsonl) as f:
            for line in f:
                if line.strip():
                    d = json.loads(line)
                    existing.add(d["signature"])
    todo = [s for s in sigs_list if s not in existing]
    print(f"Fetching {len(todo)} txs into {os.path.basename(out_jsonl)} (already have {len(existing)})...", flush=True)
    ep_idx = 0
    with open(out_jsonl, "a") as out:
        for i in range(0, len(todo), batch_size):
            chunk = todo[i:i+batch_size]
            payload = [
                {"jsonrpc": "2.0", "id": j, "method": "getTransaction",
                 "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0, "commitment": "finalized"}]}
                for j, sig in enumerate(chunk)
            ]
            body = json.dumps(payload).encode()
            ok = False
            for a in range(7):
                ep = RPCS[ep_idx % len(RPCS)]
                ep_idx += 1
                time.sleep(0.45 + a * 1.5)
                try:
                    req = urllib.request.Request(ep, body, {"Content-Type": "application/json", "User-Agent": "solana-intel-research"})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        res = json.loads(r.read())
                    if isinstance(res, list) and len(res) == len(chunk):
                        by_id = {item["id"]: item for item in res}
                        for j, sig in enumerate(chunk):
                            item = by_id.get(j, {})
                            out.write(json.dumps({"signature": sig, "result": item.get("result"), "error": item.get("error")}) + "\n")
                        out.flush()
                        ok = True
                        break
                except Exception as e:
                    if a >= 3:
                        print(f"  batch retry {a+1} err: {e}", flush=True)
            if not ok:
                # Fallback one-by-one
                for sig in chunk:
                    try:
                        tx = rpc.tx(sig)
                        out.write(json.dumps({"signature": sig, "result": tx, "error": None}) + "\n")
                    except Exception as e:
                        out.write(json.dumps({"signature": sig, "result": None, "error": str(e)}) + "\n")
                out.flush()

cr_in = [s["signature"] for s in cr_sigs if (s.get("blockTime") or 0) <= CUTOFF]
batch_get_txs(cr_in, f"{RAW}/tx_creator.jsonl", batch_size=10)
print("STEP 02 DONE!", flush=True)
