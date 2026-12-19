#!/usr/bin/env python3
"""Step 5: Build 26-worksheet Persian RTL forensic Excel workbook for CHIPS (Schema v1.2.0)."""
import csv, json, os, time
from datetime import datetime, timezone
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, BarChart, Reference

t0 = time.time()
BASE = "/workspace/solana-intel/research/phase-01/02-CHIPS"
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
OUT_XLSX = os.path.join(BASE, "excel", "02_CHIPS_Forensic_Research.xlsx")
os.makedirs(os.path.dirname(OUT_XLSX), exist_ok=True)

rq = json.load(open(os.path.join(PROC, "reconciliation_and_quality.json")))
cf = json.load(open(os.path.join(PROC, "creator_forensics.json")))
pb = json.load(open(os.path.join(PROC, "protocol_boost_summary.json")))
rug = json.load(open(os.path.join(RAW, "rugcheck.json")))
creator_txs = json.load(open(os.path.join(RAW, "creator_ok_txs.json")))

all_events = list(csv.DictReader(open(os.path.join(PROC, "all_events.csv"))))
swaps_all = list(csv.DictReader(open(os.path.join(PROC, "swaps_all.csv"))))
wallets = list(csv.DictReader(open(os.path.join(PROC, "wallets.csv"))))
mins = list(csv.DictReader(open(os.path.join(PROC, "minute_analysis.csv"))))
tl_a = list(csv.DictReader(open(os.path.join(PROC, "timeline_a.csv"))))
tl_b = list(csv.DictReader(open(os.path.join(PROC, "timeline_b.csv"))))
boost_evs = list(csv.DictReader(open(os.path.join(PROC, "protocol_boost_events.csv"))))

wb = openpyxl.Workbook()
wb.remove(wb.active)

FONT_NAME = "Tahoma"
F_TITLE = Font(name=FONT_NAME, size=13, bold=True, color="FFFFFF")
F_HDR = Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF")
F_BODY = Font(name=FONT_NAME, size=9, color="1A1A1A")
F_BOLD = Font(name=FONT_NAME, size=9, bold=True, color="1A1A1A")
F_LINK = Font(name=FONT_NAME, size=9, color="0563C1", underline="single")
F_BUY = Font(name=FONT_NAME, size=9, bold=True, color="0A6E22")
F_SELL = Font(name=FONT_NAME, size=9, bold=True, color="A8001A")
F_BOOST = Font(name=FONT_NAME, size=9, bold=True, color="9C4A00")

FILL_NAVY = PatternFill("solid", fgColor="0B3D66")
FILL_HDR = PatternFill("solid", fgColor="1F4E78")
FILL_BUY = PatternFill("solid", fgColor="E2F4E6")
FILL_SELL = PatternFill("solid", fgColor="FCE4E8")
FILL_BOOST = PatternFill("solid", fgColor="FFF0DB")
FILL_ZEBRA = PatternFill("solid", fgColor="F7F9FB")
FILL_TOTAL = PatternFill("solid", fgColor="E8EEF5")

THIN = Side(border_style="thin", color="CCCCCC")
BDR = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
AL_R = Alignment(horizontal="right", vertical="center", wrap_text=True)
AL_C = Alignment(horizontal="center", vertical="center", wrap_text=True)

def num(v):
    if v is None or v == "" or v in ("UNKNOWN", "NOT AVAILABLE"):
        return None
    try:
        return float(v)
    except Exception:
        return v

def new_sheet(name, title_fa):
    ws = wb.create_sheet(title=name)
    ws.views.sheetView[0].rightToLeft = True
    ws.cell(1, 1, title_fa).font = F_TITLE
    ws.cell(1, 1).fill = FILL_NAVY
    ws.cell(1, 1).alignment = AL_R
    ws.row_dimensions[1].height = 24
    return ws

def write_table(ws, start_row, headers, rows, col_widths=None, num_cols=None, link_col=None, type_col=None, freeze=True, autofilter=True):
    num_cols = num_cols or {}
    for c in range(1, len(headers) + 1):
        ws.cell(1, c).fill = FILL_NAVY
    for c, h in enumerate(headers, 1):
        cell = ws.cell(start_row, c, h)
        cell.font = F_HDR; cell.fill = FILL_HDR; cell.alignment = AL_C; cell.border = BDR
    ws.row_dimensions[start_row].height = 22

    r_idx = start_row + 1
    for i, row in enumerate(rows):
        for c, val in enumerate(row, 1):
            cell = ws.cell(r_idx, c, val)
            cell.font = F_BODY; cell.border = BDR
            if isinstance(val, (int, float)):
                cell.alignment = AL_C
                if c in num_cols: cell.number_format = num_cols[c]
            elif isinstance(val, str) and val.startswith("="):
                cell.alignment = AL_C; cell.font = F_BOLD
                if c in num_cols: cell.number_format = num_cols[c]
            else:
                cell.alignment = AL_R
            if link_col and c == link_col and isinstance(val, str) and val.startswith("http"):
                cell.hyperlink = val; cell.value = "Solscan"; cell.font = F_LINK; cell.alignment = AL_C
            if type_col and c == type_col:
                if val == "BUY": cell.fill = FILL_BUY; cell.font = F_BUY; cell.alignment = AL_C
                elif val == "SELL": cell.fill = FILL_SELL; cell.font = F_SELL; cell.alignment = AL_C
                elif val == "PROTOCOL_BUYBACK": cell.fill = FILL_BOOST; cell.font = F_BOOST; cell.alignment = AL_C
            elif i % 2 == 1 and cell.fill.fill_type is None:
                cell.fill = FILL_ZEBRA
        r_idx += 1

    if col_widths:
        for c, w in col_widths.items():
            ws.column_dimensions[get_column_letter(c)].width = w
    else:
        for c in range(1, len(headers) + 1):
            ws.column_dimensions[get_column_letter(c)].width = max(14, min(36, len(str(headers[c-1])) + 6))

    if freeze: ws.freeze_panes = f"A{start_row + 1}"
    if autofilter and rows: ws.auto_filter.ref = f"A{start_row}:{get_column_letter(len(headers))}{r_idx - 1}"
    return r_idx

# 01_Dashboard
ws01 = new_sheet("01_Dashboard", "داشبورد اجرایی پژوهش فارنزیک توکن CHIPS (فاز ۰۱ — Schema v1.2.0)")
ev_max_r = 3 + len(all_events)
w_max_r = 3 + len(wallets)
dash_rows = [
    ["نام توکن / نماد", "CHIPS (CHIPS)", "ONCHAIN_VERIFIED", "Token-2022 روی سولانا"],
    ["آدرس مینت (Mint)", "EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump", "ONCHAIN_VERIFIED", "راه‌اندازی در Pump.fun"],
    ["استخر اصلی PumpSwap", "q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a", "ONCHAIN_VERIFIED", "استخر مهاجرت رسمی (Canonical)"],
    ["کیف‌پول خالق (Creator)", "6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o", "ONCHAIN_VERIFIED", "فروش ۱۰۰٪ سهم اولیه در ۲۹ ثانیه"],
    ["زمان ایجاد توکن (UTC / تهران)", f"{rq['creation_utc']} | {rq['creation_tehran']}", "ONCHAIN_VERIFIED", "Slot 483513625 (Tx v1)"],
    ["زمان مهاجرت به PumpSwap", f"{rq['pool_creation_utc']} | {rq['pool_creation_tehran']}", "ONCHAIN_VERIFIED", "مدت تکمیل منحنی: ۳۵۷ ثانیه (۵ دقیقه ۵۷ ثانیه)"],
    ["زمان برش مشترک پژوهش (Cutoff)", f"{rq['research_cutoff_utc']} | {rq['research_cutoff_tehran']}", "ONCHAIN_VERIFIED", "Unix 1797717360 (۱۳ تراکنش پس از برش حذف شد)"],
    ["کل امضاهای پیش از برش (Census)", rq["signature_census"]["unique_pre_cutoff"], "ONCHAIN_VERIFIED", "۲۵٬۹۴۹ موفق + ۲۸٬۳۶۴ ناموفق (۵۲.۲٪ نرخ شکست)"],
    ["تراکنش‌های کاوشگر بی‌اثر ربات (No-Op)", rq["no_op_bot_probe_txs"], "ONCHAIN_VERIFIED", "۷۷.۷٪ از تراکنش‌های موفق بدون تبادل اقتصادی"],
    ["کل رویدادهای اقتصادی رمزگشایی‌شده", f"=COUNTA('06_All_Transactions'!A4:A{ev_max_r})", "ONCHAIN_VERIFIED", "۰ دیسکریمیناتور ناشناخته"],
    ["تعداد سواپ‌های خالص (بدون خرید پروتکل)", int(rq["total_verified_swaps_excl_protocol"]), "ONCHAIN_VERIFIED", "۲٬۲۴۸ منحنی پیوند + ۳٬۴۴۳ PumpSwap"],
    ["حجم کل معاملات کل (دلار — شامل پروتکل)", float(rq["combined_swaps_incl_protocol"]["volume_usd"]), "ONCHAIN_VERIFIED", "PumpSwap: 70,665.41 USD | منحنی پیوند: 60,428.18 USD"],
    ["حجم کل معاملات (دلار — بدون خرید پروتکل)", float(rq["combined_swaps_excl_protocol"]["volume_usd"]), "ONCHAIN_VERIFIED", "حجم خالص PumpSwap: 69,612.89 USD"],
    ["خرید و سوزاندن پروتکل (BoostBuyAndBurn)", float(pb["total_protocol_buyback_usd"]), "ONCHAIN_VERIFIED", "۳۰ تراکنش | ۱۷.۵۸۴۵ SOL | ۸۲.۴۱M CHIPS سوزانده شد (۸.۲۴٪ عرضه)"],
    ["تعداد کیف‌پول‌های یکتا", f"=COUNTA('10_Wallet_Summary'!A4:A{w_max_r})", "ONCHAIN_VERIFIED", "سهم ۱۰ کیف‌پول برتر از حجم: ۱۷.۶۶٪ | جینی: ۰.۷۴۱۷"],
    ["اوج ارزش بازار (Peak Market Cap USD)", float(rq["price_and_mcap"]["peak_mcap_usd"]), "ONCHAIN_VERIFIED", f"در {rq['price_and_mcap']['peak_mcap_utc']}"],
    ["حداکثر افت از اوج (Max Drawdown)", float(rq["price_and_mcap"]["max_drawdown"]), "ONCHAIN_VERIFIED", "-۹۴.۹۱٪ افت از اوج تا کف بعدی"],
    ["نقدینگی اولیه PumpSwap (دلار)", 9462.94, "ONCHAIN_VERIFIED", "۷۹.۱۷۴۵ SOL + ۱۸۱.۷۴M CHIPS"],
    ["نقدینگی در لحظه برش (دلار — بر پایه SOL)", float(rq["price_and_mcap"]["cutoff_liquidity_usd"]), "ONCHAIN_VERIFIED", "ذخیره SOL استخر: ۹.۴۲۲۷ SOL (افت ۸۸.۱٪ ذخیره SOL)"],
    ["سود تحقق‌یافته خالق از فروش توکن (SOL)", "='19_Creator_Financials'!B9", "ONCHAIN_VERIFIED", "+۳.۱۴۲۱ SOL (+187.87 USD) در ۲۹ ثانیه (+۳۰۴٪ بازده)"],
    ["وضعیت تکمیل و کیفیت داده", "VERIFIED_COMPLETE", "ONCHAIN_VERIFIED", "پوشش ۱۰۰.۰۰٪ تراکنش‌های موفق، ۰ خطا، ۰ دیسکریمیناتور ناشناخته"],
]
write_table(ws01, 3, ["شاخص کلیدی (KPI)", "مقدار", "سطح اعتبارسنجی", "توضیح فارنزیک"], dash_rows,
            col_widths={1: 38, 2: 46, 3: 20, 4: 58}, num_cols={2: "#,##0.00"}, autofilter=False)
ws01["B20"].number_format = "0.00%"
for r_int in (11, 12, 13, 14, 18):
    ws01[f"B{r_int}"].number_format = "#,##0"

# 02_Token_Identity
ws02 = new_sheet("02_Token_Identity", "هویت توکن، تنظیمات راه‌اندازی و امنیت قرارداد — CHIPS")
id_rows = [
    ["نام توکن", "CHIPS", "ONCHAIN_VERIFIED"],
    ["نماد (Symbol)", "CHIPS", "ONCHAIN_VERIFIED"],
    ["آدرس مینت (Mint Address)", "EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump", "ONCHAIN_VERIFIED"],
    ["برنامه توکن (Token Program)", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb (SPL Token-2022)", "ONCHAIN_VERIFIED"],
    ["اعشار (Decimals)", 6, "ONCHAIN_VERIFIED"],
    ["عرضه کل اولیه", 1000000000, "ONCHAIN_VERIFIED"],
    ["کل توکن‌های سوزانده‌شده تا برش", float(rq["burn_summary"]["total_burned_tokens"]), "ONCHAIN_VERIFIED"],
    ["عرضه کل در لحظه برش", float(rq["burn_summary"]["supply_at_cutoff"]), "ONCHAIN_VERIFIED"],
    ["تراکنش ایجاد (Creation Tx)", "https://solscan.io/tx/34GT2zTgzeA1dcUB9jku4wmMuEgAGBDeYWf5H8mJMsNLt2Kq53oBt9ePHFWqYnaVRy2uTW6srZ4FkrrVzPihtvsn", "ONCHAIN_VERIFIED"],
    ["زمان ایجاد (UTC / تهران)", f"{rq['creation_utc']} | {rq['creation_tehran']} (Slot 483513625)", "ONCHAIN_VERIFIED"],
    ["کیف‌پول خالق و پرداخت‌کننده کارمزد", "6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o", "ONCHAIN_VERIFIED"],
    ["آدرس منحنی پیوند (Bonding Curve PDA)", "GFxEJS3njhzXW3nBstugP2JaJpdjAB5t6F41QxzhDoMk", "ONCHAIN_VERIFIED"],
    ["آدرس استخر رسمی PumpSwap", "q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a (Canonical)", "ONCHAIN_VERIFIED"],
    ["استخرهای فرعی شناسایی‌شده", "Meteora: 27MGSbZMDr3A6GX6vgNoVLGBD7S4ciUeW4yiJ1Qsv4xF (نقدینگی 0.39 USD، حجم 0.62 USD)", "API_REPORTED"],
    ["Mint Authority", "لغوشده (null / Revoked)", "ONCHAIN_VERIFIED"],
    ["Freeze Authority", "لغوشده (null / Revoked)", "ONCHAIN_VERIFIED"],
    ["Metadata Update Authority", "لغوشده (11111111111111111111111111111111 / Immutable)", "ONCHAIN_VERIFIED"],
    ["Transfer Fees / Token Extensions", "بدون کارمزد انتقال (MetadataPointer + TokenMetadata)", "ONCHAIN_VERIFIED"],
    ["پیکربندی تقسیم کارمزد خالق (Fee Sharing)", "4xTKE3E1zaW6QwzstcMZJuqbzbLqbJvzW4dUbY4twUXm (CreateFeeSharingConfig در همان اسلات ایجاد)", "ONCHAIN_VERIFIED"],
    ["خزانه اعلام‌شده در وب‌سایت", "9m83NDPUrYXomrE2X3ipPugn1x15ZRprcKJzjtdtYjVj (weshipchips.fun)", "ONCHAIN_VERIFIED"],
    ["خزانه Boost پروتکل PumpSwap", "8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d (WSOL: 3nux5AHJAPBfKGafDDGTMHh89zyqQQkB3f8MUWfZbken)", "ONCHAIN_VERIFIED"],
    ["وب‌سایت رسمی", "https://weshipchips.fun/", "ONCHAIN_VERIFIED"],
    ["حساب X (توییتر)", "https://x.com/WeShipChips (ایجاد: 2026-09-06)", "API_REPORTED"],
    ["تلگرام / گیت‌هاب", "UNKNOWN (یافت نشد)", "UNKNOWN"],
    ["امتیاز RugCheck", f"Score={rug.get('score')} (Normalised={rug.get('score_normalised')}/100) | ریسک‌ها: {len(rug.get('risks') or [])}", "API_REPORTED"],
    ["Mayhem Mode / Cashback / Vesting", "بدون قرارداد Vesting؛ کارمزد خالق به FeeSharingConfig هدایت شده؛ بدون شواهد Mayhem Mode", "ONCHAIN_VERIFIED"],
    ["قفل یا سوزاندن LP", "مهاجرت خودکار Pump.fun به PumpSwap (LP در کنترل پروتکل / بدون برداشت نقدینگی توسط خالق)", "ONCHAIN_VERIFIED"],
]
write_table(ws02, 3, ["ویژگی هویتی / فنی", "مقدار تاییدشده", "سطح اعتبارسنجی"], id_rows,
            col_widths={1: 36, 2: 76, 3: 22}, num_cols={2: "#,##0.00"}, autofilter=False)

# 03_Launch_Timeline
ws03 = new_sheet("03_Launch_Timeline", "تحلیل زمانی تجمعی: خط زمانی A (از ایجاد توکن) و خط زمانی B (از ایجاد استخر PumpSwap)")
tl_hdr = ["خط زمانی", "بازه زمانی", "ثانیه", "وضعیت", "تعداد سواپ", "خرید", "فروش", "حجم کل (USD)", "حجم خرید (USD)", "حجم فروش (USD)", "جریان خالص (USD)", "حجم (SOL)", "کیف‌پول یکتا", "قیمت باز (USD)", "اوج قیمت (USD)", "کف قیمت (USD)", "قیمت بسته (USD)", "اوج ارزش بازار (USD)", "نقدینگی پایان (USD)"]
tl_rows = []
for lbl, data in [("Timeline A (از ایجاد توکن)", tl_a), ("Timeline B (از ایجاد PumpSwap)", tl_b)]:
    for r in data:
        tl_rows.append([
            lbl, r["window"], int(r["seconds"]), r["status"], int(r["swap_count"]), int(r["buy_count"]), int(r["sell_count"]),
            num(r["volume_usd"]), num(r["buy_volume_usd"]), num(r["sell_volume_usd"]), num(r["net_flow_usd"]), num(r["volume_sol"]),
            int(r["unique_wallets"]), num(r["open_price_usd"]), num(r["high_price_usd"]), num(r["low_price_usd"]), num(r["close_price_usd"]),
            num(r["peak_mcap_usd"]), num(r["end_liq_usd"])
        ])
write_table(ws03, 3, tl_hdr, tl_rows, num_cols={8:"#,##0.00",9:"#,##0.00",10:"#,##0.00",11:"#,##0.00",12:"#,##0.0000",14:"0.00000000",15:"0.00000000",16:"0.00000000",17:"0.00000000",18:"#,##0.00",19:"#,##0.00"})

# 04_Bonding_Curve
ws04 = new_sheet("04_Bonding_Curve", "بررسی فاز پیش از مهاجرت — منحنی پیوند Pump.fun (اولین ۲۵۰ سواپ + خلاصه کامل)")
bc_swaps = [s for s in swaps_all if s["platform"] == "Pump.fun"]
bc_hdr = ["ردیف", "زمان UTC", "اسلات", "نوع", "دستور", "مقدار CHIPS", "مقدار SOL", "ارزش دلار (USD)", "قیمت (USD)", "ذخیره SOL منحنی", "کیف‌پول معامله‌گر", "مسیریاب", "امضای کامل", "لینک"]
bc_rows = [
    [i+1, s["utc_timestamp"], int(s["slot"]), s["event_type"], s["instruction_name"], num(s["token_qty"]), num(s["sol_qty"]),
     num(s["usd_value"]), num(s["token_price_usd"]), num(s["bc_sol_reserve"]), s["initiating_wallet"], s["router_name"] or "Direct", s["signature"], s["solscan_url"]]
    for i, s in enumerate(bc_swaps[:250])
]
write_table(ws04, 3, bc_hdr, bc_rows, link_col=14, type_col=4,
            num_cols={6:"#,##0.00",7:"#,##0.0000",8:"#,##0.00",9:"0.00000000",10:"#,##0.0000"},
            col_widths={1:8,2:21,3:12,4:10,5:22,6:18,7:12,8:12,9:14,10:14,11:46,12:14,13:46,14:10})

# 05_Pool_Migration
ws05 = new_sheet("05_Pool_Migration", "تحلیل تراکنش مهاجرت از Pump.fun به PumpSwap و راه‌اندازی استخر")
mig = rq["migration_tx"]
ib = pb["init_boost"]
mig_rows = [
    ["تراکنش ایجاد ATA استخر (۱ اسلات قبل)", "5SerLhEzCh1jyi3Ni8ZjM2fup9fT43BkUzSttcsqHnzRzxxW335i84UTvoSk6Gtu66S5nzrF4QrTxNK8tM8JbTPk", "Slot 483515266 | 2026-12-19T19:16:41Z"],
    ["تراکنش اصلی مهاجرت (MigrateV2 + InitBoost)", mig["signature"], f"Slot {mig['slot']} | {mig['utc']} | تهران: {mig['tehran']}"],
    ["لینک Solscan تراکنش مهاجرت", f"https://solscan.io/tx/{mig['signature']}", "ONCHAIN_VERIFIED"],
    ["مدت زمان از ایجاد تا مهاجرت", "357 ثانیه (۵ دقیقه و ۵۷ ثانیه)", "تکمیل بسیار سریع منحنی پیوند"],
    ["کل SOL خارج‌شده از منحنی پیوند", 96.774022166, "از PDA منحنی پیوند GFxEJS3nj..."],
    ["SOL واریزشده به استخر PumpSwap", 79.174516362, "به استخر q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a"],
    ["CHIPS واریزشده به استخر PumpSwap", 181735050.751712, "۱۸.۱۷٪ از عرضه اولیه ۱ میلیاردی"],
    ["SOL واریزشده به خزانه Boost پروتکل (InitBoost)", 17.584505803, "به خزانه 8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d (پروتکل، نه خالق)"],
    ["نرخ SOL/USD در دقیقه مهاجرت (Coinbase)", 59.76, "ONCHAIN_VERIFIED / Coinbase 1m close"],
    ["قیمت اولیه در PumpSwap (SOL / CHIPS)", 79.174516362 / 181735050.751712, "0.00000043565 SOL"],
    ["قیمت اولیه در PumpSwap (USD)", (79.174516362 / 181735050.751712) * 59.76, "0.0000260348 USD"],
    ["نقدینگی اولیه استخر PumpSwap (USD = 2x SOL)", 79.174516362 * 2 * 59.76, "9,462.94 USD"],
    ["ارزش بازار اولیه در مهاجرت (USD)", (79.174516362 / 181735050.751712) * 59.76 * 1000000000, "26,034.77 USD"],
]
write_table(ws05, 3, ["پارامتر مهاجرت", "مقدار", "توضیح / شاهد آن‌چین"], mig_rows,
            col_widths={1: 42, 2: 52, 3: 56}, num_cols={2: "#,##0.000000"}, link_col=2, autofilter=False)

# 06_All_Transactions
ws06 = new_sheet("06_All_Transactions", "پایگاه داده کامل رویدادهای اقتصادی تاییدشده (۵٬۹۱۵ رویداد تا زمان برش — Schema v1.2.0)")
tx_hdr = ["ردیف", "زمان UTC", "زمان تهران", "اسلات", "پلتفرم", "فاز بازار", "نوع رویداد", "دسته فعالیت", "دستور", "مقدار CHIPS", "مقدار SOL", "ارزش (USD)", "نرخ SOL/USD", "قیمت (USD)", "ارزش بازار (USD)", "نقدینگی (USD)", "کیف‌پول معامله‌گر", "پرداخت‌کننده کارمزد", "مسیریاب", "کارمزد شبکه (SOL)", "شناسه رویداد", "امضای کامل", "Solscan"]
tx_rows = [
    [int(e["record_id"]), e["utc_timestamp"], e["tehran_timestamp"], int(e["slot"]), e["platform"], e["market_phase"],
     e["event_type"], e["activity_category"], e["instruction_name"], num(e["token_qty"]), num(e["sol_qty"]),
     num(e["usd_value"]), num(e["sol_usd_rate"]), num(e["token_price_usd"]), num(e["market_cap_usd"]), num(e["liquidity_usd"]),
     e["initiating_wallet"], e["fee_payer"], e["router_name"] or "Direct", num(e["network_fee_sol"]), e["event_id"], e["signature"], e["solscan_url"]]
    for e in all_events
]
write_table(ws06, 3, tx_hdr, tx_rows, link_col=23, type_col=7,
            num_cols={10:"#,##0.00",11:"#,##0.0000",12:"#,##0.00",13:"#,##0.00",14:"0.00000000",15:"#,##0.00",16:"#,##0.00",20:"0.000000"},
            col_widths={1:8,2:20,3:24,4:12,5:12,6:15,7:18,8:28,9:22,10:16,11:12,12:12,13:10,14:14,15:14,16:14,17:45,18:45,19:14,20:12,21:26,22:46,23:10})

# 07_Trades_Over_100
ws07 = new_sheet("07_Trades_Over_100", "معاملات بالای ۱۰۰ دلار و جدول توزیع آستانه‌های دلاری (All / >10 / >50 / >100 / >500 / >1k / >5k)")
th_hdr = ["آستانه دلاری", "تعداد سواپ", "خرید", "فروش", "حجم کل (USD)", "حجم کل (SOL)", "کیف‌پول یکتا"]
th_rows = []
for k in ["gte_0", "gte_10", "gte_50", "gte_100", "gte_500", "gte_1000", "gte_5000"]:
    t = rq["thresholds"][k]
    lbl_th = ">= USD " + format(t["threshold_usd"], ",")
    th_rows.append([lbl_th, int(t["swap_count"]), int(t["buy_count"]), int(t["sell_count"]), float(t["volume_usd"]), float(t["volume_sol"]), int(t["unique_wallets"])])
next_r = write_table(ws07, 3, th_hdr, th_rows, num_cols={2:"#,##0",3:"#,##0",4:"#,##0",5:"#,##0.00",6:"#,##0.00",7:"#,##0"}, freeze=False, autofilter=False)

over100 = [s for s in swaps_all if s["usd_value"] and float(s["usd_value"]) >= 100.0]
o100_hdr = ["ردیف", "زمان UTC", "پلتفرم", "نوع", "مقدار CHIPS", "مقدار SOL", "ارزش (USD)", "قیمت (USD)", "کیف‌پول معامله‌گر", "امضای کامل", "Solscan"]
o100_rows = [
    [i+1, s["utc_timestamp"], s["platform"], s["event_type"], num(s["token_qty"]), num(s["sol_qty"]), num(s["usd_value"]),
     num(s["token_price_usd"]), s["initiating_wallet"], s["signature"], s["solscan_url"]]
    for i, s in enumerate(over100)
]
write_table(ws07, next_r + 2, o100_hdr, o100_rows, link_col=11, type_col=4,
            num_cols={5:"#,##0.00",6:"#,##0.0000",7:"#,##0.00",8:"0.00000000"},
            col_widths={1:8,2:20,3:12,4:16,5:16,6:12,7:12,8:14,9:46,10:46,11:10}, freeze=False)

# 08_Large_Trades
ws08 = new_sheet("08_Large_Trades", "معاملات بزرگ (>= ۵۰۰ دلار)")
large = [s for s in swaps_all if s["usd_value"] and float(s["usd_value"]) >= 500.0]
lg_rows = [
    [i+1, s["utc_timestamp"], s["platform"], s["event_type"], num(s["token_qty"]), num(s["sol_qty"]), num(s["usd_value"]),
     num(s["token_price_usd"]), s["initiating_wallet"], s["signature"], s["solscan_url"]]
    for i, s in enumerate(large)
]
write_table(ws08, 3, o100_hdr, lg_rows, link_col=11, type_col=4,
            num_cols={5:"#,##0.00",6:"#,##0.0000",7:"#,##0.00",8:"0.00000000"},
            col_widths={1:8,2:20,3:12,4:16,5:16,6:12,7:12,8:14,9:46,10:46,11:10})

# 09_Minute_Analysis
ws09 = new_sheet("09_Minute_Analysis", "جدول پیوسته دقیقه‌به‌دقیقه (۱۶۷ دقیقه از ۱۹:۱۰ تا ۲۱:۵۶ UTC)")
m_hdr = ["دقیقه UTC", "دقیقه تهران", "باز (USD)", "اوج (USD)", "کف (USD)", "بسته (USD)", "حجم کل (USD)", "حجم خرید (USD)", "حجم فروش (USD)", "جریان خالص (USD)", "خرید", "فروش", "کیف‌پول یکتا", "جدید", "تکراری", "هولدر فعال", "ذخیره SOL", "ذخیره CHIPS", "نقدینگی (USD)", "تغییر نقدینگی (USD)", "ارزش بازار (USD)", "نوسان", "افت از اوج", "سهم ۵ برتر", "فعالیت خالق", "فعالیت رباتی", "کارمزد (SOL)", "وضعیت مشاهده"]
m_rows = [
    [r["minute_utc"], r["minute_tehran"], num(r["open_usd"]), num(r["high_usd"]), num(r["low_usd"]), num(r["close_usd"]),
     num(r["volume_usd"]), num(r["buy_volume_usd"]), num(r["sell_volume_usd"]), num(r["net_flow_usd"]),
     int(r["buy_count"]), int(r["sell_count"]), int(r["unique_wallets"]), int(r["new_wallets"]), int(r["returning_wallets"]),
     int(r["active_holders"]), num(r["sol_reserve"]), num(r["token_reserve"]), num(r["liquidity_usd"]), num(r["liquidity_change_usd"]),
     num(r["market_cap_usd"]), num(r["volatility"]), num(r["max_drawdown"]), num(r["top5_volume_share"]),
     int(r["creator_activity"]), int(r["automated_activity_count"]), num(r["creator_fee_sol"]), r["observed_or_estimated"]]
    for r in mins
]
m_end = write_table(ws09, 3, m_hdr, m_rows,
            num_cols={3:"0.00000000",4:"0.00000000",5:"0.00000000",6:"0.00000000",7:"#,##0.00",8:"#,##0.00",9:"#,##0.00",10:"#,##0.00",17:"#,##0.00",18:"#,##0",19:"#,##0.00",20:"#,##0.00",21:"#,##0.00",22:"0.00%",23:"0.00%",24:"0.00%",27:"0.0000"})

ch_mcap = LineChart()
ch_mcap.title = "ارزش بازار دقیقه‌به‌دقیقه (USD)"
ch_mcap.y_axis.title = "USD"
ch_mcap.add_data(Reference(ws09, min_col=21, min_row=3, max_row=m_end-1), titles_from_data=True)
ch_mcap.set_categories(Reference(ws09, min_col=1, min_row=4, max_row=m_end-1))
ch_mcap.width = 18; ch_mcap.height = 9
ws09.add_chart(ch_mcap, "AD4")

ch_vol = BarChart()
ch_vol.title = "حجم خرید در برابر فروش دقیقه‌به‌دقیقه (USD)"
ch_vol.add_data(Reference(ws09, min_col=8, max_col=9, min_row=3, max_row=m_end-1), titles_from_data=True)
ch_vol.set_categories(Reference(ws09, min_col=1, min_row=4, max_row=m_end-1))
ch_vol.width = 18; ch_vol.height = 9
ws09.add_chart(ch_vol, "AD22")

# 10_Wallet_Summary
ws10 = new_sheet("10_Wallet_Summary", "پایگاه داده جامع کیف‌پول‌های مشارکت‌کننده (۱٬۴۱۳ کیف‌پول یکتا)")
w_hdr = ["کیف‌پول", "اولین مشاهده", "آخرین مشاهده", "خرید", "فروش", "CHIPS خریداری", "CHIPS فروخته", "خرید (SOL)", "خرید (USD)", "فروش (SOL)", "فروش (USD)", "میانگین خرید (USD)", "میانگین فروش (USD)", "مانده در برش", "سود/زیان تحقق‌یافته (USD)", "سود/زیان تحقق‌نیافته (USD)", "هزینه شبکه (SOL)", "مدت نگهداری (ثانیه)", "سهم از حجم", "سهم از عرضه", "رابطه با خالق", "دسته‌بندی", "اطمینان", "لینک Solscan"]
w_rows = [
    [w["wallet"], w["first_seen_utc"], w["last_seen_utc"], int(w["buy_count"]), int(w["sell_count"]),
     num(w["tokens_bought"]), num(w["tokens_sold"]), num(w["buy_value_sol"]), num(w["buy_value_usd"]),
     num(w["sell_value_sol"]), num(w["sell_value_usd"]), num(w["avg_buy_price_usd"]), num(w["avg_sell_price_usd"]),
     num(w["balance_at_cutoff"]), num(w["realized_pnl_usd"]), num(w["unrealized_pnl_usd"]), num(w["tx_costs_sol"]),
     int(w["holding_duration_s"]), num(w["volume_share"]), num(w["ownership_share"]), w["creator_relationship"],
     w["classification"], w["classification_confidence"], f"https://solscan.io/account/{w['wallet']}"]
    for w in wallets
]
w_end = write_table(ws10, 3, w_hdr, w_rows, link_col=24,
            num_cols={6:"#,##0.00",7:"#,##0.00",8:"#,##0.0000",9:"#,##0.00",10:"#,##0.0000",11:"#,##0.00",12:"0.00000000",13:"0.00000000",14:"#,##0.00",15:"#,##0.00",16:"#,##0.00",17:"0.000000",19:"0.00%",20:"0.00%"},
            col_widths={1:45,2:20,3:20,4:8,5:8,6:16,7:16,8:12,9:12,10:12,11:12,12:14,13:14,14:16,15:14,16:14,17:12,18:12,19:10,20:10,21:18,22:28,23:14,24:10})
ws10.cell(w_end, 1, "جمع کل (فرمول)").font = F_BOLD
for col_i, fmt in [(4,"#,##0"),(5,"#,##0"),(8,"#,##0.00"),(9,"#,##0.00"),(10,"#,##0.00"),(11,"#,##0.00"),(14,"#,##0.00")]:
    cl = get_column_letter(col_i)
    c = ws10.cell(w_end, col_i, f"=SUM({cl}4:{cl}{w_end-1})")
    c.font = F_BOLD; c.number_format = fmt; c.fill = FILL_TOTAL; c.border = BDR

# 11_Creator_Activity
ws11 = new_sheet("11_Creator_Activity", "تاریخچه کامل ۱۰ تراکنش موفق کیف‌پول خالق (6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o)")
c_hdr = ["ردیف", "زمان UTC", "اسلات", "تغییر SOL خالق", "کارمزد شبکه (SOL)", "توضیح عملیات", "امضای کامل", "Solscan"]
c_descs = {
    "3MkmkgXkcDt93ayYDxvb2Hzc4WQZ3NonXofTDSpKb6oKn12xCRCE3jVgi61nE9ayHSyGUYTxCWbBg5TLTAxzUH76": "تامین مالی اولیه خالق (+1.4915 SOL از iGdFcQ...)",
    "34GT2zTgzeA1dcUB9jku4wmMuEgAGBDeYWf5H8mJMsNLt2Kq53oBt9ePHFWqYnaVRy2uTW6srZ4FkrrVzPihtvsn": "ایجاد توکن CHIPS (CreateV2) + خرید اولیه 34.61M CHIPS (1.0009 SOL)",
    "onruKrYgq3x97KWTbtysTEjDeKMWKpH926K2sUvgkmZLz4AvVAAcVcBH1zFkXU2uG2sfZQKYTFQXYTcm3iF1kcM": "تنظیم FeeSharingConfig + انتقال خالق منحنی به 4xTKE3...",
    "2uWAQe1zwnkasSxSSBbXtqRnR449erCNWagiyDr52BHPkTPweHAYGm8Yur3QqnaEkXF18MTKiZVNPE1QYykRmHP9": "فروش ۵۰٪ سهم خالق (17.31M CHIPS) via GMGN (+2.2216 SOL خالص، ۲۷ ثانیه پس از ایجاد)",
    "2kMmgvcWArpG63txjKB7JRKshwkmVZfsXU8UkwYtJjSWXHMEJXqh1Ex5egJxAKCkuGoXbSAnT8yyXfdmqT8TRK6d": "فروش ۵۰٪ باقی‌مانده خالق (17.31M CHIPS) via GMGN (+1.9531 SOL خالص، ۲۹ ثانیه پس از ایجاد)",
    "5ePgUpH9CEA1jubUGitGcQGRXTKZi8SV8pHAf25nv1vHboXgfCQarqatTALjv5LJeSH9CUpJPdJwNBksZh6PQcuw": "خرید کاربر دیگر 3K4Hy1... با اشاره به حساب خالق (تغییر SOL خالق = 0)",
    "4Jb2NkGFn8uZg3YPZDHkTBtdN8duVDgJaBNfCk1hFeebaT19KmSKPCYdSffZ7KjoyT7TurkGqiC8fogKX82WNfvy": "انتقال گردوغبار ۱ لامپورت (Dust/Spam)",
    "3irVu662MEE8Jcy7KXdbUR3FsrB3CTRWUwqFJXQQfsRLcduhghFW6uuDpNTWoFzmxPToxNGt8zPijTDEPDLvoe7R": "انتقال گردوغبار ۱ لامپورت (Dust/Spam)",
    "3DQ1tpGyaz1iHbXdgUqWLGCsETLRvhjzXZhjDhhLT9dnDhCFYbhk4YR3XiFPhoqkJePrGT8vE4jkpChjkAazoKa": "انتقال خروجی 4.6386 SOL به 8LjA1U... (پیش از مهاجرت)",
    "3R97Qu4Midh9dtKbk87XL5L3FwVBVJiL6BG5T6JoW8BctrHzZqDHPFCWB79iCHbF8d58RhkdN949q7HiYgKuHgH": "بازگشت 0.5074 SOL از 8LjA1U... به خالق",
}
c_rows = []
CREATOR_W = "6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o"
for i, tx in enumerate(reversed(creator_txs), 1):
    sig = tx["transaction"]["signatures"][0]
    keys = [k["pubkey"] if isinstance(k, dict) else k for k in tx["transaction"]["message"]["accountKeys"]]
    m = tx["meta"]
    idx = keys.index(CREATOR_W) if CREATOR_W in keys else -1
    sol_d = (m["postBalances"][idx] - m["preBalances"][idx]) / 1e9 if idx >= 0 else 0.0
    c_rows.append([i, datetime.fromtimestamp(tx["blockTime"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   tx["slot"], sol_d, m["fee"]/1e9, c_descs.get(sig, ""), sig, f"https://solscan.io/tx/{sig}"])
write_table(ws11, 3, c_hdr, c_rows, link_col=8, num_cols={4:"#,##0.000000",5:"0.000000"},
            col_widths={1:8,2:21,3:12,4:16,5:14,6:56,7:46,8:10})

# 12_Related_Wallets
ws12 = new_sheet("12_Related_Wallets", "کیف‌پول‌های مرتبط با خالق و طبقه‌بندی شواهد آن‌چین")
rel_rows = [
    ["6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o", "خالق تاییدشده (Creator)", "VERIFIED", "پرداخت‌کننده کارمزد تراکنش CreateV2 و فروشنده ۱۰۰٪ سهم اولیه در ۲۹ ثانیه", "https://solscan.io/account/6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o"],
    ["4xTKE3E1zaW6QwzstcMZJuqbzbLqbJvzW4dUbY4twUXm", "پیکربندی تقسیم کارمزد (FeeSharingConfig)", "VERIFIED", "ایجادشده توسط خالق در همان اسلات ۴۸۳۵۱۳۶۲۵ (tx onruKrYg...)", "https://solscan.io/account/4xTKE3E1zaW6QwzstcMZJuqbzbLqbJvzW4dUbY4twUXm"],
    ["9m83NDPUrYXomrE2X3ipPugn1x15ZRprcKJzjtdtYjVj", "خزانه اعلام‌شده پروژه (Disclosed Treasury)", "VERIFIED", "اعلام‌شده در weshipchips.fun/data/state.json؛ دریافت ۰.۵۰۶ SOL و پرداخت ۲۱.۷۵ USDC به SP3ND", "https://solscan.io/account/9m83NDPUrYXomrE2X3ipPugn1x15ZRprcKJzjtdtYjVj"],
    ["8LjA1UsdMXqKT6Qkrzf3WQnS9JZ1U7QChZGMb9xF69fs", "طرف انتقال SOL خالق (Counterparty)", "STRONGLY SUPPORTED", "دریافت ۴.۶۳۸۶ SOL از خالق در ۱۹:۱۴:۱۳ و بازگشت ۰.۵۰۷۴ SOL در ۱۹:۱۴:۵۸", "https://solscan.io/account/8LjA1UsdMXqKT6Qkrzf3WQnS9JZ1U7QChZGMb9xF69fs"],
    ["iGdFcQoyR2MwbXMHQskhmNsqddZ6rinsipHc4TNSdwu", "منبع تامین مالی اولیه خالق (Funder)", "POSSIBLE", "ارسال ۱.۴۹۱۵ SOL به خالق ۱۱ دقیقه پیش از ایجاد توکن (احتمالاً کیف‌پول صرافی یا والد)", "https://solscan.io/account/iGdFcQoyR2MwbXMHQskhmNsqddZ6rinsipHc4TNSdwu"],
    ["8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d", "خزانه Boost پروتکل PumpSwap (غیرمرتبط با خالق)", "UNVERIFIED", "خزانه پروتکل PumpSwap برای BoostBuyAndBurn (۱۷.۵۸۴۵ SOL از مهاجرت؛ کنترل‌شده توسط پروتکل)", "https://solscan.io/account/8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d"],
]
write_table(ws12, 3, ["آدرس کیف‌پول", "نقش شناسایی‌شده", "طبقه‌بندی رابطه", "شواهد آن‌چین", "Solscan"], rel_rows,
            link_col=5, col_widths={1:46,2:34,3:22,4:62,5:10})

# 13_Early_Buyers
ws13 = new_sheet("13_Early_Buyers", "خریداران اولیه (اولین ۱۰۰ خرید پس از ایجاد توکن — Block 0 و ثانیه‌های آغازین)")
buys_all = [s for s in swaps_all if s["event_type"] == "BUY"][:100]
eb_hdr = ["ردیف", "ثانیه پس از ایجاد", "اسلات", "زمان UTC", "مقدار CHIPS", "مقدار SOL", "ارزش (USD)", "قیمت (USD)", "کیف‌پول خریدار", "مسیریاب", "امضای کامل", "Solscan"]
eb_rows = [
    [i+1, int(s["unix_timestamp"]) - rq["creation_unix"], int(s["slot"]), s["utc_timestamp"], num(s["token_qty"]),
     num(s["sol_qty"]), num(s["usd_value"]), num(s["token_price_usd"]), s["initiating_wallet"], s["router_name"] or "Direct", s["signature"], s["solscan_url"]]
    for i, s in enumerate(buys_all)
]
write_table(ws13, 3, eb_hdr, eb_rows, link_col=12,
            num_cols={5:"#,##0.00",6:"#,##0.0000",7:"#,##0.00",8:"0.00000000"},
            col_widths={1:8,2:14,3:12,4:20,5:16,6:12,7:12,8:14,9:46,10:14,11:46,12:10})

# 14_Bot_Analysis
ws14 = new_sheet("14_Bot_Analysis", "تحلیل معاملات خودکار، ربات‌های MEV، تراکنش‌های ناموفق و کاوشگرهای بی‌اثر")
tot_sw = rq["total_verified_swaps_incl_protocol"]
bot_rows = [
    ["تراکنش‌های ناموفق پیش از برش (Failed)", rq["signature_census"]["failed_pre_cutoff"], "52.22% از کل ۵۴٬۳۱۳ امضا", "اسپم شدید ربات‌های آربیتراژ و اسنایپر"],
    ["تراکنش‌های موفق بی‌اثر (No-Op MEV Probes)", rq["no_op_bot_probe_txs"], "77.72% از ۲۵٬۹۴۹ تراکنش موفق", "برنامه‌های اختصاصی آربیتراژ که بدون انجام سواپ موفق برمی‌گردند"],
    ["سواپ‌های هم‌اسلات (>=۳ سواپ در یک اسلات)", rq["same_slot_swaps_3plus"], f"{rq['same_slot_swaps_3plus']/tot_sw*100:.2f}% از کل سواپ‌ها", "نشانگر رقابت رباتی/باندلینگ در لحظه ایجاد و مهاجرت"],
    ["سواپ‌های Block 0 (اسلات ایجاد 483513625)", rq["block0_swap_count"], "در همان بلوک ایجاد توکن", "شامل خرید خالق و اسنایپرهای لحظه صفر"],
    ["سواپ‌های ۱۰ ثانیه اول پس از ایجاد", rq["first10s_swap_count"], "فعالیت انفجاری اسنایپرها", "ورود سریع ده‌ها کیف‌پول خودکار"],
    ["سواپ‌های مسیریابی‌شده (Routed via Aggregator/Bot)", rq["routed_swap_count"], f"{rq['routed_swap_count']/tot_sw*100:.2f}% از کل سواپ‌ها", f"مسیریاب‌ها: {json.dumps(rq['router_breakdown'])}"],
    ["سواپ‌های دارای امضاکننده مشترک (Shared Signer)", rq["shared_signer_swap_count"], f"{rq['shared_signer_swap_count']/tot_sw*100:.2f}% از کل سواپ‌ها", "تفکیک fee_payer از actual_trader طبق بازبینی ۰۱"],
    ["تراکنش‌های چندسواپه (Multi-Swap Txs)", rq["multi_swap_tx_count"], "هر سواپ با event_id مجزا حفظ شد", "جلوگیری از ادغام اشتباه سواپ‌ها"],
]
r_bot = write_table(ws14, 3, ["شاخص فعالیت خودکار / رباتی", "تعداد", "نسبت / توضیح", "تفسیر فارنزیک"], bot_rows,
                    col_widths={1:40,2:16,3:32,4:56}, num_cols={2:"#,##0"}, autofilter=False)
noop_rows = [[", ".join(x["programs"]), x["count"]] for x in rq["top_no_op_programs"]]
write_table(ws14, r_bot + 2, ["برنامه‌های برتر کاوشگر بی‌اثر (No-Op Bot Programs)", "تعداد تراکنش موفق بی‌اثر"], noop_rows,
            col_widths={1:72,2:22}, num_cols={2:"#,##0"}, freeze=False, autofilter=False)

# 15_Liquidity_History
ws15 = new_sheet("15_Liquidity_History", "تاریخچه نقدینگی و ذخایر SOL / CHIPS (دقیقه‌به‌دقیقه)")
liq_rows = [[r["minute_utc"], num(r["sol_reserve"]), num(r["token_reserve"]), num(r["liquidity_usd"]), num(r["liquidity_change_usd"]), r["observed_or_estimated"]] for r in mins]
l_end = write_table(ws15, 3, ["دقیقه UTC", "ذخیره SOL", "ذخیره CHIPS", "نقدینگی واقعی (USD)", "تغییر نقدینگی (USD)", "وضعیت"], liq_rows,
                    num_cols={2:"#,##0.0000",3:"#,##0",4:"#,##0.00",5:"#,##0.00"}, col_widths={1:22,2:16,3:20,4:18,5:18,6:26})
ch_liq = LineChart()
ch_liq.title = "روند نقدینگی واقعی (USD)"
ch_liq.add_data(Reference(ws15, min_col=4, min_row=3, max_row=l_end-1), titles_from_data=True)
ch_liq.set_categories(Reference(ws15, min_col=1, min_row=4, max_row=l_end-1))
ch_liq.width = 18; ch_liq.height = 9
ws15.add_chart(ch_liq, "H4")

# 16_Price_Analysis
ws16 = new_sheet("16_Price_Analysis", "تحلیل قیمت، نوسان و افت از اوج (Drawdown)")
p_rows = [[r["minute_utc"], num(r["open_usd"]), num(r["high_usd"]), num(r["low_usd"]), num(r["close_usd"]), num(r["market_cap_usd"]), num(r["volatility"]), num(r["max_drawdown"])] for r in mins]
p_end = write_table(ws16, 3, ["دقیقه UTC", "باز (USD)", "اوج (USD)", "کف (USD)", "بسته (USD)", "ارزش بازار (USD)", "نوسان دقیقه‌ای", "افت از اوج"], p_rows,
                    num_cols={2:"0.00000000",3:"0.00000000",4:"0.00000000",5:"0.00000000",6:"#,##0.00",7:"0.00%",8:"0.00%"}, col_widths={1:22,2:14,3:14,4:14,5:14,6:16,7:14,8:14})
ch_dd = LineChart()
ch_dd.title = "افت قیمت از اوج (Max Drawdown)"
ch_dd.add_data(Reference(ws16, min_col=8, min_row=3, max_row=p_end-1), titles_from_data=True)
ch_dd.set_categories(Reference(ws16, min_col=1, min_row=4, max_row=p_end-1))
ch_dd.width = 18; ch_dd.height = 9
ws16.add_chart(ch_dd, "J4")

# 17_Holder_Distribution
ws17 = new_sheet("17_Holder_Distribution", "توزیع دارندگان توکن در لحظه برش (۵۰ دارنده برتر بازسازی‌شده از داده‌های آن‌چین)")
holders = sorted([w for w in wallets if float(w["balance_at_cutoff"]) > 0], key=lambda x: float(x["balance_at_cutoff"]), reverse=True)[:50]
h_rows = [[i+1, h["wallet"], float(h["balance_at_cutoff"]), float(h["ownership_share"]), float(h["buy_value_usd"]), float(h["sell_value_usd"]), h["classification"], f"https://solscan.io/account/{h['wallet']}"] for i, h in enumerate(holders)]
h_end = write_table(ws17, 3, ["رتبه", "کیف‌پول", "مانده CHIPS در برش", "سهم از عرضه", "حجم خرید (USD)", "حجم فروش (USD)", "دسته‌بندی", "Solscan"], h_rows,
                    link_col=8, num_cols={3:"#,##0.00",4:"0.00%",5:"#,##0.00",6:"#,##0.00"}, col_widths={1:8,2:46,3:20,4:12,5:14,6:14,7:26,8:10})
ch_h = BarChart()
ch_h.title = "۱۰ دارنده برتر CHIPS (سهم از عرضه)"
ch_h.add_data(Reference(ws17, min_col=4, min_row=3, max_row=min(13, h_end-1)), titles_from_data=True)
ch_h.width = 16; ch_h.height = 9
ws17.add_chart(ch_h, "J4")

# 18_Fee_Analysis
ws18 = new_sheet("18_Fee_Analysis", "تحلیل کارمزدهای شبکه، کارمزد معاملاتی و جمع‌آوری کارمزد پروتکل و خالق")
tot_net_fee = sum(float(e["network_fee_sol"]) for e in all_events if e["network_fee_sol"])
tot_prio_fee = sum(float(e["priority_fee_sol"]) for e in all_events if e["priority_fee_sol"])
tot_trd_fee = sum(float(e["trading_fee_sol"]) for e in all_events if e["trading_fee_sol"])
fee_rows = [
    ["کل کارمزد شبکه (Network Fees) در رویدادهای اقتصادی", tot_net_fee, "SOL", "ONCHAIN_VERIFIED", "پایه + اولویت (بدون احتساب ۲۸٬۳۶۴ تراکنش ناموفق)"],
    ["کل کارمزد اولویت (Priority Fees) در رویدادهای اقتصادی", tot_prio_fee, "SOL", "ONCHAIN_VERIFIED", "بخش بالای 5000 لامپورت به ازای هر امضا"],
    ["کارمزدهای پروتکل/معاملاتی مشاهده‌شده در انتقال‌های داخلی", tot_trd_fee, "SOL", "ONCHAIN_VERIFIED", "استخراج‌شده از انتقال‌های فرعی CPI"],
    ["رویدادهای SweepCreatorFee (در PumpSwap/Pump.fun)", float(cf["sweep_creator_fee_sol"]), "SOL", "ONCHAIN_VERIFIED", f"{cf['sweep_creator_fee_count']} رویداد به پیکربندی تقسیم کارمزد 4xTKE3..."],
    ["رویدادهای DistributeCreatorFees", float(cf["distribute_creator_fees_sol"]), "SOL", "ONCHAIN_VERIFIED", f"{cf['distribute_creator_fees_count']} رویداد"],
    ["وضعیت ادعای وب‌سایت درباره کارمزد خالق", 0.0, "SOL", "API_REPORTED", "weshipchips.fun گزارش می‌دهد claimedSol=0 و 0.505956 SOL واریز دستی به خزانه بوده است"],
]
write_table(ws18, 3, ["دسته کارمزد", "مقدار", "واحد", "سطح اعتبار", "توضیح"], fee_rows,
            col_widths={1:48,2:16,3:10,4:20,5:56}, num_cols={2:"#,##0.000000"}, autofilter=False)

# 19_Creator_Financials
ws19 = new_sheet("19_Creator_Financials", "صورت مالی فارنزیک خالق — تفکیک دقیق ۸ دسته مالی (بدون ادغام انتقال‌های داخلی)")
cf_rows = [[c["category"], float(c["amount_sol"]), float(c["amount_usd"]), int(c["tx_count"]), c["verification_level"], c["notes"]] for c in cf["categories"]]
write_table(ws19, 3, ["دسته مالی (۸ دسته استاندارد)", "مبلغ (SOL)", "مبلغ (USD)", "تعداد تراکنش", "سطح اعتبار", "توضیحات و شواهد"], cf_rows,
            col_widths={1:30,2:16,3:16,4:14,5:20,6:68}, num_cols={2:"#,##0.000000",3:"#,##0.00",4:"#,##0"}, autofilter=False)

# 20_Marketing
ws20 = new_sheet("20_Marketing", "تحلیل بازاریابی، وب‌سایت، شبکه‌های اجتماعی و عوامل بیرونی")
mkt_rows = [
    ["وب‌سایت رسمی", "https://weshipchips.fun/", "2026-12-19", "فعال و دارای داشبورد شفافیت JSON (state.json / transactions.json / orders.json)؛ ایده ارسال چیپس به دفاتر ۳۶ شرکت هوش مصنوعی", "ONCHAIN_VERIFIED"],
    ["حساب X (توییتر)", "https://x.com/WeShipChips", "ایجاد: 2026-09-06", "پست معرفی راه‌اندازی در ۱۹:۱۰:۱۳ UTC (۳۱ ثانیه پیش از CreateV2!)؛ ۳۸ فالوور در زمان بررسی", "API_REPORTED"],
    ["DEX Screener Enhanced Token Info", "پست X: 'd3x paid.'", "2026-12-19T19:18:15Z", "پرداخت پروفایل ارتقایافته DEX Screener (هزینه دقیق پرداختی آن‌چین: UNKNOWN)", "SUPPORTED"],
    ["DEX Screener Boosts / Ads", "0 Boost مشاهده‌شده", "2026-12-19", "هیچ Boost فعال یا تبلیغ تاییدشده‌ای در اسنپ‌شات اولیه DEX Screener ثبت نشده؛ هزینه تبلیغات بیرونی: UNKNOWN", "API_REPORTED"],
    ["سفارش اول (SP3ND #001)", "tx 3zQ9AZ7M... (21.75 USDC)", "2026-12-19T19:43:09Z", "۴۰ بسته Lay's Classic برای «گیرنده شخصی در Santa Clara» (نه دفتر NVIDIA!)؛ پس از افت شدید قیمت", "ONCHAIN_VERIFIED"],
    ["ذکر توسط اینفلوئنسرها / KOL", "حساب‌های کاربری/رباتی مانند @CryptoKittoll", "2026-12-19", "پست‌های تبلیغاتی پراکنده پس از راه‌اندازی؛ هزینه پرداختی به اینفلوئنسرها: UNKNOWN", "SUPPORTED"],
    ["تلگرام / گیت‌هاب / برند قبلی", "UNKNOWN", "UNKNOWN", "پست X اشاره به «۴۲۶ روز بعد با هویت جدید» دارد ولی هویت قبلی آن‌چین تایید نشد", "UNKNOWN"],
]
write_table(ws20, 3, ["کانال / عامل بیرونی", "شاهد / آدرس", "زمان", "تحلیل و تطبیق با بازار", "سطح اعتبار"], mkt_rows,
            col_widths={1:28,2:34,3:22,4:62,5:18}, autofilter=False)

# 21_Market_Integrity
ws21 = new_sheet("21_Market_Integrity", "ارزیابی سلامت بازار و تفکیک ۶گانه فعالیت‌ها (Independent Review 02)")
mi_rows = []
cat_labels = {
    "PROTOCOL_CONTROLLED_BUYBACK": "۱. خرید و سوزاندن تحت کنترل پروتکل (PumpSwap Boost)",
    "CREATOR_ATTRIBUTED": "۲. تراکنش‌های منتسب به خالق و خزانه",
    "THIRD_PARTY_TRADING": "۳. معاملات اشخاص ثالث (مستقل/مستقیم)",
    "UNATTRIBUTED_AUTOMATED_OR_ROUTED": "۴. فعالیت خودکار / مسیریابی‌شده / هم‌اسلات غیرمنتسب",
    "LIQUIDITY_OPERATION": "۵. عملیات نقدینگی و مهاجرت استخر",
    "OTHER_NON_SWAP": "۶. سایر رویدادهای غیرسواپ (انتقال، کارمزد، ایجاد)",
}
for k, lbl in cat_labels.items():
    st = rq["activity_categories"].get(k, {"count": 0, "sol": "0", "usd": "0"})
    mi_rows.append([lbl, int(st["count"]), float(st["sol"]), float(st["usd"]), "ONCHAIN_VERIFIED"])
mi_rows.append(["۷. تبلیغات و Boost پولی DEX Screener", 0, 0.0, 0.0, "API_REPORTED (d3x paid تاییدشده؛ هزینه UNKNOWN)"])
write_table(ws21, 3, ["دسته فعالیت (تفکیک ۶گانه + تبلیغات)", "تعداد رویداد", "حجم (SOL)", "حجم (USD)", "سطح اعتبار"], mi_rows,
            col_widths={1:48,2:14,3:16,4:16,5:36}, num_cols={2:"#,##0",3:"#,##0.0000",4:"#,##0.00"}, autofilter=False)

# 22_Key_Events
ws22 = new_sheet("22_Key_Events", "وقایع کلیدی فارنزیک چرخه عمر CHIPS با لینک تراکنش")
ke_rows = [
    ["2026-12-19T18:59:16Z", "تامین مالی خالق", "واریز ۱.۴۹۱۵ SOL به 6fPQCx... از iGdFcQ...", "https://solscan.io/tx/3MkmkgXkcDt93ayYDxvb2Hzc4WQZ3NonXofTDSpKb6oKn12xCRCE3jVgi61nE9ayHSyGUYTxCWbBg5TLTAxzUH76"],
    ["2026-12-19T19:10:13Z", "توییت معرفی @WeShipChips", "اعلام راه‌اندازی CHIPS با وعده ارسال چیپس به NVIDIA HQ (۳۱ ثانیه پیش از مینت)", "https://x.com/WeShipChips/status/2134365706892595684"],
    ["2026-12-19T19:10:44Z", "ایجاد توکن + خرید اولیه + FeeSharing", "CreateV2 (اسلات 483513625)؛ خرید ۳۴.۶۱M CHIPS توسط خالق با ۱.۰۰ SOL؛ مهاجرت خالق به 4xTKE3...", "https://solscan.io/tx/34GT2zTgzeA1dcUB9jku4wmMuEgAGBDeYWf5H8mJMsNLt2Kq53oBt9ePHFWqYnaVRy2uTW6srZ4FkrrVzPihtvsn"],
    ["2026-12-19T19:11:11Z", "فروش ۱۰۰٪ سهم خالق (۲۷ تا ۲۹ ثانیه)", "خالق تمام ۳۴.۶۱M CHIPS را در ۲ تراکنش GMGN فروخت (+۴.۱۷۴۷ SOL خالص؛ سود +۳.۱۴۲ SOL)", "https://solscan.io/tx/2uWAQe1zwnkasSxSSBbXtqRnR449erCNWagiyDr52BHPkTPweHAYGm8Yur3QqnaEkXF18MTKiZVNPE1QYykRmHP9"],
    ["2026-12-19T19:14:13Z", "انتقال ۴.۶۳۸۶ SOL توسط خالق", "ارسال سود فروش به 8LjA1U... (پیش از مهاجرت به PumpSwap)", "https://solscan.io/tx/3DQ1tpGyaz1iHbXdgUqWLGCsETLRvhjzXZhjDhhLT9dnDhCFYbhk4YR3XiFPhoqkJePrGT8vE4jkpChjkAazoKa"],
    ["2026-12-19T19:16:41Z", "مهاجرت به PumpSwap + InitBoost", "۷۹.۱۷۴۵ SOL + ۱۸۱.۷۴M CHIPS به استخر؛ ۱۷.۵۸۴۵ SOL به خزانه Boost پروتکل (8bVp3e...)", f"https://solscan.io/tx/{mig['signature']}"],
    ["2026-12-19T19:16:43Z", "آغاز ۳۰ خرید و سوزاندن پروتکل", "تخلیه کامل ۱۷.۵۸۴۵ SOL خزانه Boost تا ۱۹:۲۲:۰۹ UTC و سوزاندن ۸۲.۴۱M CHIPS (۸.۲۴٪ عرضه)", boost_evs[0]["solscan_url"]],
    [rq["price_and_mcap"]["peak_mcap_utc"], "اوج ارزش بازار (34,041.64 USD)", "اوج قیمت ۲۶ ثانیه پس از مهاجرت هم‌زمان با موج اولیه خرید پروتکل و اسنایپرها", f"https://solscan.io/tx/{rq['price_and_mcap']['peak_price_sig']}"],
    ["2026-12-19T19:18:15Z", "اعلام 'd3x paid.' در X", "به‌روزرسانی پروفایل DEX Screener", "https://x.com/MaxelRowan/status/2134370054250860715"],
    ["2026-12-19T19:43:09Z", "سفارش شخصی SP3ND (#001)", "پرداخت ۲۱.۷۵ USDC از خزانه 9m83ND... برای ۴۰ بسته چیپس (گیرنده شخصی در سانتاکلارا)", "https://solscan.io/tx/3zQ9AZ7Mtvqis3929wofNDdSwdxZo7qvAP8MsPqRGuG4vVBvwM72NjtznLwbJpbhoFZ5MSbCG4K17bgvEBAajQ3X"],
    [rq["price_and_mcap"]["trough_after_peak_utc"], "کف قیمت پس از اوج (-94.91%)", "افت شدید نقدینگی از ۹٬۴۶۳ USD به حدود ۱٬۱۳۷ USD و کاهش شدید حجم معاملات", ""],
]
write_table(ws22, 3, ["زمان UTC", "عنوان رویداد", "شرح فارنزیک", "لینک شاهد"], ke_rows,
            link_col=4, col_widths={1:22,2:30,3:66,4:14}, autofilter=False)

# 23_Data_Quality
ws23 = new_sheet("23_Data_Quality", "گزارش کیفیت داده، پوشش تاریخی و تطبیق با DEX Screener")
dq_rows = [
    ["طبقه‌بندی نهایی تکمیل داده", "VERIFIED_COMPLETE", "۱۰۰.۰۰٪ پوشش تاریخی از ایجاد تا برش با pagination_complete=True در هر ۴ آدرس"],
    ["زمان برش مشترک (Cutoff)", f"{rq['research_cutoff_utc']} (Unix {rq['research_cutoff_unix']})", "تمامی ۱۳ امضای پس از برش از شاخص‌ها حذف شدند"],
    ["کل امضاهای یکتا پیش از برش", rq["signature_census"]["unique_pre_cutoff"], "Mint + Pool + BondingCurve"],
    ["تراکنش‌های موفق دریافت و رمزگشایی‌شده", rq["total_ok_txs_decoded"], "۰ تراکنش Null، ۰ خطای دریافت، ۰ نسخه پشتیبانی‌نشده"],
    ["توزیع نسخه‌های تراکنش سولانا", json.dumps(rq["tx_versions"]), "۶۷.۹٪ تراکنش‌ها نسخه ۱ (v1) بودند؛ maxSupportedTransactionVersion=1 اعمال شد"],
    ["تراکنش‌های ناموفق ثبت‌شده (Failed)", rq["signature_census"]["failed_pre_cutoff"], "حذف‌شده از حجم معاملات انجام‌شده ولی ثبت‌شده در سرشماری"],
    ["رکوردهای تکراری حذف‌شده", f"Txs: {rq['duplicate_txs_removed']} | Events: {rq['duplicate_events_removed']}", "کلید یکتاسازی: signature:outer_ix:inner_ix:ordinal"],
    ["دیسکریمیناتورهای ناشناخته", "0 (صفر)", "۱۰۰٪ دستورهای Pump.fun (شامل V3) و PumpSwap (شامل InitBoost و BoostBuyAndBurn) رمزگشایی شد"],
    ["تطبیق PumpSwap با DEX Screener", "آن‌چین (بدون پروتکل): 3,443 سواپ (69,613 USD) | DEX Screener: 3,176 سواپ (64,160 USD)", "پوشش آن‌چین ۱۰۸.۴٪ گزارش DEX Screener (تفاوت ناشی از خرده‌معاملات و سواپ‌های چندمرحله‌ای)"],
    ["تطبیق نقدینگی برش با DEX Screener", "آن‌چین (2x SOL): 1,137.14 USD (9.42 SOL) | DEX Screener: 2,214.31 USD (9.44 SOL)", "تفاوت ناشی از قیمت مرجع بالاتر DEX Screener روی سمت CHIPS نسبت به نسبت ذخیره استخر"],
    ["تطبیق عرضه پس از سوزاندن", "بازسازی‌شده: 917,591,515.734068 | RPC زنده: 917,591,515.734068", "تطابق کامل تا ۶ رقم اعشار (اختلاف = 0.000000 CHIPS)"],
    ["منبع نرخ تاریخی SOL/USD", "Coinbase Exchange 1-minute close (SOL-USD)", "نرخ ایجاد: 59.79 USD | مهاجرت: 59.76 USD | برش: 60.34 USD (۰ دقیقه بدون قیمت)"],
]
write_table(ws23, 3, ["معیار کیفیت و اعتبارسنجی", "مقدار", "توضیح و تحلیل اختلاف‌ها"], dq_rows,
            col_widths={1:36,2:46,3:64}, autofilter=False)

# 24_Sources
ws24 = new_sheet("24_Sources", "فهرست مراجع و منابع داده پژوهش")
src_rows = [
    ["Solana Mainnet JSON-RPC (PublicNode & Mainnet-Beta)", "https://solana-rpc.publicnode.com", "منبع اصلی آن‌چین (۵۴٬۳۱۳ امضا و ۲۵٬۹۴۹ تراکنش کامل jsonParsed v1)", "PRIMARY / ONCHAIN_VERIFIED"],
    ["DEX Screener API", "https://dexscreener.com/solana/q733wpfbjony3hxtby2mwtdkxhbxziccshlyuvd4y6a", "اسنپ‌شات بازار، استخرها و تطبیق آمار PumpSwap", "SECONDARY / API_REPORTED"],
    ["GeckoTerminal API", "https://api.geckoterminal.com/api/v2/networks/solana/pools/q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a", "کندل‌های دقیقه‌ای OHLCV برای اعتبارسنجی متقابل", "SECONDARY / API_REPORTED"],
    ["RugCheck API", "https://api.rugcheck.xyz/v1/tokens/EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump/report", "بررسی اختیارات قرارداد، متادیتا و ریسک‌ها", "SECONDARY / API_REPORTED"],
    ["Coinbase Exchange API", "https://api.exchange.coinbase.com/products/SOL-USD/candles", "نرخ تاریخی دقیقه‌ای SOL/USD (Close هر دقیقه)", "PRIMARY / MARKET_RATE"],
    ["وب‌سایت رسمی پروژه (CHIPS)", "https://weshipchips.fun/data/state.json", "خزانه اعلام‌شده، سفارش SP3ND #001 و ادعای کارمزد", "EXTERNAL / PROJECT_DISCLOSURE"],
    ["حساب رسمی X (@WeShipChips)", "https://x.com/WeShipChips", "زمان‌بندی توییت راه‌اندازی، d3x paid و سفارش اول", "EXTERNAL / SOCIAL"],
    ["Pump.fun / PumpSwap Official IDL", "shared/schemas/pump_amm_idl.json", "تایید رسمی دیسکریمیناتورهای init_boost و boost_buy_and_burn", "PRIMARY / PROTOCOL_SPEC"],
]
write_table(ws24, 3, ["منبع", "نشانی (URL)", "کاربرد در پژوهش", "نقش و اعتبار"], src_rows,
            col_widths={1:34,2:52,3:48,4:26}, autofilter=False)

# 25_Conclusions
ws25 = new_sheet("25_Conclusions", "پاسخ مستند به ۱۵ پرسش کلیدی موفقیت و شکست CHIPS (با طبقه‌بندی شواهد)")
conc_rows = [
    [1, "در زمان راه‌اندازی چه اتفاقی افتاد؟", "توکن در ۱۹:۱۰:۴۴ UTC با Token-2022 ایجاد شد؛ خالق ۳۴.۶۱M CHIPS (۳.۴۶٪ عرضه) با ۱.۰۰ SOL خرید، بلافاصله FeeSharingConfig ساخت و تنها ۲۷ تا ۲۹ ثانیه بعد ۱۰۰٪ سهم خود را با سود +۳.۱۴۲ SOL فروخت.", "VERIFIED"],
    [2, "تقاضای اولیه از کجا نشأت گرفت؟", "ترکیب روایت طنز/وایرال ارسال چیپس به NVIDIA HQ (پست X ۳۱ ثانیه قبل از مینت) و ورود فوری اسنایپرها و ربات‌های خودکار در ۱۰ ثانیه اول (منحنی پیوند در ۳۵۷ ثانیه تکمیل شد).", "SUPPORTED"],
    [3, "چه میزان سرمایه واقعی وارد شد؟", "در منحنی پیوند ۹۶.۷۷ SOL خالص جمع‌آوری شد (۷۹.۱۷ SOL به استخر PumpSwap و ۱۷.۵۸ SOL به خزانه Boost پروتکل). حجم کل معاملات تا برش ۱۳۱٬۰۹۴ USD (۲٬۱۹۲ SOL) بود.", "VERIFIED"],
    [4, "چه نسبتی از حجم به‌طور مستقل قابل راستی‌آزمایی بود؟", "۱۰۰٪ حجم (۱۳۱٬۰۹۳.۵۹ USD) مستقیماً از تراکنش‌های آن‌چین تایید شد؛ از این مقدار ۱٬۰۵۲.۵۵ USD (۰.۸۰٪) خرید پروتکل و ۱۳۰٬۰۴۱.۰۷ USD معاملات غیرپروتکلی بود، اما بخش بزرگی توسط ربات‌ها و مسیریاب‌ها انجام شد.", "VERIFIED"],
    [5, "آیا فعالیت بازار به‌صورت گسترده توزیع شده بود؟", "۱٬۴۱۳ کیف‌پول یکتا مشارکت داشتند و سهم ۱۰ کیف‌پول برتر ۱۷.۶۶٪ بود (نسبتاً پخش‌تر از توکن‌های تک‌نهنگی)، اما ضریب جینی حجم ۰.۷۴۱۷ نشان‌دهنده نابرابری بالای اندازه معاملات است.", "VERIFIED"],
    [6, "آیا گروه کوچکی بر معاملات مسلط بود؟", "خیر در سطح تک‌کیف‌پول (رتبه ۱ زیر ۳٪ حجم)، اما ربات‌های اسنایپر و آربیتراژ از نظر تعداد امضا (۹۰٪ کل امضاها شامل ناموفق‌ها و No-Opها) بر ترافیک شبکه مسلط بودند.", "SUPPORTED"],
    [7, "آیا معاملات پس از دوره راه‌اندازی ادامه یافت؟", "بسیار ضعیف؛ پس از موج ۲۰ دقیقه اول و تخلیه خزانه Boost در ۱۹:۲۲ UTC، حجم ساعتی به زیر ۴۰۰ USD سقوط کرد و بازار به وضعیت نیمه‌راکد رفت.", "VERIFIED"],
    [8, "چه بر سر نقدینگی آمد؟", "ذخیره SOL استخر PumpSwap از ۷۹.۱۷ SOL (9,463 USD) در مهاجرت به ۹.۴۲ SOL (1,137 USD) در لحظه برش سقوط کرد (افت ۸۸.۱٪ ذخیره SOL بر اثر فشار فروش خالص).", "VERIFIED"],
    [9, "خالق تاییدشده چه درآمدی دریافت کرد؟", "خالق ۴.۲۳۹۴ SOL ناخالص (۴.۱۷۴۷ SOL خالص) از فروش توکن در ۲۹ ثانیه دریافت کرد که پس از کسر هزینه خرید و کارمزدها، سود تحقق‌یافته +۳.۱۴۲۱ SOL (+187.87 USD) داشت.", "VERIFIED"],
    [10, "چه بخشی از درآمد خالق از کارمزدهای رسمی بود؟", "کارمزدهای خالق از طریق FeeSharingConfig (4xTKE3...) با ۳۷ رویداد SweepCreatorFee جمع‌آوری شد؛ وب‌سایت مدعی است claimedSol=0 بوده و ۰.۵۰۶ SOL واریز دستی به خزانه انجام شده است.", "VERIFIED"],
    [11, "آیا شرکت‌کنندگان اولیه سود کردند یا زیان؟", "خالق و اسنایپرهای ثانیه‌های اول که پیش از مهاجرت یا در اوج ۱۹:۱۷ UTC فروختند سود کردند، اما خریداران پس از اوج و هولدرهای باقی‌مانده متحمل افت تا -۹۴.۹۱٪ شدند.", "VERIFIED"],
    [12, "چه شواهدی تداوم فعالیت را توضیح می‌دهد؟", "فقط در دقایق ۱۹:۱۶ تا ۱۹:۲۲ خریدهای اجباری پروتکل (BoostBuyAndBurn به ارزش ۱٬۰۵۳ USD) و اعلام d3x paid باعث نوسان مقطعی شد؛ تداوم ارگانیک پایدار مشاهده نشد.", "SUPPORTED"],
    [13, "چه شواهدی افت فعالیت را توضیح می‌دهد؟", "فروش ۱۰۰٪ سهم خالق در ۲۹ ثانیه، فشار فروش سنگین اسنایپرهای منحنی پیوند، پایان سریع بودجه Boost در ۵.۵ دقیقه، و عدم تحقق سفارش واقعی به NVIDIA HQ (ارسال به آدرس شخصی).", "SUPPORTED"],
    [14, "چه حقایق مهمی ناشناخته باقی مانده است؟", "هویت واقعی خالق، مالک نهایی کیف‌پول 8LjA1U... (دریافت‌کننده ۴.۶۴ SOL)، هزینه دقیق d3x paid و تبلیغات احتمالی خارج از زنجیره، و وضعیت آینده توکن پس از برش.", "UNKNOWN"],
    [15, "کدام نتیجه‌گیری‌ها مستقیماً با داده بلاک‌چین پشتیبانی می‌شوند؟", "خروج کامل خالق در ۲۹ ثانیه، تزریق ۱۷.۵۸ SOL پروتکل به Boost و سوزاندن ۸۲.۴۱M CHIPS، افت ۸۸٪ ذخیره SOL استخر، افت -۹۴.۹۱٪ قیمت از اوج، و ماهیت رباتی ۹۰٪ امضاهای شبکه.", "VERIFIED"],
]
write_table(ws25, 3, ["شماره", "پرسش کلیدی", "پاسخ مستند فارنزیک", "طبقه‌بندی"], conc_rows,
            col_widths={1:8,2:36,3:78,4:16}, autofilter=False)

# 26. Protocol_Boost_Analysis
ws26 = new_sheet("Protocol_Boost_Analysis", "تحلیل تخصصی PumpSwap Protocol Boost — InitBoost و ۳۰ رویداد BoostBuyAndBurn (Independent Review 02)")
pb_kpi = [
    ["تراکنش راه‌اندازی خزانه Boost (init_boost)", ib["signature"], "Slot 483515267 | 2026-12-19T19:16:41Z (همزمان با MigrateV2)"],
    ["منبع تامین مالی خزانه Boost", "GFxEJS3njhzXW3nBstugP2JaJpdjAB5t6F41QxzhDoMk (منحنی پیوند Pump.fun)", "بخشی از ۹۶.۷۷ SOL مهاجرت پروتکل (نه سرمایه‌گذاری خالق و نه تبلیغات پولی)"],
    ["آدرس مالک خزانه Boost و حساب WSOL", "Owner: 8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d | WSOL: 3nux5AHJAPBfKGafDDGTMHh89zyqQQkB3f8MUWfZbken", "ONCHAIN_VERIFIED"],
    ["مبلغ تامین مالی اولیه خزانه Boost (SOL)", 17.584505803, "معادل 1,050.85 USD در نرخ 59.76 USD لحظه مهاجرت"],
    ["موجودی فعلی آن‌چین خزانه Boost (SOL / WSOL)", 0.0, "تاییدشده از RPC زنده: 0 SOL و 0 WSOL (تخلیه ۱۰۰.۰۰٪)"],
    ["تعداد اجراهای boost_buy_and_burn", int(pb["boost_buy_and_burn_count"]), f"بازه زمانی: {pb['first_boost_utc']} تا {pb['last_boost_utc']} (۵ دقیقه ۲۶ ثانیه)"],
    ["مجموع SOL مصرف‌شده در خرید پروتکل", "=SUM(F18:F47)", "تطابق کامل با ۱۷.۵۸۴۵۰۶ SOL تامین‌شده"],
    ["مجموع ارزش دلاری خرید پروتکل (USD)", "=SUM(G18:G47)", "سهم ۱.۴۹٪ از حجم PumpSwap و ۰.۸۰٪ از حجم کل"],
    ["مجموع توکن‌های CHIPS سوزانده‌شده توسط پروتکل", "=SUM(E18:E47)", "۸۲٬۴۰۸٬۲۰۷.۰۶۷۶۲۹ CHIPS (۸.۲۴۰۸٪ از عرضه اولیه ۱ میلیاردی)"],
    ["سوزاندن‌های غیرپروتکلی (کاربران)", float(pb["non_protocol_burns_tokens"]), "۵ تراکنش خرد (۰.۰۰۰۰۳٪ عرضه)"],
    ["حجم معاملات PumpSwap بدون خرید پروتکل (USD)", float(pb["pumpswap_volume_excluding_protocol_usd"]), "۳٬۴۴۳ سواپ خالص در مقایسه با ۳٬۴۷۳ سواپ کل"],
]
r_pb = write_table(ws26, 3, ["شاخص Protocol Boost", "مقدار", "شواهد و توضیحات آن‌چین"], pb_kpi,
                   col_widths={1:42,2:48,3:58}, num_cols={2:"#,##0.000000"}, freeze=False, autofilter=False)
# Fix exact row range in SUM formulas dynamically!
tbl_start = r_pb + 3
tbl_end = tbl_start + len(boost_evs) - 1
ws26["B10"] = f"=SUM(F{tbl_start}:F{tbl_end})"
ws26["B11"] = f"=SUM(G{tbl_start}:G{tbl_end})"
ws26["B12"] = f"=SUM(E{tbl_start}:E{tbl_end})"

pb_hdr = ["ردیف", "زمان UTC", "اسلات", "مقدار خام (Raw Int)", "CHIPS سوزانده‌شده", "SOL مصرف‌شده", "ارزش (USD)", "قیمت (USD)", "امضای کامل", "Solscan"]
pb_rows = [
    [i+1, b["utc_timestamp"], int(b["slot"]), int(b["token_amount_raw"]), float(b["token_qty"]),
     float(b["sol_qty"]), float(b["usd_value"]), num(b["token_price_usd"]), b["signature"], b["solscan_url"]]
    for i, b in enumerate(boost_evs)
]
pb_end = write_table(ws26, r_pb + 2, pb_hdr, pb_rows, link_col=10,
                     num_cols={4:"#,##0",5:"#,##0.00",6:"#,##0.000000",7:"#,##0.00",8:"0.00000000"},
                     col_widths={1:8,2:20,3:12,4:18,5:18,6:14,7:12,8:14,9:46,10:10}, freeze=False)

ch_pb = BarChart()
ch_pb.title = "SOL مصرف‌شده در ۳۰ تراکنش BoostBuyAndBurn"
ch_pb.add_data(Reference(ws26, min_col=6, min_row=r_pb+2, max_row=pb_end-1), titles_from_data=True)
ch_pb.width = 16; ch_pb.height = 9
ws26.add_chart(ch_pb, "L4")

wb.save(OUT_XLSX)
sz_mb = os.path.getsize(OUT_XLSX) / (1024 * 1024)
print(f"Saved {OUT_XLSX} ({len(wb.sheetnames)} sheets, {sz_mb:.2f} MB) in {time.time()-t0:.1f}s")
print("Sheets:", wb.sheetnames)
