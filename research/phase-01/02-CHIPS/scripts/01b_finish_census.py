#!/usr/bin/env python3
"""Step 1b: Finish identity & census using maxSupportedTransactionVersion=1 and cached mint/pool sigs."""
import json, os, sys, time, urllib.request

BASE = "/workspace/solana-intel/research/phase-01/02-CHIPS"
RAW = os.path.join(BASE, "raw")
MINT = "EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump"
POOL = "q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a"
CUTOFF = 1797717360

EPS = [
    "https://solana-rpc.publicnode.com",
    "https://api.mainnet-beta.solana.com",
]

class FastRPC:
    def __init__(self, min_interval=0.18):
        self.i = 0; self.min_interval = min_interval; self._last = 0.0; self.calls = 0
    def call(self, method, params, max_retries=8, timeout=25):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        last_err = None
        for a in range(max_retries):
            ep = EPS[self.i % len(EPS)]
            wait = self.min_interval - (time.time() - self._last)
            if wait > 0: time.sleep(wait)
            self._last = time.time(); self.calls += 1
            try:
                req = urllib.request.Request(ep, body, {"Content-Type": "application/json", "User-Agent": "solana-intel-chips"})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    d = json.loads(r.read())
                if "error" in d:
                    last_err = d["error"]
                    code = d["error"].get("code")
                    if code in (-32005, 429, -32429, -32004):
                        self.i += 1; time.sleep(min(8, 1.0 * (a + 1))); continue
                    raise RuntimeError(f"RPC error {d['error']}")
                return d["result"]
            except Exception as e:
                last_err = str(e); self.i += 1; time.sleep(min(8, 1.0 * (a + 1)))
        raise RuntimeError(f"RPC {method} failed: {last_err}")
    def signatures(self, address, limit=1000, max_pages=200):
        all_sigs = []; before = None; complete = False
        for _ in range(max_pages):
            opts = {"limit": limit}
            if before: opts["before"] = before
            res = self.call("getSignaturesForAddress", [address, opts])
            if not res: complete = True; break
            all_sigs.extend(res)
            before = res[-1]["signature"]
            if len(res) < limit: complete = True; break
        return all_sigs, complete
    def tx(self, sig):
        return self.call("getTransaction", [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "finalized"}])

rpc = FastRPC(min_interval=0.18)

dm = json.load(open(os.path.join(RAW, "sigs_mint.json")))
dp = json.load(open(os.path.join(RAW, "sigs_pool.json")))
sigs_mint = dm["signatures"]
sigs_pool = dp["signatures"]

def stats(name, lst):
    pre = [s for s in lst if (s.get("blockTime") or 0) <= CUTOFF]
    ok = [s for s in pre if s.get("err") is None]
    fail = [s for s in pre if s.get("err") is not None]
    print(f"  [{name}] total={len(lst)}, pre_cutoff={len(pre)} (ok={len(ok)}, failed={len(fail)}), post_cutoff={len(lst)-len(pre)}")

stats("mint", sigs_mint)
stats("pool", sigs_pool)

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
print("  Creation blockTime:", tx_create["blockTime"], "slot:", tx_create["slot"], "version:", tx_create.get("version"))
print("  Creation postTokenBalances:", bc_candidates)
print("  Pool creation blockTime:", tx_pool_create["blockTime"], "slot:", tx_pool_create["slot"], "version:", tx_pool_create.get("version"))
print("  Pool creation logs:", (tx_pool_create["meta"].get("logMessages") or [])[:15])

bc_pda = None
for owner, amt in bc_candidates:
    if owner and owner != creator and float(amt or 0) > 500_000_000:
        bc_pda = owner
        break
print("  Identified Bonding Curve PDA:", bc_pda, flush=True)

sigs_bc, comp_bc = ([], True)
if bc_pda:
    sigs_bc, comp_bc = rpc.signatures(bc_pda)
    stats("bonding_curve", sigs_bc)
    with open(os.path.join(RAW, "sigs_bonding_curve.json"), "w") as f:
        json.dump({"address": bc_pda, "pagination_complete": comp_bc, "total": len(sigs_bc), "signatures": sigs_bc}, f)

sigs_creator, comp_creator = rpc.signatures(creator)
stats("creator", sigs_creator)
with open(os.path.join(RAW, "sigs_creator.json"), "w") as f:
    json.dump({"address": creator, "pagination_complete": comp_creator, "total": len(sigs_creator), "signatures": sigs_creator}, f)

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

sorted_sigs = sorted(u_sigs.values(), key=lambda x: (x["slot"], x["signature"]))
ok_cnt = sum(1 for v in sorted_sigs if v["err"] is None)
fail_cnt = sum(1 for v in sorted_sigs if v["err"] is not None)
ok_bc_only = sum(1 for v in sorted_sigs if v["err"] is None and "pool" not in v["sources"])
ok_pool = sum(1 for v in sorted_sigs if v["err"] is None and "pool" in v["sources"])
print(f"\n[SUMMARY] Unique token/pool/bc sigs <= cutoff: {len(sorted_sigs)} (OK={ok_cnt} [pool={ok_pool}, non-pool={ok_bc_only}], FAILED={fail_cnt}), post-cutoff excluded={len(post_cutoff_u)}")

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
        "mint": dm["pagination_complete"],
        "pool": dp["pagination_complete"],
        "bonding_curve": comp_bc,
        "creator": comp_creator,
        "all": dm["pagination_complete"] and dp["pagination_complete"] and comp_bc and comp_creator,
    },
    "counts": {
        "mint_total": len(sigs_mint),
        "pool_total": len(sigs_pool),
        "bc_total": len(sigs_bc),
        "creator_total": len(sigs_creator),
        "unique_pre_cutoff": len(sorted_sigs),
        "ok_pre_cutoff": ok_cnt,
        "ok_pool_pre_cutoff": ok_pool,
        "ok_non_pool_pre_cutoff": ok_bc_only,
        "failed_pre_cutoff": fail_cnt,
        "excluded_post_cutoff": len(post_cutoff_u),
    },
    "signatures": sorted_sigs,
}
with open(os.path.join(RAW, "unique_sigs_census.json"), "w") as f:
    json.dump(census, f)
print("Saved unique_sigs_census.json successfully.")
