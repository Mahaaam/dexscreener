"""
SOL-Research-03 (SANTARALLY) — Generate High-Resolution Evidence Charts (PNG)
"""
import csv, json, os
from datetime import datetime, timezone
from decimal import Decimal
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

BASE = "/workspace/solana-intel/research/phase-01/03-SANTARALLY"
PROC = os.path.join(BASE, "processed")
EVID = os.path.join(BASE, "evidence")
os.makedirs(EVID, exist_ok=True)

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "#fafbfc",
    "axes.grid": True,
    "grid.alpha": 0.35,
    "grid.linestyle": "--",
    "font.size": 10,
})

mins = list(csv.DictReader(open(os.path.join(PROC, "minute_analysis.csv"))))
wallets = list(csv.DictReader(open(os.path.join(PROC, "wallets_summary.csv"))))
boosts = list(csv.DictReader(open(os.path.join(PROC, "protocol_boost_events.csv"))))
holders = list(csv.DictReader(open(os.path.join(PROC, "holder_distribution.csv"))))
cf = json.load(open(os.path.join(PROC, "creator_financials.json")))
bi = json.load(open(os.path.join(PROC, "bot_and_integrity.json")))

# Focus active window + tail (first 55 minutes cover 99.9% of activity; also show full 167m where helpful)
times = [datetime.fromtimestamp(int(r["unix"]), timezone.utc) for r in mins]
close_p = [float(r["close_usd"]) if r["close_usd"] else np.nan for r in mins]
mcap = [float(r["market_cap_usd"]) if r["market_cap_usd"] else np.nan for r in mins]
liq = [float(r["liquidity_usd"]) if r["liquidity_usd"] else np.nan for r in mins]
sol_res = [float(r["sol_reserve"]) if r["sol_reserve"] else np.nan for r in mins]
bvol = [float(r["buy_volume_usd"]) for r in mins]
svol = [float(r["sell_volume_usd"]) for r in mins]
tvol = [float(r["volume_usd"]) for r in mins]
net_flow = np.cumsum([float(r["net_flow_usd"]) for r in mins])
cum_wallets = np.cumsum([int(r["new_wallets"]) for r in mins])
dd = [float(r["max_drawdown"]) * 100 for r in mins]

# 1. Price & Market Cap + Drawdown (2-panel)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
ax1.plot(times, [m/1000 if not np.isnan(m) else np.nan for m in mcap], color="#0b3d66", lw=2, label="Market Cap ($K)")
ax1.fill_between(times, [m/1000 if not np.isnan(m) else 0 for m in mcap], color="#0b3d66", alpha=0.12)
ax1.set_ylabel("Market Cap ($K USD)", fontweight="bold")
ax1.set_title("SANTARALLY — Market Capitalization & Price Drawdown (UTC, 1-Min)", fontweight="bold", color="#0b3d66")
ax1.legend(loc="upper right")
ax2.plot(times, dd, color="#b00020", lw=1.8, label="Drawdown from Peak (%)")
ax2.fill_between(times, dd, 0, color="#b00020", alpha=0.15)
ax2.set_ylabel("Drawdown (%)", fontweight="bold")
ax2.set_xlabel("Time (UTC, 2026-12-19)")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax2.legend(loc="lower left")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "01_mcap_and_drawdown.png"), dpi=160)
plt.close()

# 2. Liquidity & SOL Reserve Over Time
fig, ax1 = plt.subplots(figsize=(11, 4.5))
ax1.plot(times, sol_res, color="#1b5e20", lw=2.2, label="Pool SOL Reserve (SOL)")
ax1.fill_between(times, [s if not np.isnan(s) else 0 for s in sol_res], color="#1b5e20", alpha=0.14)
ax1.set_ylabel("SOL Reserve (SOL)", color="#1b5e20", fontweight="bold")
ax2 = ax1.twinx()
ax2.plot(times, [l/1000 if not np.isnan(l) else np.nan for l in liq], color="#e65100", lw=1.8, ls="--", label="Symmetric Liquidity ($K USD)")
ax2.set_ylabel("Symmetric Liquidity ($K USD)", color="#e65100", fontweight="bold")
ax1.set_title("SANTARALLY — PumpSwap Pool SOL Reserve & Symmetric Liquidity", fontweight="bold", color="#0b3d66")
ax1.set_xlabel("Time (UTC, 2026-12-19)")
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "02_liquidity_and_reserves.png"), dpi=160)
plt.close()

# 3. Minute-by-Minute Buy vs Sell Volume + Cumulative Net Flow (first 60 mins where 99.9% happens)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
t60 = times[:60]
ax1.bar(t60, bvol[:60], width=0.0005, color="#0a7d22", alpha=0.85, label="Buy Volume ($)")
ax1.bar(t60, [-v for v in svol[:60]], width=0.0005, color="#b00020", alpha=0.85, label="Sell Volume ($)")
ax1.axhline(0, color="#333", lw=0.8)
ax1.set_ylabel("Volume ($ USD / min)", fontweight="bold")
ax1.set_title("SANTARALLY — Buy vs. Sell Volume & Cumulative Net Flow (First 60 Min)", fontweight="bold", color="#0b3d66")
ax1.legend(loc="upper right")
ax2.plot(t60, net_flow[:60], color="#0b3d66", lw=2, label="Cumulative Net Flow (Buy - Sell, $)")
ax2.axhline(0, color="#666", lw=0.8, ls="--")
ax2.fill_between(t60, net_flow[:60], 0, where=[x >= 0 for x in net_flow[:60]], color="#0a7d22", alpha=0.15)
ax2.fill_between(t60, net_flow[:60], 0, where=[x < 0 for x in net_flow[:60]], color="#b00020", alpha=0.15)
ax2.set_ylabel("Cum. Net Flow ($)", fontweight="bold")
ax2.set_xlabel("Time (UTC, 2026-12-19)")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax2.legend(loc="lower left")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "03_volume_and_netflow.png"), dpi=160)
plt.close()

# 4. Unique Participant Growth & Trading Concentration (Top 10 Wallets)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6))
ax1.plot(times, cum_wallets, color="#1565c0", lw=2.2)
ax1.fill_between(times, cum_wallets, color="#1565c0", alpha=0.15)
ax1.set_title("Cumulative Unique Traders Over Time", fontweight="bold", color="#0b3d66")
ax1.set_ylabel("Cumulative Unique Wallets")
ax1.set_xlabel("Time (UTC)")
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

top10 = wallets[:10]
labels = [f"{r['wallet'][:6]}..{r['wallet'][-4:]}\n({r['classification'][:10]})" for r in top10]
vols = [float(r["buy_value_usd"]) + float(r["sell_value_usd"]) for r in top10]
colors = ["#b00020" if r["classification"] == "CREATOR" else ("#e65100" if "AUTO" in r["classification"] or "BOT" in r["classification"] else "#0b3d66") for r in top10]
ax2.barh(labels[::-1], vols[::-1], color=colors[::-1])
ax2.set_title("Top 10 Wallets by Total Volume ($ USD)", fontweight="bold", color="#0b3d66")
ax2.set_xlabel("Total Volume ($ USD)")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "04_participants_and_concentration.png"), dpi=160)
plt.close()

# 5. Creator Financials Breakdown & Protocol Boost Burn Progression
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6))
cats = ["Acq. Cost\n(BuyV3)", "Gross Sales\n(46 Sells)", "Creator Fees\n(24 Sweeps)", "Net Expenses", "Realized\nNet Profit"]
cat_map = {c["category"]: float(c["amount_usd"]) for c in cf["categories"]}
vals = [-cat_map["3_token_acquisition_costs"], cat_map["2_gross_token_sale_proceeds"], cat_map["1_creator_fee_revenue"], -cat_map["4_network_and_trading_expenses"], cat_map["6_realized_pnl"]]
bar_cols = ["#b00020", "#0a7d22", "#1565c0", "#757575", "#00695c"]
ax1.bar(cats, vals, color=bar_cols)
ax1.axhline(0, color="#333", lw=0.8)
ax1.set_title("Creator Financial Breakdown ($ USD)", fontweight="bold", color="#0b3d66")
ax1.set_ylabel("Amount ($ USD)")
for i, v in enumerate(vals):
    ax1.text(i, v + (180 if v >= 0 else -320), f"${v:,.0f}", ha="center", fontsize=8.5, fontweight="bold")

b_times = [datetime.fromtimestamp(int(b["unix_timestamp"]), timezone.utc) for b in boosts]
b_cum_tok = np.cumsum([float(b["tokens_burned"]) / 1e6 for b in boosts])
ax2.step(b_times, b_cum_tok, where="post", color="#e65100", lw=2.2)
ax2.fill_between(b_times, b_cum_tok, step="post", color="#e65100", alpha=0.15)
ax2.set_title("Official PumpSwap Boost: Cumulative Burn (M Tokens)", fontweight="bold", color="#0b3d66")
ax2.set_ylabel("Cumulative Burned (Millions SANTARALLY)")
ax2.set_xlabel("Time (UTC)")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
plt.tight_layout()
plt.savefig(os.path.join(EVID, "05_creator_and_protocol_boost.png"), dpi=160)
plt.close()

# 6. Holder Distribution at Cutoff (Pool vs Top Non-Pool Holders vs Rest)
fig, ax = plt.subplots(figsize=(9, 4.5))
pool_pct = float(holders[0]["pct_of_supply"]) if holders else 97.45
top2_5 = sum(float(h["pct_of_supply"]) for h in holders[1:5])
top6_20 = sum(float(h["pct_of_supply"]) for h in holders[5:20])
other_pct = max(0.0, 100.0 - pool_pct - top2_5 - top6_20)
cats_h = ["PumpSwap Pool\n(937.79M)", "Top 2-5 Holders\n(23.82M)", "Top 6-20 Holders\n(0.72M)", "All Other Holders\n(55 wallets)"]
pcts_h = [pool_pct, top2_5, top6_20, other_pct]
ax.bar(cats_h, pcts_h, color=["#0b3d66", "#e65100", "#1565c0", "#757575"])
for i, p in enumerate(pcts_h):
    ax.text(i, p + 1.2, f"{p:.2f}%", ha="center", fontweight="bold")
ax.set_ylim(0, 108)
ax.set_ylabel("Share of Circulating Supply (%)")
ax.set_title("SANTARALLY — Supply Concentration at Cutoff (962.33M Total Supply)", fontweight="bold", color="#0b3d66")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "06_holder_distribution.png"), dpi=160)
plt.close()

print("Generated 6 high-resolution PNG charts in", EVID)
