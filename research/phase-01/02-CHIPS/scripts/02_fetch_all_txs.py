#!/usr/bin/env python3
"""Step 2: Polite, resumable, 100% on-chain transaction downloader for CHIPS (maxSupportedTransactionVersion=1).
Stores full forensic transaction records in gzipped partitions (<25MB each) under raw/tx_parts/."""
import gzip, json, os, sys, threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = "/workspace/solana-intel/research/phase-01/02-CHIPS"
RAW = os.path.join(BASE, "raw")
PARTS = os.path.join(RAW, "tx_parts")
os.makedirs(PARTS, exist_ok=True)

EP_PRIMARY = "https://solana-rpc.publicnode.com"
EP_FALLBACK = "https://api.mainnet-beta.solana.com"

census = json.load(open(os.path.join(RAW, "unique_sigs_census.json")))
ok_records = [s for s in census["signatures"] if s["err"] is None]
print(f"Target successful txs <= cutoff: {len(ok_records)}", flush=True)

# Check already-fetched signatures across existing parts
done_sigs = set()
existing_parts = sorted([f for f in os.listdir(PARTS) if f.endswith(".jsonl.gz")])
for fn in existing_parts:
    with gzip.open(os.path.join(PARTS, fn), "rt", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    done_sigs.add(json.loads(line)["sig"])
                except Exception:
                    pass
print(f"Already cached: {len(done_sigs)}", flush=True)

todo = [r for r in ok_records if r["signature"] not in done_sigs]
print(f"Remaining to fetch: {len(todo)}", flush=True)

def compact_tx(sig, tx, meta_src):
    if tx is None:
        return {"sig": sig, "null_tx": True, "sources": meta_src}
    m = tx.get("meta") or {}
    msg = (tx.get("transaction") or {}).get("message") or {}
    # Keep all forensic fields needed for Independent Review 01
    return {
        "sig": sig,
        "slot": tx.get("slot"),
        "blockTime": tx.get("blockTime"),
        "version": tx.get("version"),
        "sources": meta_src,
        "signatures": (tx.get("transaction") or {}).get("signatures"),
        "accountKeys": msg.get("accountKeys"),
        "instructions": msg.get("instructions"),
        "err": m.get("err"),
        "fee": m.get("fee"),
        "preBalances": m.get("preBalances"),
        "postBalances": m.get("postBalances"),
        "preTokenBalances": m.get("preTokenBalances"),
        "postTokenBalances": m.get("postTokenBalances"),
        "innerInstructions": m.get("innerInstructions"),
        "logMessages": m.get("logMessages"),
        "loadedAddresses": m.get("loadedAddresses"),
    }

errors = []
lock = threading.Lock()
rate_pause_until = 0.0

def fetch_one(rec):
    global rate_pause_until
    sig = rec["signature"]
    body = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "getTransaction",
        "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "finalized"}]
    }).encode()
    last_err = None
    for attempt in range(8):
        now = time.time()
        if now < rate_pause_until:
            time.sleep(rate_pause_until - now)
        ep = EP_PRIMARY if attempt < 6 else EP_FALLBACK
        try:
            req = urllib.request.Request(ep, body, {"Content-Type": "application/json", "User-Agent": "solana-intel-chips"})
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.loads(r.read())
            if "error" in d:
                last_err = d["error"]
                code = d["error"].get("code")
                if code in (-32005, 429, -32429):
                    with lock:
                        rate_pause_until = max(rate_pause_until, time.time() + min(10.0, 1.0 * (attempt + 1)))
                    time.sleep(min(10.0, 1.0 * (attempt + 1)))
                    continue
                return sig, None, f"rpc_error:{d['error']}", rec["sources"]
            return sig, d.get("result"), None, rec["sources"]
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}"
            if e.code == 429:
                with lock:
                    rate_pause_until = max(rate_pause_until, time.time() + min(12.0, 1.5 * (attempt + 1)))
            time.sleep(min(12.0, 1.2 * (attempt + 1)))
        except Exception as e:
            last_err = str(e)
            time.sleep(min(10.0, 1.0 * (attempt + 1)))
    return sig, None, f"failed_after_retries:{last_err}", rec["sources"]

PART_SIZE = 5000
part_idx = len(existing_parts)
buf = []
fetched = 0
null_cnt = 0
err_cnt = 0
t0 = time.time()

def flush_part(items, idx):
    path = os.path.join(PARTS, f"part_{idx:03d}.jsonl.gz")
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=6) as f:
        for obj in items:
            f.write(json.dumps(obj, separators=(",", ":")) + "\n")
    sz = os.path.getsize(path) / (1024 * 1024)
    print(f"  [FLUSH] {os.path.basename(path)}: {len(items)} txs ({sz:.2f} MB)", flush=True)

CHUNK = 500
with ThreadPoolExecutor(max_workers=10) as ex:
    for start in range(0, len(todo), CHUNK):
        batch = todo[start:start + CHUNK]
        futs = [ex.submit(fetch_one, r) for r in batch]
        for fut in as_completed(futs):
            sig, tx, err, srcs = fut.result()
            fetched += 1
            if err:
                err_cnt += 1
                errors.append({"sig": sig, "error": err, "sources": srcs})
            else:
                if tx is None:
                    null_cnt += 1
                buf.append(compact_tx(sig, tx, srcs))
            if len(buf) >= PART_SIZE:
                flush_part(buf, part_idx)
                part_idx += 1
                buf = []
        elapsed = time.time() - t0
        rate = fetched / max(elapsed, 0.1)
        eta = (len(todo) - fetched) / max(rate, 0.1)
        print(f"Progress: {fetched}/{len(todo)} ({100*fetched/max(len(todo),1):.1f}%) | {rate:.1f} tx/s | ETA {eta:.0f}s | nulls={null_cnt} errs={err_cnt}", flush=True)

if buf:
    flush_part(buf, part_idx)

with open(os.path.join(RAW, "fetch_errors.json"), "w") as f:
    json.dump({"total_target": len(ok_records), "fetched_this_run": fetched, "null_count": null_cnt, "error_count": err_cnt, "errors": errors}, f, indent=2)

print(f"DONE in {time.time()-t0:.1f}s! null={null_cnt}, err={err_cnt}", flush=True)
