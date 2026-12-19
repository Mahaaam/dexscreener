import json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
from solana_rpc import RPC, PUMP_FUN, PUMP_AMM

MINT = "HJBYhpWYxmSQHQjySRvZFDwpN98F9RQPn9tdBQmmpump"
POOL = "2h5bB7R3L6ErrN6CXCaEoW5YEhCkr9c9GG678GKyvnDk"
CREATOR_HINT = "ZXezTa6K1KEtbZwodqu6ScPWraVVdu1Y1AjotR5se5p"
CUTOFF = 1797717360
BASE = "/workspace/solana-intel/research/phase-01/03-SANTARALLY"
RAW = os.path.join(BASE, "raw")
os.makedirs(RAW, exist_ok=True)

rpc = RPC(min_interval=0.45, max_retries=8)
rpc_fast = RPC(min_interval=0.4, max_retries=2)

print("[1] Fetching Mint & Pool account info + Supply...", flush=True)
mint_info = rpc.call("getAccountInfo", [MINT, {"encoding": "jsonParsed"}])
pool_info = rpc.call("getAccountInfo", [POOL, {"encoding": "jsonParsed"}])
supply = rpc.call("getTokenSupply", [MINT])
largest = None
try:
    largest = rpc_fast.call("getTokenLargestAccounts", [MINT])
    print("Largest accounts fetched:", len(largest.get("value", [])), flush=True)
except Exception as e:
    print("getTokenLargestAccounts skipped (RPC limit):", e, flush=True)

with open(os.path.join(RAW, "rpc_identity.json"), "w") as f:
    json.dump({"mint_info": mint_info, "pool_info": pool_info, "largest": largest, "supply": supply}, f, indent=2)

print("Mint owner:", mint_info["value"]["owner"] if mint_info and mint_info.get("value") else None, flush=True)
print("Mint parsed:", json.dumps(mint_info["value"]["data"].get("parsed", {}).get("info", {}))[:300] if mint_info and mint_info.get("value") else None, flush=True)
print("Pool owner:", pool_info["value"]["owner"] if pool_info and pool_info.get("value") else None, flush=True)
print("Supply:", supply["value"], flush=True)

def fetch_all_sigs(addr, label):
    out_path = os.path.join(RAW, f"sigs_{label}.json")
    sigs = []
    before = None
    pages = 0
    while True:
        opts = {"limit": 1000}
        if before:
            opts["before"] = before
        res = rpc.call("getSignaturesForAddress", [addr, opts])
        if not res:
            break
        sigs.extend(res)
        pages += 1
        before = res[-1]["signature"]
        print(f"  [{label}] page {pages}: total={len(sigs)}, oldest_bt={res[-1].get('blockTime')}", flush=True)
        with open(out_path, "w") as f:
            json.dump(sigs, f)
        if len(res) < 1000:
            break
    in_window = [s for s in sigs if (s.get("blockTime") or 0) <= CUTOFF]
    post_cutoff = [s for s in sigs if (s.get("blockTime") or 0) > CUTOFF]
    failed = [s for s in in_window if s.get("err") is not None]
    bts = [s["blockTime"] for s in in_window if s.get("blockTime")]
    print(f"  [{label}] DONE: total={len(sigs)}, <=cutoff={len(in_window)}, >cutoff={len(post_cutoff)}, failed(<=cutoff)={len(failed)}, min_bt={min(bts) if bts else None}, max_bt={max(bts) if bts else None}", flush=True)
    return sigs

print("[2] Signature census for MINT, POOL, CREATOR...", flush=True)
mint_sigs = fetch_all_sigs(MINT, "mint")
pool_sigs = fetch_all_sigs(POOL, "pool")
creator_sigs = fetch_all_sigs(CREATOR_HINT, "creator")

print("[3] Fetching earliest 3 mint txs + earliest 2 pool txs...", flush=True)
earliest_mint = list(reversed(mint_sigs[-3:])) if mint_sigs else []
earliest_pool = list(reversed(pool_sigs[-2:])) if pool_sigs else []
key_txs = {"earliest_mint": [], "earliest_pool": []}
for s in earliest_mint:
    tx = rpc.tx(s["signature"])
    key_txs["earliest_mint"].append({"sig": s["signature"], "blockTime": s.get("blockTime"), "slot": s.get("slot"), "tx": tx})
for s in earliest_pool:
    tx = rpc.tx(s["signature"])
    key_txs["earliest_pool"].append({"sig": s["signature"], "blockTime": s.get("blockTime"), "slot": s.get("slot"), "tx": tx})
with open(os.path.join(RAW, "earliest_key_txs.json"), "w") as f:
    json.dump(key_txs, f)

for label in ("earliest_mint", "earliest_pool"):
    for item in key_txs[label]:
        tx = item["tx"]
        if not tx: continue
        signers = [k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"] if isinstance(k, dict) and k.get("signer")]
        logs = tx.get("meta", {}).get("logMessages", [])
        print(f"  [{label}] {item['sig']} bt={item['blockTime']} slot={item['slot']} signers={signers}", flush=True)
        for l in logs:
            if any(w in l for w in ["Instruction:", "Create", "Migrate", "Initialize", "Burn"]):
                print("    LOG:", l[:120], flush=True)

def fetch_json_retry(url, out_name, retries=4):
    for i in range(retries):
        time.sleep(2.5 * (i + 1))
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode("utf-8", errors="replace")
                with open(os.path.join(RAW, out_name), "w") as f:
                    f.write(body)
                print(f"[API] {out_name}: HTTP 200 ({len(body)} bytes)", flush=True)
                return True
        except Exception as e:
            print(f"[API] {out_name} try {i+1} failed: {e}", flush=True)
    return False

print("[4] Fetching GeckoTerminal & DexScreener endpoints...", flush=True)
fetch_json_retry(f"https://api.dexscreener.com/latest/dex/tokens/{MINT}", "dexscreener_token.json")
fetch_json_retry(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}", "geckoterminal_pool.json")
fetch_json_retry(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}/ohlcv/minute?aggregate=1&limit=1000&before_timestamp={CUTOFF}", "geckoterminal_ohlcv_1m.json")
fetch_json_retry(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}/trades", "geckoterminal_trades.json")
print("CENSUS COMPLETE.", flush=True)
