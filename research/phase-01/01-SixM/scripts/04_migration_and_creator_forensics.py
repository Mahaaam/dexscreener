#!/usr/bin/env python3
"""Step 04: Find exact Migration tx + fetch complete histories of Real Creator & Fee Recipient PDA."""
import json, os, sys, time
from decimal import Decimal
sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
from solana_rpc import RPC, account_keys, signers, fee_payer, sol_diffs, token_diffs

BASE = "/workspace/solana-intel/research/phase-01/01-SixM"
RAW = f"{BASE}/raw"
MINT = "HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump"
POOL = "5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts"
BC = "HgrfaPJm1Mjp1q4BbhGmC3hNMZXkDp39kDGvq8YaHMya"
REAL_CREATOR = "FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz"
FEE_RECIPIENT = "FL8qnATMjjXbjDeYxUE3DdSDsXhmwMwKgkCnJGrJvDNN"
CUTOFF = 1797717360

rpc = RPC(min_interval=0.22, max_retries=8)

# 1. Fetch all 23 pool_slot0 txs to locate exact Migration / CreatePool tx
pool_sigs = json.load(open(f"{RAW}/sigs_pumpswap_pool.json"))
pool_slot0 = [s for s in pool_sigs if s["slot"] == 483505409 and s.get("err") is None]
print(f"[1] Inspecting all {len(pool_slot0)} txs in pool creation slot 483505409...", flush=True)
slot0_txs = []
mig_tx = None
for s in pool_slot0:
    tx = rpc.tx(s["signature"])
    slot0_txs.append({"signature": s["signature"], "tx": tx})
    if not tx: continue
    logs = (tx.get("meta") or {}).get("logMessages") or []
    ixs = [l.split("Instruction: ")[1] for l in logs if "Instruction: " in l]
    if any(k in " ".join(ixs) for k in ["Migrate", "CreatePool", "Deposit"]):
        mig_tx = (s["signature"], tx, ixs)
        print(f"  >>> FOUND MIGRATION TX: {s['signature']}")
        print(f"      ixs={ixs[:20]}")
        sd = sol_diffs(tx)
        td = token_diffs(tx, MINT)
        print(f"      sol_diffs(>0.01): { {k: str(v) for k, v in sd.items() if abs(v) >= Decimal('0.01')} }")
        print(f"      tok_diffs(MINT): { {k[0]: str(v) for k, v in td.items()} }")
with open(f"{RAW}/tx_pool_slot0.json", "w") as f:
    json.dump(slot0_txs, f)

# 2. Signatures for Real Creator & Fee Recipient PDA
def collect_all_sigs(label, addr, out_path, max_pages=10):
    sigs = []
    before = None
    pages = 0
    complete = False
    while pages < max_pages:
        opts = {"limit": 1000}
        if before: opts["before"] = before
        res = rpc.call("getSignaturesForAddress", [addr, opts])
        if not res:
            complete = True
            break
        sigs.extend(res)
        before = res[-1]["signature"]
        pages += 1
        if len(res) < 1000:
            complete = True
            break
    with open(out_path, "w") as f:
        json.dump(sigs, f)
    inc = [s for s in sigs if (s.get("blockTime") or 0) <= CUTOFF]
    print(f"[2] {label} ({addr}): total={len(sigs)}, <=cutoff={len(inc)}, complete={complete}", flush=True)
    return sigs, complete

rc_sigs, rc_comp = collect_all_sigs("REAL_CREATOR", REAL_CREATOR, f"{RAW}/sigs_real_creator.json", max_pages=5)
fr_sigs, fr_comp = collect_all_sigs("FEE_RECIPIENT", FEE_RECIPIENT, f"{RAW}/sigs_fee_recipient.json", max_pages=5)

# Also check accountInfo of FEE_RECIPIENT (is it a wallet or a PDA?)
fr_info = rpc.call("getAccountInfo", [FEE_RECIPIENT, {"encoding": "jsonParsed"}])
rc_info = rpc.call("getAccountInfo", [REAL_CREATOR, {"encoding": "jsonParsed"}])
with open(f"{RAW}/creator_accounts_info.json", "w") as f:
    json.dump({"real_creator": rc_info, "fee_recipient": fr_info}, f, indent=2)
print("  REAL_CREATOR owner:", (rc_info.get("value") or {}).get("owner"), "lamports:", (rc_info.get("value") or {}).get("lamports"))
print("  FEE_RECIPIENT owner:", (fr_info.get("value") or {}).get("owner"), "lamports:", (fr_info.get("value") or {}).get("lamports"))

# 3. Fetch full txs for REAL_CREATOR (up to 150) and FEE_RECIPIENT (up to 150)
def fetch_all_txs(label, sigs, out_jsonl, limit=150):
    inc = [s for s in sigs if (s.get("blockTime") or 0) <= CUTOFF]
    # Also include any pre-creation txs (which are already <= CUTOFF)
    todo = [s["signature"] for s in inc[:limit]]
    print(f"[3] Fetching {len(todo)} txs for {label}...", flush=True)
    rows = []
    with open(out_jsonl, "w") as f:
        for idx, sig in enumerate(todo):
            try:
                tx = rpc.tx(sig)
                rec = {"signature": sig, "result": tx, "error": None}
            except Exception as e:
                rec = {"signature": sig, "result": None, "error": str(e)}
            f.write(json.dumps(rec) + "\n")
            rows.append(rec)
    print(f"  {label}: fetched {sum(1 for r in rows if r['result'])}/{len(rows)} valid", flush=True)
    return rows

rc_txs = fetch_all_txs("REAL_CREATOR", rc_sigs, f"{RAW}/tx_real_creator.jsonl", limit=150)
fr_txs = fetch_all_txs("FEE_RECIPIENT", fr_sigs, f"{RAW}/tx_fee_recipient.jsonl", limit=150)

# Print summary of REAL_CREATOR txs
print("\n=== REAL CREATOR ACTIVITY SUMMARY ===")
rc_valid = [r for r in rc_txs if r["result"]]
rc_valid.sort(key=lambda r: (r["result"]["slot"], r["signature"]))
for i, r in enumerate(rc_valid[:40]):
    tx = r["result"]
    sd = sol_diffs(tx)
    td = token_diffs(tx, MINT)
    logs = (tx.get("meta") or {}).get("logMessages") or []
    ixs = [l.split("Instruction: ")[1] for l in logs if "Instruction: " in l]
    print(f"  RC[{i:02d}] slot={tx['slot']} bt={tx['blockTime']} err={tx['meta']['err']} sol={sd.get(REAL_CREATOR, 0):+.6f} tok={td.get((REAL_CREATOR, MINT), 0):+.2f} ix={ixs[:5]} sig={r['signature'][:16]}..")

# Print summary of FEE_RECIPIENT txs
print("\n=== FEE RECIPIENT ACTIVITY SUMMARY ===")
fr_valid = [r for r in fr_txs if r["result"]]
fr_valid.sort(key=lambda r: (r["result"]["slot"], r["signature"]))
tot_in = Decimal("0")
tot_out = Decimal("0")
for i, r in enumerate(fr_valid):
    tx = r["result"]
    sd = sol_diffs(tx)
    d = sd.get(FEE_RECIPIENT, Decimal("0"))
    if d > 0: tot_in += d
    elif d < 0: tot_out += abs(d)
    logs = (tx.get("meta") or {}).get("logMessages") or []
    ixs = [l.split("Instruction: ")[1] for l in logs if "Instruction: " in l]
    if i < 25 or abs(d) > Decimal("0.5"):
        print(f"  FR[{i:02d}] slot={tx['slot']} bt={tx['blockTime']} err={tx['meta']['err']} sol={d:+.6f} ix={ixs[:5]} sig={r['signature'][:16]}..")
print(f"FEE_RECIPIENT TOTALS (<=cutoff, {len(fr_valid)} txs): IN={tot_in:.6f} SOL, OUT={tot_out:.6f} SOL, NET={tot_in - tot_out:.6f} SOL")
PY