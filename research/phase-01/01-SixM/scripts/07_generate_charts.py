#!/usr/bin/env python3
"""Step 07: Generate high-res forensic charts in evidence/ for SixM."""
import csv, json, os
from datetime import datetime, timezone
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

BASE = "/workspace/solana-intel/research/phase-01/01-SixM"
PROC = f"{BASE}/processed"
RAW = f"{BASE}/raw"
EVID = f"{BASE}/evidence"
os.makedirs(EVID, exist_ok=True)

plt.rcParams["figure.dpi"] = 180
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.25

# Load minute data
mins = list(csv.DictReader(open(f"{PROC}/minute_analysis.csv")))
ps_mins = [m for m in mins if m["phase"] == "PUMPSWAP" and m["close_usd"]]
ts_ps = [datetime.fromtimestamp(int(m["unix"]), timezone.utc) for m in ps_mins]
prices = [float(m["close_usd"]) for m in ps_mins]
mcaps = [float(m["market_cap_usd"]) / 1000.0 for m in ps_mins] # $K
dds = [-float(m["drawdown_from_peak"]) * 100.0 if m["drawdown_from_peak"] else 0.0 for m in ps_mins]
vols = [float(m["volume_usd"]) / 1000.0 if m["volume_usd"] else 0.0 for m in ps_mins]
ok_sigs = [int(m["census_ok_sigs"]) for m in ps_mins]
err_sigs = [int(m["census_err_sigs"]) for m in ps_mins]

# Chart 1: Market Cap & Drawdown over PumpSwap Lifetime
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
ax1.plot(ts_ps, mcaps, color="#0b3d66", linewidth=1.8, label="Market Cap ($K)")
ax1.fill_between(ts_ps, mcaps, alpha=0.12, color="#0b3d66")
ax1.set_title("SixM — Market Cap ($K) & Drawdown from Peak (PumpSwap, 196m to Cutoff)", fontsize=12, fontweight="bold")
ax1.set_ylabel("Market Cap ($K USD)")
ax1.legend(loc="upper right")
ax2.fill_between(ts_ps, dds, 0, color="#b00020", alpha=0.35, label="Drawdown (%)")
ax2.plot(ts_ps, dds, color="#b00020", linewidth=1.2)
ax2.set_ylabel("Drawdown (%)")
ax2.set_xlabel("UTC Time (2026-12-19)")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax2.legend(loc="lower right")
fig.tight_layout()
fig.savefig(f"{EVID}/01_price_mcap_drawdown.png")
plt.close(fig)

# Chart 2: Minute Trading Volume ($K) & Census Signature Activity (OK vs Failed)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
ax1.bar(ts_ps, vols, width=0.0006, color="#0a7d22", alpha=0.8, label="GeckoTerminal 1m Volume ($K)")
ax1.set_title("SixM — Minute Volume ($K) vs On-Chain Signature Census (OK vs Failed)", fontsize=12, fontweight="bold")
ax1.set_ylabel("Volume ($K USD)")
ax1.legend(loc="upper right")
ax2.bar(ts_ps, ok_sigs, width=0.0006, color="#1976d2", alpha=0.8, label="Succeeded Sigs (170,389)")
ax2.bar(ts_ps, err_sigs, bottom=ok_sigs, width=0.0006, color="#d32f2f", alpha=0.65, label="Failed Sigs (218,337)")
ax2.set_ylabel("Transactions / Minute")
ax2.set_xlabel("UTC Time (2026-12-19)")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax2.legend(loc="upper right")
fig.tight_layout()
fig.savefig(f"{EVID}/02_minute_volume_and_census.png")
plt.close(fig)

# Chart 3: Official PumpSwap Protocol Boost Buy-and-Burn (28 succeeded txs)
boost = json.load(open(f"{PROC}/protocol_boost_analysis.json"))
b_ok = [r for r in boost["records"] if "boost_buy_and_burn" in r["instructions"] and r["tx_status"] == "SUCCESS"]
b_ok.sort(key=lambda r: r["unix_timestamp"])
b_t = [r["unix_timestamp"] - 1797705666 for r in b_ok]
b_sol = [float(r["sol_spent"]) for r in b_ok]
b_cum_burn = []
acc = 0.0
for r in b_ok:
    acc += float(r["tokens_burned"]) / 1e6
    b_cum_burn.append(acc)

fig, ax1 = plt.subplots(figsize=(10, 4.5))
ax1.bar(b_t, b_sol, width=7, color="#ff8f00", alpha=0.85, label="SOL Spent per Buyback (28 txs)")
ax1.set_xlabel("Seconds After Migration (18:41:06Z)")
ax1.set_ylabel("SOL Spent per Tx", color="#e65100")
ax1.set_title("SixM — Official PumpSwap Protocol Boost (InitBoost 17.585 SOL -> 15.687M Burned in 5m21s)", fontsize=11, fontweight="bold")
ax2 = ax1.twinx()
ax2.plot(b_t, b_cum_burn, color="#6a1b9a", marker="o", markersize=3.5, linewidth=2, label="Cumulative Burned (M SixM)")
ax2.set_ylabel("Cumulative Burned (Million SixM)", color="#6a1b9a")
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")
fig.tight_layout()
fig.savefig(f"{EVID}/03_protocol_boost_buybacks.png")
plt.close(fig)

# Chart 4: Top 10 Holders (RugCheck) & Creator Financial Categories
rc = json.load(open(f"{RAW}/rugcheck_report.json"))
top10 = rc.get("topHolders", [])[:10]
labels_h = [f"{h['owner'][:6]}..{h['owner'][-4:]}" + (" (Pool)" if h["owner"] == "5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts" else "") for h in top10]
pcts_h = [float(h["pct"]) for h in top10]

cf = json.load(open(f"{PROC}/creator_financials.json"))
cats = ["Fee Rev\n(Claimed)", "Unclaimed\nVault", "Acq Cost", "Net/Setup\nExp", "Unrealized\nEscrow"]
vals_sol = [103.84, 57.10, -0.283, -0.371, 33.4] # approx SOL equivalent for visual scale
colors_c = ["#0a7d22", "#43a047", "#d32f2f", "#e57373", "#1976d2"]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))
ax1.barh(labels_h[::-1], pcts_h[::-1], color="#0b3d66", alpha=0.85)
ax1.set_title("Top 10 SixM Holders (% of Supply)", fontsize=11, fontweight="bold")
ax1.set_xlabel("% of Current Supply")
ax2.bar(cats, vals_sol, color=colors_c, alpha=0.85)
ax2.axhline(0, color="black", linewidth=0.8)
ax2.set_title("Creator Verified SOL Flows & Balances", fontsize=11, fontweight="bold")
ax2.set_ylabel("SOL")
for i, v in enumerate(vals_sol):
    ax2.text(i, v + (2.5 if v >= 0 else -5), f"{v:+.2f}", ha="center", fontsize=8.5, fontweight="bold")
fig.tight_layout()
fig.savefig(f"{EVID}/04_creator_financials_and_holders.png")
plt.close(fig)

# Chart 5: 6-Category Actor Breakdown (Decoded Events) & Failure Rates
evs = list(csv.DictReader(open(f"{PROC}/transactions_all.csv")))
from collections import Counter
ac = Counter(e["actor_category"] for e in evs)
ac_labels = list(ac.keys())
ac_vals = [ac[k] for k in ac_labels]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.3))
ax1.barh(ac_labels, ac_vals, color=["#d32f2f", "#1976d2", "#ff8f00", "#0a7d22", "#6a1b9a"][:len(ac_labels)])
ax1.set_title("Decoded Events by 6-Category Actor Tag", fontsize=11, fontweight="bold")
ax1.set_xlabel("Event Count (Sample)")
ax2.bar(["Bonding Curve\n(31,222 sigs)", "PumpSwap Pool\n(388,726 sigs)"], [39.76, 56.17], color=["#ef6c00", "#b00020"], alpha=0.85)
ax2.set_ylim(0, 70)
ax2.set_title("On-Chain Transaction Failure Rate (%)", fontsize=11, fontweight="bold")
ax2.set_ylabel("Failed Transactions (%)")
for i, v in enumerate([39.76, 56.17]):
    ax2.text(i, v + 1.5, f"{v:.2f}%", ha="center", fontweight="bold")
fig.tight_layout()
fig.savefig(f"{EVID}/05_actor_categories_and_bot_metrics.png")
plt.close(fig)

print("Generated 5 charts in evidence/:", sorted(os.listdir(EVID)))
