#!/usr/bin/env python3
"""Step 05v2: Fetch ~1,200 launch-window + stratified full txs with maxSupportedTransactionVersion=1."""
import json, os, sys, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
from solana_rpc import RPC, RPCS

BASE = "/workspace/solana-intel/research/phase-01/01-SixM"
RAW = f"{BASE}/raw"
CREATOR_RECIP = "8torN9gKpYwwwmm9SShYCRUfyChhnWJLJVKTfesJ3eXj"
CUTOFF = 1797717360

rpc = RPC(min_interval=0.22, max_retries=6, max_tx_version=1)

# Check accountInfo on CREATOR_RECIP (wallet vs lock/vesting PDA?)
cr_info = rpc.call("getAccountInfo", [CREATOR_RECIP, {"encoding": "jsonParsed"}])
with open(f"{RAW}/creator_recip_info.json", "w") as f:
    json.dump(cr_info, f, indent=2)
print("CREATOR_RECIP accountInfo:", json.dumps(cr_info.get("value"), indent=2)[:400], flush=True)

bc_sigs = json.load(open(f"{RAW}/sigs_bonding_curve.json"))
pool_sigs = json.load(open(f"{RAW}/sigs_pumpswap_pool.json"))

bc_ok = sorted([s for s in bc_sigs if (s.get("blockTime") or 0) <= CUTOFF and s.get("err") is None], key=lambda x: (x["slot"], x["signature"]))
bc_err = sorted([s for s in bc_sigs if (s.get("blockTime") or 0) <= CUTOFF and s.get("err") is not None], key=lambda x: (x["slot"], x["signature"]))
pool_ok = sorted([s for s in pool_sigs if (s.get("blockTime") or 0) <= CUTOFF and s.get("err") is None], key=lambda x: (x["slot"], x["signature"]))
pool_err = sorted([s for s in pool_sigs if (s.get("blockTime") or 0) <= CUTOFF and s.get("err") is not None], key=lambda x: (x["slot"], x["signature"]))

targets = {}
# BC: first 200 ok, last 50 pre-grad ok, 150 stratified ok, 20 err
for s in bc_ok[:200]:
    targets[s["signature"]] = "BC_EARLY_OK"
bc_pre = [s for s in bc_ok if (s.get("blockTime") or 0) <= 1797705666]
for s in bc_pre[-50:]:
    targets.setdefault(s["signature"], "BC_PREGRAD_OK")
step = max(1, len(bc_ok) // 150)
for s in bc_ok[::step][:150]:
    targets.setdefault(s["signature"], "BC_STRAT_OK")
step_e = max(1, len(bc_err) // 20)
for s in bc_err[::step_e][:20]:
    targets.setdefault(s["signature"], "BC_ERR_SAMPLE")

# Pool: first 250 ok, 2-3 per minute across all 196 minutes (~500), 30 err
for s in pool_ok[:250]:
    targets[s["signature"]] = "POOL_EARLY_OK"
by_min = {}
for s in pool_ok:
    m = (s.get("blockTime") or 0) // 60
    by_min.setdefault(m, []).append(s)
for m, lst in sorted(by_min.items()):
    k = min(3, len(lst))
    if k == 1:
        targets.setdefault(lst[0]["signature"], "POOL_MIN_STRAT_OK")
    else:
        for idx in [int(i * (len(lst) - 1) / (k - 1)) for i in range(k)]:
            targets.setdefault(lst[idx]["signature"], "POOL_MIN_STRAT_OK")
step_pe = max(1, len(pool_err) // 30)
for s in pool_err[::step_pe][:30]:
    targets.setdefault(s["signature"], "POOL_ERR_SAMPLE")

out_path = f"{RAW}/tx_full_sample.jsonl"
# Keep only already-successful v0/v1 fetches; re-fetch any previous errors (like -32015)
good_lines = []
done = set()
if os.path.exists(out_path):
    with open(out_path) as f:
        for line in f:
            if not line.strip(): continue
            try:
                d = json.loads(line)
                if d.get("result") is not None:
                    done.add(d["signature"])
                    good_lines.append(line)
            except Exception:
                pass
    with open(out_path, "w") as f:
        for l in good_lines:
            f.write(l)

todo = [(sig, tag) for sig, tag in targets.items() if sig not in done]
print(f"Target={len(targets)}, already_ok={len(done)}, todo={len(todo)}", flush=True)

write_lock = threading.Lock()
counter = {"ok": 0, "null": 0, "err": 0}
ep_idx = [0]
ep_lock = threading.Lock()

def fetch_one(sig_tag):
    sig, tag = sig_tag
    body = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "getTransaction",
        "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "finalized"}]
    }).encode()
    last_err = None
    for a in range(5):
        with ep_lock:
            ep = RPCS[ep_idx[0] % len(RPCS)]
            ep_idx[0] += 1
        time.sleep(0.06 if a == 0 else min(10, 0.7 * (2 ** a)))
        try:
            req = urllib.request.Request(ep, body, {"Content-Type": "application/json", "User-Agent": "solana-intel-research"})
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.loads(r.read())
            if "error" in d:
                last_err = str(d["error"])
                continue
            return {"signature": sig, "tag": tag, "result": d.get("result"), "error": None}
        except Exception as e:
            last_err = str(e)
    return {"signature": sig, "tag": tag, "result": None, "error": last_err}

t0 = time.time()
with open(out_path, "a") as out_f:
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_one, item) for item in todo]
        for idx, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            with write_lock:
                out_f.write(json.dumps(rec) + "\n")
                if rec["result"] is not None: counter["ok"] += 1
                elif rec["error"]: counter["err"] += 1
                else: counter["null"] += 1
                if idx % 200 == 0 or idx == len(todo):
                    out_f.flush()
                    print(f"  Progress {idx}/{len(todo)} ({time.time()-t0:.1f}s): ok={counter['ok']}, null={counter['null']}, err={counter['err']}", flush=True)

print("STEP 05v2 DONE!", flush=True)
