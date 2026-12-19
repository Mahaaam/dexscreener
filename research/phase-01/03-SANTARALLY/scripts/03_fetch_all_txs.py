import concurrent.futures, json, os, sys, threading, time, urllib.request, urllib.error

BASE = "/workspace/solana-intel/research/phase-01/03-SANTARALLY"
RAW = os.path.join(BASE, "raw")
CUTOFF = 1797717360
CREATION_TS = 1797707400
PRIMARY_EP = "https://solana-rpc.publicnode.com"
FALLBACK_EP = "https://api.mainnet-beta.solana.com"

mint_sigs = json.load(open(os.path.join(RAW, "sigs_mint.json")))
pool_sigs = json.load(open(os.path.join(RAW, "sigs_pool.json")))
bc_sigs = json.load(open(os.path.join(RAW, "sigs_bonding_curve.json")))
creator_sigs = json.load(open(os.path.join(RAW, "sigs_creator.json")))

sig_meta = {}
def add_sigs(lst, src):
    for s in lst:
        sig = s["signature"]
        bt = s.get("blockTime") or 0
        if bt > CUTOFF:
            continue
        if sig not in sig_meta:
            sig_meta[sig] = {"signature": sig, "blockTime": bt, "slot": s.get("slot"), "err": s.get("err"), "sources": [src]}
        elif src not in sig_meta[sig]["sources"]:
            sig_meta[sig]["sources"].append(src)

add_sigs(mint_sigs, "mint")
add_sigs(pool_sigs, "pool")
add_sigs(bc_sigs, "bonding_curve")
creator_window = [s for s in creator_sigs if (CREATION_TS - 86400) <= (s.get("blockTime") or 0) <= CUTOFF]
add_sigs(creator_window, "creator_24h")

all_sigs = sorted(sig_meta.values(), key=lambda x: (x["blockTime"], x["slot"] or 0, x["signature"]))

cache_path = os.path.join(RAW, "tx_cache.jsonl")
already = set()
if os.path.exists(cache_path):
    with open(cache_path) as f:
        for line in f:
            if not line.strip(): continue
            try:
                obj = json.loads(line)
                if obj.get("sig") and obj.get("tx") is not None:
                    already.add(obj["sig"])
            except Exception:
                pass

tier1 = [s["signature"] for s in all_sigs if s["signature"] not in already and ("bonding_curve" in s["sources"] or "creator_24h" in s["sources"] or "pool" not in s["sources"])]
tier1_set = set(tier1)
tier2 = [s["signature"] for s in all_sigs if s["signature"] not in already and s["signature"] not in tier1_set and s["err"] is None]
tier3 = [s["signature"] for s in all_sigs if s["signature"] not in already and s["signature"] not in tier1_set and s["err"] is not None]
queue = tier1 + tier2 + tier3
print(f"[START] already={len(already)}, queue={len(queue)} (tier1={len(tier1)}, tier2={len(tier2)}, tier3={len(tier3)})", flush=True)

lock = threading.Lock()
stats = {"done": 0, "ok": 0, "null": 0, "err": 0, "t0": time.time()}
out_f = open(cache_path, "a")

def fetch_one(sig):
    payload = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getTransaction",
        "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "finalized"}]
    }).encode()
    for attempt in range(7):
        ep = PRIMARY_EP if attempt < 5 else FALLBACK_EP
        try:
            req = urllib.request.Request(ep, payload, {"Content-Type": "application/json", "User-Agent": "solana-intel-research"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read())
            if "error" in d:
                code = d["error"].get("code")
                if code in (-32005, 429, -32429):
                    time.sleep(min(15, 0.8 * (2 ** attempt)))
                    continue
                if code == -32015:
                    # Auto-bump tx version
                    payload2 = json.dumps({
                        "jsonrpc": "2.0", "id": 1, "method": "getTransaction",
                        "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 2, "commitment": "finalized"}]
                    }).encode()
                    req2 = urllib.request.Request(ep, payload2, {"Content-Type": "application/json", "User-Agent": "solana-intel-research"})
                    with urllib.request.urlopen(req2, timeout=30) as r2:
                        d2 = json.loads(r2.read())
                    return (sig, d2.get("result"), d2.get("error"))
                return (sig, None, d["error"])
            return (sig, d.get("result"), None)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(min(15, 1.0 * (2 ** attempt)))
            else:
                time.sleep(min(10, 0.6 * (2 ** attempt)))
        except Exception as e:
            time.sleep(min(10, 0.6 * (2 ** attempt)))
    return (sig, None, {"message": "failed_after_retries"})

# Use 6 workers with gentle pacing (~25-35 tx/s on publicnode)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    for sig, tx, err in ex.map(fetch_one, queue):
        with lock:
            stats["done"] += 1
            if tx is not None:
                stats["ok"] += 1
                out_f.write(json.dumps({"sig": sig, "tx": tx}) + "\n")
            elif err is None:
                stats["null"] += 1
                out_f.write(json.dumps({"sig": sig, "tx": None, "status": "NULL_OR_MISSING"}) + "\n")
            else:
                stats["err"] += 1
                out_f.write(json.dumps({"sig": sig, "tx": None, "err": err}) + "\n")
            if stats["done"] % 500 == 0 or stats["done"] == len(queue):
                out_f.flush()
                el = time.time() - stats["t0"]
                rate = stats["done"] / max(el, 0.1)
                eta = (len(queue) - stats["done"]) / max(rate, 0.1)
                print(f"[PROGRESS] {stats['done']}/{len(queue)} (ok={stats['ok']}, null={stats['null']}, err={stats['err']}) | {rate:.1f} tx/s | ETA {eta:.0f}s", flush=True)

out_f.flush()
out_f.close()
print(f"[COMPLETE] done={stats['done']}, ok={stats['ok']}, null={stats['null']}, err={stats['err']}, elapsed={time.time()-stats['t0']:.1f}s", flush=True)
