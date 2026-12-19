#!/usr/bin/env python3
"""Stage 1: Collect CATILITY identity, external API snapshots, and complete signature census."""
import json, os, sys, time, urllib.request, urllib.error

BASE = "/workspace/solana-intel/research/phase-01/05-CATILITY"
RAW = os.path.join(BASE, "raw")
os.makedirs(RAW, exist_ok=True)

MINT = "Ry9DXCANFh5kkdw2jTWg9fKngqYan1jLjQvqkAbpump"
POOL = "FGEePdKqn2D2b17imvubozte3LFAaLmxVwzPdbrhD664"
CUTOFF = 1797717360
RPCS = [
    "https://solana-rpc.publicnode.com",
    "https://api.mainnet-beta.solana.com",
]
UA = {"User-Agent": "Mozilla/5.0 solana-intel-research"}

rpc_idx = 0
def rpc_call(method, params, retries=8, optional=False):
    global rpc_idx
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last_err = None
    for a in range(retries):
        ep = RPCS[rpc_idx % len(RPCS)]
        try:
            req = urllib.request.Request(ep, body, {"Content-Type": "application/json", **UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read())
            if "error" in d:
                code = d["error"].get("code")
                last_err = d["error"]
                if code in (-32005, 429, -32429, -32016):
                    rpc_idx += 1
                    time.sleep(min(15, 1.5 * (1.6 ** a)))
                    continue
                if optional:
                    return {"error": d["error"]}
                raise RuntimeError(f"RPC error {method}: {d['error']}")
            time.sleep(0.3)
            return d["result"]
        except Exception as e:
            last_err = str(e)
            rpc_idx += 1
            time.sleep(min(15, 1.5 * (1.6 ** a)))
    if optional:
        return {"error": last_err}
    raise RuntimeError(f"RPC {method} failed after {retries} retries: {last_err}")

def fetch_json(url, timeout=30):
    for a in range(5):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return {"ok": True, "status": r.status, "data": json.loads(r.read())}
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and a < 4:
                time.sleep(2.5 * (a + 1))
                continue
            return {"ok": False, "status": e.code, "error": str(e)}
        except Exception as e:
            if a < 4:
                time.sleep(2 * (a + 1))
                continue
            return {"ok": False, "status": None, "error": str(e)}

def get_all_sigs(address, label):
    all_sigs = []
    before = None
    page = 0
    while True:
        opts = {"limit": 1000}
        if before:
            opts["before"] = before
        res = rpc_call("getSignaturesForAddress", [address, opts], retries=10)
        if not res:
            break
        all_sigs.extend(res)
        page += 1
        before = res[-1]["signature"]
        print(f"  [{label}] page {page}: got {len(res)}, total={len(all_sigs)}, oldest_bt={res[-1].get('blockTime')}", flush=True)
        if len(res) < 1000:
            break
    return all_sigs

print("1. Fetching RPC account info & supply...", flush=True)
mint_info = rpc_call("getAccountInfo", [MINT, {"encoding": "jsonParsed"}])
pool_info = rpc_call("getAccountInfo", [POOL, {"encoding": "jsonParsed"}])
supply = rpc_call("getTokenSupply", [MINT])
largest = rpc_call("getTokenLargestAccounts", [MINT], retries=3, optional=True)

with open(os.path.join(RAW, "rpc_identity.json"), "w") as f:
    json.dump({"mint_info": mint_info, "pool_info": pool_info, "largest_accounts": largest, "supply": supply}, f, indent=2)
print("  RPC identity saved. largest_ok:", "value" in (largest or {}), flush=True)

print("2. Fetching external APIs (DexScreener, RugCheck, GeckoTerminal)...", flush=True)
dex_token = fetch_json(f"https://api.dexscreener.com/latest/dex/tokens/{MINT}")
time.sleep(1.0)
dex_orders = fetch_json(f"https://api.dexscreener.com/orders/v1/solana/{MINT}")
time.sleep(1.0)
rugcheck = fetch_json(f"https://api.rugcheck.xyz/v1/tokens/{MINT}/report")
time.sleep(1.5)
gecko_pool = fetch_json(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}?include=base_token,quote_token,dex")
time.sleep(2.2)
gecko_ohlcv = fetch_json(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}/ohlcv/minute?aggregate=1&limit=1000&before_timestamp={CUTOFF}")
time.sleep(2.2)
gecko_trades = fetch_json(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}/trades?trade_volume_in_usd_greater_than=0")

with open(os.path.join(RAW, "external_apis.json"), "w") as f:
    json.dump({
        "dexscreener_token": dex_token,
        "dexscreener_orders": dex_orders,
        "rugcheck": rugcheck,
        "gecko_pool": gecko_pool,
        "gecko_ohlcv": gecko_ohlcv,
        "gecko_trades": gecko_trades,
    }, f, indent=2)

meta_uri = None
if rugcheck.get("ok") and isinstance(rugcheck.get("data"), dict):
    tm = rugcheck["data"].get("tokenMeta") or {}
    meta_uri = tm.get("uri")
if meta_uri:
    print(f"3. Fetching off-chain metadata URI: {meta_uri}", flush=True)
    offchain = fetch_json(meta_uri)
    with open(os.path.join(RAW, "offchain_metadata.json"), "w") as f:
        json.dump({"uri": meta_uri, "result": offchain}, f, indent=2)

print("4. Fetching complete signature census for MINT and POOL...", flush=True)
mint_sigs = get_all_sigs(MINT, "MINT")
pool_sigs = get_all_sigs(POOL, "POOL")

with open(os.path.join(RAW, "sigs_mint.json"), "w") as f:
    json.dump(mint_sigs, f)
with open(os.path.join(RAW, "sigs_pool.json"), "w") as f:
    json.dump(pool_sigs, f)

def sig_stats(sigs):
    pre = [s for s in sigs if (s.get("blockTime") or 0) <= CUTOFF]
    post = [s for s in sigs if (s.get("blockTime") or 0) > CUTOFF]
    failed_pre = [s for s in pre if s.get("err") is not None]
    bts = [s["blockTime"] for s in pre if s.get("blockTime")]
    return {
        "total": len(sigs),
        "pre_cutoff": len(pre),
        "post_cutoff": len(post),
        "failed_pre_cutoff": len(failed_pre),
        "min_bt": min(bts) if bts else None,
        "max_bt": max(bts) if bts else None,
    }

print("=== SUMMARY ===", flush=True)
print("MINT sigs:", json.dumps(sig_stats(mint_sigs)))
print("POOL sigs:", json.dumps(sig_stats(pool_sigs)))
union_pre = {s["signature"] for s in mint_sigs + pool_sigs if (s.get("blockTime") or 0) <= CUTOFF}
print("UNION unique pre-cutoff sigs:", len(union_pre))
print("DexScreener pairs count:", len((dex_token.get("data") or {}).get("pairs") or []) if dex_token.get("ok") else dex_token)
print("DexScreener orders:", json.dumps(dex_orders)[:400])
print("RugCheck ok:", rugcheck.get("ok"), "score:", (rugcheck.get("data") or {}).get("score") if rugcheck.get("ok") else rugcheck.get("status"))
print("Gecko OHLCV count:", len((((gecko_ohlcv.get("data") or {}).get("data") or {}).get("attributes") or {}).get("ohlcv_list") or []) if gecko_ohlcv.get("ok") else gecko_ohlcv.get("status"))
