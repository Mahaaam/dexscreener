#!/usr/bin/env python3
"""Step 4: Verify boost vault on-chain balance + generate 10 high-res forensic charts in evidence/."""
import csv, json, os, urllib.request
from decimal import Decimal
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timezone

BASE = "/workspace/solana-intel/research/phase-01/02-CHIPS"
PROC = os.path.join(BASE, "processed")
EVID = os.path.join(BASE, "evidence")
os.makedirs(EVID, exist_ok=True)

# 1. Verify boost vault remaining balance on-chain (with proper User-Agent)
boost_path = os.path.join(PROC, "protocol_boost_summary.json")
boost = json.load(open(boost_path))
ib = boost.get("init_boost") or {}
vault_owner = "8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d"
vault_wsol_acct = "3nux5AHJAPBfKGafDDGTMHh89zyqQQkB3f8MUWfZbken"
EP = "https://solana-rpc.publicnode.com"
UA = {"Content-Type": "application/json", "User-Agent": "solana-intel-chips"}

def rpc(method, params):
    req = urllib.request.Request(EP, json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode(), UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())["result"]

try:
    b_owner = rpc("getBalance", [vault_owner])["value"]
    b_acct = rpc("getAccountInfo", [vault_wsol_acct, {"encoding": "jsonParsed"}])["value"]
    wsol_rem = 0
    if b_acct and isinstance(b_acct.get("data"), dict):
        wsol_rem = int(b_acct["data"]["parsed"]["info"]["tokenAmount"]["amount"])
    ib.pop("balance_query_error", None)
    ib["boost_vault_owner"] = vault_owner
    ib["boost_vault_wsol_account"] = vault_wsol_acct
    ib["remaining_owner_sol_lamports"] = b_owner
    ib["remaining_owner_sol"] = str(Decimal(b_owner) / Decimal("1000000000"))
    ib["remaining_wsol_lamports"] = wsol_rem
    ib["remaining_wsol"] = str(Decimal(wsol_rem) / Decimal("1000000000"))
    ib["vault_fully_exhausted"] = (wsol_rem == 0)
    boost["init_boost"] = ib
    with open(boost_path, "w") as f:
        json.dump(boost, f, indent=2)
    # Also update in reconciliation_and_quality.json
    rq_path = os.path.join(PROC, "reconciliation_and_quality.json")
    rq = json.load(open(rq_path))
    rq["protocol_boost"] = boost
    with open(rq_path, "w") as f:
        json.dump(rq, f, indent=2)
    print(f"Boost vault verified: owner_sol={ib['remaining_owner_sol']}, wsol_rem={ib['remaining_wsol']}, exhausted={ib['vault_fully_exhausted']}")
except Exception as e:
    print("Boost vault check err:", e)

# 2. Load processed datasets
mins = list(csv.DictReader(open(os.path.join(PROC, "minute_analysis.csv"))))
wallets = list(csv.DictReader(open(os.path.join(PROC, "wallets.csv"))))
boost_evs = list(csv.DictReader(open(os.path.join(PROC, "protocol_boost_events.csv"))))
rq = json.load(open(os.path.join(PROC, "reconciliation_and_quality.json")))
cf = json.load(open(os.path.join(PROC, "creator_forensics.json")))

times = [datetime.fromtimestamp(int(r["unix"]), timezone.utc) for r in mins]
grad_dt = datetime.fromtimestamp(rq["pool_creation_unix"], timezone.utc)
closes = [float(r["close_usd"]) for r in mins]
mcaps = [float(r["market_cap_usd"]) for r in mins]
liqs = [float(r["liquidity_usd"]) for r in mins]
sol_res = [float(r["sol_reserve"]) for r in mins]
bvols = [float(r["buy_volume_usd"]) for r in mins]
svols = [float(r["sell_volume_usd"]) for r in mins]
net_flows = [float(r["net_flow_usd"]) for r in mins]
cum_net = []
s = 0.0
for nf in net_flows:
    s += nf; cum_net.append(s)
dds = [float(r["max_drawdown"]) * 100.0 for r in mins]
act_holders = [int(r["active_holders"]) for r in mins]
cum_w = []
cw = 0
for r in mins:
    cw += int(r["new_wallets"]); cum_w.append(cw)

plt.rcParams.update({"figure.dpi": 160, "axes.grid": True, "grid.alpha": 0.25, "font.size": 9})

def fmt_ax(ax):
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=timezone.utc))
    ax.set_xlabel("UTC Time (2026-12-19)")

# Chart 1: Price & Market Cap
fig, ax1 = plt.subplots(figsize=(9, 4.2))
ax1.plot(times, mcaps, color="#0b3d66", lw=1.8, label="Market Cap (USD)")
ax1.axvline(grad_dt, color="#e67e22", ls="--", lw=1.3, label="PumpSwap Graduation (19:16:41 UTC)")
ax1.fill_between(times, mcaps, alpha=0.12, color="#0b3d66")
ax1.set_ylabel("Market Cap (USD)", color="#0b3d66")
ax1.set_title("CHIPS — Market Capitalization & Graduation Timeline (On-Chain 1-Min Close)")
fmt_ax(ax1); ax1.legend(loc="upper right")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "01_price_and_mcap.png")); plt.close()

# Chart 2: Liquidity & SOL Reserves
fig, ax1 = plt.subplots(figsize=(9, 4.2))
ax1.plot(times, liqs, color="#16a085", lw=1.8, label="Real Liquidity (USD = 2x SOL Reserve)")
ax1.axvline(grad_dt, color="#e67e22", ls="--", lw=1.3, label="PumpSwap Graduation")
ax1.fill_between(times, liqs, alpha=0.12, color="#16a085")
ax1.set_ylabel("Liquidity (USD)")
ax1.set_title("CHIPS — On-Chain Liquidity Trajectory (Bonding Curve -> PumpSwap)")
fmt_ax(ax1); ax1.legend(loc="upper right")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "02_liquidity_and_reserves.png")); plt.close()

# Chart 3: Minute Buy vs Sell Volume & Cumulative Net Flow
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
ax1.bar(times, bvols, width=0.0005, color="#1b8a3e", alpha=0.8, label="Buy Volume (USD)")
ax1.bar(times, [-v for v in svols], width=0.0005, color="#c0392b", alpha=0.8, label="Sell Volume (USD)")
ax1.axvline(grad_dt, color="#e67e22", ls="--", lw=1.2)
ax1.set_ylabel("1-Min Volume (USD)")
ax1.set_title("CHIPS — Minute-by-Minute Buy vs Sell Volume & Cumulative Net Flow")
ax1.legend(loc="upper right")
ax2.plot(times, cum_net, color="#2c3e50", lw=1.6, label="Cumulative Net Flow (USD)")
ax2.axhline(0, color="#7f8c8d", lw=0.8)
ax2.axvline(grad_dt, color="#e67e22", ls="--", lw=1.2)
ax2.set_ylabel("Cum. Net Flow (USD)")
fmt_ax(ax2); ax2.legend(loc="upper right")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "03_minute_volume_buy_sell.png")); plt.close()

# Chart 4: Unique Participants & Active Holders
fig, ax1 = plt.subplots(figsize=(9, 4.2))
ax1.plot(times, cum_w, color="#2980b9", lw=1.8, label="Cumulative Unique Traders")
ax1.plot(times, act_holders, color="#8e44ad", lw=1.8, label="Active Holders (Net Balance > 1 CHIPS)")
ax1.axvline(grad_dt, color="#e67e22", ls="--", lw=1.2, label="Graduation")
ax1.set_ylabel("Wallet Count")
ax1.set_title("CHIPS — Cumulative Unique Traders vs Active Holders Over Time")
fmt_ax(ax1); ax1.legend(loc="center right")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "04_participant_growth.png")); plt.close()

# Chart 5: Drawdown from Peak
fig, ax = plt.subplots(figsize=(9, 4.0))
ax.plot(times, dds, color="#c0392b", lw=1.8, label="Drawdown from Running Peak (%)")
ax.fill_between(times, dds, 0, alpha=0.15, color="#c0392b")
ax.axvline(grad_dt, color="#e67e22", ls="--", lw=1.2, label="Graduation")
ax.set_ylabel("Drawdown (%)")
ax.set_ylim(-100, 5)
ax.set_title("CHIPS — Price Drawdown from Peak (Max Drawdown: -94.91%)")
fmt_ax(ax); ax.legend(loc="lower left")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "05_drawdown_and_recovery.png")); plt.close()

# Chart 6: Top 15 Wallets Trading Volume Concentration
top15 = wallets[:15]
labels = [w["wallet"][:6] + "..." + w["wallet"][-4:] for w in top15]
vols15 = [float(w["buy_value_usd"]) + float(w["sell_value_usd"]) for w in top15]
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.barh(labels[::-1], vols15[::-1], color="#34495e")
ax.set_xlabel("Total Trading Volume (USD)")
ax.set_title(f"CHIPS — Top 15 Wallets by Trading Volume (Top 10 = {float(rq['top10_volume_share'])*100:.1f}%, Gini = {rq['gini_volume']})")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "06_concentration_and_holders.png")); plt.close()

# Chart 7: Protocol Boost Buy & Burn (30 executions)
b_times = [datetime.fromtimestamp(int(b["block_time"]), timezone.utc) for b in boost_evs]
b_sols = [float(b["sol_qty"]) for b in boost_evs]
b_toks = [float(b["token_qty"]) / 1e6 for b in boost_evs]
fig, ax1 = plt.subplots(figsize=(9, 4.2))
ax1.bar(range(1, len(b_sols)+1), b_sols, color="#d35400", alpha=0.85, label="SOL Spent per Execution")
ax1.set_xlabel("BoostBuyAndBurn Execution # (19:16:43 - 19:22:09 UTC)")
ax1.set_ylabel("SOL Spent", color="#d35400")
ax2 = ax1.twinx()
ax2.plot(range(1, len(b_toks)+1), b_toks, color="#2c3e50", marker="o", ms=3, lw=1.5, label="CHIPS Burned (Millions)")
ax2.set_ylabel("CHIPS Burned (M)", color="#2c3e50")
ax1.set_title("CHIPS — PumpSwap Protocol BoostBuyAndBurn (30 Txs | 17.58 SOL | 82.41M CHIPS Burned)")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "07_protocol_boost_buybacks.png")); plt.close()

# Chart 8: On-Chain Signature Composition (54,313 pre-cutoff sigs)
cats = ["Failed Txs\n(Bot/MEV Reverts)", "Succeeded No-Op\n(MEV Arb Probes)", "Verified Swaps\n(Excl. Protocol)", "Protocol Boost\n& Other Events"]
vals = [rq["signature_census"]["failed_pre_cutoff"], rq["no_op_bot_probe_txs"], rq["total_verified_swaps_excl_protocol"], rq["total_economic_events"] - rq["total_verified_swaps_excl_protocol"]]
colors = ["#c0392b", "#f39c12", "#27ae60", "#2980b9"]
fig, ax = plt.subplots(figsize=(8.5, 4.0))
bars = ax.bar(cats, vals, color=colors)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width()/2, v + 500, f"{v:,}", ha="center", va="bottom", fontweight="bold")
ax.set_ylabel("Count")
ax.set_title("CHIPS — Breakdown of All 54,313 Pre-Cutoff On-Chain Signatures")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "08_tx_composition_integrity.png")); plt.close()

# Chart 9: Creator Verified Cash Flows (SOL)
c_labels = ["Initial Buy\nCost", "Fees &\nConfig", "Gross Token\nSales (29s)", "Realized\nProfit (Net)", "Unattributed\nTransfer Out", "Manual Treasury\nDeposit"]
c_vals = [-1.0009, -0.0965, 4.2394, 3.1421, -4.1312, -0.5060]
c_cols = ["#c0392b" if v < 0 else "#1b8a3e" for v in c_vals]
fig, ax = plt.subplots(figsize=(8.8, 4.0))
bars = ax.bar(c_labels, c_vals, color=c_cols)
ax.axhline(0, color="#333", lw=0.9)
for b, v in zip(bars, c_vals):
    ax.text(b.get_x() + b.get_width()/2, v + (0.15 if v >= 0 else -0.35), f"{v:+.3f} SOL", ha="center", fontweight="bold", fontsize=8)
ax.set_ylabel("SOL")
ax.set_title("CHIPS — Verified Creator Financial Categories (Strictly Separated)")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "09_creator_cashflows.png")); plt.close()

# Chart 10: USD Trade Size Thresholds
ths = rq["thresholds"]
t_labels = ["All", ">=$10", ">=$50", ">=$100", ">=$500", ">=$1,000", ">=$5,000"]
t_keys = ["gte_0", "gte_10", "gte_50", "gte_100", "gte_500", "gte_1000", "gte_5000"]
t_cnts = [ths[k]["swap_count"] for k in t_keys]
t_vols = [float(ths[k]["volume_usd"]) for k in t_keys]
fig, ax1 = plt.subplots(figsize=(8.8, 4.0))
x = range(len(t_labels))
ax1.bar([i - 0.18 for i in x], t_cnts, width=0.36, color="#2980b9", label="Swap Count")
ax1.set_xticks(list(x)); ax1.set_xticklabels(t_labels)
ax1.set_ylabel("Swap Count", color="#2980b9")
ax2 = ax1.twinx()
ax2.bar([i + 0.18 for i in x], t_vols, width=0.36, color="#16a085", label="Volume (USD)")
ax2.set_ylabel("Volume (USD)", color="#16a085")
ax1.set_title("CHIPS — Swap Count & Volume Across USD Size Thresholds")
plt.tight_layout(); plt.savefig(os.path.join(EVID, "10_usd_thresholds.png")); plt.close()

print("Generated 10 charts in evidence/:", sorted(os.listdir(EVID)))
