#!/usr/bin/env python3
"""Step 08: Build 26-worksheet Persian RTL forensic Excel workbook for SixM (SOL-Research-01)."""
import csv, json, os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, BarChart, Reference

BASE = "/workspace/solana-intel/research/phase-01/01-SixM"
RAW = f"{BASE}/raw"
PROC = f"{BASE}/processed"
OUT_XLSX = f"{BASE}/excel/01_SixM_Forensic_Research.xlsx"
os.makedirs(os.path.dirname(OUT_XLSX), exist_ok=True)

summary = json.load(open(f"{BASE}/summary.json"))
dq = json.load(open(f"{PROC}/data_quality_reconciliation.json"))
cf = json.load(open(f"{PROC}/creator_financials.json"))
boost = json.load(open(f"{PROC}/protocol_boost_analysis.json"))
bot = json.load(open(f"{PROC}/bot_and_integrity_analysis.json"))
rugcheck = json.load(open(f"{RAW}/rugcheck_report.json"))

tx_all = list(csv.DictReader(open(f"{PROC}/transactions_all.csv")))
tx_100 = list(csv.DictReader(open(f"{PROC}/transactions_over_100.csv")))
tx_500 = list(csv.DictReader(open(f"{PROC}/transactions_over_500.csv")))
wallets = list(csv.DictReader(open(f"{PROC}/wallets.csv")))
minutes = list(csv.DictReader(open(f"{PROC}/minute_analysis.csv")))
tl_a = list(csv.DictReader(open(f"{PROC}/timeline_A_from_creation.csv")))
tl_b = list(csv.DictReader(open(f"{PROC}/timeline_B_from_pumpswap.csv")))

wb = openpyxl.Workbook()
wb.remove(wb.active)

FONT_FAMILY = "Tahoma"
F_TITLE = Font(name=FONT_FAMILY, size=14, bold=True, color="FFFFFF")
F_HDR = Font(name=FONT_FAMILY, size=10, bold=True, color="FFFFFF")
F_BODY = Font(name=FONT_FAMILY, size=9, color="1A1A1A")
F_BOLD = Font(name=FONT_FAMILY, size=9, bold=True, color="1A1A1A")
F_BUY = Font(name=FONT_FAMILY, size=9, bold=True, color="0A7D22")
F_SELL = Font(name=FONT_FAMILY, size=9, bold=True, color="B00020")
F_LINK = Font(name=FONT_FAMILY, size=9, color="0563C1", underline="single")

FILL_NAVY = PatternFill("solid", fgColor="0B3D66")
FILL_SLATE = PatternFill("solid", fgColor="1E5B88")
FILL_ALT = PatternFill("solid", fgColor="F4F7FA")
FILL_BUY = PatternFill("solid", fgColor="E8F5E9")
FILL_SELL = PatternFill("solid", fgColor="FFEBEE")
FILL_TOTAL = PatternFill("solid", fgColor="E3ECF5")

THIN = Side(border_style="thin", color="CCCCCC")
BDR = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

def num(v):
    if v is None or v == "" or v == "None": return None
    try:
        f = float(v)
        return int(f) if f.is_integer() and abs(f) < 1e15 and "." not in str(v) else f
    except Exception:
        return v

def new_sheet(name, title_fa):
    ws = wb.create_sheet(title=name)
    ws.views.sheetView[0].rightToLeft = True
    ws.cell(1, 1, title_fa).font = F_TITLE
    ws.cell(1, 1).fill = FILL_NAVY
    ws.row_dimensions[1].height = 26
    return ws

def style_table(ws, header_row, headers, rows, col_widths=None, freeze_cell=None, add_filter=True, link_cols=None, buy_sell_col=None):
    link_cols = link_cols or set()
    for c_idx, h in enumerate(headers, 1):
        cell = ws.cell(header_row, c_idx, h)
        cell.font = F_HDR; cell.fill = FILL_SLATE
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BDR
    ws.row_dimensions[header_row].height = 24
    for r_off, row in enumerate(rows, 1):
        r_idx = header_row + r_off
        bs_val = str(row[buy_sell_col - 1]).upper() if (buy_sell_col and len(row) >= buy_sell_col) else ""
        for c_idx, val in enumerate(row, 1):
            v = "NOT AVAILABLE" if val is None or val == "" else val
            cell = ws.cell(r_idx, c_idx, v)
            cell.border = BDR
            if c_idx in link_cols and isinstance(v, str) and v.startswith("http"):
                cell.hyperlink = v; cell.font = F_LINK
            elif buy_sell_col and c_idx == buy_sell_col:
                if "BUY" in bs_val:
                    cell.fill = FILL_BUY; cell.font = F_BUY
                elif "SELL" in bs_val:
                    cell.fill = FILL_SELL; cell.font = F_SELL
                else:
                    cell.font = F_BODY
            else:
                cell.font = F_BODY
                if r_off % 2 == 0: cell.fill = FILL_ALT
            if isinstance(v, (int, float)):
                cell.alignment = Alignment(horizontal="right", vertical="center")
                if abs(v) >= 1000 and isinstance(v, int): cell.number_format = "#,##0"
                elif isinstance(v, float):
                    cell.number_format = "0.00000000" if (0 < abs(v) < 0.01) else "#,##0.00"
            else:
                cell.alignment = Alignment(horizontal="right", vertical="center", wrap_text=False)
    if freeze_cell:
        ws.freeze_panes = freeze_cell
    if add_filter and rows:
        ws.auto_filter.ref = f"A{header_row}:{get_column_letter(len(headers))}{header_row + len(rows)}"
    if col_widths:
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
    else:
        for i, h in enumerate(headers, 1):
            ws.column_dimensions[get_column_letter(i)].width = min(46, max(14, len(str(h)) + 6))

# 01_Dashboard
ws01 = new_sheet("01_Dashboard", "داشبورد خلاصه تحقیقات فارنزیک توکن SixM — عامل مستقل SOL-Research-01")
dash_rows = [
    ["نام توکن / نماد (Token)", "SixM (SixM)", "VERIFIED", "تأییدشده از متادیتای آنچین Token-2022"],
    ["آدرس Mint", "HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump", "VERIFIED", "برنامه TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb (Token-2022)"],
    ["استخر اصلی PumpSwap", "5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts", "VERIFIED", "استخر مهاجرت رسمی (100% LP قفل/سوخته طبق RugCheck)"],
    ["زمان برش مشترک (Cutoff)", "2026-12-19T21:56:00Z | 2026-12-20T01:26:00+03:30", "VERIFIED", "Unix: 1797717360 — تراکنش‌های پس از برش کاملاً حذف شده‌اند"],
    ["زمان ایجاد توکن (UTC / تهران)", "2026-12-19T18:26:50Z | 2026-12-19T21:56:50+03:30", "VERIFIED", "اسلات 483501476 — مدت تا مهاجرت: 856 ثانیه (14 دقیقه و 16 ثانیه)"],
    ["سازنده واقعی تأییدشده (Creator)", "FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz", "VERIFIED", "RugCheck به اشتباه PDA کارمزد (G5qPNJ..) را سازنده نشان داده بود"],
    ["تعداد کل امضاهای سرشماری‌شده تا برش", 419948, "VERIFIED", "31,222 باندینگ کرو + 388,726 استخر PumpSwap (صفحه‌بندی 100% کامل)"],
    ["تراکنش‌های کامل رمزگشایی‌شده (نمونه+کلیدی)", "=COUNTA('06_All_Transactions'!A4:A2000)", "VERIFIED", "شامل 100% سازنده، کارمزد، بوست پروتکل، ایجاد/مهاجرت + نمونه طبقه‌بندی‌شده"],
    ["تعداد سواپ‌های اجرایی رمزگشایی‌شده", "=COUNTIF('06_All_Transactions'!J4:J2000, TRUE)", "VERIFIED", "تراکنش‌های ناموفق از حجم اجرایی حذف شده‌اند"],
    ["حجم کل معاملات PumpSwap (GeckoTerminal 1m)", "=SUM('09_Minute_Analysis'!I4:I220)", "SUPPORTED", "196 کندل 1 دقیقه‌ای کامل (مقایسه با DexScreener: USD 961,724.74)"],
    ["سقف ارزش بازار (Peak Market Cap USD)", "=MAX('09_Minute_Analysis'!T4:T220)", "SUPPORTED", "ارزش بازار در لحظه برش: USD 200,338 (بازیابی پس از افت)"],
    ["حداکثر افت از سقف (Max Drawdown %)", float(round(summary["max_drawdown"] * 100, 2)), "SUPPORTED", "محاسبه‌شده از کندل‌های 1 دقیقه‌ای GeckoTerminal"],
    ["نقدینگی اولیه در مهاجرت (USD)", summary["liquidity_initial_usd"], "VERIFIED", "69.501142 SOL + 201,923,718.16 SixM منتقل‌شده در MigrateV2"],
    ["نقدینگی در لحظه برش (USD)", summary["liquidity_cutoff_usd"], "API_REPORTED", "رشد +277% نسبت به نقدینگی اولیه مهاجرت"],
    ["درآمد کارمزد سازنده — برداشت‌شده (SOL)", summary["creator_fee_sol"], "VERIFIED", "7 تراکنش SweepCreatorFee مختص SixM (معادل USD 6,202.70) به FL8qnA.."],
    ["درآمد کارمزد سازنده — برداشت‌نشده در خزانه (SOL)", summary["creator_unclaimed_vault_sol"], "VERIFIED", "موجودی WSOL در خزانه HxAWP6.. در اسلات 483565421"],
    ["درآمد فروش توکن توسط سازنده (SOL)", 0.0, "VERIFIED", "سازنده 10M توکن خرید و 9,999,999.999999 را به اسکرو 8torN9.. منتقل کرد (فروش = 0)"],
    ["بازخرید و سوزاندن رسمی پروتکل (InitBoost SOL)", float(boost["total_protocol_buyback_sol"]), "VERIFIED", "28 تراکنش موفق BoostBuyAndBurn، سوزاندن 15,686,676.45 SixM (1.569% عرضه)"],
    ["طبقه‌بندی تکمیل و کیفیت داده", "VERIFIED_PARTIAL", "VERIFIED", "سرشماری امضاها، سازنده، کارمزد و بوست 100% کامل؛ رمزگشایی کل 170k سواپ به دلیل محدودیت RPC عمومی جزئی است"],
]
style_table(ws01, 3, ["شاخص کلیدی (KPI)", "مقدار", "سطح اطمینان", "توضیحات و شواهد"], dash_rows, [38, 46, 16, 62], "A4")

# 02_Token_Identity
ws02 = new_sheet("02_Token_Identity", "شناسایی و ویژگی‌های فنی توکن SixM")
id_rows = [
    ["Token Name", "SixM", "On-Chain Token-2022 Metadata"],
    ["Symbol", "SixM", "On-Chain Token-2022 Metadata"],
    ["Mint Address", "HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump", "Solana Mainnet"],
    ["Token Program", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb", "Token-2022 (SPL Token Extensions)"],
    ["Decimals", 6, "On-Chain getAccountInfo"],
    ["Original Total Supply", 1000000000, "MintTo in Creation Tx"],
    ["Current Total Supply (at inspection)", 984313205.54759, "On-Chain getTokenSupply (15,686,794.452410 burned)"],
    ["Mint Authority", "REVOKED (null)", "SetAuthority in Creation Tx"],
    ["Freeze Authority", "REVOKED (null)", "On-Chain getAccountInfo"],
    ["Metadata Update Authority", "IMMUTABLE (null)", "Token-2022 tokenMetadata extension"],
    ["Token-2022 Extensions", "metadataPointer, tokenMetadata", "No TransferFeeConfig / PermanentDelegate"],
    ["Metadata URI", "https://ipfs.io/ipfs/bafkreigr7s5fnaqmiazmgpcddfapcktpjr3sdtpfjnbem64e5sjayikupy", "IPFS"],
    ["Creation Transaction", "2p7uyEd4USsR3Ld1ceucgsvo2dC1PFFwFxu3p8xVG7FubYVDvmVwNgoYzJ19XdmAo63svKJ5Zti1j7KEzjPpKPsc", "Slot 483501476 | 2026-12-19T18:26:50Z"],
    ["Verified Creator Wallet", "FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz", "Fee Payer & Signer of CreateV2"],
    ["Fee Sharing Config PDA", "G5qPNJkmgu4eKUTQuwgNicCxPBmKwk6uwMkpvobXrhCp", "Migrated in same slot 483501476"],
    ["Social Fee PDA", "FL8qnATMjjXbjDeYxUE3DdSDsXhmwMwKgkCnJGrJvDNN", "Owned by pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ"],
    ["Bonding Curve Address", "HgrfaPJm1Mjp1q4BbhGmC3hNMZXkDp39kDGvq8YaHMya", "Pump.fun"],
    ["Canonical PumpSwap Pool", "5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts", "Verified via MigrateV2 + CreatePool"],
    ["Additional Pools Discovered", "4 Meteora pools + 3 minor Pump.fun SixM-quoted pairs", "DexScreener Token Endpoint (combined liq < USD 165)"],
    ["LP Lock / Burn Status", "100% Locked / Burned (PumpSwap AMM)", "RugCheck Report (score: 1, risks: [])"],
    ["Website", "https://benicoinrbh.lol/", "DexScreener Profile (JS-rendered SPA)"],
    ["X / Twitter", "https://x.com/PlaySixM", "DexScreener Profile"],
    ["Protocol Boost", "Official PumpSwap InitBoost Active (17.585 SOL -> 28 buy-and-burns)", "Anchor discriminators 8ce9215e845ac28f & 694406af000723a2"],
]
style_table(ws02, 3, ["فیلد مشخصات", "مقدار تأییدشده", "منبع و شواهد"], id_rows, [32, 60, 52], "A4")

# 03_Launch_Timeline
ws03 = new_sheet("03_Launch_Timeline", "تحلیل زمانی دوتایی — جدول A (از ایجاد توکن) و جدول B (از ایجاد استخر PumpSwap)")
tl_headers = ["خط زمانی", "پنجره زمانی", "ثانیه", "وضعیت", "کل امضاهای سرشماری", "امضاهای موفق", "امضاهای ناموفق", "سواپ‌های رمزگشایی‌شده", "حجم نمونه (USD)", "خرید نمونه (USD)", "فروش نمونه (USD)", "حجم کل Gecko OHLCV (USD)", "کیف‌پول یکتا (نمونه)"]
tl_rows = []
for tag, lst in [("Timeline A (Creation)", tl_a), ("Timeline B (PumpSwap)", tl_b)]:
    for r in lst:
        tl_rows.append([tag, r["window"], num(r["seconds"]), r["status"], num(r["census_total_sigs"]), num(r["census_ok_sigs"]), num(r["census_err_sigs"]), num(r["decoded_swaps"]), num(r["sample_volume_usd"]), num(r["sample_buy_usd"]), num(r["sample_sell_usd"]), num(r.get("gecko_ohlcv_volume_usd")), num(r["unique_wallets_sample"])])
style_table(ws03, 3, tl_headers, tl_rows, [22, 14, 10, 14, 18, 16, 16, 18, 16, 16, 16, 20, 16], "A4")

# 04_Bonding_Curve
ws04 = new_sheet("04_Bonding_Curve", "تحقیقات فاز پیش از مهاجرت — منحنی باندینگ Pump.fun")
bc_events = [e for e in tx_all if e["market_phase"] == "BONDING_CURVE"]
bc_rows = [[num(e["record_id"]), e["utc_timestamp"], e["tehran_timestamp"], num(e["slot"]), e["event_type"], e["actor_category"], e["tx_status"], num(e["token_qty"]), num(e["sol_qty"]), num(e["usd_value"]), num(e["token_price_usd"]), e["actual_trader"], e["signature"], e["solscan_url"]] for e in bc_events]
style_table(ws04, 3, ["ردیف", "زمان UTC", "زمان تهران", "اسلات", "نوع رویداد", "دسته بازیگر", "وضعیت", "تعداد توکن", "مقدار SOL", "ارزش USD", "قیمت واحد USD", "معامله‌گر واقعی", "امضای تراکنش", "لینک Solscan"], bc_rows, [8,20,24,12,14,22,10,18,14,14,14,44,48,38], "A4", link_cols={14}, buy_sell_col=5)

# 05_Pool_Migration
ws05 = new_sheet("05_Pool_Migration", "تحلیل دقیق مهاجرت و ایجاد استخر PumpSwap")
mig_rows = [
    ["تراکنش مهاجرت (Migration Tx)", "5AUSdEKtwpZAoxhJ1SNfbY9Gc34wnthnbtSQcyYMZw5yQSGZQXDpFbraVkp7CXGgxmpXFdqTdE46nUs2DaWsgx8Q", "https://solscan.io/tx/5AUSdEKtwpZAoxhJ1SNfbY9Gc34wnthnbtSQcyYMZw5yQSGZQXDpFbraVkp7CXGgxmpXFdqTdE46nUs2DaWsgx8Q"],
    ["اسلات و زمان مهاجرت", "Slot 483505409 | 2026-12-19T18:41:06Z | 2026-12-19T22:11:06+03:30", "856 ثانیه (14 دقیقه و 16 ثانیه) پس از ایجاد"],
    ["خروج SOL از باندینگ کرو", -87.099893461, "از حساب HgrfaPJm1Mjp1q4BbhGmC3hNMZXkDp39kDGvq8YaHMya"],
    ["ورود SOL به خزانه WSOL استخر PumpSwap", 69.501142452, "به حساب Av5NDBBnWVbe8MXnySC8EjAoS1HumSrF3xRP4qFkmD4v"],
    ["ورود SOL به خزانه بوست رسمی پروتکل (InitBoost)", 17.585259958, "به حساب J8wnTWwbUnP2CAmPo7x1oe9jubA6KgyGBRGzEQ7jn9Ti"],
    ["ورود توکن SixM به استخر PumpSwap", 201923718.164176, "20.19% از عرضه اولیه (به 5jUWCq5Z..)"],
    ["قیمت اولیه در لحظه مهاجرت (SOL / SixM)", 0.000000344195, "69.501142 / 201,923,718.164"],
    ["نقدینگی اولیه استخر (USD)", summary["liquidity_initial_usd"], "2 * 69.501142 SOL * نرخ تاریخی SOL/USD"],
    ["ارزش بازار اولیه در لحظه مهاجرت (USD)", 20496.83, "تقریباً USD 20.5K در نقطه شروع PumpSwap"],
    ["تعداد تراکنش موفق در اسلات اول استخر (483505409)", 23, "شامل مهاجرت + 22 معامله اسنایپر/ربات در همان اسلات"],
]
style_table(ws05, 3, ["پارامتر مهاجرت", "مقدار تأییدشده", "توضیحات / لینک"], mig_rows, [38, 60, 56], "A4", link_cols={3})

# 06_All_Transactions, 07_Trades_Over_100, 08_Large_Trades
tx_hdrs = ["ردیف", "زمان UTC", "زمان تهران", "اسلات", "پلتفرم", "فاز بازار", "نوع رویداد", "دسته بازیگر", "وضعیت", "حجم اجرایی", "تعداد توکن", "مقدار SOL", "ارزش USD", "قیمت واحد USD", "نرخ SOL/USD", "معامله‌گر واقعی", "پرداخت‌کننده کارمزد", "مسیریابی", "امضای تراکنش", "لینک Solscan"]
def map_tx(lst):
    return [[num(e["record_id"]), e["utc_timestamp"], e["tehran_timestamp"], num(e["slot"]), e["platform"], e["market_phase"], e["event_type"], e["actor_category"], e["tx_status"], e["executed_volume"] == "True", num(e["token_qty"]), num(e["sol_qty"]), num(e["usd_value"]), num(e["token_price_usd"]), num(e["sol_usd_rate"]), e["actual_trader"], e["fee_payer"], e["router_name"] or "DIRECT", e["signature"], e["solscan_url"]] for e in lst]

ws06 = new_sheet("06_All_Transactions", "پایگاه داده کامل رویدادها و تراکنش‌های رمزگشایی‌شده (تا لحظه برش)")
style_table(ws06, 3, tx_hdrs, map_tx(tx_all), [8,20,24,12,12,14,14,22,10,10,16,12,12,14,12,44,44,14,48,38], "A4", link_cols={20}, buy_sell_col=7)

ws07 = new_sheet("07_Trades_Over_100", "معاملات اجرایی بالای 100 دلار (Trades > USD 100)")
style_table(ws07, 3, tx_hdrs, map_tx(tx_100), [8,20,24,12,12,14,14,22,10,10,16,12,12,14,12,44,44,14,48,38], "A4", link_cols={20}, buy_sell_col=7)

ws08 = new_sheet("08_Large_Trades", "معاملات بزرگ اجرایی بالای 500 دلار (Large Trades > USD 500)")
style_table(ws08, 3, tx_hdrs, map_tx(tx_500), [8,20,24,12,12,14,14,22,10,10,16,12,12,14,12,44,44,14,48,38], "A4", link_cols={20}, buy_sell_col=7)

# 09_Minute_Analysis
ws09 = new_sheet("09_Minute_Analysis", "جدول پیوسته 1 دقیقه‌ای از ایجاد توکن تا زمان برش (210 دقیقه)")
m_hdrs = ["دقیقه UTC", "دقیقه تهران", "Unix", "فاز", "Open USD", "High USD", "Low USD", "Close USD", "حجم کل (USD)", "خرید نمونه (USD)", "فروش نمونه (USD)", "خالص جریان نمونه", "تعداد خرید نمونه", "تعداد فروش نمونه", "سرشماری موفق", "سرشماری ناموفق", "کیف‌پول یکتا", "کیف‌پول جدید", "کیف‌پول بازگشتی", "ارزش بازار (USD)", "نوسان", "افت از سقف", "فعالیت سازنده", "خودکار/بوست", "منبع داده"]
m_rows = [[m["minute_utc"], m["minute_tehran"], num(m["unix"]), m["phase"], num(m["open_usd"]), num(m["high_usd"]), num(m["low_usd"]), num(m["close_usd"]), num(m["volume_usd"]), num(m["sample_buy_volume_usd"]), num(m["sample_sell_volume_usd"]), num(m["sample_net_flow_usd"]), num(m["sample_buy_count"]), num(m["sample_sell_count"]), num(m["census_ok_sigs"]), num(m["census_err_sigs"]), num(m["unique_wallets_sample"]), num(m["new_wallets_sample"]), num(m["returning_wallets_sample"]), num(m["market_cap_usd"]), num(m["volatility"]), num(m["drawdown_from_peak"]), num(m["creator_activity"]), num(m["automated_or_boost_count"]), m["observed_or_estimated"]] for m in minutes]
style_table(ws09, 3, m_hdrs, m_rows, [20,24,12,14,12,12,12,12,14,14,14,14,12,12,14,14,12,12,12,16,10,12,12,12,24], "A4")

c_mcap = LineChart()
c_mcap.title = "روند ارزش بازار SixM (USD) — 1 دقیقه‌ای"
c_mcap.y_axis.title = "USD"; c_mcap.x_axis.title = "دقیقه"
c_mcap.add_data(Reference(ws09, min_col=20, min_row=3, max_row=3+len(m_rows)), titles_from_data=True)
c_mcap.width = 16; c_mcap.height = 9
ws01.add_chart(c_mcap, "F3")

c_vol = BarChart()
c_vol.title = "حجم معاملات دقیقه‌ای SixM (USD)"
c_vol.y_axis.title = "USD"
c_vol.add_data(Reference(ws09, min_col=9, min_row=3, max_row=3+len(m_rows)), titles_from_data=True)
c_vol.width = 16; c_vol.height = 9
ws01.add_chart(c_vol, "F20")

# 10_Wallet_Summary
ws10 = new_sheet("10_Wallet_Summary", "پایگاه داده جامع کیف‌پول‌ها و رفتار معاملاتی (372 کیف‌پول یکتا در نمونه)")
w_hdrs = ["آدرس کیف‌پول", "اولین مشاهده UTC", "آخرین مشاهده UTC", "تعداد خرید", "تعداد فروش", "توکن خریداری‌شده", "توکن فروخته‌شده", "ارزش خرید USD", "ارزش فروش USD", "میانگین قیمت خرید", "میانگین قیمت فروش", "مانده نمونه", "سود/زیان محقق‌شده USD", "سود/زیان تحقق‌نیافته USD", "مدت نگهداری (ثانیه)", "سهم حجم نمونه", "رابطه با سازنده", "طبقه‌بندی", "سطح اطمینان", "شواهد امضا"]
w_rows = [[w["wallet"], w["first_seen_utc"], w["last_seen_utc"], num(w["buy_count"]), num(w["sell_count"]), num(w["tokens_bought"]), num(w["tokens_sold"]), num(w["buy_value_usd"]), num(w["sell_value_usd"]), num(w["avg_buy_price_usd"]), num(w["avg_sell_price_usd"]), num(w["balance_at_cutoff"]), num(w["realized_pnl_usd"]), num(w["unrealized_pnl_usd"]), num(w["holding_duration_s"]), num(w["volume_share"]), w["creator_relationship"], w["classification"], w["classification_confidence"], w["evidence_signatures"]] for w in wallets]
style_table(ws10, 3, w_hdrs, w_rows, [44,20,20,10,10,16,16,14,14,14,14,16,16,16,14,12,16,24,14,48], "A4")

# 11_Creator_Activity
ws11 = new_sheet("11_Creator_Activity", "تحقیقات فارنزیک فعالیت‌های سازنده (FiRXNv..) و خزانه کارمزد اجتماعی (FL8qnA..)")
cr_rows = [
    ["2026-12-19T18:06:24Z", "تأمین مالی اولیه سازنده", "10 واریز متوالی 0.093576 SOL از 7T1hung2..", 0.93576, 0, "VERIFIED", "3s9FjAJPRn8xmxV984Zitmy1NiRcpE6qwSdqfUvTyyVMnBmAPcsJGsftjRSWgQHefSA5TEhh5fiduK6pygk4p4eD", "https://solscan.io/tx/3s9FjAJPRn8xmxV984Zitmy1NiRcpE6qwSdqfUvTyyVMnBmAPcsJGsftjRSWgQHefSA5TEhh5fiduK6pygk4p4eD"],
    ["2026-12-19T18:26:50Z", "ایجاد توکن SixM + خرید اولیه (CreateV2 + BuyV2)", "خرید 10,000,000 SixM (1% عرضه) در اسلات 483501476", -0.289857, 10000000, "VERIFIED", "2p7uyEd4USsR3Ld1ceucgsvo2dC1PFFwFxu3p8xVG7FubYVDvmVwNgoYzJ19XdmAo63svKJ5Zti1j7KEzjPpKPsc", "https://solscan.io/tx/2p7uyEd4USsR3Ld1ceucgsvo2dC1PFFwFxu3p8xVG7FubYVDvmVwNgoYzJ19XdmAo63svKJ5Zti1j7KEzjPpKPsc"],
    ["2026-12-19T18:26:50Z", "تنظیم اشتراک کارمزد (CreateFeeSharingConfig)", "انتقال کارمزد سازنده به PDA G5qPNJ.. و FL8qnA..", -0.008971, 0, "VERIFIED", "3sMoY4YvH25BhQoqBnWCcucKPrNxftarrd2rjKsQtsBW8ecrRAMabaSzwmuvzj7a7jMENLhze3k1AcVLejUFETjH", "https://solscan.io/tx/3sMoY4YvH25BhQoqBnWCcucKPrNxftarrd2rjKsQtsBW8ecrRAMabaSzwmuvzj7a7jMENLhze3k1AcVLejUFETjH"],
    ["2026-12-19T18:33:05Z", "انتقال به حساب اسکرو/قفل (8torN9gK..)", "انتقال 9,999,999.999999 SixM (بدون فروش تا زمان برش)", -0.355115, -9999999.999999, "VERIFIED", "5n9KwX1dJ13t3e3vzHv8ebPe17vuwRVHZSrK1xB4LzgYenPAAjGTH6mZm6kQW87b71sJZaM8hxAxAGmwF4VTUkuW", "https://solscan.io/tx/5n9KwX1dJ13t3e3vzHv8ebPe17vuwRVHZSrK1xB4LzgYenPAAjGTH6mZm6kQW87b71sJZaM8hxAxAGmwF4VTUkuW"],
    ["2026-12-19T18:38:18Z", "جارو کردن کارمزد سازنده SixM #1", "SweepCreatorFee از باندینگ کرو به FL8qnA..", 1.021679, 0, "VERIFIED", "dhCuqRw4aQTGk5qD46Z9XtadUi27PjAt2U8idU1KfTztKoEoSogkcN6nDwKZhFsXCzm9S6FW4MwCcdsUykmu8DU", "https://solscan.io/tx/dhCuqRw4aQTGk5qD46Z9XtadUi27PjAt2U8idU1KfTztKoEoSogkcN6nDwKZhFsXCzm9S6FW4MwCcdsUykmu8DU"],
    ["2026-12-19T18:39:56Z", "جارو کردن کارمزد سازنده SixM #2", "SweepCreatorFee به FL8qnA..", 0.028858, 0, "VERIFIED", "5oBm8bkBqCg5drNAP2wCqbKzJZ4yksyvm4mZVZydwR8npyDuPizgz2xoC8eh993X4VddX9F54zJBrLxw1mZhDXeK", "https://solscan.io/tx/5oBm8bkBqCg5drNAP2wCqbKzJZ4yksyvm4mZVZydwR8npyDuPizgz2xoC8eh993X4VddX9F54zJBrLxw1mZhDXeK"],
    ["2026-12-19T19:00:25Z", "جارو کردن کارمزد سازنده SixM #3 (عمده)", "SweepCreatorFee از PumpSwap به FL8qnA..", 81.409169, 0, "VERIFIED", "3MS718b1ftFmCs791DTgmqVSvpgv7bNtcUs4Qh735dcbTvatoYwQBDhKTiCbXEguth2Evm7bLjtc32q1mGgbfbzZ", "https://solscan.io/tx/3MS718b1ftFmCs791DTgmqVSvpgv7bNtcUs4Qh735dcbTvatoYwQBDhKTiCbXEguth2Evm7bLjtc32q1mGgbfbzZ"],
    ["2026-12-19T19:03:40Z", "جارو کردن کارمزد سازنده SixM #4", "SweepCreatorFee به FL8qnA..", 2.700332, 0, "VERIFIED", "2fs2suLRHuDctjW8iauaRiASKaQFVBymbPu7yxWTTZoBhRh3tyKua1XxW99tarv1RYDKshFdEXNPxz4vAYazM1RE", "https://solscan.io/tx/2fs2suLRHuDctjW8iauaRiASKaQFVBymbPu7yxWTTZoBhRh3tyKua1XxW99tarv1RYDKshFdEXNPxz4vAYazM1RE"],
    ["2026-12-19T19:16:02Z", "جارو کردن کارمزد سازنده SixM #5", "SweepCreatorFee به FL8qnA..", 11.797389, 0, "VERIFIED", "3fa8NXbhzHFHmEDLNi3qScB5YPEixiVV3QbJNrStqVGdeiYrqWS9aKPYo6BscdYXjpSmF8KZHVzSueP3QAy3XQ24", "https://solscan.io/tx/3fa8NXbhzHFHmEDLNi3qScB5YPEixiVV3QbJNrStqVGdeiYrqWS9aKPYo6BscdYXjpSmF8KZHVzSueP3QAy3XQ24"],
    ["2026-12-19T19:29:58Z", "جارو کردن کارمزد سازنده SixM #6", "SweepCreatorFee به FL8qnA..", 6.059752, 0, "VERIFIED", "qgu2ZKiR7arbgbuGdXdaMTaBiia5wem8QQaXJewVGdbAcWDkwJRoTxBMEmqg4otD6BvvCCZYEPj2sxxdFYAciiQ", "https://solscan.io/tx/qgu2ZKiR7arbgbuGdXdaMTaBiia5wem8QQaXJewVGdbAcWDkwJRoTxBMEmqg4otD6BvvCCZYEPj2sxxdFYAciiQ"],
    ["2026-12-19T19:31:57Z", "جارو کردن کارمزد سازنده SixM #7", "SweepCreatorFee به FL8qnA..", 0.824262, 0, "VERIFIED", "5kKG1UUuqQcCRkzyRssCWi5cPUqpe3hFS4MG9Yxt6duBst8RjgiZeAahiR4JyZ4jKgKpqiokQNBJ716sSUTYBLdv", "https://solscan.io/tx/5kKG1UUuqQcCRkzyRssCWi5cPUqpe3hFS4MG9Yxt6duBst8RjgiZeAahiR4JyZ4jKgKpqiokQNBJ716sSUTYBLdv"],
]
style_table(ws11, 3, ["زمان UTC", "شرح رویداد", "جزئیات آنچین", "تغییر SOL", "تغییر SixM", "سطح اطمینان", "امضای تراکنش", "لینک Solscan"], cr_rows, [22,34,44,14,18,14,48,38], "A4", link_cols={8})

# 12_Related_Wallets
ws12 = new_sheet("12_Related_Wallets", "کیف‌پول‌های مرتبط با سازنده و طبقه‌بندی سطح اطمینان")
rel_rows = [
    ["FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz", "VERIFIED", "Verified Token Creator", "امضاکننده و پرداخت‌کننده کارمزد CreateV2 در اسلات 483501476"],
    ["8torN9gKpYwwwmm9SShYCRUfyChhnWJLJVKTfesJ3eXj", "VERIFIED", "Creator Token Escrow/Lock Account", "دریافت مستقیم 9,999,999.999999 SixM از سازنده (بدون فروش تا برش)"],
    ["G5qPNJkmgu4eKUTQuwgNicCxPBmKwk6uwMkpvobXrhCp", "VERIFIED", "Fee Sharing Config PDA", "ایجادشده توسط سازنده در اسلات 483501476"],
    ["FL8qnATMjjXbjDeYxUE3DdSDsXhmwMwKgkCnJGrJvDNN", "VERIFIED", "Social Fee PDA (Shared)", "دریافت 103.841441 SOL کارمزد SixM + 8.915611 SOL از توکن‌های دیگر"],
    ["De5f1AYp4Kj6JGvHf81RFXUCzwxrgYZbjmJTbhr5rEA5", "STRONGLY SUPPORTED", "Social Fee Claimer Wallet", "برداشت‌کننده کل 112.756261 SOL از FL8qnA.. در 5 تراکنش ClaimSocialFeePdaV2"],
    ["7T1hung2BAd5S4y6QPB3rTzEHU48ZBNqJfYkcWGtJWTz", "STRONGLY SUPPORTED", "Creator Initial Funder", "ارسال 10 واریز 0.093576 SOL به سازنده 20 دقیقه قبل از لانچ"],
    ["AmhNVheFCYMy7yREeXcQT7znvqhwgz6BqtWWjXvt42az", "POSSIBLE", "SOL Withdrawal Recipient", "دریافت 0.404088 SOL از سازنده در bt=1797707059 (مالک نهایی نامشخص)"],
    ["J8wnTWwbUnP2CAmPo7x1oe9jubA6KgyGBRGzEQ7jn9Ti", "UNVERIFIED (PROTOCOL)", "Pump.fun Official Boost Vault PDA", "تحت کنترل پروتکل PumpSwap، نه کیف‌پول شخصی سازنده"],
]
style_table(ws12, 3, ["آدرس کیف‌پول / حساب", "سطح رابطه", "نقش شناسایی‌شده", "شواهد آنچین"], rel_rows, [46, 22, 32, 62], "A4")

# 13_Early_Buyers
ws13 = new_sheet("13_Early_Buyers", "خریداران اولیه (نخستین 100 خرید رمزگشایی‌شده پس از ایجاد)")
eb_ev = [e for e in tx_all if e["executed_volume"] == "True" and e["event_type"] == "BUY"][:100]
style_table(ws13, 3, tx_hdrs, map_tx(eb_ev), [8,20,24,12,12,14,14,22,10,10,16,12,12,14,12,44,44,14,48,38], "A4", link_cols={20}, buy_sell_col=7)

# 14_Bot_Analysis
ws14 = new_sheet("14_Bot_Analysis", "تحلیل معاملات خودکار، ربات‌ها و رقابت MEV")
bot_rows = [
    ["کل امضاهای استخر PumpSwap تا زمان برش", bot["pumpswap_census_total_le_cutoff"], "VERIFIED", "صفحه‌بندی 100% کامل (392 صفحه)"],
    ["تراکنش‌های ناموفق استخر PumpSwap", bot["pumpswap_census_failed"], "VERIFIED", f"{bot['pumpswap_failure_rate_pct']}% نرخ خطا — نشانه قوی رقابت شدید MEV/آربیتراژ"],
    ["کل امضاهای باندینگ کرو تا زمان برش", bot["bonding_curve_census_total_le_cutoff"], "VERIFIED", "صفحه‌بندی 100% کامل"],
    ["تراکنش‌های ناموفق باندینگ کرو", bot["bonding_curve_census_failed"], "VERIFIED", f"{bot['bonding_curve_failure_rate_pct']}% نرخ خطا در 14 دقیقه اولیه"],
    ["سهم تراکنش‌های هم‌اسلات در PumpSwap (%)", bot["pumpswap_same_slot_share_pct"], "VERIFIED", f"{bot['pumpswap_txs_in_multi_tx_slots']:,} از {bot['pumpswap_census_total_le_cutoff']:,} تراکنش در اسلات‌های چندتراکنشی"],
    ["بیشترین تعداد تراکنش در یک اسلات واحد", bot["pumpswap_max_txs_in_single_slot"], "VERIFIED", "فشار بسیار بالای ربات‌ها در اسلات‌های پرتلاطم"],
    ["سواپ‌های بازخرید پروتکل (BoostBuyAndBurn)", bot["decoded_protocol_buybacks"], "VERIFIED", "28 موفق + 5 ناموفق — کاملاً جدا از معاملات ارگانیک"],
    ["سواپ‌های مسیریابی‌شده در نمونه (Routed)", bot["decoded_routed_swaps"], "VERIFIED", "تراکنش‌های عبوری از روترها (Jupiter/OKX/Photon و غیره)"],
    ["سواپ‌های با امضاکننده مشترک در نمونه", bot["decoded_shared_signer_swaps"], "VERIFIED", "تفکیک‌شده از مالک واقعی توکن (عدم تجمیع کاربران مستقل)"],
]
style_table(ws14, 3, ["شاخص رباتیک و اتوماسیون", "مقدار", "سطح اطمینان", "تفسیر و روش‌شناسی"], bot_rows, [40, 18, 16, 62], "A4")

# 15_Liquidity_History
ws15 = new_sheet("15_Liquidity_History", "تاریخچه و تغییرات نقدینگی استخر SixM")
liq_rows = [
    ["2026-12-19T18:26:50Z", "ایجاد باندینگ کرو", 0.28308, 990000000, 16.9, "VERIFIED", "خرید اولیه سازنده (10M توکن)"],
    ["2026-12-19T18:41:06Z", "مهاجرت به PumpSwap (MigrateV2)", 69.501142, 201923718.16, summary["liquidity_initial_usd"], "VERIFIED", "87.10 SOL از باندینگ کرو خارج شد (69.50 به استخر + 17.585 به InitBoost)"],
    ["2026-12-19T21:56:00Z", "اسنپ‌شات زمان برش (DexScreener)", 250.3418, 80131409, 31204.8, "API_REPORTED", "رشد +277% نقدینگی دلاری و +260% ذخیره SOL نسبت به لحظه مهاجرت"],
    ["استخرهای فرعی Meteora (4 استخر)", "مجموع نقدینگی استخرهای فرعی", None, None, 164.93, "API_REPORTED", "کمتر از 0.6% کل نقدینگی — استخر PumpSwap کاملاً غالب است"],
]
style_table(ws15, 3, ["زمان / مقطع", "رویداد نقدینگی", "ذخیره SOL", "ذخیره SixM", "نقدینگی کل (USD)", "سطح اطمینان", "توضیحات"], liq_rows, [24, 30, 16, 20, 18, 16, 54], "A4")

# 16_Price_Analysis
ws16 = new_sheet("16_Price_Analysis", "تحلیل قیمت، ارزش بازار و افت از سقف (PumpSwap 1m OHLCV)")
ps_m = [m for m in minutes if m["phase"] == "PUMPSWAP"]
p_rows = [[m["minute_utc"], m["minute_tehran"], num(m["open_usd"]), num(m["high_usd"]), num(m["low_usd"]), num(m["close_usd"]), num(m["market_cap_usd"]), num(m["volatility"]), num(m["drawdown_from_peak"])] for m in ps_m]
style_table(ws16, 3, ["دقیقه UTC", "دقیقه تهران", "Open USD", "High USD", "Low USD", "Close USD", "ارزش بازار USD", "نوسان", "افت از سقف"], p_rows, [20,24,14,14,14,14,16,12,14], "A4")

c_dd = LineChart()
c_dd.title = "نمودار افت قیمت از سقف (Drawdown)"
c_dd.add_data(Reference(ws16, min_col=9, min_row=3, max_row=3+len(p_rows)), titles_from_data=True)
c_dd.width = 16; c_dd.height = 8
ws16.add_chart(c_dd, "K3")

# 17_Holder_Distribution
ws17 = new_sheet("17_Holder_Distribution", "توزیع 20 دارنده برتر توکن SixM (منبع: RugCheck On-Chain Snapshot)")
h_rows = []
for i, h in enumerate(rugcheck.get("topHolders", [])[:20], 1):
    note = "Canonical PumpSwap Pool" if h["owner"] == "5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts" else ("Creator Escrow (8torN9..)" if h["owner"] == "8torN9gKpYwwwmm9SShYCRUfyChhnWJLJVKTfesJ3eXj" else "Third-Party Holder")
    h_rows.append([i, h["owner"], h["address"], float(h["uiAmountString"]), round(float(h["pct"]), 4), "Yes" if h.get("insider") else "No", note])
style_table(ws17, 3, ["رتبه", "مالک کیف‌پول (Owner)", "حساب توکن (ATA)", "موجودی SixM", "سهم از عرضه (%)", "پرچم Insider", "توضیحات"], h_rows, [8,44,44,20,16,14,32], "A4")

c_h = BarChart()
c_h.title = "توزیع 10 دارنده برتر SixM (%)"
c_h.add_data(Reference(ws17, min_col=5, min_row=3, max_row=13), titles_from_data=True)
c_h.width = 15; c_h.height = 9
ws17.add_chart(c_h, "I3")

# 18_Fee_Analysis
ws18 = new_sheet("18_Fee_Analysis", "تحلیل کارمزدهای شبکه، کارمزد سازنده و خزانه کارمزد اجتماعی")
fee_rows = [
    ["کارمزد سازنده SixM (جارو و برداشت‌شده)", 103.841441, 6202.70, 7, "VERIFIED", "مختص SixM (8.9156 SOL متعلق به توکن‌های دیگر جدا شده است)"],
    ["کارمزد سازنده SixM (برداشت‌نشده در خزانه HxAWP6..)", 57.099482, 3448.81, 1, "VERIFIED", "موجودی WSOL در اسلات 483565421 (پس از آخرین جارو در 19:31:57Z)"],
    ["مجموع کارمزد سازنده مشاهده‌شده (برداشت‌شده + خزانه)", "=SUM(B4:B5)", "=SUM(C4:C5)", 8, "VERIFIED", "بیش از 160.94 SOL (~USD 9,651) درآمد کارمزد رسمی پروتکل"],
    ["کارمزد سایر توکن‌ها روی همان Social Fee PDA", 8.915611, None, 2, "VERIFIED", "به عمد از درآمد SixM حذف شد تا آلودگی آماری رخ ندهد"],
    ["هزینه شبکه و کارمزد اولویت سازنده (Create+Config+Escrow)", 0.370864, 22.15, 3, "VERIFIED", "شامل اجاره حساب‌ها، انعام Jito (0.006 SOL) و هزینه اسکرو"],
]
style_table(ws18, 3, ["دسته کارمزد", "مقدار (SOL)", "معادل تقریبی (USD)", "تعداد تراکنش", "سطح اطمینان", "توضیحات"], fee_rows, [44, 16, 18, 14, 14, 58], "A4")

# 19_Creator_Financials
ws19 = new_sheet("19_Creator_Financials", "صورت مالی تفکیک‌شده سازنده در 8 دسته الزامی")
cf_rows = [[c["category"], num(c["amount_sol"]), num(c["amount_usd"]), c["tx_count"], c["verification_level"], " | ".join(c["evidence_signatures"][:3]), c["notes"]] for c in cf["categories"]]
style_table(ws19, 3, ["دسته مالی (Category)", "مقدار (SOL)", "مقدار (USD)", "تعداد تراکنش", "سطح تأیید", "امضاهای مستند", "توضیحات فارنزیک"], cf_rows, [30,16,16,14,18,52,64], "A4")

# 20_Marketing
ws20 = new_sheet("20_Marketing", "تحقیقات بازاریابی، وب‌سایت، شبکه‌های اجتماعی و عوامل بیرونی")
mkt_rows = [
    ["وب‌سایت رسمی", "https://benicoinrbh.lol/", "API_REPORTED", "ثبت‌شده در پروفایل DexScreener؛ صفحه SPA مبتنی بر JS"],
    ["حساب X / Twitter", "https://x.com/PlaySixM", "API_REPORTED", "ثبت‌شده در پروفایل DexScreener؛ موضوع روایت PlaySixM"],
    ["بوست یا تبلیغ پولی DexScreener", "0 (مشاهده نشد)", "API_REPORTED", "فیلد boosts در پاسخ API DexScreener خالی بود"],
    ["پوشش تحلیلی وب", "DexTrading Narrative (playsixm-2026121819)", "SUPPORTED", "ذکر نام SixM به عنوان قرارداد اصلی در برابر کپی‌کت‌ها"],
    ["هزینه بازاریابی پرداختی", "UNKNOWN", "UNKNOWN", "هیچ مدرک آنچین یا عمومی از پرداخت مستقیم تبلیغاتی یافت نشد"],
    ["تمایز با Protocol Boost", "InitBoost یک مکانیک پروتکل PumpSwap است", "VERIFIED", "17.585 SOL بوست از باندینگ کرو تأمین شده و تبلیغ پولی DexScreener نیست"],
]
style_table(ws20, 3, ["کانال / عامل", "مقدار / نشانی", "سطح اطمینان", "توضیحات و شواهد"], mkt_rows, [28, 42, 16, 66], "A4")

# 21_Market_Integrity
ws21 = new_sheet("21_Market_Integrity", "ارزیابی سلامت بازار و تفکیک 6 دسته بازیگر (Review 02)")
mi_rows = [
    ["(a) Protocol-Controlled Buybacks", "28 موفق + 5 ناموفق (17.585 SOL / USD 1,048.47)", "0.10% از حجم کل PumpSwap", "VERIFIED", "سوزاندن 15.687M توکن در 5 دقیقه اول؛ حجم ارگانیک نیست"],
    ["(b) Creator-Attributed Transactions", "1 خرید اولیه (10M) + 1 انتقال اسکرو + 7 جاروی کارمزد", "0 فروش توکن توسط سازنده", "VERIFIED", "درآمد سازنده صرفاً از کارمزد رسمی معاملات (103.84+57.10 SOL)"],
    ["(c) Third-Party Trading", "306 رویداد در نمونه رمزگشایی‌شده", "توزیع گسترده دارندگان (بزرگترین غیر-استخر 2.84%)", "SUPPORTED", "نشان‌دهنده مشارکت واقعی معامله‌گران مستقل در کنار ربات‌ها"],
    ["(d) Unattributed Automated Activity", "316 رویداد در نمونه + 56.17% نرخ خطای کل استخر", "98.24% امضاها در اسلات‌های چندتراکنشی", "SUPPORTED", "رقابت بسیار شدید ربات‌های آربیتراژ/MEV — لزوماً واش‌تریدینگ نیست"],
    ["(e) Liquidity Operations", "1 مهاجرت رسمی (MigrateV2) + 4 استخر کوچک Meteora", "100% LP استخر اصلی قفل/سوخته", "VERIFIED", "نقدینگی از USD 8.28K به USD 31.20K رشد کرد"],
    ["(f) DEX Screener Paid Ads & Boosts", "0 بوست پولی مشاهده‌شده", "UNKNOWN هزینه خارجی", "API_REPORTED", "عدم مشاهده پرداخت بوست در متادیتای DexScreener"],
]
style_table(ws21, 3, ["دسته فعالیت (6-Category Separation)", "شواهد کمی", "سهم / نسبت", "سطح اطمینان", "تحلیل سلامت بازار"], mi_rows, [34, 40, 32, 16, 56], "A4")

# 22_Key_Events
ws22 = new_sheet("22_Key_Events", "رویدادهای کلیدی تاریخچه توکن SixM")
ev_rows = [
    ["2026-12-19T18:06:24Z", "تأمین مالی کیف‌پول سازنده (0.93576 SOL)", "3s9FjAJPRn8xmxV984Zitmy1NiRcpE6qwSdqfUvTyyVMnBmAPcsJGsftjRSWgQHefSA5TEhh5fiduK6pygk4p4eD", "https://solscan.io/tx/3s9FjAJPRn8xmxV984Zitmy1NiRcpE6qwSdqfUvTyyVMnBmAPcsJGsftjRSWgQHefSA5TEhh5fiduK6pygk4p4eD"],
    ["2026-12-19T18:26:50Z", "ایجاد توکن SixM + خرید اولیه 10M توسط سازنده", "2p7uyEd4USsR3Ld1ceucgsvo2dC1PFFwFxu3p8xVG7FubYVDvmVwNgoYzJ19XdmAo63svKJ5Zti1j7KEzjPpKPsc", "https://solscan.io/tx/2p7uyEd4USsR3Ld1ceucgsvo2dC1PFFwFxu3p8xVG7FubYVDvmVwNgoYzJ19XdmAo63svKJ5Zti1j7KEzjPpKPsc"],
    ["2026-12-19T18:26:50Z", "تنظیم Social Fee Sharing در همان اسلات", "3sMoY4YvH25BhQoqBnWCcucKPrNxftarrd2rjKsQtsBW8ecrRAMabaSzwmuvzj7a7jMENLhze3k1AcVLejUFETjH", "https://solscan.io/tx/3sMoY4YvH25BhQoqBnWCcucKPrNxftarrd2rjKsQtsBW8ecrRAMabaSzwmuvzj7a7jMENLhze3k1AcVLejUFETjH"],
    ["2026-12-19T18:33:05Z", "انتقال 10M توکن سازنده به حساب اسکرو 8torN9..", "5n9KwX1dJ13t3e3vzHv8ebPe17vuwRVHZSrK1xB4LzgYenPAAjGTH6mZm6kQW87b71sJZaM8hxAxAGmwF4VTUkuW", "https://solscan.io/tx/5n9KwX1dJ13t3e3vzHv8ebPe17vuwRVHZSrK1xB4LzgYenPAAjGTH6mZm6kQW87b71sJZaM8hxAxAGmwF4VTUkuW"],
    ["2026-12-19T18:41:06Z", "مهاجرت به PumpSwap + تأمین InitBoost (17.585 SOL)", "5AUSdEKtwpZAoxhJ1SNfbY9Gc34wnthnbtSQcyYMZw5yQSGZQXDpFbraVkp7CXGgxmpXFdqTdE46nUs2DaWsgx8Q", "https://solscan.io/tx/5AUSdEKtwpZAoxhJ1SNfbY9Gc34wnthnbtSQcyYMZw5yQSGZQXDpFbraVkp7CXGgxmpXFdqTdE46nUs2DaWsgx8Q"],
    ["2026-12-19T18:41:07Z", "آغاز 28 بازخرید و سوزاندن پروتکل (تا 18:46:27Z)", "J8wnTWwbUnP2CAmPo7x1oe9jubA6KgyGBRGzEQ7jn9Ti", "https://solscan.io/account/J8wnTWwbUnP2CAmPo7x1oe9jubA6KgyGBRGzEQ7jn9Ti"],
    ["2026-12-19T19:00:25Z", "بزرگ‌ترین برداشت کارمزد سازنده (81.409 SOL)", "3MS718b1ftFmCs791DTgmqVSvpgv7bNtcUs4Qh735dcbTvatoYwQBDhKTiCbXEguth2Evm7bLjtc32q1mGgbfbzZ", "https://solscan.io/tx/3MS718b1ftFmCs791DTgmqVSvpgv7bNtcUs4Qh735dcbTvatoYwQBDhKTiCbXEguth2Evm7bLjtc32q1mGgbfbzZ"],
    ["2026-12-19T21:56:00Z", "زمان برش مشترک تحقیق (Cutoff)", "Unix 1797717360", "https://dexscreener.com/solana/5juwcq5z7rzgxup6xt5cppvwyb1zxpjpoii5finl7kts"],
]
style_table(ws22, 3, ["زمان UTC", "شرح رویداد کلیدی", "امضا / شناسه", "لینک مرجع"], ev_rows, [22, 46, 52, 44], "A4", link_cols={4})

# 23_Data_Quality
ws23 = new_sheet("23_Data_Quality", "گزارش کیفیت داده، پوشش تاریخی و تطبیق منابع")
dq_rows = [
    ["طبقه‌بندی تکمیل تحقیق", dq["completion_classification"], "سرشماری امضاها 100% کامل؛ رمزگشایی جزئی به دلیل حجم 419,948 امضا در RPC عمومی"],
    ["زمان شروع تحقیق (UTC)", dq["research_start_utc"], "ثبت‌شده در status.json"],
    ["زمان برش مشترک (UTC / تهران)", f"{dq['research_cutoff_utc']} | {dq['research_cutoff_tehran']}", f"Unix {dq['research_cutoff_unix']}"],
    ["بازه تراکنش‌های بازیابی‌شده", f"{dq['earliest_recovered_tx_utc']} تا {dq['latest_recovered_tx_utc']}", "کل عمر توکن تا زمان برش"],
    ["سرشماری باندینگ کرو (<= برش)", dq["signature_census"]["bonding_curve_total_le_cutoff"], f"موفق: {dq['signature_census']['bonding_curve_ok']} | ناموفق: {dq['signature_census']['bonding_curve_failed']} | صفحه‌بندی کامل: True"],
    ["سرشماری استخر PumpSwap (<= برش)", dq["signature_census"]["pumpswap_pool_total_le_cutoff"], f"موفق: {dq['signature_census']['pumpswap_pool_ok']} | ناموفق: {dq['signature_census']['pumpswap_pool_failed']} | حذف پس از برش: {dq['signature_census']['pumpswap_pool_post_cutoff_excluded']}"],
    ["سرشماری سازنده، Social Fee PDA و Boost Vault", "37 + 18 + 34 = 89 امضا", "100% صفحه‌بندی کامل و 100% رمزگشایی کامل"],
    ["تراکنش‌های کامل رمزگشایی‌شده (<= برش)", dq["full_tx_decoding"]["unique_full_txs_decoded_le_cutoff"], f"رویدادها: {dq['full_tx_decoding']['total_decoded_events']} | سواپ اجرایی: {dq['full_tx_decoding']['executed_swap_events']} | تکراری حذف‌شده: {dq['full_tx_decoding']['dedup_removed']}"],
    ["تراکنش‌های خطادار RPC / Null / پس از برش", f"err={dq['full_tx_decoding']['fetch_errors']}, null={dq['full_tx_decoding']['null_or_missing_txs']}, post_cutoff={dq['full_tx_decoding']['post_cutoff_txs_excluded']}", "هیچ تراکنش پس از برش در آمارها وارد نشده است"],
    ["تطبیق حجم با GeckoTerminal (196 کندل 1m)", dq["reconciliation"]["geckoterminal_1m_ohlcv_vol_usd"], "پوشش 100% تمام 196 دقیقه PumpSwap"],
    ["تطبیق حجم با DexScreener (24h PumpSwap)", dq["reconciliation"]["dexscreener_pumpswap_vol_usd_h24"], f"خرید: {dq['reconciliation']['dexscreener_pumpswap_buys_h24']} | فروش: {dq['reconciliation']['dexscreener_pumpswap_sells_h24']}"],
]
style_table(ws23, 3, ["شاخص کیفیت داده", "مقدار", "جزئیات و تطبیق"], dq_rows, [38, 30, 68], "A4")

# 24_Sources
ws24 = new_sheet("24_Sources", "فهرست منابع و داده‌های خام استفاده‌شده")
src_rows = [
    ["Solana Mainnet RPC (PublicNode & Mainnet-Beta)", "On-Chain Signatures, AccountInfo, Full Transactions (v1)", "ONCHAIN_VERIFIED", "https://solana-rpc.publicnode.com"],
    ["Pump.fun Official IDL (pump_amm.json)", "Anchor 8-byte discriminators (init_boost, boost_buy_and_burn)", "ONCHAIN_VERIFIED", "shared/schemas/pump_amm_idl.json"],
    ["GeckoTerminal API v2", "196 complete 1-minute OHLCV candles & pool attributes", "API_REPORTED", "https://api.geckoterminal.com/api/v2/networks/solana/pools/5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts"],
    ["DexScreener Token API", "Canonical & secondary pools, cutoff snapshot, socials", "API_REPORTED", "https://dexscreener.com/solana/5juwcq5z7rzgxup6xt5cppvwyb1zxpjpoii5finl7kts"],
    ["RugCheck API v1", "Top 20 holders, LP lock 100%, risk score (1)", "API_REPORTED", "https://api.rugcheck.xyz/v1/tokens/HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump/report"],
    ["Coinbase Exchange API", "Historical 1-minute SOL/USD close rates", "API_REPORTED", "https://api.exchange.coinbase.com/products/SOL-USD/candles"],
]
style_table(ws24, 3, ["منبع", "داده استخراج‌شده", "سطح اعتبار", "نشانی / مسیر"], src_rows, [34, 44, 18, 62], "A4")

# 25_Conclusions
ws25 = new_sheet("25_Conclusions", "جمع‌بندی نهایی و طبقه‌بندی یافته‌های تحقیق SixM")
conc_rows = [
    ["C1", "VERIFIED", "سازنده واقعی FiRXNv.. است (نه PDA کارمزد G5qPNJ..)، و هیچ توکنی قبل از برش نفروخته است (10M توکن در اسکرو 8torN9.. نگهداری شده).", "2p7uyEd4.. | 5n9KwX1d.."],
    ["C2", "VERIFIED", "درآمد واقعی و تأییدشده کارمزد سازنده مختص SixM برابر 103.841441 SOL (USD 6,202.70) برداشت‌شده + 57.099482 SOL در خزانه HxAWP6.. است.", "3MS718b1.. (7 sweeps)"],
    ["C3", "VERIFIED", "پروتکل PumpSwap از طریق InitBoost مبلغ 17.585260 SOL از باندینگ کرو به خزانه J8wnTW.. واریز کرد و در 28 تراکنش BoostBuyAndBurn تعداد 15,686,676.45 SixM (99.999% کل توکن‌های سوخته) را سوزاند.", "5AUSdEKt.. (34 txs)"],
    ["C4", "VERIFIED", "تراکم شدید ربات‌ها و MEV: 98.24% از 388,726 امضای استخر PumpSwap در اسلات‌های چندتراکنشی و 56.17% ناموفق بوده‌اند.", "sigs_pumpswap_pool.json.gz"],
    ["C5", "SUPPORTED", "با وجود افت 80.5% از سقف USD 291K، توکن SixM نقدینگی خود را از USD 8.28K به USD 31.20K (+277%) افزایش داد و در زمان برش در ارزش بازار ~USD 200K با توزیع گسترده دارندگان فعال ماند.", "GeckoTerminal 196m OHLCV + RugCheck"],
    ["C6", "UNKNOWN", "هویت مالک نهایی کیف‌پول برداشت‌کننده کارمزد (De5f1A..) و هزینه‌های احتمالی بازاریابی خارج از زنجیره از داده‌های عمومی قابل اثبات نیست.", "محدودیت آنچین"],
]
style_table(ws25, 3, ["کد", "طبقه‌بندی", "نتیجه‌گیری مبتنی بر شواهد", "شواهد پشتیبان"], conc_rows, [8, 16, 84, 34], "A4")

# 26. Protocol_Boost_Analysis
ws26 = new_sheet("Protocol_Boost_Analysis", "تحلیل کامل مکانیک بوست رسمی پروتکل PumpSwap (InitBoost و BoostBuyAndBurn)")
b_summary = [
    ["آدرس خزانه بوست (Boost Vault)", boost["boost_vault_address"], "تأمین‌شده در تراکنش مهاجرت MigrateV2 از باندینگ کرو"],
    ["تراکنش InitBoost", boost["init_boost_signature"], f"Slot {boost['init_boost_slot']} | {boost['init_boost_utc']}"],
    ["تأمین مالی اولیه خزانه (SOL)", float(boost["initial_funding_sol"]), f"{boost['initial_funding_lamports']:,} lamports (100% مصرف شد)"],
    ["مانده فعلی خزانه بوست (SOL)", 0.0, "حساب بسته شده (getAccountInfo = null)"],
    ["تعداد تلاش‌های BoostBuyAndBurn", f"{boost['boost_buy_and_burn_attempts']} ({boost['boost_buy_and_burn_succeeded']} موفق، {boost['boost_buy_and_burn_failed']} ناموفق)", f"بازه فعال: {boost['first_buyback_utc']} تا {boost['last_buyback_utc']} ({boost['active_duration_seconds']} ثانیه)"],
    ["کل ارزش بازخرید پروتکل (SOL / USD)", f"{boost['total_protocol_buyback_sol']} SOL | USD {boost['total_protocol_buyback_usd']}", f"سهم از حجم کل GeckoTerminal: {boost['protocol_share_of_gecko_pumpswap_volume_pct']}%"],
    ["کل توکن سوزانده‌شده توسط پروتکل", float(boost["total_tokens_burned"]), f"{boost['total_tokens_burned_raw']:,} raw units ({boost['share_of_total_supply_burned_pct']}% عرضه اولیه | {boost['share_of_onchain_burned_supply_pct']}% کل توکن‌های سوخته)"],
    ["حجم معاملات PumpSwap بدون احتساب بازخرید پروتکل", float(boost["gecko_pumpswap_volume_excluding_protocol_usd"]), f"GeckoTerminal بدون بوست (DexScreener بدون بوست: USD {boost['dexscreener_pumpswap_volume_excluding_protocol_usd']})"],
]
style_table(ws26, 3, ["شاخص بوست پروتکل", "مقدار تأییدشده", "توضیحات و تفکیک"], b_summary, [36, 56, 62], "A4", add_filter=False)

b_hdrs = ["ردیف", "زمان UTC", "زمان تهران", "اسلات", "دستورالعمل", "وضعیت", "تغییر SOL خزانه", "SOL مصرف‌شده", "ارزش USD", "توکن سوخته (Raw)", "توکن سوخته (SixM)", "امضای تراکنش", "لینک Solscan"]
b_rows = [[i, r["utc_timestamp"], r["tehran_timestamp"], r["slot"], ",".join(r["instructions"]), r["tx_status"], num(r["boost_vault_sol_delta"]), num(r["sol_spent"]), num(r["usd_spent"]), r["tokens_burned_raw"], num(r["tokens_burned"]), r["signature"], r["solscan_url"]] for i, r in enumerate(boost["records"], 1)]
style_table(ws26, 14, b_hdrs, b_rows, [8,20,24,12,24,10,16,14,12,18,18,48,38], None, add_filter=True, link_cols={13})

tot_r = 14 + len(b_rows) + 1
ws26.cell(tot_r, 1, "جمع کل").font = F_BOLD
ws26.cell(tot_r, 8, f"=SUM(H15:H{tot_r-1})").font = F_BOLD
ws26.cell(tot_r, 9, f"=SUM(I15:I{tot_r-1})").font = F_BOLD
ws26.cell(tot_r, 10, f"=SUM(J15:J{tot_r-1})").font = F_BOLD
ws26.cell(tot_r, 11, f"=SUM(K15:K{tot_r-1})").font = F_BOLD
for c in range(1, 14):
    ws26.cell(tot_r, c).fill = FILL_TOTAL; ws26.cell(tot_r, c).border = BDR

wb.save(OUT_XLSX)
sz = os.path.getsize(OUT_XLSX)
print(f"SAVED {OUT_XLSX} | sheets={len(wb.sheetnames)} | size={sz/1024:.1f} KB")
print("Sheets:", wb.sheetnames)
