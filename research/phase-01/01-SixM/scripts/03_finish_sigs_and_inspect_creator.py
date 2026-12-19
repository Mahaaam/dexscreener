#!/usr/bin/env python3
"""Step 03: Finish PumpSwap pool pagination + deeply inspect creator txs + bonding curve graduation txs."""
import json, os, sys
from decimal import Decimal
from datetime import datetime, timezone

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
from solana_rpc import RPC, account_keys, signers, fee_payer, sol_diffs, token_diffs, fees, programs_invoked

BASE = "/workspace/solana-intel/research/phase-01/01-SixM"
RAW = f"{BASE}/raw"
POOL = "5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts"
MINT = "HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump"
BC = "HgrfaPJm1Mjp1q4BbhGmC3hNMZXkDp39kDGvq8YaHMya"
CREATOR = "G5qPNJkmgu4eKUTQuwgNicCxPBmKwk6uwMkpvobXrhCp"
CUTOFF = 1797717360

rpc = RPC(min_interval=0.30, max_retries=8)

# 1. Finish PumpSwap pool pagination
pool_sigs = json.load(open(f"{RAW}/sigs_pumpswap_pool.json"))
pm = json.load(open(f"{RAW}/pagination_meta.json"))
if not pm.get("pool_pagination_complete"):
    before = pool_sigs[-1]["signature"]
    pages = pm.get("pool_pages", 0)
    complete = False
    while pages < 600:
        res = rpc.call("getSignaturesForAddress", [POOL, {"limit": 1000, "before": before}])
        if not res:
            complete = True
            break
        pool_sigs.extend(res)
        before = res[-1]["signature"]
        pages += 1
        if pages % 10 == 0:
            print(f"  POOL page {pages}: {len(pool_sigs)} sigs, oldest bt={res[-1].get('blockTime')}", flush=True)
        if len(res) < 1000:
            complete = True
            break
    with open(f"{RAW}/sigs_pumpswap_pool.json", "w") as f:
        json.dump(pool_sigs, f)
    pm["pool_pages"] = pages
    pm["pool_pagination_complete"] = complete
    pm["pool_total_sigs"] = len(pool_sigs)
    with open(f"{RAW}/pagination_meta.json", "w") as f:
        json.dump(pm, f, indent=2)
    inc = [s for s in pool_sigs if (s.get("blockTime") or 0) <= CUTOFF]
    ok = [s for s in inc if s.get("err") is None]
    err = [s for s in inc if s.get("err") is not None]
    print(f"POOL COMPLETE={complete}: pages={pages}, total={len(pool_sigs)}, <=cutoff={len(inc)}, ok={len(ok)}, err={len(err)}", flush=True)
    ok_sorted = sorted(ok, key=lambda x: (x["slot"], x["signature"]))
    for s in ok_sorted[:5]:
        print(f"  earliest pool ok: slot={s['slot']} bt={s['blockTime']} sig={s['signature']}", flush=True)

# 2. Analyze all 86 creator transactions
cr_txs = []
with open(f"{RAW}/tx_creator.jsonl") as f:
    for line in f:
        if line.strip():
            cr_txs.append(json.loads(line))
cr_txs_valid = [x for x in cr_txs if x.get("result")]
cr_txs_valid.sort(key=lambda x: (x["result"]["slot"], x["signature"]))
print(f"\n=== CREATOR TXS: total={len(cr_txs)}, valid={len(cr_txs_valid)}, null/err={len(cr_txs)-len(cr_txs_valid)} ===")
for idx, item in enumerate(cr_txs_valid):
    tx = item["result"]
    sig = item["signature"]
    bt = tx.get("blockTime")
    slot = tx.get("slot")
    fp = fee_payer(tx)
    sigs = signers(tx)
    sd = sol_diffs(tx)
    td = token_diffs(tx, MINT)
    logs = (tx.get("meta") or {}).get("logMessages") or []
    inst_logs = [l.split("Instruction: ")[1] for l in logs if "Instruction: " in l]
    cr_sol = sd.get(CREATOR, 0.0)
    cr_tok = td.get((CREATOR, MINT), 0.0)
    if idx < 15 or idx >= len(cr_txs_valid) - 10 or abs(cr_sol) > 0.05 or abs(cr_tok) > 0:
        print(f"  [{idx:02d}] slot={slot} bt={bt} fp={fp[:8]}.. cr_sol={cr_sol:+.6f} cr_tok={cr_tok:+.2f} ix={inst_logs[:6]} sig={sig}")
PY