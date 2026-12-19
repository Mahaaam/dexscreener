#!/usr/bin/env python3
"""SOL-Research-04 (RUCKUS): Complete on-chain data acquisition up to cutoff 1797717360."""
import gzip, json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
import solana_rpc as srpc
import sol_price

MINT = "9uNx3spzxySEvdqaBcVjuB46weTAruskQUKVkxyXpump"
POOL = "2urcbyRgXM94z44ZCmgmUqJULHFkPeQGu4jEoP22M7vW"
CREATOR_HINT = "EArQZbNCTQ8JDHNbCsoFVJK9qESqeiHguGtTSuT8kAXR"
CUTOFF = 1797717360

BASE = "/workspace/solana-intel/research/phase-01/04-RUCKUS"
RAW = os.path.join(BASE, "raw")
os.makedirs(RAW, exist_ok=True)

RPCS = ["https://solana-rpc.publicnode.com", "https://api.mainnet-beta.solana.com"]

class BatchRPC(srpc.RPC):
    def __init__(self):
        super().__init__(endpoints=RPCS, min_interval=0.22, max_retries=10)

    def batch_txs(self, sigs, batch_size=12):
        """Fetch getTransaction in JSON-RPC batches with fallback to smaller batches on 429/error."""
        results = {}
        i = 0
        while i < len(sigs):
            chunk = sigs[i:i+batch_size]
            payload = [
                {
                    "jsonrpc": "2.0",
                    "id": idx,
                    "method": "getTransaction",
                    "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0, "commitment": "finalized"}]
                }
                for idx, sig in enumerate(chunk)
            ]
            body = json.dumps(payload).encode()
            ok = False
            for attempt in range(10):
                ep = self.eps[self.i % len(self.eps)]
                wait = self.min_interval - (time.time() - self._last)
                if wait > 0:
                    time.sleep(wait)
                self._last = time.time()
                self.calls += 1
                try:
                    req = urllib.request.Request(ep, body, {"Content-Type": "application/json", "User-Agent": "solana-intel-research-04"})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        resp = json.loads(r.read())
                    if isinstance(resp, list):
                        missing_in_chunk = []
                        for item in resp:
                            idx = item.get("id")
                            if idx is None or idx >= len(chunk):
                                continue
                            if "error" in item:
                                code = item["error"].get("code")
                                if code in (-32005, 429, -32429):
                                    missing_in_chunk.append(chunk[idx])
                                else:
                                    results[chunk[idx]] = {"_rpc_error": item["error"]}
                            else:
                                results[chunk[idx]] = item.get("result")
                        if not missing_in_chunk:
                            ok = True
                            break
                        else:
                            # retry only missing ones individually or next attempt
                            self.i += 1
                            time.sleep(min(20, 1.5 * (1.7 ** attempt)))
                            # narrow chunk to missing
                            chunk = missing_in_chunk
                            payload = [
                                {
                                    "jsonrpc": "2.0",
                                    "id": idx,
                                    "method": "getTransaction",
                                    "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0, "commitment": "finalized"}]
                                }
                                for idx, sig in enumerate(chunk)
                            ]
                            body = json.dumps(payload).encode()
                            continue
                    elif isinstance(resp, dict) and "error" in resp:
                        self.i += 1
                        time.sleep(min(25, 1.5 * (1.8 ** attempt)))
                        continue
                except Exception as e:
                    self.i += 1
                    time.sleep(min(25, 1.5 * (1.8 ** attempt)))
            if not ok:
                # fallback single calls
                for sig in chunk:
                    if sig not in results:
                        try:
                            results[sig] = self.tx(sig)
                        except Exception as e:
                            results[sig] = {"_rpc_error": str(e)}
            i += batch_size
        return results

rpc = BatchRPC()

print("[1] Fetching account info (Mint, Pool, Largest Accounts)...", flush=True)
mint_info = rpc.call("getAccountInfo", [MINT, {"encoding": "jsonParsed"}])
pool_info = rpc.call("getAccountInfo", [POOL, {"encoding": "jsonParsed"}])
try:
    old_r = rpc.max_retries; rpc.max_retries = 2
    largest_accts = rpc.call("getTokenLargestAccounts", [MINT])
    rpc.max_retries = old_r
except Exception as e:
    rpc.max_retries = 10
    print(f"    WARN getTokenLargestAccounts failed: {e}", flush=True)
    largest_accts = {"error": str(e)}
token_supply = rpc.call("getTokenSupply", [MINT])

# Also fetch off-chain metadata URI from RugCheck if available
offchain_meta = None
rc_path = os.path.join(RAW, "rugcheck_report.json")
if os.path.exists(rc_path):
    rc = json.load(open(rc_path))
    uri = (rc.get("tokenMeta") or {}).get("uri")
    if uri:
        try:
            req = urllib.request.Request(uri, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                offchain_meta = json.loads(r.read())
        except Exception as e:
            offchain_meta = {"error": str(e), "uri": uri}

with open(os.path.join(RAW, "accounts_and_meta.json"), "w") as f:
    json.dump({
        "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mint_info": mint_info,
        "pool_info": pool_info,
        "largest_accounts": largest_accts,
        "token_supply": token_supply,
        "offchain_meta": offchain_meta,
    }, f, indent=2)
print("    Saved accounts_and_meta.json", flush=True)

print("[2] Fetching complete signature census for MINT and POOL...", flush=True)
mint_sigs = list(rpc.signatures(MINT, limit=1000))
pool_sigs = list(rpc.signatures(POOL, limit=1000))
print(f"    MINT sigs total: {len(mint_sigs)}, POOL sigs total: {len(pool_sigs)}", flush=True)

with open(os.path.join(RAW, "sigs_mint.json"), "w") as f:
    json.dump(mint_sigs, f)
with open(os.path.join(RAW, "sigs_pool.json"), "w") as f:
    json.dump(pool_sigs, f)

# Identify earliest mint tx to verify creator and bonding curve PDA
mint_sigs_sorted = sorted([s for s in mint_sigs if s.get("blockTime")], key=lambda x: (x["slot"], x["blockTime"]))
earliest_sig = mint_sigs_sorted[0]["signature"]
earliest_tx = rpc.tx(earliest_sig)
with open(os.path.join(RAW, "creation_tx.json"), "w") as f:
    json.dump(earliest_tx, f, indent=2)

# Find bonding curve account from creation_tx (owner of token balance with ~1B or ~793M+ tokens, or account owned by PUMP_FUN)
bc_candidates = []
for b in (earliest_tx.get("meta") or {}).get("postTokenBalances") or []:
    if b.get("mint") == MINT:
        bc_candidates.append((b.get("owner"), float(b["uiTokenAmount"].get("uiAmountString") or 0)))
bc_candidates.sort(key=lambda x: -x[1])
bonding_curve = bc_candidates[0][0] if bc_candidates else None
creator_verified = srpc.fee_payer(earliest_tx)
print(f"    Creation tx: {earliest_sig} | slot={earliest_tx['slot']} | time={earliest_tx['blockTime']}", flush=True)
print(f"    Verified creator (fee_payer): {creator_verified} | Bonding curve: {bonding_curve}", flush=True)

bc_sigs = []
if bonding_curve and bonding_curve != MINT and bonding_curve != POOL:
    print(f"[3] Fetching complete signature census for Bonding Curve ({bonding_curve})...", flush=True)
    bc_sigs = list(rpc.signatures(bonding_curve, limit=1000))
    print(f"    Bonding Curve sigs total: {len(bc_sigs)}", flush=True)
    with open(os.path.join(RAW, "sigs_bonding_curve.json"), "w") as f:
        json.dump(bc_sigs, f)

print(f"[4] Fetching signature census for Creator ({creator_verified}) (up to 3000 sigs)...", flush=True)
creator_sigs = list(rpc.signatures(creator_verified, limit=1000, max_pages=3))
print(f"    Creator sigs fetched: {len(creator_sigs)}", flush=True)
with open(os.path.join(RAW, "sigs_creator.json"), "w") as f:
    json.dump(creator_sigs, f)

# Build union of all token-relevant signatures (Mint + Pool + Bonding Curve) <= CUTOFF
all_sig_meta = {}
for src_name, arr in [("mint", mint_sigs), ("pool", pool_sigs), ("bc", bc_sigs)]:
    for s in arr:
        sig = s["signature"]
        if sig not in all_sig_meta:
            all_sig_meta[sig] = {"signature": sig, "slot": s.get("slot"), "blockTime": s.get("blockTime"), "err": s.get("err"), "sources": [src_name]}
        else:
            if src_name not in all_sig_meta[sig]["sources"]:
                all_sig_meta[sig]["sources"].append(src_name)

in_cutoff = [v for v in all_sig_meta.values() if v["blockTime"] is not None and v["blockTime"] <= CUTOFF]
post_cutoff = [v for v in all_sig_meta.values() if v["blockTime"] is not None and v["blockTime"] > CUTOFF]
no_bt = [v for v in all_sig_meta.values() if v["blockTime"] is None]

print(f"    Union unique sigs: {len(all_sig_meta)} | <= cutoff: {len(in_cutoff)} | > cutoff (excluded): {len(post_cutoff)} | no blockTime: {len(no_bt)}", flush=True)

# Load existing tx_cache.jsonl if any
cache_path = os.path.join(RAW, "tx_cache.jsonl")
cached = set()
if os.path.exists(cache_path):
    with open(cache_path) as f:
        for line in f:
            if line.strip():
                try:
                    obj = json.loads(line)
                    if obj.get("sig") and obj.get("tx") and not (isinstance(obj["tx"], dict) and "_rpc_error" in obj["tx"]):
                        cached.add(obj["sig"])
                except Exception:
                    pass
print(f"    Already cached txs: {len(cached)}", flush=True)

# Fetch all in_cutoff + no_bt txs (chronological oldest->newest)
to_fetch = [v["signature"] for v in sorted(in_cutoff + no_bt, key=lambda x: (x["slot"] or 0)) if v["signature"] not in cached]
print(f"[5] Fetching {len(to_fetch)} full transactions in batches...", flush=True)

t0 = time.time()
fetched_count = 0
err_count = 0
with open(cache_path, "a") as out_f:
    CHUNK = 60
    for start in range(0, len(to_fetch), CHUNK):
        sub = to_fetch[start:start+CHUNK]
        res = rpc.batch_txs(sub, batch_size=12)
        for sig in sub:
            tx = res.get(sig)
            if tx is None or (isinstance(tx, dict) and "_rpc_error" in tx):
                err_count += 1
            else:
                fetched_count += 1
            out_f.write(json.dumps({"sig": sig, "tx": tx}) + "\n")
        out_f.flush()
        elapsed = time.time() - t0
        done = start + len(sub)
        if done % 300 == 0 or done == len(to_fetch):
            print(f"    Progress: {done}/{len(to_fetch)} ({fetched_count} ok, {err_count} err) in {elapsed:.1f}s | rpc_calls={rpc.calls}", flush=True)

# Also fetch creator's non-RUCKUS transactions around launch (up to 150 sigs: 50 before creation, and all between creation and cutoff, plus any fee claims)
creation_ts = earliest_tx["blockTime"]
creator_extra = []
for s in creator_sigs:
    sig = s["signature"]
    bt = s.get("blockTime")
    if sig in cached or sig in all_sig_meta:
        continue
    if bt is not None and bt <= CUTOFF and bt >= creation_ts - 86400 * 7:
        creator_extra.append(sig)
# Also take up to 50 oldest/recent prior to creation if within 30 days
creator_extra = creator_extra[:120]
if creator_extra:
    print(f"[6] Fetching {len(creator_extra)} additional creator history txs...", flush=True)
    creator_cache_path = os.path.join(RAW, "creator_extra_txs.jsonl")
    res = rpc.batch_txs(creator_extra, batch_size=12)
    with open(creator_cache_path, "w") as f:
        for sig in creator_extra:
            f.write(json.dumps({"sig": sig, "tx": res.get(sig)}) + "\n")

# Fetch SOL/USD 1-minute prices for entire range
print(f"[7] Fetching 1-minute SOL/USD candles for [{creation_ts - 600}, {CUTOFF + 60}]...", flush=True)
sol_cache = sol_price.fetch_range(creation_ts - 600, CUTOFF + 60)
r_create = sol_price.sol_usd_at(creation_ts, sol_cache)
r_cutoff = sol_price.sol_usd_at(CUTOFF, sol_cache)
print(f"    SOL/USD at creation ({creation_ts}): {r_create} | at cutoff ({CUTOFF}): {r_cutoff}", flush=True)

# Save census summary
census = {
    "mint": MINT,
    "pool": POOL,
    "bonding_curve": bonding_curve,
    "creator_verified": creator_verified,
    "creation_sig": earliest_sig,
    "creation_slot": earliest_tx["slot"],
    "creation_ts": creation_ts,
    "cutoff_ts": CUTOFF,
    "mint_sigs_total": len(mint_sigs),
    "pool_sigs_total": len(pool_sigs),
    "bc_sigs_total": len(bc_sigs),
    "creator_sigs_fetched": len(creator_sigs),
    "union_unique_sigs": len(all_sig_meta),
    "in_cutoff_sigs": len(in_cutoff),
    "post_cutoff_excluded_sigs": len(post_cutoff),
    "no_blocktime_sigs": len(no_bt),
    "fetched_ok_this_run": fetched_count,
    "fetched_err_this_run": err_count,
    "sol_usd_creation": r_create,
    "sol_usd_cutoff": r_cutoff,
    "pagination_complete": {"mint": True, "pool": True, "bc": bool(bonding_curve), "creator_truncated_at_3000": len(creator_sigs) >= 3000},
    "rpc_calls": rpc.calls,
}
with open(os.path.join(RAW, "census.json"), "w") as f:
    json.dump(census, f, indent=2)
print("[DONE] Census saved:", json.dumps(census, indent=2), flush=True)
