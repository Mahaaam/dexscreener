#!/usr/bin/env python3
"""SOL-Research-04 (RUCKUS): Generate 6 High-Res Forensic Charts (evidence/) and
26-Worksheet Persian RTL Excel Workbook (excel/04_RUCKUS_Forensic_Research.xlsx)."""
import csv, json, os, sys
from decimal import Decimal
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timezone
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, BarChart, Reference

BASE = "/workspace/solana-intel/research/phase-01/04-RUCKUS"
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
EVID = os.path.join(BASE, "evidence")
EXCEL_DIR = os.path.join(BASE, "excel")
os.makedirs(EVID, exist_ok=True)
os.makedirs(EXCEL_DIR, exist_ok=True)

summary = json.load(open(os.path.join(PROC, "analytics_summary.json")))
rugcheck = json.load(open(os.path.join(RAW, "rugcheck_report.json")))
accts_meta = json.load(open(os.path.join(RAW, "accounts_and_meta.json")))
dex_init = json.load(open(os.path.join(RAW, "dexscreener_init_ruckus.json")))

def load_csv(name):
    with open(os.path.join(PROC, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))

all_events = load_csv("all_events.csv")
ps_swaps = load_csv("pumpswap_swaps.csv")
boost_events = load_csv("protocol_boost_events.csv")
wallets = load_csv("wallets_summary.csv")
creator_ledger = load_csv("creator_ledger.csv")
timeline_ab = load_csv("timeline_a_b.csv")
minute_rows = load_csv("minute_analysis.csv")

def fnum(v):
    if v is None or v == "" or v == "None": return None
    try: return float(v)
    except: return None

# ============================================================
# PART 1: GENERATE 6 HIGH-RES MATPLOTLIB CHARTS IN evidence/
# ============================================================
print("[1] Generating 6 forensic charts in evidence/...", flush=True)
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3})

ps_mins = [r for r in minute_rows if r["phase"] == "PUMPSWAP"]
times_ps = [datetime.fromtimestamp(int(r["unix"]), timezone.utc) for r in ps_mins]
mcaps_ps = [fnum(r["market_cap_usd"]) or 0 for r in ps_mins]
dds_ps = [(fnum(r["max_drawdown"]) or 0) * 100 for r in ps_mins]
liqs_ps = [fnum(r["liquidity_usd"]) or 0 for r in ps_mins]
sol_res_ps = [fnum(r["sol_reserve"]) or 0 for r in ps_mins]
bvols_ps = [fnum(r["buy_volume_usd"]) or 0 for r in ps_mins]
svols_ps = [fnum(r["sell_volume_usd"]) or 0 for r in ps_mins]
bovols_ps = [fnum(r["boost_volume_usd"]) or 0 for r in ps_mins]
net_cum = []
acc = 0.0
for r in ps_mins:
    acc += (fnum(r["net_flow_usd"]) or 0)
    net_cum.append(acc)

# Chart 1: Market Cap & Drawdown
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.0), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
ax1.plot(times_ps, mcaps_ps, color="#0b3d66", linewidth=1.8, label="Market Cap (USD)")
ax1.fill_between(times_ps, mcaps_ps, alpha=0.12, color="#0b3d66")
ax1.set_title("RUCKUS PumpSwap Market Cap & Drawdown (19:52 - 21:56 UTC, 2026-12-19)", fontweight="bold")
ax1.set_ylabel("Market Cap (USD)")
ax1.legend(loc="upper right")
ax2.plot(times_ps, dds_ps, color="#b00020", linewidth=1.5, label="Drawdown from Peak (%)")
ax2.fill_between(times_ps, dds_ps, 0, alpha=0.18, color="#b00020")
ax2.set_ylabel("Drawdown (%)")
ax2.set_xlabel("UTC Time")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax2.legend(loc="lower left")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "01_price_mcap_drawdown.png"), dpi=160)
plt.close()

# Chart 2: Minute Volume + Cumulative Net Flow
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.0), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
ax1.bar(times_ps, bvols_ps, width=0.00055, color="#0a7d22", alpha=0.8, label="Buy Volume (USD)")
ax1.bar(times_ps, [-x for x in svols_ps], width=0.00055, color="#b00020", alpha=0.8, label="Sell Volume (USD, inverted)")
ax1.bar(times_ps, bovols_ps, bottom=bvols_ps, width=0.00055, color="#e67e22", alpha=0.9, label="Protocol Boost Buyback (USD)")
ax1.axhline(0, color="#333", linewidth=0.8)
ax1.set_title("RUCKUS PumpSwap 1-Minute Volume (Buy / Sell / Protocol Boost) & Net Flow", fontweight="bold")
ax1.set_ylabel("Volume (USD)")
ax1.legend(loc="upper right")
ax2.plot(times_ps, net_cum, color="#1f618d", linewidth=1.8, label="Cumulative Net Flow (Buy - Sell, USD)")
ax2.axhline(0, color="#333", linewidth=0.8, linestyle="--")
ax2.set_ylabel("Cum. Net Flow (USD)")
ax2.set_xlabel("UTC Time")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax2.legend(loc="lower left")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "02_volume_buy_sell_netflow.png"), dpi=160)
plt.close()

# Chart 3: Liquidity & SOL Reserves
fig, ax1 = plt.subplots(figsize=(10, 4.4))
ax1.plot(times_ps, liqs_ps, color="#117864", linewidth=2, label="Total Pool Liquidity (USD)")
ax1.fill_between(times_ps, liqs_ps, alpha=0.14, color="#117864")
ax1.set_title("RUCKUS PumpSwap Liquidity Deterioration (USD & SOL Quote Reserve)", fontweight="bold")
ax1.set_ylabel("Liquidity (USD)", color="#117864")
ax1.set_xlabel("UTC Time")
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax2 = ax1.twinx()
valid_sr = [(t, s) for t, s in zip(times_ps, sol_res_ps) if s > 0]
if valid_sr:
    ax2.plot([x[0] for x in valid_sr], [x[1] for x in valid_sr], color="#7d3c98", linestyle="--", linewidth=1.5, label="SOL Quote Reserve")
ax2.set_ylabel("SOL Reserve", color="#7d3c98")
l1, lb1 = ax1.get_legend_handles_labels()
l2, lb2 = ax2.get_legend_handles_labels()
ax1.legend(l1 + l2, lb1 + lb2, loc="upper right")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "03_liquidity_reserves.png"), dpi=160)
plt.close()

# Chart 4: Unique Participants & Top-10 Wallets
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
cum_w = []
cw = 0
for r in ps_mins:
    cw += int(r["new_wallets"] or 0)
    cum_w.append(cw)
ax1.plot(times_ps, cum_w, color="#0b3d66", linewidth=2)
ax1.fill_between(times_ps, cum_w, alpha=0.12, color="#0b3d66")
ax1.set_title("Cumulative Unique Participants (PumpSwap)", fontweight="bold")
ax1.set_ylabel("Unique Wallets")
ax1.set_xlabel("UTC Time")
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

top10_w = wallets[:10]
labels_w = [w["wallet"][:6] + ".." for w in top10_w]
vols_w = [fnum(w["total_volume_usd"]) or 0 for w in top10_w]
ax2.barh(labels_w[::-1], vols_w[::-1], color="#2e86c1")
ax2.set_title("Top 10 Wallets by Volume (USD)", fontweight="bold")
ax2.set_xlabel("Total Volume (USD)")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "04_participants_concentration.png"), dpi=160)
plt.close()

# Chart 5: Protocol BoostBuyAndBurn (29 events)
bnb_rows = [e for e in boost_events if e["event_type"] == "PROTOCOL_BUYBACK_BURN"]
bnb_idx = list(range(1, len(bnb_rows) + 1))
bnb_sol = [fnum(e["sol_qty"]) or 0 for e in bnb_rows]
bnb_burn_cum = []
bcum = 0.0
for e in bnb_rows:
    bcum += (fnum(e["burn_qty"]) or 0) / 1e6
    bnb_burn_cum.append(bcum)
fig, ax1 = plt.subplots(figsize=(10, 4.4))
ax1.bar(bnb_idx, bnb_sol, color="#e67e22", alpha=0.85, label="SOL Spent per Event")
ax1.set_title("PumpSwap Protocol boost_buy_and_burn: 29 Events (17.5845 SOL -> 52.37M RUCKUS Burned)", fontweight="bold")
ax1.set_xlabel("Protocol Buyback Event #")
ax1.set_ylabel("SOL Spent", color="#d35400")
ax2 = ax1.twinx()
ax2.plot(bnb_idx, bnb_burn_cum, color="#b00020", marker="o", markersize=3.5, linewidth=2, label="Cumulative RUCKUS Burned (M)")
ax2.set_ylabel("Cumulative Burned (Millions RUCKUS)", color="#b00020")
l1, lb1 = ax1.get_legend_handles_labels()
l2, lb2 = ax2.get_legend_handles_labels()
ax1.legend(l1 + l2, lb1 + lb2, loc="center right")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "05_protocol_boost_burns.png"), dpi=160)
plt.close()

# Chart 6: Creator Financial Categories & 6-Category PumpSwap Breakdown
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
cf = summary["creator_financials"]
cr_labels = ["Acq. Cost\n(Outflow)", "Gross Sales\n(Inflow)", "Creator Fees\n(Inflow)", "Net Realized\nCashflow"]
cr_vals = [
    -float(cf["3_token_acquisition_costs"]["usd"]),
    float(cf["2_gross_token_sale_proceeds"]["usd"]),
    float(cf["1_creator_fee_revenue"]["usd"]),
    float(cf["6_realized_pnl"]["net_cashflow_incl_fees_usd"]),
]
cr_cols = ["#b00020", "#0a7d22", "#1e8449", "#0b3d66"]
ax1.bar(cr_labels, cr_vals, color=cr_cols)
ax1.axhline(0, color="#333", linewidth=0.8)
ax1.set_title("Creator Verified Cashflows (USD)", fontweight="bold")
ax1.set_ylabel("USD")
for i, v in enumerate(cr_vals):
    ax1.text(i, v + (12 if v >= 0 else -22), "$" + f"{v:,.1f}", ha="center", fontsize=8, fontweight="bold")

sc6 = summary["six_category_pumpswap"]
cat_labels = ["Third-Party\nTrading", "Unattributed\nAutomated", "Protocol\nBuyback", "Creator\nAttributed"]
cat_vals = [
    float(sc6.get("THIRD_PARTY_TRADING", {}).get("usd", 0)),
    float(sc6.get("UNATTRIBUTED_AUTOMATED", {}).get("usd", 0)),
    float(sc6.get("PROTOCOL_BUYBACK", {}).get("usd", 0)),
    float(sc6.get("CREATOR_ATTRIBUTED", {}).get("usd", 0)),
]
ax2.bar(cat_labels, cat_vals, color=["#2e86c1", "#8e44ad", "#e67e22", "#c0392b"])
ax2.set_title("PumpSwap Activity by Strict Category (USD)", fontweight="bold")
ax2.set_ylabel("USD")
for i, v in enumerate(cat_vals):
    ax2.text(i, v + 600, "$" + f"{v:,.0f}", ha="center", fontsize=8, fontweight="bold")
plt.tight_layout()
plt.savefig(os.path.join(EVID, "06_creator_financials.png"), dpi=160)
plt.close()
print("    Saved 6 charts in evidence/", flush=True)

# ============================================================
# PART 2: BUILD 26-SHEET PERSIAN RTL EXCEL WORKBOOK
# ============================================================
print("[2] Building 26-worksheet Persian RTL Excel workbook...", flush=True)
wb = openpyxl.Workbook()
wb.remove(wb.active)

F_TITLE = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
F_HDR = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
F_BOLD = Font(name="Calibri", size=10, bold=True, color="1A1A1A")
F_REG = Font(name="Calibri", size=10, color="1A1A1A")
F_LINK = Font(name="Calibri", size=9, color="0563C1", underline="single")
F_BUY = Font(name="Calibri", size=10, bold=True, color="0A7D22")
F_SELL = Font(name="Calibri", size=10, bold=True, color="B00020")
F_BOOST = Font(name="Calibri", size=10, bold=True, color="B75B00")

FILL_NAVY = PatternFill("solid", fgColor="0B3D66")
FILL_SLATE = PatternFill("solid", fgColor="1F4E79")
FILL_BUY = PatternFill("solid", fgColor="E6F4EA")
FILL_SELL = PatternFill("solid", fgColor="FCE8E6")
FILL_BOOST = PatternFill("solid", fgColor="FEF5E7")
FILL_ZEBRA = PatternFill("solid", fgColor="F8FAFC")

THIN = Side(border_style="thin", color="CCCCCC")
BDR = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
AL_RTL = Alignment(horizontal="right", vertical="center", wrap_text=True)
AL_CTR = Alignment(horizontal="center", vertical="center", wrap_text=True)
AL_NUM = Alignment(horizontal="left", vertical="center")

def make_sheet(name, title_fa, headers, freeze="A4"):
    ws = wb.create_sheet(title=name)
    ws.views.sheetView[0].rightToLeft = True
    ncols = max(len(headers), 2)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c1 = ws.cell(1, 1, title_fa)
    c1.font = F_TITLE; c1.fill = FILL_NAVY; c1.alignment = AL_RTL
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 6
    for ci, h in enumerate(headers, 1):
        c = ws.cell(3, ci, h)
        c.font = F_HDR; c.fill = FILL_SLATE; c.alignment = AL_CTR; c.border = BDR
    ws.row_dimensions[3].height = 24
    if freeze: ws.freeze_panes = freeze
    return ws

def style_data_rows(ws, start_row, end_row, ncols, buy_sell_col=None, link_col=None):
    for r in range(start_row, end_row + 1):
        ev_val = str(ws.cell(r, buy_sell_col).value or "") if buy_sell_col else ""
        row_fill = FILL_ZEBRA if r % 2 == 0 else None
        if ev_val == "BUY": row_fill = FILL_BUY
        elif ev_val == "SELL": row_fill = FILL_SELL
        elif "BOOST" in ev_val or "BUYBACK" in ev_val: row_fill = FILL_BOOST
        for c in range(1, ncols + 1):
            cell = ws.cell(r, c)
            cell.border = BDR
            if row_fill: cell.fill = row_fill
            if link_col and c == link_col and cell.value and str(cell.value).startswith("http"):
                cell.hyperlink = str(cell.value)
                cell.font = F_LINK; cell.alignment = AL_NUM
            elif buy_sell_col and c == buy_sell_col:
                cell.font = F_BUY if ev_val == "BUY" else (F_SELL if ev_val == "SELL" else (F_BOOST if "BOOST" in ev_val or "BUYBACK" in ev_val else F_REG))
                cell.alignment = AL_CTR
            elif isinstance(cell.value, (int, float)):
                cell.font = F_REG; cell.alignment = AL_NUM
            else:
                cell.font = F_REG; cell.alignment = AL_RTL
    ws.auto_filter.ref = f"A3:{get_column_letter(ncols)}{max(end_row, 3)}"

def autofit(ws, max_w=46):
    for col in ws.columns:
        cl = get_column_letter(col[0].column)
        best = 12
        for cell in col[:80]:
            v = str(cell.value or "")
            if v.startswith("="): continue
            best = max(best, min(len(v) + 3, max_w))
        ws.column_dimensions[cl].width = best

ps = summary["pumpswap_complete"]
cn = summary["census"]
dx = summary["dexscreener_reconciliation"]
last_tx_row = 3 + len(all_events)

# 01_Dashboard
ws01 = make_sheet("01_Dashboard", "داشبورد اجرایی پژوهش فارنزیک توکن RUCKUS (SOL-Research-04)", ["شاخص کلیدی (KPI)", "مقدار", "واحد / توضیح", "سطح تایید"], freeze="A4")
dash_rows = [
    ["نام و نماد توکن", "Ruckus (RUCKUS)", "SPL Token-2022 (CreateV2)", "VERIFIED"],
    ["آدرس مینت (Mint)", summary["mint"], "دقیقاً تایید شده در شبکه اصلی سولانا", "VERIFIED"],
    ["آدرس استخر کانونیکال PumpSwap", summary["pool"], "تنها استخر فعال PumpSwap", "VERIFIED"],
    ["زمان برش مشترک (UTC / تهران)", f"{summary['cutoff_utc']} | {summary['cutoff_tehran']}", f"Unix: {summary['cutoff_unix']}", "VERIFIED"],
    ["زمان ساخت توکن (UTC / تهران)", f"{summary['creation_utc']} | {summary['creation_tehran']}", "Slot 483501240", "VERIFIED"],
    ["زمان مهاجرت به PumpSwap", f"{summary['migration_utc']} | {summary['migration_tehran']}", "مدت زمان Bonding Curve: 86.4 دقیقه (5,183 ثانیه)", "VERIFIED"],
    ["تعداد کل امضاهای استخر تا زمان برش", cn["pool_sigs_in_cutoff"], f"موفق: {cn['pool_sigs_in_cutoff_ok']} (100% بازیابی) | ناموفق: {cn['pool_sigs_in_cutoff_fail']}", "VERIFIED"],
    ["کل رویدادهای رمزگشایی‌شده (فرمول)", f"=COUNTA('06_All_Transactions'!A4:A{last_tx_row})", "کل رویدادهای ثبت‌شده در دیتابیس", "VERIFIED"],
    ["حجم معاملات عادی PumpSwap (دلار)", float(ps["regular_volume_usd"]), f"{ps['regular_swaps']} سوآپ ({ps['buys']} خرید / {ps['sells']} فروش) | {ps['regular_volume_sol']} SOL", "VERIFIED"],
    ["بازخرید پروتکلی PumpSwap (BoostBuyAndBurn)", float(ps["protocol_boost_vol_usd"]), f"{ps['protocol_boost_events']} رویداد | {ps['protocol_boost_vol_sol']} SOL | {ps['protocol_share_of_pumpswap_vol_pct']}% حجم کل PumpSwap", "VERIFIED"],
    ["مجموع حجم PumpSwap با احتساب Boost (فرمول)", "=B12+B13", "مجموع معاملات عادی و بازخرید پروتکلی (USD)", "VERIFIED"],
    ["توکن‌های سوزانده‌شده توسط پروتکل Boost", float(ps["protocol_boost_burned_tokens"]), "5.237% از عرضه اولیه ۱ میلیاردی | خزانه Boost بسته (مانده ۰)", "VERIFIED"],
    ["اوج ارزش بازار (Peak Market Cap)", float(ps["peak_mcap_usd"]), "اوج قیمت: USD " + ps["peak_price_usd"], "VERIFIED"],
    ["حداکثر افت قیمت (Max Drawdown)", float(ps["max_drawdown_pct"]) / 100.0, "از اوج PumpSwap تا کف پس از اوج", "VERIFIED"],
    ["نقدینگی اولیه در مهاجرت (USD)", float(ps["liquidity_initial_usd"]), "67.4730 SOL + 206.74M RUCKUS (LP قفل/سوخته 100%)", "VERIFIED"],
    ["نقدینگی در زمان برش (USD)", float(ps["liquidity_cutoff_usd"]), f"ذخیره SOL: {ps['liquidity_cutoff_sol']} SOL (-65.1% افت نقدینگی)", "VERIFIED"],
    ["معامله‌گران یکتا در PumpSwap", ps["unique_pumpswap_traders"], f"سهم ۵ کیف‌پول برتر: {ps['top5_trader_vol_share_pct']}% | ۱۰ برتر: {ps['top10_trader_vol_share_pct']}%", "VERIFIED"],
    ["خالص جریان نقدی محقق‌شده خالق (با کارمزدها)", float(cf["6_realized_pnl"]["net_cashflow_incl_fees_usd"]), f"{cf['6_realized_pnl']['net_cashflow_incl_fees_sol']} SOL (فروش ۲۹ ثانیه اول + ۷ برداشت کارمزد)", "VERIFIED"],
    ["درآمد رسمی کارمزد خالق (۷ تراکنش)", float(cf["1_creator_fee_revenue"]["usd"]), f"{cf['1_creator_fee_revenue']['sol']} SOL", "VERIFIED"],
    ["وضعیت تکمیل و کیفیت داده", summary["completion_classification"], "100% PumpSwap & Creator کامل | Bonding Curve نمونه‌برداری (87.6% پراب بدون تغییر ربات)", "VERIFIED"],
]
for i, row in enumerate(dash_rows, 4):
    for j, val in enumerate(row, 1): ws01.cell(i, j, val)
ws01.cell(17, 2).number_format = "0.00%"
for r_usd in (12, 13, 14, 16, 18, 19, 21, 22):
    ws01.cell(r_usd, 2).number_format = "$#,##0.00"
style_data_rows(ws01, 4, 3 + len(dash_rows), 4)
autofit(ws01)

# 02_Token_Identity
ws02 = make_sheet("02_Token_Identity", "شناسایی و مشخصات فنی توکن RUCKUS", ["فیلد", "مقدار", "منبع / توضیح"])
id_rows = [
    ["نام توکن (Name)", "Ruckus", "On-chain Token-2022 Metadata Extension"],
    ["نماد (Symbol)", "RUCKUS", "On-chain Token-2022 Metadata Extension"],
    ["آدرس مینت (Mint Address)", summary["mint"], "Solana Mainnet"],
    ["برنامه توکن (Token Program)", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb (SPL Token-2022)", "CreateV2"],
    ["اعشار (Decimals)", 6, "getAccountInfo"],
    ["عرضه اولیه (Original Supply)", 1000000000, "MintTo در تراکنش ساخت"],
    ["عرضه فعلی پس از سوزاندن (Current Supply)", 947628123.873166, "getTokenSupply (52,371,876.13 توکن توسط BoostBuyAndBurn سوزانده شد)"],
    ["تراکنش ساخت (Creation Signature)", summary["creation_sig"], f"https://solscan.io/tx/{summary['creation_sig']}"],
    ["اسلات و زمان ساخت", f"Slot 483501240 | {summary['creation_utc']} | {summary['creation_tehran']}", "On-chain"],
    ["کیف‌پول خالق و پرداخت‌کننده کارمزد", summary["creator"], "تایید شده به عنوان signer و fee_payer در CreateV2"],
    ["Mint Authority", "NULL (Revoked)", "تایید شده در getAccountInfo"],
    ["Freeze Authority", "NULL (Revoked)", "تایید شده در getAccountInfo"],
    ["Metadata Update Authority", "NULL (Immutable)", "تایید شده در Token-2022 tokenMetadata extension"],
    ["Token Extensions", "metadataPointer, tokenMetadata", "بدون Transfer Fee Extension"],
    ["تخصیص و خرید اولیه خالق", "96,449,438.144093 RUCKUS (9.645%) برای 3.0359989 SOL", "در همان تراکنش ساخت"],
    ["متادیتای خارج از زنجیره (URI)", "https://meta.uxento.io/data/9af74a11-0bae-4f42-860b-458c476bc20b", "توضیح: Launched on discord.gg/uxento"],
    ["وب‌سایت / شبکه اجتماعی", "https://x.com/Ruckus_thecat | توییت راه‌اندازی: x.com/sunshinenath0/status/2134354383735341418", "بدون وب‌سایت مستقل"],
    ["پلتفرم راه‌اندازی و استخر کانونیکال", f"Pump.fun -> PumpSwap ({summary['pool']})", "تک‌استخر؛ بدون استخر ثانویه"],
    ["وضعیت Protocol Boost", "PumpSwap Protocol Boost فعال (InitBoost + 29 BoostBuyAndBurn)", "تامین‌شده از 17.5845 SOL ذخیره Bonding Curve"],
    ["وضعیت قفل نقدینگی (LP Lock/Burn)", "100% قفل/سوخته (lpLockedPct = 100 در RugCheck)", "بدون برداشت LP توسط خالق"],
    ["قرارداد وستینگ (Vesting Contract)", "Streamflow: DLdUya4PypcwS2G1yyMSqoP6uJ2cvHBnFpBeEnfq1DeT (17,085,000 RUCKUS)", "قفل‌شده ۳۱ دقیقه پس از ساخت توسط خالق"],
    ["امتیاز ریسک RugCheck", f"Score: {rugcheck.get('score')} (Normalized: {rugcheck.get('score_normalised')})", "هشدار Danger: سابقه توکن‌های راگ‌شده توسط خالق + نقدینگی پایین"],
]
for i, r in enumerate(id_rows, 4):
    for j, v in enumerate(r, 1): ws02.cell(i, j, v)
style_data_rows(ws02, 4, 3 + len(id_rows), 3)
autofit(ws02)

# 03_Launch_Timeline
tl_hdr = ["خط زمانی", "پنجره زمانی", "مدت (ثانیه)", "وضعیت", "رویدادها", "تعداد خرید", "تعداد فروش", "تعداد Boost", "حجم خرید (SOL)", "حجم فروش (SOL)", "حجم Boost (SOL)", "حجم کل (USD)", "حجم خرید (USD)", "حجم فروش (USD)", "حجم Boost (USD)", "خالص جریان (USD)", "کیف‌پول یکتا", "قیمت باز (USD)", "سقف قیمت (USD)", "کف قیمت (USD)", "قیمت بسته (USD)"]
ws03 = make_sheet("03_Launch_Timeline", "تحلیل خط زمانی A (از ساخت توکن) و خط زمانی B (از ساخت استخر PumpSwap)", tl_hdr)
for i, r in enumerate(timeline_ab, 4):
    vals = [r["timeline"], r["window"], fnum(r["seconds"]), r["status"], fnum(r.get("tx_events")), fnum(r.get("buy_count")), fnum(r.get("sell_count")), fnum(r.get("boost_count")), fnum(r.get("buy_vol_sol")), fnum(r.get("sell_vol_sol")), fnum(r.get("boost_vol_sol")), fnum(r.get("total_vol_usd")), fnum(r.get("buy_vol_usd")), fnum(r.get("sell_vol_usd")), fnum(r.get("boost_vol_usd")), fnum(r.get("net_flow_usd")), fnum(r.get("unique_wallets")), fnum(r.get("open_price_usd")), fnum(r.get("high_price_usd")), fnum(r.get("low_price_usd")), fnum(r.get("close_price_usd"))]
    for j, v in enumerate(vals, 1): ws03.cell(i, j, v if v is not None else "NOT AVAILABLE")
style_data_rows(ws03, 4, 3 + len(timeline_ab), len(tl_hdr))
autofit(ws03)

# 04_Bonding_Curve
bc_evs = [e for e in all_events if e["market_phase"] == "BONDING_CURVE"]
bc_hdr = ["ردیف", "زمان UTC", "زمان تهران", "اسلات", "نوع رویداد", "دستور", "دسته‌بندی", "مقدار توکن", "مقدار SOL", "ارزش USD", "قیمت USD", "معامله‌گر واقعی", "امضای کامل", "لینک Solscan"]
ws04 = make_sheet("04_Bonding_Curve", "تحلیل فاز پیش از مهاجرت (Pump.fun Bonding Curve — نمونه اولیه، میانی و پیش از مهاجرت)", bc_hdr)
for i, e in enumerate(bc_evs, 4):
    vals = [i-3, e["utc_timestamp"], e["tehran_timestamp"], int(e["slot"]), e["event_type"], e["instruction_name"], e["activity_category"], fnum(e["token_qty"]), fnum(e["sol_qty"]), fnum(e["usd_value"]), fnum(e["token_price_usd"]), e["actual_trader"], e["signature"], e["solscan_url"]]
    for j, v in enumerate(vals, 1): ws04.cell(i, j, v if v is not None else "UNKNOWN")
style_data_rows(ws04, 4, 3 + len(bc_evs), len(bc_hdr), buy_sell_col=5, link_col=14)
autofit(ws04)

# 05_Pool_Migration
ws05 = make_sheet("05_Pool_Migration", "تحلیل کامل مهاجرت از Pump.fun به استخر PumpSwap و راه‌اندازی خزانه Boost", ["مورد", "مقدار", "جزئیات و شواهد زنجیره‌ای"])
mig_rows = [
    ["تراکنش مهاجرت (MigrateV2 + CreatePool + InitBoost)", summary["migration_sig"], f"https://solscan.io/tx/{summary['migration_sig']}"],
    ["اسلات و زمان مهاجرت", f"Slot 483525110 | {summary['migration_utc']} | {summary['migration_tehran']}", "مدت زمان از ساخت تا مهاجرت: 5,183 ثانیه (86 دقیقه و 23 ثانیه)"],
    ["کل SOL خروجی از Bonding Curve", 85.072472214, "حساب مبدا: 87sgSNfLUsou7tAsY6AXtRXtZNypBvttr5Za3pNcENqv"],
    ["SOL منتقل‌شده به استخر PumpSwap", 67.472966523, "خزانه WSOL استخر: 81sjhRP2n6aBqxL1QknTTXMkeDBJ18MaPAHTYmktpkqA"],
    ["توکن منتقل‌شده به استخر PumpSwap", 206736753.782716, "خزانه توکن استخر: AeWHoQAigPpiZa9U2DViSkoNLyxEkYTf6WVg3SZP2oUu (20.67% عرضه)"],
    ["SOL اختصاص‌یافته به خزانه پروتکل Boost (InitBoost)", 17.584505690, "خزانه Boost: DzrHx9sWkiTvCoYiySXbyr3f4XocHWR5YgrYM81KwMwk (ATA: F9Ao6uuPmeFHwwyXqwf2YVfnZAN5Q1MBHQxzUyhv5SVi)"],
    ["نرخ SOL/USD در زمان مهاجرت", 59.85, "Coinbase 1m close candle"],
    ["قیمت اولیه در PumpSwap (SOL / USD)", "0.0000003264 SOL | USD 0.00001953", "نسبت ذخیره 67.4730 SOL / 206.7368M RUCKUS"],
    ["نقدینگی اولیه PumpSwap (USD)", float(ps["liquidity_initial_usd"]), "2 × 67.4730 SOL × 59.85 USD"],
    ["ارزش بازار اولیه در مهاجرت (USD)", 19533.00, "بر مبنای عرضه ۱ میلیاردی قبل از سوزاندن Boost"],
    ["تراکنش‌های ناموفق اسنایپ قبل/حین مهاجرت", 3683, "ربات‌ها از اسلات 483525109 با خطای Custom 3012 (AccountNotInitialized) تلاش به خرید داشتند"],
]
for i, r in enumerate(mig_rows, 4):
    for j, v in enumerate(r, 1): ws05.cell(i, j, v)
style_data_rows(ws05, 4, 3 + len(mig_rows), 3)
autofit(ws05)

# 06_All_Transactions
tx_hdr = ["ID", "زمان UTC", "زمان تهران", "Unix", "اسلات", "اندیس دستور", "امضای کامل تراکنش", "شناسه رویداد", "وضعیت", "پلتفرم", "فاز بازار", "نوع رویداد", "دستور Anchor", "دسته‌بندی ۶گانه", "مقدار توکن", "مقدار SOL", "ارزش USD", "نرخ SOL/USD", "قیمت USD", "قیمت SOL", "ارزش بازار USD", "نقدینگی USD", "معامله‌گر واقعی", "پرداخت‌کننده کارمزد", "مسیریابی", "کارمزد شبکه SOL", "لینک Solscan"]
ws06 = make_sheet("06_All_Transactions", "پایگاه داده کامل رویدادهای رمزگشایی‌شده (100% PumpSwap + نمونه Bonding Curve + خالق)", tx_hdr)
for i, e in enumerate(all_events, 4):
    vals = [int(e["record_id"]), e["utc_timestamp"], e["tehran_timestamp"], int(e["unix_timestamp"]), int(e["slot"]), f"{e['outer_ix']}:{e['inner_ix']}", e["signature"], e["event_id"], e["tx_status"], e["platform"], e["market_phase"], e["event_type"], e["instruction_name"], e["activity_category"], fnum(e["token_qty"]), fnum(e["sol_qty"]), fnum(e["usd_value"]), fnum(e["sol_usd_rate"]), fnum(e["token_price_usd"]), fnum(e["token_price_sol"]), fnum(e["market_cap_usd"]), fnum(e["liquidity_usd"]), e["actual_trader"], e["fee_payer"], e["router_programs"] or "DIRECT", fnum(e["network_fee_sol"]), e["solscan_url"]]
    for j, v in enumerate(vals, 1): ws06.cell(i, j, v if v is not None else "UNKNOWN")
style_data_rows(ws06, 4, 3 + len(all_events), len(tx_hdr), buy_sell_col=12, link_col=27)
autofit(ws06, max_w=34)

# 07_Trades_Over_100
t100 = [e for e in all_events if e["include_in_aggregates"] == "True" and (fnum(e["usd_value"]) or 0) > 100]
ws07 = make_sheet("07_Trades_Over_100", f"معاملات بالای ۱۰۰ دلار ({len(t100)} معامله تاییدشده)", bc_hdr)
for i, e in enumerate(t100, 4):
    vals = [i-3, e["utc_timestamp"], e["tehran_timestamp"], int(e["slot"]), e["event_type"], e["instruction_name"], e["activity_category"], fnum(e["token_qty"]), fnum(e["sol_qty"]), fnum(e["usd_value"]), fnum(e["token_price_usd"]), e["actual_trader"], e["signature"], e["solscan_url"]]
    for j, v in enumerate(vals, 1): ws07.cell(i, j, v if v is not None else "UNKNOWN")
style_data_rows(ws07, 4, 3 + len(t100), len(bc_hdr), buy_sell_col=5, link_col=14)
autofit(ws07)

# 08_Large_Trades
ws08 = make_sheet("08_Large_Trades", "تحلیل آستانه‌های اندازه معامله (All / >10 / >50 / >100 / >500 / >1k / >5k USD) و ۵۰ معامله بزرگ", ["آستانه دلاری / ردیف", "تعداد کل بازیابی", "حجم کل (USD)", "تعداد PumpSwap", "حجم PumpSwap (USD)", "توضیح / امضا"])
r_cur = 4
for th in summary["thresholds"]:
    lbl = "همه معاملات (> 0 USD)" if th["threshold_usd"] == 0 else f"بالای {th['threshold_usd']:,} USD"
    vals = [lbl, th["all_recovered_count"], float(th["all_recovered_vol_usd"]), th["pumpswap_count"], float(th["pumpswap_vol_usd"]), "هیچ معامله نهنگ بالای 500 USD وجود نداشته است" if th["threshold_usd"] >= 500 else "تاییدشده آن‌چین"]
    for j, v in enumerate(vals, 1): ws08.cell(r_cur, j, v)
    r_cur += 1
r_cur += 1
top50 = sorted([e for e in all_events if e["include_in_aggregates"] == "True" and fnum(e["usd_value"])], key=lambda x: fnum(x["usd_value"]), reverse=True)[:50]
for k, e in enumerate(top50, 1):
    vals = [f"رتبه {k} ({e['event_type']})", e["utc_timestamp"], fnum(e["usd_value"]), fnum(e["sol_qty"]), e["actual_trader"], e["solscan_url"]]
    for j, v in enumerate(vals, 1): ws08.cell(r_cur, j, v)
    r_cur += 1
style_data_rows(ws08, 4, r_cur - 1, 6, link_col=6)
autofit(ws08)

# 09_Minute_Analysis
m_hdr = ["دقیقه UTC", "دقیقه تهران", "فاز", "باز USD", "سقف USD", "کف USD", "بسته USD", "حجم کل USD", "حجم خرید USD", "حجم فروش USD", "حجم Boost USD", "خالص جریان USD", "تعداد خرید", "تعداد فروش", "تعداد Boost", "کیف‌پول یکتا", "جدید", "بازگشتی", "ذخیره SOL", "ذخیره توکن", "نقدینگی USD", "تغییر نقدینگی USD", "ارزش بازار USD", "نوسان", "افت از اوج", "سهم ۵ برتر", "فعالیت خالق", "فعالیت ربات", "کارمزد خالق SOL", "نوع مشاهده"]
ws09 = make_sheet("09_Minute_Analysis", "جدول پیوسته دقیقه‌به‌دقیقه از ساخت توکن تا زمان برش (211 دقیقه)", m_hdr)
for i, r in enumerate(minute_rows, 4):
    vals = [r["minute_utc"], r["minute_tehran"], r["phase"], fnum(r["open_usd"]), fnum(r["high_usd"]), fnum(r["low_usd"]), fnum(r["close_usd"]), fnum(r["volume_usd"]), fnum(r["buy_volume_usd"]), fnum(r["sell_volume_usd"]), fnum(r["boost_volume_usd"]), fnum(r["net_flow_usd"]), int(r["buy_count"]), int(r["sell_count"]), int(r["boost_count"]), int(r["unique_wallets"]), int(r["new_wallets"]), int(r["returning_wallets"]), fnum(r["sol_reserve"]), fnum(r["token_reserve"]), fnum(r["liquidity_usd"]), fnum(r["liquidity_change_usd"]), fnum(r["market_cap_usd"]), fnum(r["volatility"]), fnum(r["max_drawdown"]), fnum(r["top5_volume_share"]), int(r["creator_activity"]), int(r["automated_activity_count"]), fnum(r["creator_fee_sol"]), r["observed_or_estimated"]]
    for j, v in enumerate(vals, 1): ws09.cell(i, j, v if v is not None else "UNKNOWN")
style_data_rows(ws09, 4, 3 + len(minute_rows), len(m_hdr))
autofit(ws09, max_w=24)

ps_start_row = next((i for i, r in enumerate(minute_rows, 4) if r["phase"] == "PUMPSWAP"), 4)
ps_end_row = 3 + len(minute_rows)
ch_vol = BarChart()
ch_vol.title = "حجم معاملات دقیقه‌به‌دقیقه PumpSwap (USD)"
ch_vol.y_axis.title = "USD"
ch_vol.add_data(Reference(ws09, min_col=8, min_row=ps_start_row, max_row=ps_end_row), titles_from_data=False)
ch_vol.width = 18; ch_vol.height = 9
ws09.add_chart(ch_vol, "AF4")

# 10_Wallet_Summary
w_hdr = ["آدرس کامل کیف‌پول", "اولین مشاهده UTC", "آخرین مشاهده UTC", "تعداد خرید", "تعداد فروش", "توکن خریداری‌شده", "توکن فروخته‌شده", "ارزش خرید SOL", "ارزش خرید USD", "ارزش فروش SOL", "ارزش فروش USD", "میانگین قیمت خرید", "میانگین قیمت فروش", "مانده تخمینی در برش", "سود/زیان محقق USD", "سود/زیان تحقق‌نیافته USD", "هزینه تراکنش SOL", "مدت نگهداری (ثانیه)", "حجم کل USD", "سهم از حجم", "رابطه با خالق", "طبقه‌بندی کیف‌پول", "اطمینان", "امضای شاهد"]
ws10 = make_sheet("10_Wallet_Summary", f"پایگاه داده کامل کیف‌پول‌ها ({len(wallets)} آدرس یکتا)", w_hdr)
for i, w in enumerate(wallets, 4):
    vals = [w["wallet"], w["first_seen_utc"], w["last_seen_utc"], int(w["buy_count"]), int(w["sell_count"]), fnum(w["tokens_bought"]), fnum(w["tokens_sold"]), fnum(w["buy_value_sol"]), fnum(w["buy_value_usd"]), fnum(w["sell_value_sol"]), fnum(w["sell_value_usd"]), fnum(w["avg_buy_price_usd"]), fnum(w["avg_sell_price_usd"]), fnum(w["balance_at_cutoff"]), fnum(w["realized_pnl_usd"]), fnum(w["unrealized_pnl_usd"]), fnum(w["tx_costs_sol"]), int(w["holding_duration_s"]), fnum(w["total_volume_usd"]), fnum(w["volume_share"]), w["creator_relationship"], w["wallet_class"], w["confidence"], w["evidence_sig"]]
    for j, v in enumerate(vals, 1): ws10.cell(i, j, v if v is not None else "UNKNOWN")
style_data_rows(ws10, 4, 3 + len(wallets), len(w_hdr))
autofit(ws10, max_w=32)

# 11_Creator_Activity
c_hdr = ["زمان UTC", "زمان تهران", "اسلات", "اقدام", "تغییر SOL", "تغییر توکن RUCKUS", "نرخ SOL/USD", "ارزش دلاری (USD)", "کارمزد شبکه SOL", "امضای کامل", "لینک Solscan"]
ws11 = make_sheet("11_Creator_Activity", f"ریز کامل فعالیت‌های زنجیره‌ای خالق تاییدشده ({summary['creator']})", c_hdr)
for i, r in enumerate(creator_ledger, 4):
    vals = [r["utc_timestamp"], r["tehran_timestamp"], int(r["slot"]), r["action"], fnum(r["sol_delta"]), fnum(r["token_delta"]), fnum(r["sol_usd_rate"]), fnum(r["usd_delta"]), fnum(r["network_fee_sol"]), r["signature"], r["solscan_url"]]
    for j, v in enumerate(vals, 1): ws11.cell(i, j, v)
style_data_rows(ws11, 4, 3 + len(creator_ledger), len(c_hdr), buy_sell_col=4, link_col=11)
autofit(ws11)

# 12_Related_Wallets
ws12 = make_sheet("12_Related_Wallets", "تحلیل کیف‌پول‌های مرتبط و تامین‌کننده مالی خالق (با طبقه‌بندی سطح شواهد)", ["آدرس کیف‌پول", "نقش / ارتباط", "طبقه‌بندی رابطه", "مقدار جریان", "امضای شاهد", "توضیح"])
rel_rows = [
    [summary["creator"], "خالق اصلی توکن (CreateV2)", "VERIFIED", "96.45M خرید اولیه / 89.67M فروش در ۲۹ ثانیه", summary["creation_sig"], "امضاکننده اصلی تراکنش ساخت"],
    ["DLdUya4PypcwS2G1yyMSqoP6uJ2cvHBnFpBeEnfq1DeT", "قرارداد قفل/وستینگ Streamflow", "VERIFIED", "17,085,000 RUCKUS", "5Wp8qAMVqPfjVgpM6Eh9CHfctTPmA76A3PPtZ6TsJygMaXKbbHtyrJVmLG9RwyU72JM5KeZgNGo27dpwkrp1WHhQ", "واریز مستقیم خالق به قرارداد Streamflow در 18:56:27 UTC"],
    ["BuKqctfDskAcmz9XTHqcjxm6rfWhroKUNAr4jHHeWeuh", "گیرنده انتقال مستقیم توکن از خالق", "POSSIBLE", "3,000,000 RUCKUS", "5f4pGfhWcBxamasTY9wHx8jdb2V3FBEKKwQ49to25tfbfuFYPhC1sddu2HxbDgi8N1WFoE1NSGLpWq3pp2STk4bj", "انتقال رایگان در 20:43:05 UTC؛ مالکیت نهایی تایید نشده"],
    ["78N177fzNJpp8pG49xDv1efYcTMSzo9tPTKEA9mAVkh2", "تامین‌کننده ۱۰ SOL قبل از راه‌اندازی", "STRONGLY SUPPORTED", "+10.000000000 SOL", "5e8JjbYXrwtQiJLvpxYCX7fDLm2Y5cy2R37fGfRSJQF2B7nfGekViovQA3T5CSWBoQmnsSKvUe38cK9nZgoerxd", "واریز ۱۰ SOL در 18:06:57 UTC (۱۹ دقیقه پیش از ساخت RUCKUS)"],
    ["DzrHx9sWkiTvCoYiySXbyr3f4XocHWR5YgrYM81KwMwk", "خزانه پروتکل PumpSwap Boost (غیروابسته به خالق)", "UNVERIFIED", "17.584505690 SOL -> 52.37M سوزاندن", summary["migration_sig"], "حساب PDA پروتکل PumpSwap؛ خالق کنترل مستقیم روی آن ندارد"],
]
for i, r in enumerate(rel_rows, 4):
    for j, v in enumerate(r, 1): ws12.cell(i, j, v)
style_data_rows(ws12, 4, 3 + len(rel_rows), 6)
autofit(ws12)

# 13_Early_Buyers
early_w = sorted([w for w in wallets if int(w["buy_count"]) > 0], key=lambda x: x["first_seen_utc"] or "9999")[:50]
ws13 = make_sheet("13_Early_Buyers", "۵۰ خریدار اولیه توکن (به ترتیب زمانی اولین حضور)", ["رتبه", "کیف‌پول", "اولین مشاهده UTC", "تعداد خرید", "تعداد فروش", "ارزش خرید USD", "ارزش فروش USD", "سود/زیان محقق USD", "طبقه کیف‌پول", "امضای شاهد"])
for i, w in enumerate(early_w, 4):
    vals = [i-3, w["wallet"], w["first_seen_utc"], int(w["buy_count"]), int(w["sell_count"]), fnum(w["buy_value_usd"]), fnum(w["sell_value_usd"]), fnum(w["realized_pnl_usd"]), w["wallet_class"], w["evidence_sig"]]
    for j, v in enumerate(vals, 1): ws13.cell(i, j, v if v is not None else "UNKNOWN")
style_data_rows(ws13, 4, 3 + len(early_w), 10)
autofit(ws13)

# 14_Bot_Analysis
bots = [w for w in wallets if w["wallet_class"] in ("SUSPECTED_AUTOMATED_BOT", "LAUNCH_SNIPER", "HIGH_FREQUENCY_TRADER", "SHARED_FEE_PAYER_INFRA")]
ws14 = make_sheet("14_Bot_Analysis", f"تحلیل معاملات خودکار، اسنایپرها و ربات‌های با فرکانس بالا ({len(bots)} کیف‌پول شاخص + پراب‌های Bonding Curve)", ["کیف‌پول", "طبقه‌بندی", "تعداد خرید", "تعداد فروش", "جفت هم‌اسلات", "فلیپ سریع (<=15s)", "حجم کل USD", "سهم از حجم", "سود/زیان محقق USD", "امضای شاهد"])
for i, w in enumerate(bots, 4):
    vals = [w["wallet"], w["wallet_class"], int(w["buy_count"]), int(w["sell_count"]), int(w["same_slot_pairs"]), int(w["rapid_flip_count"]), fnum(w["total_volume_usd"]), fnum(w["volume_share"]), fnum(w["realized_pnl_usd"]), w["evidence_sig"]]
    for j, v in enumerate(vals, 1): ws14.cell(i, j, v if v is not None else "UNKNOWN")
style_data_rows(ws14, 4, 3 + len(bots), 10)
autofit(ws14)

# 15_Liquidity_History
ws15 = make_sheet("15_Liquidity_History", "تاریخچه نقدینگی و ذخایر استخر PumpSwap (دقیقه‌به‌دقیقه)", ["دقیقه UTC", "دقیقه تهران", "ذخیره SOL", "ذخیره توکن RUCKUS", "نقدینگی کل (USD)", "تغییر نقدینگی (USD)", "ارزش بازار (USD)"])
for i, r in enumerate(ps_mins, 4):
    vals = [r["minute_utc"], r["minute_tehran"], fnum(r["sol_reserve"]), fnum(r["token_reserve"]), fnum(r["liquidity_usd"]), fnum(r["liquidity_change_usd"]), fnum(r["market_cap_usd"])]
    for j, v in enumerate(vals, 1): ws15.cell(i, j, v if v is not None else "UNKNOWN")
style_data_rows(ws15, 4, 3 + len(ps_mins), 7)
autofit(ws15)
ch_liq = LineChart()
ch_liq.title = "روند نقدینگی استخر PumpSwap (USD)"
ch_liq.y_axis.title = "USD"
ch_liq.add_data(Reference(ws15, min_col=5, min_row=3, max_row=3 + len(ps_mins)), titles_from_data=True)
ch_liq.width = 18; ch_liq.height = 9
ws15.add_chart(ch_liq, "I4")

# 16_Price_Analysis
ws16 = make_sheet("16_Price_Analysis", "تحلیل رفتار قیمت، نوسان و افت از اوج (PumpSwap)", ["دقیقه UTC", "باز USD", "سقف USD", "کف USD", "بسته USD", "نوسان دقیقه‌ای", "افت از اوج (Drawdown)", "ارزش بازار USD"])
for i, r in enumerate(ps_mins, 4):
    vals = [r["minute_utc"], fnum(r["open_usd"]), fnum(r["high_usd"]), fnum(r["low_usd"]), fnum(r["close_usd"]), fnum(r["volatility"]), fnum(r["max_drawdown"]), fnum(r["market_cap_usd"])]
    for j, v in enumerate(vals, 1): ws16.cell(i, j, v if v is not None else "UNKNOWN")
style_data_rows(ws16, 4, 3 + len(ps_mins), 8)
autofit(ws16)
ch_pr = LineChart()
ch_pr.title = "روند ارزش بازار RUCKUS در PumpSwap (USD)"
ch_pr.y_axis.title = "Market Cap (USD)"
ch_pr.add_data(Reference(ws16, min_col=8, min_row=3, max_row=3 + len(ps_mins)), titles_from_data=True)
ch_pr.width = 18; ch_pr.height = 9
ws16.add_chart(ch_pr, "J4")

# 17_Holder_Distribution
top_h = rugcheck.get("topHolders") or []
ws17 = make_sheet("17_Holder_Distribution", "توزیع ۲۰ هولدر برتر توکن RUCKUS (گزارش آن‌چین RugCheck)", ["رتبه", "مالک کیف‌پول (Owner)", "حساب توکن (ATA)", "مقدار توکن RUCKUS", "درصد از عرضه فعلی", "برچسب / نقش"])
for i, h in enumerate(top_h, 4):
    o = h.get("owner")
    role = "استخر PumpSwap (Pool Vault)" if o == summary["pool"] else ("قرارداد وستینگ Streamflow" if o == "DLdUya4PypcwS2G1yyMSqoP6uJ2cvHBnFpBeEnfq1DeT" else ("خالق توکن" if o == summary["creator"] else "هولدر مستقل / ناشناس"))
    vals = [i-3, o, h.get("address"), float(h.get("uiAmount") or 0), float(h.get("pct") or 0) / 100.0, role]
    for j, v in enumerate(vals, 1): ws17.cell(i, j, v)
    ws17.cell(i, 5).number_format = "0.00%"
style_data_rows(ws17, 4, 3 + len(top_h), 6)
autofit(ws17)

# 18_Fee_Analysis
ws18 = make_sheet("18_Fee_Analysis", "تحلیل کارمزدهای شبکه، اولویت و کارمزدهای رسمی خالق", ["نوع کارمزد / رویداد", "تعداد", "مجموع SOL", "معادل دلاری تقریبی (USD)", "توضیح"])
tot_net_fee = sum(fnum(e["network_fee_sol"]) or 0 for e in all_events)
tot_prio_fee = sum(fnum(e["priority_fee_sol"]) or 0 for e in all_events)
tot_proto_fee = sum(fnum(e["protocol_fee_sol"]) or 0 for e in all_events)
fee_rows = [
    ["کارمزد شبکه کل رویدادهای رمزگشایی‌شده", len(all_events), round(tot_net_fee, 6), round(tot_net_fee * 60.0, 2), "Base + Priority Fee در کل رویدادها"],
    ["کارمزد اولویت (Priority Fee)", len(all_events), round(tot_prio_fee, 6), round(tot_prio_fee * 60.0, 2), "پرداختی به ولیدیتورها"],
    ["کارمزد پروتکل و کارمزدهای داخلی سوآپ‌ها", len(ps_swaps), round(tot_proto_fee, 6), round(tot_proto_fee * 60.0, 2), "کارمزدهای کسرشده در انتقال‌های داخلی PumpSwap/Pump.fun"],
    ["کارمزد رسمی برداشت‌شده توسط خالق (۷ تراکنش)", cf["1_creator_fee_revenue"]["claims_count"], float(cf["1_creator_fee_revenue"]["sol"]), float(cf["1_creator_fee_revenue"]["usd"]), "CollectCreatorFee + CollectCoinCreatorFee"],
    ["هزینه قرارداد Streamflow خالق", 1, 0.215115225, round(0.215115225 * 60.1, 2), "کارمزد و اجاره قفل 17.085M توکن"],
]
for i, r in enumerate(fee_rows, 4):
    for j, v in enumerate(r, 1): ws18.cell(i, j, v)
style_data_rows(ws18, 4, 3 + len(fee_rows), 5)
autofit(ws18)

# 19_Creator_Financials
ws19 = make_sheet("19_Creator_Financials", "صورت مالی فارنزیک خالق — تفکیک کامل ۸ دسته مالی الزامی", ["دسته مالی", "مقدار SOL", "مقدار USD", "مقدار توکن RUCKUS", "توضیحات و شواهد"])
cf_rows = [
    ["۱. درآمد کارمزد رسمی خالق (Creator Fee Revenue)", float(cf["1_creator_fee_revenue"]["sol"]), float(cf["1_creator_fee_revenue"]["usd"]), 0, cf["1_creator_fee_revenue"]["note"]],
    ["۲. درآمد ناخالص فروش توکن (Gross Sale Proceeds)", float(cf["2_gross_token_sale_proceeds"]["sol"]), float(cf["2_gross_token_sale_proceeds"]["usd"]), float(cf["2_gross_token_sale_proceeds"]["tokens_sold"]), "۵ فروش متوالی در ۲۹ ثانیه نخست پس از ساخت"],
    ["۳. هزینه تملک توکن (Token Acquisition Costs)", -float(cf["3_token_acquisition_costs"]["sol"]), -float(cf["3_token_acquisition_costs"]["usd"]), float(cf["3_token_acquisition_costs"]["tokens_bought"]), "خرید اولیه 3.036 SOL + ۶ خرید کوچک نمایشی (1.016 SOL)"],
    ["۴. هزینه‌های شبکه و معاملاتی (Network Expenses)", -float(cf["4_network_and_trading_expenses"]["sol"]), -float(cf["4_network_and_trading_expenses"]["usd"]), 0, "علاوه بر 0.2151 SOL هزینه قفل Streamflow"],
    ["۵. جریان‌های نقدی نقدینگی (Liquidity Cash Flows)", 0, 0, 0, cf["5_liquidity_related_flows"]["note"]],
    ["۶. سود/زیان خالص محقق‌شده (Realized PnL - فرمول)", "=SUM(B4:B8)", "=SUM(C4:C8)", 0, "سود خالص نقدی محقق‌شده شامل کارمزدهای رسمی"],
    ["۷. دارایی‌های تحقق‌نیافته (Unrealized Holdings)", 0, float(cf["7_unrealized_holdings"]["liquid_usd_at_cutoff"]) + float(cf["7_unrealized_holdings"]["streamflow_locked_usd_at_cutoff"]), float(cf["7_unrealized_holdings"]["liquid_tokens"]) + float(cf["7_unrealized_holdings"]["streamflow_locked_tokens"]), "نقد: 1.16M (6.60 USD) | قفل Streamflow: 17.085M (96.85 USD)"],
    ["۸. انتقال‌های بدون انتساب درآمدی (Unattributed Transfers)", 0, 0, float(cf["8_unattributed_transfers"]["tokens_sent"]), "انتقال 3M توکن به " + cf["8_unattributed_transfers"]["recipient"]],
]
for i, r in enumerate(cf_rows, 4):
    for j, v in enumerate(r, 1): ws19.cell(i, j, v)
style_data_rows(ws19, 4, 3 + len(cf_rows), 5)
autofit(ws19)

# 20_Marketing
ws20 = make_sheet("20_Marketing", "تحلیل بازاریابی، شبکه‌های اجتماعی و عوامل بیرونی", ["کانال / عامل", "وضعیت / زمان", "شواهد و لینک", "تطبیق با رفتار بازار"])
mkt_rows = [
    ["توییت راه‌اندازی (@sunshinenath0)", "2026-12-19 18:25:14 UTC (۴۴ ثانیه پیش از ساخت)", "https://x.com/sunshinenath0/status/2134354383735341418", "ادعای CTO و هولد کامل (bagwork) در تضاد کامل با فروش ۹۳٪ دارایی خالق در ۲۹ ثانیه اول"],
    ["حساب رسمی X (@Ruckus_thecat)", "پست در 2026-12-19 20:02:16 UTC", "https://x.com/Ruckus_thecat", "دقیقاً ۱۶ ثانیه پیش از اولین برداشت بزرگ کارمزد خالق (3.3691 SOL در 20:02:32 UTC)"],
    ["پروفایل ارتقایافته DEX Screener", "فعال (آواتار + بنر هدر + لینک X)", "dexscreener_init_ruckus.json", "هزینه پرداخت‌شده در DEX Screener: UNKNOWN (در زنجیره ثبت نشده)"],
    ["تبلیغات و بوست پولی DEX Screener", "UNKNOWN / مشاهده نشد", "عدم مشاهده پرداخت بوست DEX Screener در اسنپ‌شات", "نباید با PumpSwap Protocol Boost اشتباه گرفته شود"],
    ["وب‌سایت مستقل و تلگرام و GitHub", "وجود ندارد (websites: [])", "offchain_meta و dexscreener", "تکیه صرف بر میم و حساب X؛ متادیتا روی uxento.io (discord.gg/uxento)"],
]
for i, r in enumerate(mkt_rows, 4):
    for j, v in enumerate(r, 1): ws20.cell(i, j, v)
style_data_rows(ws20, 4, 3 + len(mkt_rows), 4)
autofit(ws20)

# 21_Market_Integrity
ws21 = make_sheet("21_Market_Integrity", "سلامت بازار و تفکیک اکید ۶ دسته فعالیت (الزام بازبینی مستقل ۰۲)", ["دسته فعالیت (۶گانه)", "تعداد رویداد (PumpSwap)", "حجم SOL", "ارزش USD", "توضیح و سطح اطمینان"])
mi_rows = [
    ["(الف) بازخرید پروتکلی PumpSwap (Protocol Buybacks)", sc6.get("PROTOCOL_BUYBACK", {}).get("events", 0), float(sc6.get("PROTOCOL_BUYBACK", {}).get("sol", 0)), float(sc6.get("PROTOCOL_BUYBACK", {}).get("usd", 0)), "29 رویداد boost_buy_and_burn (2.49% حجم کل) — تامین از ذخیره Bonding Curve"],
    ["(ب) تراکنش‌های منتسب به خالق (Creator-Attributed)", sc6.get("CREATOR_ATTRIBUTED", {}).get("events", 0), float(sc6.get("CREATOR_ATTRIBUTED", {}).get("sol", 0)), float(sc6.get("CREATOR_ATTRIBUTED", {}).get("usd", 0)), "خریدهای نمایشی کوچک + برداشت‌های کارمزد در فاز PumpSwap"],
    ["(ج) معاملات اشخاص ثالث مستقل (Third-Party Trading)", sc6.get("THIRD_PARTY_TRADING", {}).get("events", 0), float(sc6.get("THIRD_PARTY_TRADING", {}).get("sol", 0)), float(sc6.get("THIRD_PARTY_TRADING", {}).get("usd", 0)), "بدنه اصلی معاملات خرد (میانگین معامله ~22.6 دلار)"],
    ["(د) فعالیت خودکار بدون انتساب (Unattributed Automated)", sc6.get("UNATTRIBUTED_AUTOMATED", {}).get("events", 0), float(sc6.get("UNATTRIBUTED_AUTOMATED", {}).get("sol", 0)), float(sc6.get("UNATTRIBUTED_AUTOMATED", {}).get("usd", 0)), "ربات‌های فلیپ سریع و HFT در PumpSwap (+ 87.6% پراب بدون معامله در Bonding Curve)"],
    ["(هـ) عملیات نقدینگی (Liquidity Operations)", sc6.get("LIQUIDITY_OPERATION", {}).get("events", 0), float(sc6.get("LIQUIDITY_OPERATION", {}).get("sol", 0)), float(sc6.get("LIQUIDITY_OPERATION", {}).get("usd", 0)), "مهاجرت اولیه (CreatePool + InitBoost)؛ بدون افزودن یا برداشت دستی LP"],
    ["(و) تبلیغات و بوست پولی DEX Screener", 0, 0, 0, "پروفایل ارتقایافته فعال؛ هزینه پرداختی: UNKNOWN (کاملاً جدا از Protocol Boost)"],
]
for i, r in enumerate(mi_rows, 4):
    for j, v in enumerate(r, 1): ws21.cell(i, j, v)
style_data_rows(ws21, 4, 3 + len(mi_rows), 5)
autofit(ws21)

# 22_Key_Events
ws22 = make_sheet("22_Key_Events", "رویدادهای کلیدی چرخه حیات توکن RUCKUS", ["زمان UTC", "زمان تهران", "رویداد", "تأثیر و جزئیات", "امضا / لینک"])
ke_rows = [
    ["2026-12-19T18:06:57Z", "2026-12-19T21:36:57+03:30", "تامین مالی خالق (+10 SOL)", "واریز 10 SOL از 78N177fz... به کیف‌پول خالق ۱۹ دقیقه قبل از ساخت", "https://solscan.io/tx/5e8JjbYXrwtQiJLvpxYCX7fDLm2Y5cy2R37fGfRSJQF2B7nfGekViovQA3T5CSWBoQmnsSKvUe38cK9nZgoerxd"],
    ["2026-12-19T18:25:14Z", "2026-12-19T21:55:14+03:30", "توییت راه‌اندازی @sunshinenath0", "اعلام عمومی راه‌اندازی و وعده هولد و CTO روی @Ruckus_thecat", "https://x.com/sunshinenath0/status/2134354383735341418"],
    ["2026-12-19T18:25:58Z", "2026-12-19T21:55:58+03:30", "ساخت توکن (CreateV2)", "خرید اولیه خالق: 96.45M RUCKUS برای 3.036 SOL + ورود ۳ اسنایپر هم‌اسلات", f"https://solscan.io/tx/{summary['creation_sig']}"],
    ["2026-12-19T18:26:04Z", "2026-12-19T21:56:04+03:30", "فروش سنگین خالق در ۲۹ ثانیه اول", "فروش 89.67M RUCKUS (93% دارایی اولیه) در ۵ تراکنش برای 4.3891 SOL", "https://solscan.io/tx/63LPvYgpGom7MAJBK78WgGsQMNsnPhRC4prQPV8mc5Hah9YoA42XU9hrUobS1dgUq8PdYznEYGTyWuY2hX6iivqc"],
    ["2026-12-19T18:56:27Z", "2026-12-19T22:26:27+03:30", "قفل توکن در Streamflow", "قفل 17,085,000 RUCKUS (1.71%) توسط خالق پس از فروش اولیه", "https://solscan.io/tx/5Wp8qAMVqPfjVgpM6Eh9CHfctTPmA76A3PPtZ6TsJygMaXKbbHtyrJVmLG9RwyU72JM5KeZgNGo27dpwkrp1WHhQ"],
    ["2026-12-19T19:52:21Z", "2026-12-19T23:22:21+03:30", "مهاجرت به PumpSwap + InitBoost", "انتقال 67.4730 SOL به استخر و 17.5845 SOL به خزانه Boost", f"https://solscan.io/tx/{summary['migration_sig']}"],
    ["2026-12-19T19:52:22Z", "2026-12-19T23:22:22+03:30", "آغاز ۲۹ رویداد BoostBuyAndBurn", "بازخرید و سوزاندن 52.37M RUCKUS با 17.5845 SOL (تخلیه کامل خزانه)", "https://solscan.io/tx/5uzQhVU3GiQgeqNNbwoD8MZQhwzSFoBLu1azF59yVmqRUXTf7Jt3ufDR8xYw5c5L1wAT2MCGpHvNjjmTCiBSW2yV"],
    ["2026-12-19T20:02:32Z", "2026-12-19T23:32:32+03:30", "اولین برداشت بزرگ کارمزد خالق", "برداشت 3.3691 SOL (۱۶ ثانیه پس از پست @Ruckus_thecat در X)", "https://solscan.io/tx/CYsNdwa4vRWoEWRbuZh33ahj1zT1P392krMwyri7y95ndPsT3VRDj23Z9z6WDRfgBAXE1tw87BGtZ2yaWrXLRiZ"],
    ["2026-12-19T20:43:05Z", "2026-12-20T00:13:05+03:30", "انتقال 3M توکن خالق", "ارسال 3,000,000 RUCKUS به BuKqctfDskAcmz9XTHqcjxm6rfWhroKUNAr4jHHeWeuh", "https://solscan.io/tx/5f4pGfhWcBxamasTY9wHx8jdb2V3FBEKKwQ49to25tfbfuFYPhC1sddu2HxbDgi8N1WFoE1NSGLpWq3pp2STk4bj"],
    ["2026-12-19T21:56:00Z", "2026-12-20T01:26:00+03:30", "زمان برش مشترک پژوهش", "نقدینگی 2,817 USD (-65.1%)، افت قیمت -84.23%، رکود معاملاتی (3 معامله در ۱۰ دقیقه آخر)", "COMMON_CUTOFF"],
]
for i, r in enumerate(ke_rows, 4):
    for j, v in enumerate(r, 1): ws22.cell(i, j, v)
style_data_rows(ws22, 4, 3 + len(ke_rows), 5, link_col=5)
autofit(ws22)

# 23_Data_Quality
ws23 = make_sheet("23_Data_Quality", "گزارش کیفیت داده، پوشش تاریخی و تطبیق با DEX Screener", ["معیار کیفیت داده", "مقدار", "توضیح و تحلیل اختلاف"])
dq_rows = [
    ["طبقه‌بندی تکمیل پژوهش", summary["completion_classification"], "100% فاز PumpSwap و خالق کامل؛ فاز میانی Bonding Curve نمونه‌برداری سیستماتیک"],
    ["تکمیل صفحه‌بندی امضاها (Pagination Complete)", "MINT: True (81,258) | POOL: True (7,058) | CREATOR: True (732)", "سرشماری ۱۰۰٪ امضاها انجام شده است"],
    ["تراکنش‌های پس از برش حذف‌شده (> 1797717360)", f"MINT: {cn['mint_sigs_post_cutoff_excluded']} | POOL: {cn['pool_sigs_post_cutoff_excluded']}", "به طور کامل از همه محاسبات کنار گذاشته شدند"],
    ["تراکنش‌های کامل دریافت‌شده در کش", cn["full_txs_fetched_in_cache"], f"موفق: {cn['valid_succeeded_txs_parsed']} | ناموفق: {cn['failed_txs_parsed']} | خطا/خالی: {cn['null_or_error_txs']}"],
    ["رکوردهای تکراری حذف‌شده", f"Raw: {cn['dup_raw_lines_skipped']} | Events: {cn['dup_events_removed']}", "کلید یکتا: signature:outer_ix:inner_ix:ordinal"],
    ["تطبیق تعداد سوآپ: آن‌چین PumpSwap در برابر DEX Screener", f"آن‌چین: {dx['onchain_pumpswap_regular_swaps']} (990 خرید/796 فروش) | DEX Screener: {dx['dexscreener_total_swaps']} (882/720)", "پوشش آن‌چین ما +184 معامله (+11.5%) کامل‌تر از DEX Screener است (به علاوه 29 رویداد BoostBuyAndBurn)"],
    ["تطبیق حجم دلاری: آن‌چین در برابر DEX Screener", f"آن‌چین عادی: {dx['onchain_pumpswap_regular_vol_usd']} USD (با Boost: {dx['onchain_pumpswap_incl_boost_vol_usd']} USD) | DEX Screener: {dx['dexscreener_vol_usd']} USD", "تفاوت ناشی از نمایه‌سازی ناقص DEX Screener و اختلاف نرخ لحظه‌ای SOL/USD"],
    ["کشف ماهیت 74,215 تراکنش Bonding Curve", "87.6% پراب بدون معامله ربات‌های GcKJeQNP و 8Tww5R7Z (99.89% بدون تغییر موجودی)", "اثبات شد انبوه تراکنش‌های مینت معامله واقعی نبوده‌اند"],
    ["نسخه تراکنش سولانا و دیکودر", "maxSupportedTransactionVersion=1 | Anchor 8-byte Discriminator v1.2.0", "تنها 1 دستور ناشناخته در کل 6,644 تراکنش موفق"],
    ["محدودیت‌های باقیمانده", "هزینه تبلیغات خارج از زنجیره: UNKNOWN | مالکیت واقعی کیف‌پول BuKqctfD...: POSSIBLE", "هیچ عددی جعل یا به صفر تبدیل نشده است"],
]
for i, r in enumerate(dq_rows, 4):
    for j, v in enumerate(r, 1): ws23.cell(i, j, v)
style_data_rows(ws23, 4, 3 + len(dq_rows), 3)
autofit(ws23)

# 24_Sources
ws24 = make_sheet("24_Sources", "منابع داده و مراجع فنی پژوهش", ["منبع", "نوع", "آدرس / شناسه", "کاربرد در پژوهش"])
src_rows = [
    ["Solana Mainnet RPC (PublicNode & Mainnet-Beta)", "On-Chain Primary", "https://solana-rpc.publicnode.com", "منبع اصلی امضاها، تراکنش‌های کامل v1 و اطلاعات حساب‌ها"],
    ["Pump.fun Official AMM IDL (pump_amm.json)", "Protocol Spec", "shared/schemas/pump_amm_idl.json", "تایید رسمی دیسکریمیناتورهای init_boost و boost_buy_and_burn"],
    ["Coinbase Exchange 1-Minute SOL-USD Candles", "Market Price", "https://api.exchange.coinbase.com/products/SOL-USD/candles", "نرخ دقیق تاریخی دقیقه‌به‌دقیقه SOL/USD"],
    ["DEX Screener API Snapshot", "Market Aggregator", "https://dexscreener.com/solana/2urcbyrgxm94z44zcmgmuqjulhfkpeqgu4jeop22m7vw", "تطبیق حجم/تعداد معاملات و متادیتای پروفایل"],
    ["RugCheck API Report", "Risk & Holders", f"https://api.rugcheck.xyz/v1/tokens/{summary['mint']}/report", "بررسی سابقه خالق، قفل LP و ۲۰ هولدر برتر"],
    ["uXento Off-Chain Metadata", "Token Metadata", "https://meta.uxento.io/data/9af74a11-0bae-4f42-860b-458c476bc20b", "تایید ابزار راه‌اندازی (discord.gg/uxento) و لینک توییت"],
    ["X / Twitter Public Posts", "Social Evidence", "https://x.com/sunshinenath0/status/2134354383735341418", "ثبت زمان‌بندی دقیق وعده CTO و همبستگی با برداشت کارمزد"],
]
for i, r in enumerate(src_rows, 4):
    for j, v in enumerate(r, 1): ws24.cell(i, j, v)
style_data_rows(ws24, 4, 3 + len(src_rows), 4, link_col=3)
autofit(ws24)

# 25_Conclusions
ws25 = make_sheet("25_Conclusions", "پاسخ مستند به ۱۵ پرسش کلیدی موفقیت/شکست و جمع‌بندی نهایی", ["شماره", "پرسش کلیدی پژوهش", "پاسخ مستند بر پایه شواهد زنجیره‌ای", "طبقه‌بندی اطمینان"])
conc_rows = [
    [1, "در زمان راه‌اندازی چه اتفاقی افتاد؟", "توکن در 18:25:58 UTC با CreateV2 ساخته شد؛ خالق 9.645% عرضه را خرید، ۳ اسنایپر در همان اسلات وارد شدند و خالق ظرف ۲۹ ثانیه ۹۳٪ دارایی خود را با سود فوری فروخت.", "VERIFIED"],
    [2, "تقاضای اولیه از کجا نشأت گرفت؟", "ترکیبی از اسنایپرهای خودکار هم‌اسلات، توییت ۴۴ ثانیه قبل @sunshinenath0 (وعده CTO) و معامله‌گران خرد Pump.fun.", "SUPPORTED"],
    [3, "چه میزان سرمایه واقعی وارد بازار شد؟", "در فاز Bonding Curve حدود 85.07 SOL برای تکمیل منحنی جذب شد؛ در کل ۲ ساعت PumpSwap حجم کل معاملات عادی 41,282 USD (689.88 SOL) با صفر معامله بالای 500 USD بود.", "VERIFIED"],
    [4, "چه نسبتی از حجم به طور مستقل قابل تایید است؟", "100% حجم PumpSwap (42,334 USD با احتساب Boost) مستقیماً از تراکنش‌های زنجیره‌ای تایید شد؛ از این میزان 84.4% معاملات اشخاص ثالث، 13.0% خودکار بدون انتساب و 2.49% بازخرید پروتکلی بود.", "VERIFIED"],
    [5, "آیا فعالیت بازار توزیع گسترده‌ای داشت؟", "بله در سطح خرد: 572 معامله‌گر یکتا در PumpSwap و سهم ۵ کیف‌پول برتر تنها 13.76% بود، اما هیچ تقاضای نهنگ/سرمایه‌گذار بزرگ (> 500 USD) وجود نداشت.", "VERIFIED"],
    [6, "آیا گروه کوچکی بر معاملات مسلط بود؟", "در PumpSwap خیر (Top-10 فقط 20.85%)؛ اما در تعداد تراکنش‌های خام Bonding Curve دو ربات پراب (GcKJeQNP و 8Tww5R7Z) 87.6% کل امضاها را ایجاد کردند.", "VERIFIED"],
    [7, "آیا معاملات پس از دوره راه‌اندازی ادامه یافت؟", "خیر؛ ۷۵٪ کل فعالیت PumpSwap در ۱۰ دقیقه اول پس از مهاجرت (19:50Z) رخ داد و در ۱۰ دقیقه منتهی به برش به تنها ۳ تراکنش سقوط کرد.", "VERIFIED"],
    [8, "چه اتفاقی برای نقدینگی افتاد؟", "نقدینگی استخر بدون هیچ برداشت LP (قفل 100%)، صرفاً بر اثر فشار فروش خالص از 8,076.51 USD (67.47 SOL) به 2,817.29 USD (23.35 SOL) کاهش یافت (-65.1%).", "VERIFIED"],
    [9, "خالق تاییدشده چه درآمدی کسب کرد؟", "خالص جریان نقدی محقق‌شده خالق +4.6335 SOL (+277.20 USD) بود شامل 4.3891 SOL فروش ناخالص و 4.2982 SOL برداشت کارمزد رسمی منهای 4.0520 SOL خرید.", "VERIFIED"],
    [10, "چه مقدار از درآمد خالق از کارمزدهای رسمی بود؟", "4.298170197 SOL (256.85 USD) از طریق ۷ تراکنش CollectCreatorFee/CollectCoinCreatorFee (بخش عمده سود خالص خالق!).", "VERIFIED"],
    [11, "آیا شرکت‌کنندگان اولیه سود کردند یا زیان؟", "فروشندگان بسیار سریع و اسنایپرهای اولیه سود محدودی بردند، اما خریداران پس از مهاجرت با افت -84.23% قیمت از اوج و سقوط نقدینگی دچار زیان سنگین شدند.", "SUPPORTED"],
    [12, "چه شواهدی فعالیت پایدار را توضیح می‌دهد؟", "فعالیت پایداری شکل نگرفت؛ تنها تکانه کوتاه‌مدت، ۲۹ بازخرید پروتکلی Boost (1,052 USD) و پست X در 20:02Z بود که پایدار نماند.", "VERIFIED"],
    [13, "چه شواهدی افت فعالیت را توضیح می‌دهد؟", "فروش ۹۳٪ دارایی خالق در ۲۹ ثانیه اول، هشدار Danger سابقه راگ خالق در RugCheck، نبود وب‌سایت/محصول، تخلیه سریع خزانه Boost و خروج خالص سرمایه از استخر.", "SUPPORTED"],
    [14, "چه حقایق مهمی ناشناخته باقی مانده است؟", "هویت واقعی پشت @sunshinenath0، هزینه پرداختی پروفایل DEX Screener، هدف انتقال 3M توکن به BuKqctfD... و سهم دقیق کارمزدهای قدیمی در اولین برداشت 3.37 SOL.", "UNKNOWN"],
    [15, "کدام نتیجه‌گیری‌ها با داده بلاکچین پشتیبانی می‌شوند؟", "تایید کامل فروش ۲۹ ثانیه اول خالق، قفل 17.085M در Streamflow، ۲۹ رویداد BoostBuyAndBurn با سوزاندن 52.37M توکن، ۷ برداشت کارمزد خالق و سقوط -65.1% نقدینگی.", "VERIFIED"],
]
for i, r in enumerate(conc_rows, 4):
    for j, v in enumerate(r, 1): ws25.cell(i, j, v)
style_data_rows(ws25, 4, 3 + len(conc_rows), 4)
autofit(ws25, max_w=58)

# 26_Protocol_Boost_Analysis
pb_hdr = ["ردیف", "زمان UTC", "زمان تهران", "اسلات", "نوع رویداد Boost", "دستور Anchor", "مقدار SOL", "ارزش USD", "توکن سوزانده‌شده (RUCKUS)", "مقدار خام سوزانده‌شده (Raw)", "خزانه Boost", "امضای کامل تراکنش", "لینک Solscan"]
ws26 = make_sheet("Protocol_Boost_Analysis", "تحلیل تخصصی پروتکل PumpSwap Boost (init_boost + 29 رویداد boost_buy_and_burn)", pb_hdr)
for i, e in enumerate(boost_events, 4):
    vals = [i-3, e["utc_timestamp"], e["tehran_timestamp"], int(e["slot"]), e["event_type"], e["instruction_name"], fnum(e["sol_qty"]), fnum(e["usd_value"]), fnum(e["burn_qty"]), int(e["burn_amount_raw"]), summary["boost_vault_owner"], e["signature"], e["solscan_url"]]
    for j, v in enumerate(vals, 1): ws26.cell(i, j, v if v is not None else "UNKNOWN")
tot_r = 4 + len(boost_events)
ws26.cell(tot_r, 1, "مجموع (فقط Buyback)").font = F_BOLD
ws26.cell(tot_r, 7, f"=SUMIF(E4:E{tot_r-1},\"PROTOCOL_BUYBACK_BURN\",G4:G{tot_r-1})").font = F_BOLD
ws26.cell(tot_r, 8, f"=SUMIF(E4:E{tot_r-1},\"PROTOCOL_BUYBACK_BURN\",H4:H{tot_r-1})").font = F_BOLD
ws26.cell(tot_r, 9, f"=SUM(I4:I{tot_r-1})").font = F_BOLD
ws26.cell(tot_r, 10, f"=SUM(J4:J{tot_r-1})").font = F_BOLD
ws26.cell(tot_r, 11, "مانده فعلی خزانه آن‌چین: 0 (CLOSED)").font = F_BOLD
style_data_rows(ws26, 4, tot_r, len(pb_hdr), buy_sell_col=5, link_col=13)
autofit(ws26, max_w=36)

out_xlsx = os.path.join(EXCEL_DIR, "04_RUCKUS_Forensic_Research.xlsx")
wb.save(out_xlsx)
print(f"[DONE] Saved {out_xlsx} ({os.path.getsize(out_xlsx):,} bytes) with {len(wb.sheetnames)} sheets!", flush=True)
print("Sheets:", wb.sheetnames, flush=True)
