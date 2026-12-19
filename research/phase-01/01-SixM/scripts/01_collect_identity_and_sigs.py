#!/usr/bin/env python3
"""Step 01: On-chain identity, GeckoTerminal OHLCV, SOL/USD candles, and complete signature census."""
import json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
from solana_rpc import RPC
from sol_price import fetch_range

BASE = "/workspace/solana-intel/research/phase-01/01-SixM"
RAW = f"{BASE}/raw"
os.makedirs(RAW, exist_ok=True)

MINT = "HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump"
BONDING_CURVE = "HgrfaPJm1Mjp1q4BbhGmC3hNMZXkDp39kDGvq8YaHMya"
POOL = "5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts"
CREATOR = "G5qPNJkmgu4eKUTQuwgNicCxPBmKwk6uwMkpvobXrhCp"
CUTOFF = 1797717360

rpc = RPC(min_interval=0.5, max_retries=8)

def safe_rpc(method, params, retries=4):
    r = RPC(min_interval=0.5, max_retries=retries)
    try:
        return r.call(method, params)
    except Exception as e:
        print(f"  WARN {method} failed: {e}", flush=True)
        return None

# 1. On-chain account info + largest accounts
print("[1] Fetching on-chain account info...", flush=True)
mint_info = safe_rpc("getAccountInfo", [MINT, {"encoding": "jsonParsed"}], retries=6)
bc_info = safe_rpc("getAccountInfo", [BONDING_CURVE, {"encoding": "jsonParsed"}], retries=6)
pool_info = safe_rpc("getAccountInfo", [POOL, {"encoding": "jsonParsed"}], retries=6)
supply = safe_rpc("getTokenSupply", [MINT], retries=6)
largest = safe_rpc("getTokenLargestAccounts", [MINT], retries=3)

top_owners = {}
if largest and largest.get("value"):
    top_addrs = [a["address"] for a in largest["value"]]
    mult = safe_rpc("getMultipleAccounts", [top_addrs, {"encoding": "jsonParsed"}], retries=4)
    if mult and mult.get("value"):
        for addr, acc in zip(top_addrs, mult["value"]):
            if acc and isinstance(acc.get("data"), dict):
                top_owners[addr] = acc["data"].get("parsed", {}).get("info", {})

onchain_identity = {
    "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "mint_info": mint_info,
    "bonding_curve_info": bc_info,
    "pool_info": pool_info,
    "token_supply": supply,
    "largest_accounts": largest,
    "largest_accounts_parsed": top_owners,
}
with open(f"{RAW}/onchain_identity.json", "w") as f:
    json.dump(onchain_identity, f, indent=2)
print("  Saved onchain_identity.json; mint ok:", mint_info is not None, "largest ok:", largest is not None, flush=True)

# 2. Fetch IPFS metadata
uri = "https://ipfs.io/ipfs/bafkreigr7s5fnaqmiazmgpcddfapcktpjr3sdtpfjnbem64e5sjayikupy"
try:
    req = urllib.request.Request(uri, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        meta_json = json.loads(r.read())
    with open(f"{RAW}/ipfs_metadata.json", "w") as f:
        json.dump(meta_json, f, indent=2)
    print("  IPFS metadata:", json.dumps(meta_json)[:350], flush=True)
except Exception as e:
    print("  IPFS fetch failed:", e, flush=True)

# 3. Historical SOL/USD 1-minute candles (from 1797703000 to 1797718000)
print("[2] Fetching SOL/USD 1m candles...", flush=True)
sol_cache = fetch_range(1797703000, 1797718000)
print(f"  SOL/USD cache has {len(sol_cache)} minute entries", flush=True)

# 4. GeckoTerminal pool + OHLCV (with polite retry)
print("[3] Fetching GeckoTerminal pool + 1m OHLCV...", flush=True)
def fetch_gecko(url, out_path):
    for a in range(6):
        time.sleep(3.5 + a * 3)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=25) as r:
                data = r.read().decode()
            with open(out_path, "w") as f:
                f.write(data)
            return json.loads(data)
        except Exception as e:
            print(f"  Gecko retry {a+1}: {e}", flush=True)
    return None

gp = fetch_gecko(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}", f"{RAW}/geckoterminal_pool.json")
go = fetch_gecko(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}/ohlcv/minute?aggregate=1&limit=1000&before_timestamp={CUTOFF}", f"{RAW}/geckoterminal_ohlcv_1m.json")
if go:
    ol = go.get("data", {}).get("attributes", {}).get("ohlcv_list", [])
    print(f"  Gecko OHLCV rows: {len(ol)}", flush=True)

# 5. Complete signature census
def collect_sigs(label, addr, out_path):
    print(f"[4] Collecting signatures for {label} ({addr})...", flush=True)
    sigs = []
    for s in rpc.signatures(addr, limit=1000, max_pages=100):
        sigs.append(s)
        if len(sigs) % 5000 == 0:
            print(f"  {label}: {len(sigs)} sigs so far (oldest blockTime={s.get('blockTime')})", flush=True)
    with open(out_path, "w") as f:
        json.dump(sigs, f)
    in_cutoff = [s for s in sigs if (s.get("blockTime") or 0) <= CUTOFF]
    post_cutoff = [s for s in sigs if (s.get("blockTime") or 0) > CUTOFF]
    err_in = [s for s in in_cutoff if s.get("err") is not None]
    bt_min = min((s["blockTime"] for s in in_cutoff if s.get("blockTime")), default=None)
    bt_max = max((s["blockTime"] for s in in_cutoff if s.get("blockTime")), default=None)
    print(f"  {label} DONE: total={len(sigs)}, <=cutoff={len(in_cutoff)}, >cutoff={len(post_cutoff)}, err_in_cutoff={len(err_in)}, range=[{bt_min}, {bt_max}]", flush=True)
    return sigs

bc_sigs = collect_sigs("BONDING_CURVE", BONDING_CURVE, f"{RAW}/sigs_bonding_curve.json")
creator_sigs = collect_sigs("CREATOR", CREATOR, f"{RAW}/sigs_creator.json")
pool_sigs = collect_sigs("PUMPSWAP_POOL", POOL, f"{RAW}/sigs_pumpswap_pool.json")

print("ALL STEP 01 DONE!", flush=True)
