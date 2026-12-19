#!/usr/bin/env python3
"""Step 1: Identity + Full Signature Census for CHIPS (Mint, Pool, Bonding Curve, Creator)."""
import json, os, sys, time, urllib.request, urllib.error

BASE = "/workspace/solana-intel/research/phase-01/02-CHIPS"
RAW = os.path.join(BASE, "raw")
os.makedirs(RAW, exist_ok=True)

MINT = "EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump"
POOL = "q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a"
CUTOFF = 1797717360

EPS = [
    "https://solana-rpc.publicnode.com",
    "https://api.mainnet-beta.solana.com",
]

class FastRPC:
    def __init__(self, min_interval=0.2):
        self.i = 0
        self.min_interval = min_interval
        self._last = 0.0
        self.calls = 0

    def call(self, method, params, max_retries=6, timeout=20):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        last_err = None
        for a in range(max_retries):
            ep = EPS[self.i % len(EPS)]
            wait = self.min_interval - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            self.calls += 1
            try:
                req = urllib.request.Request(ep, body, {"Content-Type": "application/json", "User-Agent": "solana-intel-chips"})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    d = json.loads(r.read())
                if "error" in d:
                    last_err = d["error"]
                    code = d["error"].get("code")
                    if code in (-32005, 429, -32429, -32004):
                        self.i += 1
                        time.sleep(min(8, 1.0 * (a + 1)))
                        continue
                    raise RuntimeError(f"RPC error {d['error']}")
                return d["result"]
            except Exception as e:
                last_err = str(e)
                self.i += 1
                time.sleep(min(8, 1.0 * (a + 1)))
        raise RuntimeError(f"RPC {method} failed after {max_retries} retries: {last_err}")

    def signatures(self, address, limit=1000, max_pages=100):
        all_sigs = []
        before = None
        pagination_complete = False
        for page in range(max_pages):
            opts = {"limit": limit}
            if before:
                opts["before"] = before
            res = self.call("getSignaturesForAddress", [address, opts], max_retries=8, timeout=25)
            if not res:
                pagination_complete = True
                break
            all_sigs.extend(res)
            before = res[-1]["signature"]
            if len(res) < limit:
                pagination_complete = True
                break
        return all_sigs, pagination_complete

    def tx(self, sig):
        return self.call("getTransaction", [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0, "commitment": "finalized"}], max_retries=8, timeout=25)

rpc = FastRPC(min_interval=0.18)

print("[1a] getAccountInfo mint...", flush=True)
mint_info = rpc.call("getAccountInfo", [MINT, {"encoding": "jsonParsed"}])
print("[1b] getAccountInfo pool...", flush=True)
pool_info = rpc.call("getAccountInfo", [POOL, {"encoding": "base64"}])
print("[1c] getTokenSupply...", flush=True)
supply = rpc.call("getTokenSupply", [MINT])
print("[1d] getTokenLargestAccounts (best effort)...", flush=True)
try:
    largest = rpc.call("getTokenLargestAccounts", [MINT], max_retries=3, timeout=15)
except Exception as e:
    print("  getTokenLargestAccounts skipped/failed:", e, flush=True)
    largest = {"error": str(e)}

rpc_identity = {
    "mint_info": mint_info,
    "pool_info": {
        "owner": pool_info["value"]["owner"] if pool_info and pool_info.get("value") else None,
        "lamports": pool_info["value"]["lamports"] if pool_info and pool_info.get("value") else None,
        "space": pool_info["value"]["space"] if pool_info and pool_info.get("value") else None,
    },
    "largest_accounts": largest,
    "supply": supply,
}
with open(os.path.join(RAW, "rpc_identity.json"), "w") as f:
    json.dump(rpc_identity, f, indent=2)
print("  Mint owner:", mint_info["value"]["owner"], "Supply:", supply["value"]["uiAmountString"], flush=True)

def fetch_sigs(addr, label):
    t0 = time.time()
    sigs, complete = rpc.signatures(addr, limit=1000)
    pre = [s for s in sigs if (s.get("blockTime") or 0) <= CUTOFF]
    post = [s for s in sigs if (s.get("blockTime") or 0) > CUTOFF]
    print(f"  [{label}] total={len(sigs)}, <=cutoff={len(pre)}, >cutoff={len(post)}, complete={complete}, oldest={sigs[-1]['blockTime'] if sigs else None}, newest={sigs[0]['blockTime'] if sigs else None} ({round(time.time()-t0,1)}s)", flush=True)
    with open(os.path.join(RAW, f"sigs_{label}.json"), "w") as f:
        json.dump({"address": addr, "pagination_complete": complete, "total": len(sigs), "pre_cutoff": len(pre), "post_cutoff": len(post), "signatures": sigs}, f)
    return sigs, complete

print("[2] Fetching signature census for MINT and POOL...", flush=True)
sigs_mint, comp_mint = fetch_sigs(MINT, "mint")
sigs_pool, comp_pool = fetch_sigs(POOL, "pool")

creation_sig = sigs_mint[-1]["signature"]
pool_create_sig = sigs_pool[-1]["signature"]
print("[3] Fetching creation tx:", creation_sig, flush=True)
tx_create = rpc.tx(creation_sig)
print("[4] Fetching pool creation tx:", pool_create_sig, flush=True)
tx_pool_create = rpc.tx(pool_create_sig)

with open(os.path.join(RAW, "tx_creation.json"), "w") as f:
    json.dump(tx_create, f, indent=2)
with open(os.path.join(RAW, "tx_pool_creation.json"), "w") as f:
    json.dump(tx_pool_create, f, indent=2)

keys_c = [k["pubkey"] if isinstance(k, dict) else k for k in tx_create["transaction"]["message"]["accountKeys"]]
creator = keys_c[0]
post_tb = tx_create["meta"].get("postTokenBalances") or []
bc_candidates = [(b.get("owner"), b.get("uiTokenAmount", {}).get("uiAmountString")) for b in post_tb if b.get("mint") == MINT]
print("  Creator (fee payer):", creator)
print("  Creation blockTime:", tx_create["blockTime"], "slot:", tx_create["slot"])
print("  Creation postTokenBalances:", bc_candidates)
print("  Pool creation blockTime:", tx_pool_create["blockTime"], "slot:", tx_pool_create["slot"])

bc_pda = None
for owner, amt in bc_candidates:
    if owner and owner != creator and float(amt or 0) > 500_000_000:
        bc_pda = owner
        break
print("  Identified Bonding Curve PDA:", bc_pda, flush=True)

sigs_bc, comp_bc = ([], True)
if bc_pda:
    sigs_bc, comp_bc = fetch_sigs(bc_pda, "bonding_curve")

sigs_creator, comp_creator = fetch_sigs(creator, "creator")

# Combine unique signatures <= cutoff across mint + pool + bonding_curve
u_sigs = {}
post_cutoff_u = set()
for label, lst in [("mint", sigs_mint), ("pool", sigs_pool), ("bc", sigs_bc)]:
    for s in lst:
        bt = s.get("blockTime") or 0
        sig = s["signature"]
        if bt <= CUTOFF:
            if sig not in u_sigs:
                u_sigs[sig] = {"signature": sig, "slot": s["slot"], "blockTime": bt, "err": s.get("err"), "sources": [label]}
            else:
                if label not in u_sigs[sig]["sources"]:
                    u_sigs[sig]["sources"].append(label)
        else:
            post_cutoff_u.add(sig)

# Sort chronologically (oldest first)
sorted_sigs = sorted(u_sigs.values(), key=lambda x: (x["slot"], x["signature"]))
failed_cnt = sum(1 for v in sorted_sigs if v["err"] is not None)
print(f"\n[SUMMARY] Unique token/pool/bc sigs <= cutoff: {len(sorted_sigs)} (failed: {failed_cnt}), excluded post-cutoff: {len(post_cutoff_u)}")

census = {
    "mint": MINT,
    "pool": POOL,
    "bonding_curve": bc_pda,
    "creator": creator,
    "cutoff": CUTOFF,
    "creation_sig": creation_sig,
    "creation_time": tx_create["blockTime"],
    "creation_slot": tx_create["slot"],
    "pool_creation_sig": pool_create_sig,
    "pool_creation_time": tx_pool_create["blockTime"],
    "pool_creation_slot": tx_pool_create["slot"],
    "pagination_complete": {
        "mint": comp_mint,
        "pool": comp_pool,
        "bonding_curve": comp_bc,
        "creator": comp_creator,
        "all": comp_mint and comp_pool and comp_bc and comp_creator,
    },
    "counts": {
        "mint_total": len(sigs_mint),
        "pool_total": len(sigs_pool),
        "bc_total": len(sigs_bc),
        "creator_total": len(sigs_creator),
        "unique_pre_cutoff": len(sorted_sigs),
        "failed_pre_cutoff": failed_cnt,
        "excluded_post_cutoff": len(post_cutoff_u),
    },
    "signatures": sorted_sigs,
}
with open(os.path.join(RAW, "unique_sigs_census.json"), "w") as f:
    json.dump(census, f)
print("Saved unique_sigs_census.json successfully.")
