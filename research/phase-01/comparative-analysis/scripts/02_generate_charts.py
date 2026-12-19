#!/usr/bin/env python3
"""Generate 6 high-resolution comparative charts for the Phase 01 Cross-Token Report."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path("/workspace/solana-intel/research/phase-01/comparative-analysis")
EV = OUT / "evidence"
EV.mkdir(parents=True, exist_ok=True)
bundle = json.loads((OUT / "processed/comparative_bundle.json").read_text(encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#cbd5e1",
    "axes.linewidth": 0.9,
    "grid.color": "#e2e8f0",
    "grid.linestyle": "--",
    "grid.linewidth": 0.7,
    "figure.facecolor": "white",
    "axes.facecolor": "#fafbfc",
})

COLORS = {
    "SixM": "#0f766e",
    "CHIPS": "#2563eb",
    "SANTARALLY": "#dc2626",
    "RUCKUS": "#d97706",
    "CATILITY": "#7c3aed",
}
TOKENS = ["SixM", "CHIPS", "SANTARALLY", "RUCKUS", "CATILITY"]
c_list = [COLORS[t] for t in TOKENS]

# Chart 1: Official PumpSwap Protocol Boost Comparison (Review 02)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=200)
boost = bundle["protocol_boost"]
burned_m = [r["tokens_burned"] / 1e6 for r in boost]
pct_sup = [r["pct_supply_burned"] for r in boost]
share_ps = [r["protocol_share_pumpswap_pct"] for r in boost]

bars1 = ax1.bar(TOKENS, burned_m, color=c_list, width=0.58, edgecolor="#1e293b", linewidth=0.6)
ax1.set_title("Protocol Boost: Tokens Burned (Millions) & % of 1B Supply\n(All 5 Vaults Funded ~17.5845 SOL -> 100% Spent & Closed)", fontsize=10.5, fontweight="bold", pad=10)
ax1.set_ylabel("Tokens Burned (Millions)", fontsize=9.5)
ax1.grid(axis="y", alpha=0.8)
ax1.set_ylim(0, max(burned_m) * 1.24)
for b, m, p in zip(bars1, burned_m, pct_sup):
    ax1.text(b.get_x() + b.get_width()/2, m + 1.8, f"{m:.2f}M\n({p:.2f}%)", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

bars2 = ax2.bar(TOKENS, share_ps, color=c_list, width=0.58, edgecolor="#1e293b", linewidth=0.6)
ax2.set_title("Protocol Buyback Share of PumpSwap Volume (%)\n(Strictly Separated from Organic Volume & Ads)", fontsize=10.5, fontweight="bold", pad=10)
ax2.set_ylabel("Share of PumpSwap Volume (%)", fontsize=9.5)
ax2.grid(axis="y", alpha=0.8)
ax2.set_ylim(0, max(share_ps) * 1.25)
for b, v, r in zip(bars2, share_ps, boost):
    ax2.text(b.get_x() + b.get_width()/2, v + 0.08, f"{v:.2f}%\n({r['buyback_succeeded_count']} txs)", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

plt.tight_layout()
plt.savefig(EV / "01_protocol_boost_comparison.png", dpi=200)
plt.close()

# Chart 2: Liquidity Retention vs Max Drawdown (100% LP Burn Myth)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=200)
master = bundle["master"]
liq_init = [r["liquidity_initial_usd"] / 1000.0 for r in master]
liq_cut = [r["liquidity_cutoff_usd"] / 1000.0 for r in master]
dd = [abs(r["max_drawdown_pct"]) for r in master]

x = np.arange(len(TOKENS))
w = 0.36
ax1.bar(x - w/2, liq_init, w, label="Initial PumpSwap Liquidity ($k)", color="#94a3b8", edgecolor="#334155", linewidth=0.6)
b2 = ax1.bar(x + w/2, liq_cut, w, label="Cutoff Liquidity ($k)", color=c_list, edgecolor="#1e293b", linewidth=0.6)
ax1.set_xticks(x); ax1.set_xticklabels(TOKENS)
ax1.set_title("Pool Liquidity: Initial vs Cutoff ($ Thousands)\n(All 5 Pools Had 100% LP Locked/Burned)", fontsize=10.5, fontweight="bold", pad=10)
ax1.set_ylabel("Liquidity (USD Thousands)", fontsize=9.5)
ax1.legend(fontsize=8.5, loc="upper right")
ax1.grid(axis="y", alpha=0.8)
ax1.set_ylim(0, 36.5)
for bar, chg in zip(b2, [r["liquidity_change_pct"] for r in master]):
    sign = "+" if chg > 0 else ""
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.6, f"{sign}{chg:.1f}%", ha="center", va="bottom", fontsize=8, fontweight="bold", color="#0f766e" if chg > 0 else "#b91c1c")

bars_dd = ax2.bar(TOKENS, dd, color=["#0f766e" if t == "SixM" else "#dc2626" for t in TOKENS], width=0.55, edgecolor="#1e293b", linewidth=0.6)
ax2.set_title("Peak-to-Trough Max Market Cap Drawdown (%)\n(SixM Recovered to ~$200k MC; Other 4 Collapsed)", fontsize=10.5, fontweight="bold", pad=10)
ax2.set_ylabel("Max Drawdown (%)", fontsize=9.5)
ax2.set_ylim(0, 115)
ax2.grid(axis="y", alpha=0.8)
for b, v, r in zip(bars_dd, dd, master):
    pk = r["peak_mcap_usd"] / 1000.0
    ax2.text(b.get_x() + b.get_width()/2, v + 1.8, f"-{v:.1f}%\n(Peak ${pk:.0f}k)", ha="center", va="bottom", fontsize=8.2, fontweight="bold")

plt.tight_layout()
plt.savefig(EV / "02_liquidity_and_drawdown.png", dpi=200)
plt.close()

# Chart 3: Creator Monetization Models
fig, ax = plt.subplots(figsize=(11.5, 5.0), dpi=200)
creators = bundle["creators"]
fee_usd = [r["creator_fee_swept_usd"] for r in creators]
sale_usd = [round(r["token_sale_proceeds_sol"] * 59.9, 2) for r in creators]
pnl_usd = [r["realized_net_pnl_usd"] for r in creators]

x = np.arange(len(TOKENS))
w = 0.26
ax.bar(x - w, fee_usd, w, label="Verified Creator Fee Sweeps ($)", color="#0f766e", edgecolor="#1e293b", linewidth=0.6)
ax.bar(x, sale_usd, w, label="Gross Token Sale Proceeds (Est. $)", color="#dc2626", edgecolor="#1e293b", linewidth=0.6)
ax.bar(x + w, pnl_usd, w, label="Verified Realized Net PnL ($)", color="#2563eb", edgecolor="#1e293b", linewidth=0.6)

ax.set_xticks(x)
ax.set_xticklabels([
    "SixM\n(Fee-Only, 0 Sales\n+$3.26k Unclaimed)",
    "CHIPS\n(100% Dump 29s\n+ FeeSharing)",
    "SANTARALLY\n(Serial, 53% Supply\n46 Sells + Fees)",
    "RUCKUS\n(Serial, 93% Dump\n29s + Fees)",
    "CATILITY\n(Serial 16x, 45%\nDump in 17m)"
], fontsize=8.5)
ax.set_title("Creator Monetization Comparison Across All 5 Tokens (USD)", fontsize=11.5, fontweight="bold", pad=12)
ax.set_ylabel("USD Value", fontsize=9.5)
ax.grid(axis="y", alpha=0.8)
ax.legend(fontsize=9, loc="upper right")
ax.set_ylim(0, 7400)
for i in range(len(TOKENS)):
    ax.text(x[i] - w, fee_usd[i] + 90, f"${fee_usd[i]:,.0f}", ha="center", va="bottom", fontsize=7.8, color="#0f766e", fontweight="bold")
    ax.text(x[i], sale_usd[i] + 90, f"${sale_usd[i]:,.0f}", ha="center", va="bottom", fontsize=7.8, color="#b91c1c", fontweight="bold")
    ax.text(x[i] + w, pnl_usd[i] + 90, f"${pnl_usd[i]:,.0f}", ha="center", va="bottom", fontsize=7.8, color="#1d4ed8", fontweight="bold")

plt.tight_layout()
plt.savefig(EV / "03_creator_monetization.png", dpi=200)
plt.close()

# Chart 4: Equivalent Elapsed-Time Windows From Migration (Timeline B)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=200)
wb = bundle["windows_migration"]
w_labels = ["1m", "5m", "15m", "30m", "1h", "2h", "Cutoff"]
col_map = {
    "SixM": "SixM_gecko_vol_usd",
    "CHIPS": "CHIPS_ps_vol_usd",
    "SANTARALLY": "SANTARALLY_ps_vol_usd",
    "RUCKUS": "RUCKUS_ps_vol_usd",
    "CATILITY": "CATILITY_ps_vol_usd",
}
for t in TOKENS:
    vals = [r[col_map[t]] for r in wb]
    pcts = [v / vals[-1] * 100.0 for v in vals]
    ax1.plot(w_labels, [v / 1000.0 for v in vals], marker="o", linewidth=2.2, label=t, color=COLORS[t])
    ax2.plot(w_labels, pcts, marker="o", linewidth=2.2, label=t, color=COLORS[t])

ax1.set_yscale("log")
ax1.set_title("Cumulative PumpSwap Volume Post-Migration (Log $k)\n(SixM=GeckoTerminal OHLCV; Others=100% On-Chain)", fontsize=10, fontweight="bold", pad=10)
ax1.set_ylabel("Cumulative Volume ($ Thousands, Log Scale)", fontsize=9)
ax1.grid(True, alpha=0.7)
ax1.legend(fontsize=8.5, loc="lower right")

ax2.set_title("Volume Front-Loading: % of Lifetime PumpSwap Volume\n(SANTARALLY & CATILITY Hit 99.9% by 15m; SixM Only 48.1%)", fontsize=10, fontweight="bold", pad=10)
ax2.set_ylabel("% of Cutoff PumpSwap Volume", fontsize=9)
ax2.set_ylim(0, 108)
ax2.axhline(90, color="#94a3b8", linestyle=":", linewidth=1.2)
ax2.grid(True, alpha=0.7)
ax2.legend(fontsize=8.5, loc="lower right")

plt.tight_layout()
plt.savefig(EV / "04_elapsed_windows_migration.png", dpi=200)
plt.close()

# Chart 5: Six-Category Activity Separation
fig, ax = plt.subplots(figsize=(11.5, 4.8), dpi=200)
sc_tokens = ["CHIPS", "SANTARALLY", "RUCKUS", "CATILITY"]
sc_map = {r["token"]: r for r in bundle["six_categories"]}
cats = [
    ("a_protocol_buybacks_usd", "A. Protocol Buybacks (Boost)", "#0f766e"),
    ("b_creator_attributed_usd", "B. Creator-Attributed", "#dc2626"),
    ("c_third_party_trading_usd", "C. Third-Party Trading", "#2563eb"),
    ("d_unattributed_automated_usd", "D. Unattributed Automated/Routed", "#d97706"),
    ("e_liquidity_operations_usd", "E. Liquidity Operations", "#64748b"),
]
bottom = np.zeros(len(sc_tokens))
for key, label, col in cats:
    vals = np.array([sc_map[t][key] / 1000.0 for t in sc_tokens])
    ax.bar(sc_tokens, vals, bottom=bottom, label=label, color=col, width=0.52, edgecolor="white", linewidth=0.6)
    bottom += vals

ax.set_title("Six-Category Activity Separation (USD Thousands)\n(SixM Omitted from Stack: Stratified Swap Sample Only; Full GeckoTerminal Vol = $1,048k)", fontsize=10.5, fontweight="bold", pad=10)
ax.set_ylabel("Activity Value (USD Thousands)", fontsize=9.5)
ax.grid(axis="y", alpha=0.8)
ax.legend(fontsize=8.5, loc="upper right")
for i, tot in enumerate(bottom):
    ax.text(i, tot + 2.0, f"${tot:,.1f}k", ha="center", va="bottom", fontsize=9, fontweight="bold")
ax.set_ylim(0, max(bottom) * 1.15)

plt.tight_layout()
plt.savefig(EV / "05_six_category_separation.png", dpi=200)
plt.close()

# Chart 6: Graduation Speed vs Total Volume (Log-Log)
fig, ax = plt.subplots(figsize=(10.5, 4.6), dpi=200)
grad_s = [r["graduation_duration_s"] for r in master]
vol_k = [r["volume_excl_protocol_usd"] / 1000.0 for r in master]
for t, gs, vk, r in zip(TOKENS, grad_s, vol_k, master):
    marker = "D" if r["completion"] == "VERIFIED_COMPLETE" else "o"
    ax.scatter(gs, vk, s=220, color=COLORS[t], marker=marker, edgecolor="#0f172a", linewidth=1.2, zorder=5)
    xy_off = (10, 8) if t != "RUCKUS" else (-115, -24)
    comp = r["completion"]
    ax.annotate(f"{t}\n({gs}s | ${vk:,.1f}k)\n[{comp}]", (gs, vk),
                textcoords="offset points", xytext=xy_off,
                fontsize=8.3, fontweight="bold", color=COLORS[t])

ax.set_xscale("log")
ax.set_yscale("log")
ax.set_title("Graduation Speed (Seconds) vs Trading Volume Excl. Protocol Buybacks ($k)\n(Diamond = VERIFIED_COMPLETE | Circle = VERIFIED_PARTIAL)", fontsize=10.5, fontweight="bold", pad=10)
ax.set_xlabel("Graduation Duration from Creation to PumpSwap Migration (Seconds, Log Scale)", fontsize=9.5)
ax.set_ylabel("Volume Excl. Protocol Buybacks ($ Thousands, Log Scale)", fontsize=9.5)
ax.set_xlim(4, 15000)
ax.set_ylim(20, 2500)
ax.grid(True, which="both", alpha=0.6)

plt.tight_layout()
plt.savefig(EV / "06_graduation_vs_volume.png", dpi=200)
plt.close()

print("Generated 6 comparative charts in", EV)