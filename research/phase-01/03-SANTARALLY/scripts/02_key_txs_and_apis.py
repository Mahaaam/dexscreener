import json, os, sys, time, urllib.request
sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
from solana_rpc import RPC

MINT = "HJBYhpWYxmSQHQjySRvZFDwpN98F9RQPn9tdBQmmpump"
POOL = "2h5bB7R3L6ErrN6CXCaEoW5YEhCkr9c9GG678GKyvnDk"
CUTOFF = 1797717360
RAW = "/workspace/solana-intel/research/phase-01/03-SANTARALLY/raw"

rpc = RPC(min_interval=0.4, max_retries=8)
def get_tx_v1(sig):
    return rpc.call("getTransaction", [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "finalized"}])

mint_sigs = json.load(open(os.path.join(RAW, "sigs_mint.json")))
pool_sigs = json.load(open(os.path.join(RAW, "sigs_pool.json")))

print(f"Loaded mint_sigs={len(mint_sigs)}, pool_sigs={len(pool_sigs)}", flush=True)

earliest_mint = list(reversed(mint_sigs[-5:]))
earliest_pool = list(reversed(pool_sigs[-3:]))
key_txs = {"earliest_mint": [], "earliest_pool": []}

for s in earliest_mint:
    tx = get_tx_v1(s["signature"])
    key_txs["earliest_mint"].append({"sig": s["signature"], "blockTime": s.get("blockTime"), "slot": s.get("slot"), "err": s.get("err"), "tx": tx})
for s in earliest_pool:
    tx = get_tx_v1(s["signature"])
    key_txs["earliest_pool"].append({"sig": s["signature"], "blockTime": s.get("blockTime"), "slot": s.get("slot"), "err": s.get("err"), "tx": tx})

with open(os.path.join(RAW, "earliest_key_txs.json"), "w") as f:
    json.dump(key_txs, f)

for label in ("earliest_mint", "earliest_pool"):
    print(f"\n=== {label} ===", flush=True)
    for item in key_txs[label]:
        tx = item["tx"]
        if not tx:
            print(f"  {item['sig']} -> NULL tx")
            continue
        signers = [k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"] if isinstance(k, dict) and k.get("signer")]
        logs = tx.get("meta", {}).get("logMessages", [])
        pre_tb = tx.get("meta", {}).get("preTokenBalances") or []
        post_tb = tx.get("meta", {}).get("postTokenBalances") or []
        owners = sorted({b.get("owner") for b in pre_tb + post_tb if b.get("mint") == MINT and b.get("owner")})
        print(f"  {item['sig']} bt={item['blockTime']} slot={item['slot']} ver={tx.get('version')} err={item['err']} signers={signers}")
        print(f"    mint owners in tx: {owners}")
        for l in logs:
            if any(w in l for w in ["Instruction:", "Create", "Migrate", "Initialize", "Burn", "Buy", "Sell", "Program 6EF8", "Program pAMM"]):
                print("    LOG:", l[:130])

# Also fetch GeckoTerminal OHLCV & Pool + DexScreener
def fetch_json_retry(url, out_name, retries=3):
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

fetch_json_retry(f"https://api.dexscreener.com/latest/dex/tokens/{MINT}", "dexscreener_token.json")
fetch_json_retry(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}", "geckoterminal_pool.json")
fetch_json_retry(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}/ohlcv/minute?aggregate=1&limit=1000&before_timestamp={CUTOFF}", "geckoterminal_ohlcv_1m.json")
