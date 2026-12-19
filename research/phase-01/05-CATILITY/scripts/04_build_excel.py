#!/usr/bin/env python3
"""Stage 4: Build 26-worksheet Persian RTL Forensic Excel Workbook for CATILITY."""
import csv, json, os
from decimal import Decimal
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, BarChart, PieChart, Reference

BASE = "/workspace/solana-intel/research/phase-01/05-CATILITY"
PROC = os.path.join(BASE, "processed")
RAW = os.path.join(BASE, "raw")
OUT_XLSX = os.path.join(BASE, "excel", "05_CATILITY_Forensic_Research.xlsx")
os.makedirs(os.path.dirname(OUT_XLSX), exist_ok=True)

bundle = json.load(open(os.path.join(PROC, "analysis_bundle.json")))
ext_apis = json.load(open(os.path.join(RAW, "external_apis.json")))
offchain = json.load(open(os.path.join(RAW, "offchain_metadata.json")))

def load_csv(name):
    p = os.path.join(PROC, name)
    if not os.path.exists(p): return []
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))

txs = load_csv("transactions.csv")
wallets = load_csv("wallets.csv")
minutes = load_csv("minute_analysis.csv")
tl_a = load_csv("timeline_a.csv")
tl_b = load_csv("timeline_b.csv")
boost_evts = load_csv("protocol_boost_events.csv")

CREATOR = bundle["creator"]
cr_fee_evts = [t for t in txs if t["event_type"] == "FEE_COLLECTION" and (t["fee_payer"] == CREATOR or t["sol_recipient"] == CREATOR)]
cr_fee_sol = sum((Decimal(t["sol_qty"]) for t in cr_fee_evts), Decimal("0"))
cr_fee_usd = sum((Decimal(t["usd_value"] or "0") for t in cr_fee_evts), Decimal("0"))

for cf in bundle["creator_financials"]:
    if cf["category"] == "1_creator_fee_revenue":
        cf["amount_sol"] = str(cr_fee_sol)
        cf["amount_usd"] = str(cr_fee_usd.quantize(Decimal("0.01")))
        cf["tx_count"] = len(cr_fee_evts)
        cf["notes"] = f"Verified on-chain CATILITY creator fee sweep ({len(cr_fee_evts)} events, sig 3Z7NUfXW1N8V2icn...)."
    elif cf["category"] == "6_realized_pnl":
        s_sol = Decimal(bundle["creator_financials"][1]["amount_sol"])
        b_sol = Decimal(bundle["creator_financials"][2]["amount_sol"])
        e_sol = Decimal(bundle["creator_financials"][3]["amount_sol"])
        s_usd = Decimal(bundle["creator_financials"][1]["amount_usd"])
        b_usd = Decimal(bundle["creator_financials"][2]["amount_usd"])
        e_usd = Decimal(bundle["creator_financials"][3]["amount_usd"])
        cf["amount_sol"] = str(s_sol - b_sol - e_sol + cr_fee_sol)
        cf["amount_usd"] = str((s_usd - b_usd - e_usd + cr_fee_usd).quantize(Decimal("0.01")))
with open(os.path.join(PROC, "analysis_bundle.json"), "w", encoding="utf-8") as f:
    json.dump(bundle, f, indent=2)

wb = openpyxl.Workbook()
wb.remove(wb.active)

FONT_MAIN = Font(name="Calibri", size=10, color="1A1A1A")
FONT_TITLE = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
FONT_HEADER = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_LINK = Font(name="Calibri", size=10, color="0563C1", underline="single")
FILL_NAVY = PatternFill("solid", fgColor="0B3D66")
FILL_BUY = PatternFill("solid", fgColor="E2F5E9")
FILL_SELL = PatternFill("solid", fgColor="FCE4E4")
FILL_PROTO = PatternFill("solid", fgColor="FFF4D6")
FILL_ZEBRA = PatternFill("solid", fgColor="F7F9FC")
THIN = Side(style="thin", color="CCCCCC")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
ALIGN_R = Alignment(horizontal="right", vertical="center", wrap_text=True)
ALIGN_C = Alignment(horizontal="center", vertical="center", wrap_text=True)
ALIGN_L = Alignment(horizontal="left", vertical="center", wrap_text=False)

def fnum(v):
    if v is None or v == "" or v == "None": return None
    try: return float(v)
    except: return v

def fint(v):
    if v is None or v == "" or v == "None": return None
    try: return int(float(v))
    except: return v

def make_sheet(name, title_fa):
    ws = wb.create_sheet(title=name[:31])
    ws.views.sheetView[0].rightToLeft = True
    ws.cell(1, 1, title_fa).font = FONT_TITLE
    ws.cell(1, 1).fill = FILL_NAVY
    ws.cell(1, 1).alignment = ALIGN_R
    ws.row_dimensions[1].height = 28
    return ws

def write_table(ws, headers, rows, start_row=3, freeze=True, auto_filter=True, col_widths=None, link_cols=None, type_col=None):
    link_cols = link_cols or set()
    for c, h in enumerate(headers, 1):
        cell = ws.cell(start_row, c, h)
        cell.font = FONT_HEADER
        cell.fill = FILL_NAVY
        cell.alignment = ALIGN_C
        cell.border = BORDER
    ws.row_dimensions[start_row].height = 24
    for r_idx, row in enumerate(rows, start_row + 1):
        ev_t = str(row[type_col - 1]) if type_col and len(row) >= type_col else ""
        row_fill = FILL_BUY if ev_t == "BUY" else (FILL_SELL if ev_t == "SELL" else (FILL_PROTO if "PROTOCOL" in ev_t else (FILL_ZEBRA if r_idx % 2 == 0 else None)))
        for c_idx, val in enumerate(row, 1):
            cell = ws.cell(r_idx, c_idx, val if val is not None else "UNKNOWN")
            cell.font = FONT_MAIN
            cell.border = BORDER
            if row_fill: cell.fill = row_fill
            if c_idx in link_cols and isinstance(val, str) and val.startswith("http"):
                cell.hyperlink = val
                cell.font = FONT_LINK
                cell.alignment = ALIGN_L
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                cell.alignment = ALIGN_C
                if isinstance(val, float):
                    cell.number_format = "#,##0.00000000" if abs(val) < 0.01 and val != 0 else "#,##0.00"
                else:
                    cell.number_format = "#,##0"
            else:
                cell.alignment = ALIGN_R
    last_row = start_row + len(rows)
    last_col = len(headers)
    if freeze:
        ws.freeze_panes = ws.cell(start_row + 1, 1)
    if auto_filter and rows:
        ws.auto_filter.ref = f"A{start_row}:{get_column_letter(last_col)}{last_row}"
    if col_widths:
        for c_idx, w in col_widths.items():
            ws.column_dimensions[get_column_letter(c_idx)].width = w
    else:
        for c_idx in range(1, last_col + 1):
            ws.column_dimensions[get_column_letter(c_idx)].width = min(38, max(14, len(str(headers[c_idx-1])) + 4))
    return last_row

m = bundle["metrics"]
cnt = bundle["counts"]
D = "$"

# 01_Dashboard
ws1 = make_sheet("01_Dashboard", "داشبورد اجرایی تحقیقات فارنزیک توکن CATILITY (SOL-Research-05)")
dash_rows = [
    ["نام توکن / نماد", "Catility (CATILITY)", "VERIFIED", "توکن SPL Token-2022 راه‌اندازی شده در Pump.fun"],
    ["آدرس Mint", bundle["mint"], "VERIFIED", "تأیید شده از Solana Mainnet RPC"],
    ["استخر اصلی PumpSwap", bundle["pool"], "VERIFIED", "استخر مهاجرت رسمی (LP 100% سوزانده شده)"],
    ["آدرس سازنده تأیید شده", bundle["creator"], "VERIFIED", "راه‌انداز سریالی: ۱۶ توکن در یک روز (تأمین مالی از DUcZCJLj...)"],
    ["زمان ایجاد توکن (UTC / تهران)", "2026-12-19T19:25:37Z | 2026-12-19 22:55:37+03:30", "VERIFIED", "تراکنش ایجاد: koRRKNVUFTbRBXbf..."],
    ["زمان مهاجرت به PumpSwap", "2026-12-19T19:30:05Z | 2026-12-19 23:00:05+03:30", "VERIFIED", "مدت فارغ‌التحصیلی: ۲۶۸ ثانیه (۴ دقیقه و ۲۸ ثانیه)"],
    ["زمان قطع مشترک تحقیق (Cutoff)", "2026-12-19T21:56:00Z | 2026-12-20 01:26:00+03:30", "VERIFIED", "Unix: 1797717360 (۰ تراکنش پس از قطع)"],
    ["کل تراکنش‌های بازیابی شده (قبل از قطع)", cnt["total_pre_cutoff_sigs"], "VERIFIED", f"{cnt['succeeded_token_txs']} موفق + {cnt['failed_tx_count']} ناموفق (پوشش ۱۰۰٪)"],
    ["کل رویدادهای ثبت‌شده در شیت تراکنش‌ها", f"=COUNTA('06_All_Transactions'!A4:A{len(txs)+3})", "VERIFIED", f"سواپ اجرا شده: {cnt['swap_event_count_all']} (شامل {cnt['protocol_buyback_count']} بازخرید پروتکل)"],
    ["حجم کل معاملات (USD)", f"=SUMIF('06_All_Transactions'!L4:L{len(txs)+3},TRUE,'06_All_Transactions'!R4:R{len(txs)+3})", "VERIFIED", "مجموع Pump.fun ($6,815.05) + PumpSwap ($30,406.90)"],
    ["حجم معاملات کاربران (بدون بازخرید پروتکل، USD)", float(m["user_volume_excl_protocol_usd"]), "VERIFIED", "۱,۴۸۰ سواپ کاربری و رباتی بدون ۲۹ بازخرید پروتکل"],
    ["ارزش بازخرید و سوزاندن پروتکل (USD)", float(m["protocol_buyback_usd"]), "VERIFIED", f"۱۷.۵۸۴۵۰۵۲۹۸ SOL در ۲۹ تراکنش | ۲۸,۴۹۶,۰۸۳.۸۷ توکن سوزانده شده ({m['protocol_share_of_total_vol_pct']}٪ حجم کل)"],
    ["تعداد کیف‌پول‌های منحصربه‌فرد", f"=COUNTA('10_Wallet_Summary'!A4:A{len(wallets)+3})", "VERIFIED", "تمرکز شدید: ۵ کیف‌پول برتر = ۸۷.۰۶٪ حجم کل!"],
    ["سقف ارزش بازار (Peak Market Cap USD)", float(m["peak_mcap_usd"]), "VERIFIED", "حداکثر افت قیمت (Max Drawdown): -۹۸.۶۸٪"],
    ["نقدینگی در زمان قطع (USD متقارن)", float(m["liquidity_cutoff_usd"]), "VERIFIED", f"اولیه: {D}{m['liquidity_initial_usd']} | اوج: {D}{m['liquidity_max_usd']} | قطع: {D}{m['liquidity_cutoff_usd']} (۰.۷۲۴ SOL)"],
    ["سود تحقق‌یافته سازنده (USD)", float(bundle["creator_financials"][5]["amount_usd"]), "VERIFIED", f"خرید ۲۲ SOL (۴۵.۰۷٪ عرضه) -> فروش ۶۷.۸۰ SOL (+۴۵.۸۷ SOL خالص شامل {float(cr_fee_sol):.4f} SOL کارمزد)"],
    ["وضعیت تکمیل و کیفیت داده", "VERIFIED_COMPLETE", "VERIFIED", "پوشش ۱۰۰٪ بلاک‌چین بدون خطا، تطبیق کامل با DexScreener و IDL رسمی"],
]
write_table(ws1, ["شاخص کلیدی (KPI)", "مقدار", "سطح اطمینان", "توضیحات و شواهد فارنزیک"], dash_rows, col_widths={1: 42, 2: 38, 3: 16, 4: 65})

# 02_Token_Identity
ws2 = make_sheet("02_Token_Identity", "هویت توکن، پیکربندی و قراردادهای هوشمند CATILITY")
off = offchain.get("result", {}).get("data", {})
rc = ext_apis.get("rugcheck", {}).get("data", {})
id_rows = [
    ["نام توکن (Name)", "Catility", "RPC + IPFS"],
    ["نماد (Symbol)", "CATILITY", "RPC + IPFS"],
    ["آدرس Mint", bundle["mint"], "Solana RPC"],
    ["برنامه توکن (Token Program)", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb (Token-2022)", "Solana RPC"],
    ["اعشار (Decimals)", 6, "Solana RPC"],
    ["عرضه اولیه کل (Original Supply)", 1000000000, "Creation TX"],
    ["عرضه فعلی در زمان قطع (Current Supply)", 971503916.131987, "Solana RPC getTokenSupply"],
    ["مقدار توکن سوزانده شده (Burned)", 28496083.868012, "29x boost_buy_and_burn"],
    ["تراکنش ایجاد (Creation Signature)", bundle["creation"]["signature"], "Solana RPC"],
    ["زمان ایجاد (UTC / تهران)", "2026-12-19T19:25:37Z | 2026-12-19 22:55:37+03:30", "Slot 483517737"],
    ["آدرس سازنده (Creator Wallet)", bundle["creator"], "Creation TX Fee Payer"],
    ["Mint Authority", "Revoked (null)", "Solana RPC"],
    ["Freeze Authority", "Revoked (null)", "Solana RPC"],
    ["Metadata Update Authority", "Revoked (null / Immutable)", "Token-2022 Extension"],
    ["Token Extensions", "metadataPointer, tokenMetadata (No transfer fees)", "Solana RPC"],
    ["پلتفرم راه‌اندازی", "Pump.fun (CreateV2 + BuyV3)", "Solana RPC"],
    ["استخر اصلی PumpSwap", bundle["pool"], "Verified Canonical Pool"],
    ["آدرس Bonding Curve", bundle["bonding_curve"], "Verified Pump.fun Curve"],
    ["استخرهای اضافی", "هیچ استخر دیگری به جز Pump.fun BC و PumpSwap Pool وجود ندارد", "DexScreener + RugCheck"],
    ["وضعیت LP", "100% Burned (4,193,388,283,664 LP tokens burned in migration tx)", "Migration TX + RugCheck"],
    ["وب‌سایت رسمی", off.get("website", "https://www.catility.lol") + " (HTTP 404 DEPLOYMENT_NOT_FOUND on Vercel)", "IPFS + HTTP Check"],
    ["اکانت X (توییتر)", off.get("twitter", "https://x.com/CatilityCoin") + " (Created 2025-12-23, 22 followers)", "IPFS + Public X"],
    ["توضیحات متادیتا", off.get("description", ""), "IPFS Pinata"],
    ["امتیاز ریسک RugCheck", f"Score: {rc.get('score')} (Normalised: {rc.get('score_normalised')}) - Danger: Low Liquidity ($43.56)", "RugCheck API"],
    ["Mayhem Mode / Cashback / Vesting", "None observed on-chain (Standard Pump.fun v2 + PumpSwap Protocol Boost)", "On-chain Verification"],
]
write_table(ws2, ["فیلد هویتی", "مقدار تأیید شده", "منبع تأیید"], id_rows, col_widths={1: 36, 2: 72, 3: 28})

# 03_Launch_Timeline
ws3 = make_sheet("03_Launch_Timeline", "تحلیل زمانی تجمعی: تایم‌لاین A (از ایجاد توکن) و تایم‌لاین B (از ایجاد استخر PumpSwap)")
tl_headers = ["تایم‌لاین", "پنجره زمانی", "وضعیت", "تعداد سواپ", "خرید", "فروش", "حجم کل (USD)", "حجم خرید (USD)", "حجم فروش (USD)", "جریان خالص (USD)", "کیف‌پول یکتا", "قیمت پایانی (USD)", "سقف قیمت (USD)", "کف قیمت (USD)", "اوج ارزش بازار (USD)", "نقدینگی پایان پنجره (USD)"]
tl_rows = [[row["timeline"], row["window"], row["status"], fint(row.get("swaps")), fint(row.get("buys")), fint(row.get("sells")), fnum(row.get("volume_usd")), fnum(row.get("buy_volume_usd")), fnum(row.get("sell_volume_usd")), fnum(row.get("net_flow_usd")), fint(row.get("unique_wallets")), fnum(row.get("close_price_usd")), fnum(row.get("high_price_usd")), fnum(row.get("low_price_usd")), fnum(row.get("peak_mcap_usd")), fnum(row.get("end_liq_usd"))] for row in tl_a + tl_b]
write_table(ws3, tl_headers, tl_rows)

# 04_Bonding_Curve
ws4 = make_sheet("04_Bonding_Curve", "تحلیل کامل فاز منحنی پیوند Pump.fun (پیش از مهاجرت)")
bc_txs = [t for t in txs if t["platform"] == "Pump.fun"]
bc_headers = ["ردیف", "زمان (UTC)", "زمان (تهران)", "اسلات", "نوع رویداد", "دستور", "مقدار توکن", "مقدار SOL", "ارزش (USD)", "قیمت (USD)", "ارزش بازار (USD)", "کیف‌پول معامله‌گر", "امضای تراکنش", "لینک Solscan"]
bc_rows = [[fint(t["record_id"]), t["utc_timestamp"], t["tehran_timestamp"], fint(t["slot"]), t["event_type"], t["instruction_name"], fnum(t["token_qty"]), fnum(t["sol_qty"]), fnum(t["usd_value"]), fnum(t["token_price_usd"]), fnum(t["market_cap_usd"]), t["actual_trader"], t["signature"], t["solscan_url"]] for t in bc_txs]
write_table(ws4, bc_headers, bc_rows, link_cols={14}, type_col=5)

# 05_Pool_Migration
ws5 = make_sheet("05_Pool_Migration", "تحلیل مهاجرت از Pump.fun به PumpSwap و تأسیس استخر نقدینگی")
mig = bundle["migration"]
mig_rows = [
    ["امضای تراکنش مهاجرت", mig["signature"], f"https://solscan.io/tx/{mig['signature']}"],
    ["اسلات / زمان (UTC / تهران)", f"Slot {mig['slot']} | {mig['utc']} | {mig['tehran']}", "ONCHAIN_VERIFIED"],
    ["مدت زمان از ایجاد تا فارغ‌التحصیلی", f"{mig['graduation_duration_s']} ثانیه (۴ دقیقه و ۲۸ ثانیه)", "19:25:37 -> 19:30:05 UTC"],
    ["مقدار توکن منتقل شده به استخر PumpSwap", 206900000, "B6A9WbEFfcvQg7fgvfwtk3nmi5K9pfDzTTqxxMr2tAi7"],
    ["مقدار WSOL واریز شده به استخر (ناخالص)", 84.990359103, "6huqsPb88VskSh2tSQsZ9xzKepS6K3M3cwodcMjg4yaF"],
    ["مقدار WSOL منتقل شده به خزانه Boost (init_boost)", 17.584505298, "HyvEi6Ji2C85LtTBo5E5E6s7TJeqdnxhrQjoZWN3UWgf"],
    ["ذخیره خالص WSOL استخر پس از init_boost", 67.405853805, "معادل نقدینگی اولیه ~$8,106.39"],
    ["وضعیت توکن‌های LP", "4,193,388,283,664 توکن LP (APfSQCcX...) ۱۰۰٪ سوزانده شد", "VERIFIED در همین تراکنش"],
    ["معامله همزمان در همین تراکنش", "خرید ۰.۲۵ SOL (۵۹۹,۳۴۳.۶۶ توکن) توسط 9cY4LiUC1hZgrjNFSdEUZqvDavk1F42EhyAozftyKvxu", "inner[4]"],
]
write_table(ws5, ["پارامتر مهاجرت", "مقدار / جزئیات", "شواهد / لینک"], mig_rows, col_widths={1: 42, 2: 58, 3: 55}, link_cols={3})

# 06_All_Transactions
ws6 = make_sheet("06_All_Transactions", "پایگاه داده کامل تراکنش‌ها و رویدادهای رمزگشایی شده (۱,۵۷۳ رویداد)")
tx_headers = ["ردیف", "زمان (UTC)", "زمان (تهران)", "Unix", "اسلات", "پلتفرم", "فاز بازار", "نوع رویداد", "دستور", "وضعیت", "حجم اجراشده", "شمول در آمار", "مقدار توکن (Raw)", "مقدار توکن", "مقدار SOL (Lamports)", "مقدار SOL", "نرخ SOL/USD", "ارزش (USD)", "قیمت توکن (USD)", "ارزش بازار (USD)", "نقدینگی (USD)", "معامله‌گر واقعی", "پرداخت‌کننده کارمزد", "مسیریاب (Router)", "کارمزد شبکه (SOL)", "امضای تراکنش", "لینک Solscan"]
def tx_to_row(t):
    return [fint(t["record_id"]), t["utc_timestamp"], t["tehran_timestamp"], fint(t["unix_timestamp"]), fint(t["slot"]), t["platform"], t["market_phase"], t["event_type"], t["instruction_name"], t["tx_status"], t["executed_volume"] == "True", t["include_in_aggregates"] == "True", fint(t["token_amount_raw"]), fnum(t["token_qty"]), fint(t["sol_lamports"]), fnum(t["sol_qty"]), fnum(t["sol_usd_rate"]), fnum(t["usd_value"]), fnum(t["token_price_usd"]), fnum(t["market_cap_usd"]), fnum(t["liquidity_usd"]), t["actual_trader"], t["fee_payer"], t["router_name"] or "DIRECT", fnum(t["network_fee_sol"]), t["signature"], t["solscan_url"]]
write_table(ws6, tx_headers, [tx_to_row(t) for t in txs], link_cols={27}, type_col=8)

# 07_Trades_Over_100
ws7 = make_sheet("07_Trades_Over_100", "معاملات بالای ۱۰۰ دلار (USD >= 100)")
over100 = [tx_to_row(t) for t in txs if t["include_in_aggregates"] == "True" and fnum(t["usd_value"]) and fnum(t["usd_value"]) >= 100]
write_table(ws7, tx_headers, over100, link_cols={27}, type_col=8)

# 08_Large_Trades
ws8 = make_sheet("08_Large_Trades", "معاملات بزرگ (>= $500) و جدول تفکیک آستانه‌های دلاری ($10 تا $5,000)")
th_headers = ["آستانه دلاری", "تعداد سواپ", "تعداد خرید", "تعداد فروش", "حجم (USD)", "حجم (SOL)", "کیف‌پول یکتا"]
th_rows = [[label, bundle["threshold_summary"][k]["count"], bundle["threshold_summary"][k]["buys"], bundle["threshold_summary"][k]["sells"], float(bundle["threshold_summary"][k]["volume_usd"]), float(bundle["threshold_summary"][k]["volume_sol"]), bundle["threshold_summary"][k]["unique_wallets"]] for k, label in [("gte_0","همه معاملات (All)"),("gte_10","بالای $10"),("gte_50","بالای $50"),("gte_100","بالای $100"),("gte_500","بالای $500"),("gte_1000","بالای $1,000"),("gte_5000","بالای $5,000")]]
r_end = write_table(ws8, th_headers, th_rows, start_row=3, freeze=False, auto_filter=False)
over500 = [tx_to_row(t) for t in txs if t["include_in_aggregates"] == "True" and fnum(t["usd_value"]) and fnum(t["usd_value"]) >= 500]
write_table(ws8, tx_headers, over500, start_row=r_end + 3, freeze=False, auto_filter=True, link_cols={27}, type_col=8)

# 09_Minute_Analysis + Embedded Charts
ws9 = make_sheet("09_Minute_Analysis", "تحلیل پیوسته دقیقه‌به‌دقیقه بازار از ایجاد تا زمان قطع (۱۵۲ دقیقه)")
min_headers = ["دقیقه (UTC)", "دقیقه (تهران)", "قیمت باز", "سقف", "کف", "قیمت بسته (USD)", "حجم کل (USD)", "حجم خرید", "حجم فروش", "جریان خالص", "جریان خالص تجمعی", "تعداد خرید", "تعداد فروش", "کیف‌پول یکتا", "کیف‌پول جدید", "کیف‌پول تجمعی", "نقدینگی (USD)", "ارزش بازار (USD)", "افت از سقف", "سهم ۵ کیف‌پول برتر", "فعالیت سازنده", "بازخرید پروتکل", "نوع داده"]
min_rows = [[r["minute_utc"], r["minute_tehran"], fnum(r["open_usd"]), fnum(r["high_usd"]), fnum(r["low_usd"]), fnum(r["close_usd"]), fnum(r["volume_usd"]), fnum(r["buy_volume_usd"]), fnum(r["sell_volume_usd"]), fnum(r["net_flow_usd"]), fnum(r["cum_net_flow_usd"]), fint(r["buy_count"]), fint(r["sell_count"]), fint(r["unique_wallets"]), fint(r["new_wallets"]), fint(r["cum_unique_wallets"]), fnum(r["liquidity_usd"]), fnum(r["market_cap_usd"]), fnum(r["max_drawdown"]), fnum(r["top5_volume_share"]), fint(r["creator_activity"]), fint(r["protocol_buyback_count"]), r["observed_or_estimated"]] for r in minutes]
m_last = write_table(ws9, min_headers, min_rows)

for title, col_s, col_e, kind, anchor in [
    ("روند قیمت (USD)", 6, 6, "line", "Y3"),
    ("حجم خرید در برابر فروش (دقیقه‌ای)", 8, 9, "bar", "Y22"),
    ("جریان خالص تجمعی (USD)", 11, 11, "line", "Y41"),
    ("رشد تجمعی کیف‌پول‌های یکتا", 16, 16, "line", "Y60"),
]:
    ch = LineChart() if kind == "line" else BarChart()
    ch.title = title
    ch.add_data(Reference(ws9, min_col=col_s, max_col=col_e, min_row=3, max_row=min(m_last, 65) if kind == "bar" else m_last), titles_from_data=True)
    ch.width = 16; ch.height = 9
    ws9.add_chart(ch, anchor)

# 10_Wallet_Summary
ws10 = make_sheet("10_Wallet_Summary", "پایگاه داده کامل کیف‌پول‌ها و رفتار معاملاتی (۷۰۷ آدرس منحصربه‌فرد)")
w_headers = ["آدرس کیف‌پول", "اولین حضور (UTC)", "آخرین حضور (UTC)", "خرید", "فروش", "توکن خریداری شده", "توکن فروخته شده", "ارزش خرید (SOL)", "ارزش خرید (USD)", "ارزش فروش (SOL)", "ارزش فروش (USD)", "موجودی قطع", "سود/زیان تحقق‌یافته (USD)", "سود/زیان تحقق‌نیافته (USD)", "سهم از حجم", "سهم از عرضه", "رابطه با سازنده", "طبقه‌بندی", "اطمینان", "لینک Solscan"]
w_rows = [[w["wallet"], w["first_seen_utc"], w["last_seen_utc"], fint(w["buy_count"]), fint(w["sell_count"]), fnum(w["tokens_bought"]), fnum(w["tokens_sold"]), fnum(w["buy_value_sol"]), fnum(w["buy_value_usd"]), fnum(w["sell_value_sol"]), fnum(w["sell_value_usd"]), fnum(w["balance_at_cutoff"]), fnum(w["realized_pnl_usd"]), fnum(w["unrealized_pnl_usd"]), fnum(w["volume_share"]), fnum(w["ownership_share"]), w["creator_relationship"], w["classification"], w["classification_confidence"], f"https://solscan.io/account/{w['wallet']}"] for w in wallets]
write_table(ws10, w_headers, w_rows, link_cols={20})
c5 = BarChart(); c5.title = "تمرکز حجم معاملات: ۱۰ کیف‌پول برتر"
c5.add_data(Reference(ws10, min_col=15, min_row=3, max_row=13), titles_from_data=True)
c5.width = 16; c5.height = 9; ws10.add_chart(c5, "V3")

# 11_Creator_Activity
ws11 = make_sheet("11_Creator_Activity", "فعالیت کامل آن‌چین سازنده CATILITY و تاریخچه ۱۶ توکن راه‌اندازی شده در یک روز")
cr_cat_rows = [tx_to_row(t) for t in txs if t["actual_trader"] == CREATOR or t["fee_payer"] == CREATOR]
r11 = write_table(ws11, tx_headers, cr_cat_rows, start_row=3, freeze=False, auto_filter=True, link_cols={27}, type_col=8)
cm_headers = ["آدرس Mint توکن ساخته شده", "زمان ایجاد (UTC)", "اسلات", "تغییر SOL سازنده", "امضای تراکنش ایجاد", "لینک Solscan"]
cm_rows = [[x["mint"], x["utc"], x["slot"], fnum(x["sol_delta"]), x["create_sig"], f"https://solscan.io/tx/{x['create_sig']}"] for x in bundle["creator_other_mints"]]
write_table(ws11, cm_headers, cm_rows, start_row=r11 + 3, freeze=False, auto_filter=False, link_cols={6})

# 12_Related_Wallets
ws12 = make_sheet("12_Related_Wallets", "بررسی کیف‌پول‌های مرتبط، تأمین‌کننده مالی سازنده و طبقه‌بندی شواهد")
rel_rows = [
    [bundle["creator"], "CREATOR", "VERIFIED", "امضاکننده و پرداخت‌کننده کارمزد تراکنش ایجاد koRRKNVUFTbRBXbf...", "خرید ۲۲ SOL و فروش ۶۷.۸۰ SOL در ۱۴ تراکنش"],
    ["DUcZCJLj8mbqLV58TzdfFrVAdeNoTKwAu5ykRt3RysRZ", "CREATOR_FUNDER", "VERIFIED", "تأمین‌کننده مستقیم SOL سازنده در ۱۶ نوبت (۲۲ تا ۲۵.۴ SOL، یک ثانیه قبل از هر راه‌اندازی)", "شواهد مستقیم آن‌چین در ۱۶ تراکنش واریز SOL"],
    ["Bwdh18LjinKvmaaygPVukBpjisPy1VkrnzKUAYuzHuNc", "EARLY_BONDING_CURVE_WHALE", "POSSIBLE", "بزرگ‌ترین خریدار منحنی پیوند ($4,437.78) و بیشترین سود تحقق‌یافته ($2,796.42) با سهم ۳۱.۳۶٪ از حجم کل", "رابطه مالکیت با سازنده تأیید نشده (UNVERIFIED برای مالکیت، POSSIBLE برای هماهنگی زمانی)"],
    ["HTVZVEQMBsNanubDPTs3CxDAEGNFQHJY8c1441iy2S5r", "PROTOCOL_BOOST_AUTHORITY", "UNVERIFIED", "آدرس پروتکل PumpSwap برای اجرای ۲۹ تراکنش boost_buy_and_burn (غیرمرتبط با سازنده)", "کنترل‌شده توسط پروتکل PumpSwap"],
]
write_table(ws12, ["آدرس کیف‌پول", "نقش", "سطح رابطه با سازنده", "شواهد آن‌چین", "توضیحات"], rel_rows, col_widths={1: 48, 2: 26, 3: 20, 4: 58, 5: 48})

# 13_Early_Buyers
ws13 = make_sheet("13_Early_Buyers", "خریداران اولیه (فاز منحنی پیوند و ۵ دقیقه نخست پس از مهاجرت)")
eb_rows = [w_rows[i] for i, w in enumerate(wallets) if w["first_seen_utc"] <= "2026-12-19T19:35:05Z"][:150]
write_table(ws13, w_headers, eb_rows, link_cols={20})

# 14_Bot_Analysis
ws14 = make_sheet("14_Bot_Analysis", "تحلیل معاملات خودکار، ربات‌ها، اسنایپرها و تراکنش‌های اسپم ATA")
bot_rows = [
    ["کل سواپ‌های هم‌اسلات (Same-Slot Swaps)", cnt["same_slot_swaps"], f"{cnt['same_slot_swaps']/cnt['swap_event_count_all']*100:.2f}%", "سواپ‌هایی که در یک اسلات مشترک با سواپ دیگر اجرا شده‌اند"],
    ["تراکنش‌های دارای Jito Tip (MEV)", cnt["jito_tipped_swaps"], f"{cnt['jito_tipped_swaps']/cnt['swap_event_count_all']*100:.2f}%", "پرداخت انعام مستقیم به حساب‌های Jito برای اولویت اجرا"],
    ["سواپ‌های مسیریابی شده (Routed)", cnt["routed_swaps"], f"{cnt['routed_swaps']/cnt['swap_event_count_all']*100:.2f}%", "از طریق تجمیع‌کننده‌ها و روترهای معاملاتی"],
    ["تراکنش‌های صرفاً ایجاد ATA (بدون سواپ)", cnt["ata_only_txs"], "N/A", "ایجاد حساب توکن بدون انجام معامله"],
    ["تراکنش‌های کاوشگر / غیرسواپ روی Mint", cnt["other_non_swap_txs"], "N/A", "بیش از ۲,۳۶۳ تراکنش اسنایپرها/ربات‌های کاوشگر در دقیقه اول ایجاد توکن بدون انتقال توکن"],
    ["تراکنش‌های ناموفق (Failed TXs)", cnt["failed_tx_count"], f"{cnt['failed_tx_count']/cnt['total_pre_cutoff_sigs']*100:.2f}%", "۲۵.۵٪ نرخ خطا (ناشی از رقابت اسنایپرها و لغزش قیمت؛ از حجم حذف شده)"],
    ["بازخرید خودکار پروتکل (VERIFIED AUTOMATED)", cnt["protocol_buyback_count"], f"{float(m['protocol_share_of_total_vol_pct']):.2f}% حجم", "۲۹ تراکنش رسمی boost_buy_and_burn پروتکل PumpSwap"],
    ["کیف‌پول‌های مشکوک به ربات / اسنایپر", cnt["automated_wallets"], f"{cnt['automated_wallets']/cnt['unique_wallets']*100:.2f}% کیف‌پول‌ها", f"شامل {cnt['sniper_wallets']} اسنایپر اولیه و کیف‌پول‌های رفت‌وبرگشت سریع (<۱۵ ثانیه)"],
]
write_table(ws14, ["شاخص فعالیت خودکار", "تعداد / مقدار", "نسبت / درصد", "تفسیر فارنزیک"], bot_rows, col_widths={1: 42, 2: 18, 3: 18, 4: 68})

# 15_Liquidity_History
ws15 = make_sheet("15_Liquidity_History", "تاریخچه نقدینگی و ذخایر استخر PumpSwap")
liq_rows = [[r["minute_utc"], fnum(r["sol_reserve"]), fnum(r["token_reserve"]), fnum(r["liquidity_usd"]), fnum(r["liquidity_change_usd"]), fnum(r["market_cap_usd"])] for r in minutes if r["liquidity_usd"]]
l_last = write_table(ws15, ["دقیقه (UTC)", "ذخیره SOL استخر", "ذخیره توکن استخر", "نقدینگی متقارن (USD)", "تغییر نقدینگی (USD)", "ارزش بازار (USD)"], liq_rows)
cl = LineChart(); cl.title = "روند نقدینگی در طول زمان (USD)"; cl.add_data(Reference(ws15, min_col=4, min_row=3, max_row=l_last), titles_from_data=True); cl.width = 16; cl.height = 9; ws15.add_chart(cl, "H3")

# 16_Price_Analysis
ws16 = make_sheet("16_Price_Analysis", "تحلیل رفتار قیمت، ارزش بازار و افت از سقف (Drawdown)")
px_rows = [[r["minute_utc"], fnum(r["open_usd"]), fnum(r["high_usd"]), fnum(r["low_usd"]), fnum(r["close_usd"]), fnum(r["market_cap_usd"]), fnum(r["volatility"]), fnum(r["max_drawdown"])] for r in minutes if r["close_usd"]]
p_last = write_table(ws16, ["دقیقه (UTC)", "قیمت باز (USD)", "سقف (USD)", "کف (USD)", "قیمت بسته (USD)", "ارزش بازار (USD)", "نوسان (Volatility)", "افت از سقف (Drawdown)"], px_rows)
cm_ch = LineChart(); cm_ch.title = "ارزش بازار در طول زمان (USD)"; cm_ch.add_data(Reference(ws16, min_col=6, min_row=3, max_row=p_last), titles_from_data=True); cm_ch.width = 16; cm_ch.height = 9; ws16.add_chart(cm_ch, "J3")
cd_ch = LineChart(); cd_ch.title = "افت قیمت از سقف (Drawdown)"; cd_ch.add_data(Reference(ws16, min_col=8, min_row=3, max_row=p_last), titles_from_data=True); cd_ch.width = 16; cd_ch.height = 9; ws16.add_chart(cd_ch, "J22")

# 17_Holder_Distribution
ws17 = make_sheet("17_Holder_Distribution", "توزیع دارندگان توکن (Top Holders از RugCheck و موجودی‌های محاسبه‌شده)")
top_h = rc.get("topHolders") or []
h_rows = [[i, h.get("owner"), h.get("address"), fnum(h.get("uiAmount")), fnum(h.get("pct")), "PumpSwap Pool Vault (99.63%!)" if h.get("owner") == bundle["pool"] else "دارنده مستقل"] for i, h in enumerate(top_h, 1)]
h_last = write_table(ws17, ["رتبه", "آدرس مالک (Owner)", "حساب توکن (Token Account)", "موجودی توکن", "درصد از عرضه فعلی", "نقش / توضیح"], h_rows)
cp = PieChart(); cp.title = "توزیع دارندگان برتر (۹۹.۶۳٪ در استخر)"; cp.add_data(Reference(ws17, min_col=5, min_row=3, max_row=min(h_last, 13)), titles_from_data=True); cp.width = 14; cp.height = 9; ws17.add_chart(cp, "H3")

# 18_Fee_Analysis
ws18 = make_sheet("18_Fee_Analysis", "تحلیل کارمزدهای شبکه، کارمزدهای معاملاتی و برداشت کارمزد سازنده/پروتکل")
fee_txs = [t for t in txs if t["event_type"] == "FEE_COLLECTION"]
f_rows = [[t["utc_timestamp"], t["platform"], t["instruction_name"], fnum(t["sol_qty"]), fnum(t["usd_value"]), t["sol_recipient"], t["fee_payer"], t["signature"], t["solscan_url"]] for t in fee_txs]
write_table(ws18, ["زمان (UTC)", "پلتفرم", "دستور", "مقدار SOL", "ارزش (USD)", "دریافت‌کننده", "پرداخت‌کننده کارمزد", "امضای تراکنش", "لینک Solscan"], f_rows, link_cols={9})

# 19_Creator_Financials
ws19 = make_sheet("19_Creator_Financials", "صورت مالی تفکیک‌شده سازنده در ۸ طبقه استاندارد")
cf_rows = [[c["category"], fnum(c["amount_sol"]), fnum(c["amount_usd"]), fint(c["tx_count"]), c["verification_level"], c["notes"]] for c in bundle["creator_financials"]]
cf_last = write_table(ws19, ["طبقه مالی", "مبلغ (SOL)", "مبلغ (USD)", "تعداد تراکنش", "سطح تأیید", "توضیحات و شواهد"], cf_rows, col_widths={1: 32, 2: 18, 3: 16, 4: 14, 5: 20, 6: 68})
ccf = BarChart(); ccf.title = "تفکیک مالی سازنده (USD)"; ccf.add_data(Reference(ws19, min_col=3, min_row=3, max_row=cf_last), titles_from_data=True); ccf.width = 16; ccf.height = 9; ws19.add_chart(ccf, "H3")

# 20_Marketing
ws20 = make_sheet("20_Marketing", "تحلیل بازاریابی، تبلیغات پولی DEX Screener و حضور رسانه‌ای خارجی")
mkt_rows = [
    ["2025-12-23", "اکانت X (@CatilityCoin)", "اکانت قدیمی (ساخته‌شده ۱ سال قبل)، تنها ۲۲ دنبال‌کننده و ۱ فالوئینگ", "PUBLIC_X", "UNKNOWN"],
    ["2026-12-19T13:04:52Z", "پست معرفی در X (@CatilityCoin)", "۶ ساعت و ۲۰ دقیقه قبل از ایجاد توکن: اشاره به جمله Paolo Ardoino درباره Inutility tokens", "PUBLIC_X", "UNKNOWN"],
    ["2026-12-19T19:25:37Z", "وب‌سایت رسمی (https://www.catility.lol)", "در متادیتا ثبت شده اما در زمان بررسی خطای HTTP 404 (Vercel DEPLOYMENT_NOT_FOUND) می‌دهد", "HTTP_CHECK", "UNKNOWN"],
    ["2026-12-19T19:37:55Z", "سفارش پولی DEX Screener (tokenProfile)", "تأیید شده (paymentTimestamp: 1797709075916) — ۳ دقیقه و ۳۵ ثانیه پس از فروش ۴۹.۹۲ SOL سازنده! بدون Boost.", "DEXSCREENER_API", "PAID (مبلغ دقیق آن‌چین UNKNOWN)"],
    ["2026-12-19T19:42:42Z", "پست سیگنال پولی (@GemChaserSOL)", "اعلام PAID DEX SIGNAL CATILITY | MC 87.1K — ۴۲ ثانیه پس از خروج کامل سازنده به موجودی صفر!", "PUBLIC_X", "UNKNOWN"],
    ["ندارد", "کانال تلگرام / گیت‌هاب", "هیچ کانال تلگرام رسمی یا مخزن گیت‌هاب عمومی یافت نشد", "WEB_SEARCH", "NOT AVAILABLE"],
]
write_table(ws20, ["زمان (UTC)", "کانال / رویداد بازاریابی", "جزئیات و مقایسه با روند بازار", "منبع", "هزینه بازاریابی"], mkt_rows, col_widths={1: 24, 2: 34, 3: 64, 4: 20, 5: 32})

# 21_Market_Integrity
ws21 = make_sheet("21_Market_Integrity", "ارزیابی سلامت بازار و تفکیک ۶گانه فعالیت‌ها (مطابق بازبینی مستقل ۰۲)")
sc = bundle["six_categories"]
mi_rows = [
    ["(a) بازخریدهای کنترل‌شده توسط پروتکل (Protocol Buybacks)", sc["a_protocol_buybacks"]["count"], float(sc["a_protocol_buybacks"]["sol"]), float(sc["a_protocol_buybacks"]["usd"]), f"{float(sc['a_protocol_buybacks']['usd'])/float(m['total_volume_usd'])*100:.2f}%", "۲۹ تراکنش رسمی boost_buy_and_burn (حجم غیرارگانیک پروتکلی)"],
    ["(b) تراکنش‌های منتسب به سازنده (Creator-Attributed)", sc["b_creator_attributed"]["count"], float(sc["b_creator_attributed"]["sol"]), float(sc["b_creator_attributed"]["usd"]), f"{float(sc['b_creator_attributed']['usd'])/float(m['total_volume_usd'])*100:.2f}%", "۱ خرید ۲۲ SOL و ۱۴ فروش ۶۷.۸۰ SOL (۱۴.۴۶٪ کل حجم)"],
    ["(c) معاملات اشخاص ثالث (Third-Party Trading)", sc["c_third_party_trading"]["count"], float(sc["c_third_party_trading"]["sol"]), float(sc["c_third_party_trading"]["usd"]), f"{float(sc['c_third_party_trading']['usd'])/float(m['total_volume_usd'])*100:.2f}%", "شامل نهنگ اولیه Bwdh18 (۳۱.۳۶٪ حجم) و ۳ خریدار بزرگ متضرر ($10.1K خرید)"],
    ["(d) فعالیت خودکار بدون انتساب (Unattributed Automated)", sc["d_unattributed_automated"]["count"], float(sc["d_unattributed_automated"]["sol"]), float(sc["d_unattributed_automated"]["usd"]), f"{float(sc['d_unattributed_automated']['usd'])/float(m['total_volume_usd'])*100:.2f}%", "اسنایپرها و ربات‌های رفت‌وبرگشت سریع (<۱۵ ثانیه)"],
    ["(e) عملیات نقدینگی و تأسیس Boost (Liquidity Operations)", sc["e_liquidity_and_boost_init"]["count"], float(sc["e_liquidity_and_boost_init"]["sol"]), float(sc["e_liquidity_and_boost_init"]["usd"]), "N/A (غیرحجمی)", "مهاجرت ۸۴.۹۹ SOL به استخر و تخصیص ۱۷.۵۸ SOL به Boost Vault"],
    ["(f) تبلیغات و Boost پولی DEX Screener", 1, 0, 0, "N/A (خارج از زنجیره)", "۱ سفارش tokenProfile پولی در ۱۹:۳۷:۵۵ UTC | تعداد Boost: صفر (۰)"],
]
write_table(ws21, ["طبقه ۶گانه فعالیت", "تعداد رویداد", "مقدار (SOL)", "ارزش (USD)", "سهم از حجم کل", "تحلیل سلامت بازار"], mi_rows, col_widths={1: 48, 2: 14, 3: 16, 4: 16, 5: 16, 6: 58})

# 22_Key_Events
ws22 = make_sheet("22_Key_Events", "رویدادهای کلیدی چرخه عمر CATILITY به ترتیب زمانی")
ke_rows = [
    ["2026-12-19T13:04:52Z", "2026-12-19 16:34:52+03:30", "پست معرفی @CatilityCoin در X", "۶ ساعت و ۲۰ دقیقه قبل از ایجاد توکن", "PUBLIC_X"],
    ["2026-12-19T19:25:37Z", "2026-12-19 22:55:37+03:30", "ایجاد توکن + خرید ۲۲ SOL سازنده (۴۵.۰۷٪ عرضه)", "تأمین مالی از DUcZCJLj... یک ثانیه قبل؛ koRRKNVU...", "ONCHAIN_VERIFIED"],
    ["2026-12-19T19:26:21Z", "2026-12-19 22:56:21+03:30", "آغاز فروش‌های پله‌ای سازنده در منحنی پیوند", "۱۲ فروش متوالی در منحنی پیوند (مجموع ۱۴.۱۵ SOL)", "ONCHAIN_VERIFIED"],
    ["2026-12-19T19:30:05Z", "2026-12-19 23:00:05+03:30", "مهاجرت به PumpSwap + init_boost (۱۷.۵۸۴۵ SOL) + سوزاندن ۱۰۰٪ LP", "مدت فارغ‌التحصیلی ۲۶۸ ثانیه؛ تراکنش 293QYEPf...", "ONCHAIN_VERIFIED"],
    ["2026-12-19T19:30-19:34Z", "2026-12-19 23:00-23:04+03:30", "اوج قیمت و ارزش بازار ($75,202) و نقدینگی ($17,078)", "ورود ۳ خریدار بزرگ با ~$10,131 خرید و بازخریدهای پروتکل", "ONCHAIN_VERIFIED"],
    ["2026-12-19T19:34:20Z", "2026-12-19 23:04:20+03:30", "فروش سنگین سازنده: ۶۰.۴۱ میلیون توکن به ارزش ۴۹.۹۲ SOL ($2,994.73)", "نقطه سقوط اصلی بازار؛ تراکنش 5byJRhCZKpRs9zMj...", "ONCHAIN_VERIFIED"],
    ["2026-12-19T19:37:55Z", "2026-12-19 23:07:55+03:30", "تأیید پروفایل پولی DEX Screener (tokenProfile)", "۳.۵ دقیقه پس از فروش سنگین سازنده", "DEXSCREENER_API"],
    ["2026-12-19T19:42:00Z", "2026-12-19 23:12:00+03:30", "فروش نهایی سازنده: ۱۵۹.۰۹ میلیون توکن به ارزش ۳.۷۴ SOL", "موجودی سازنده به صفر رسید؛ تراکنش 29h1LnWG...", "ONCHAIN_VERIFIED"],
    ["2026-12-19T19:42:42Z", "2026-12-19 23:12:42+03:30", "انتشار سیگنال پولی @GemChaserSOL در X", "۴۲ ثانیه پس از خروج کامل سازنده!", "PUBLIC_X"],
    ["2026-12-19T19:43:37Z", "2026-12-19 23:13:37+03:30", "برداشت کارمزد سازنده در PumpSwap (۰.۰۶۵۲ SOL)", "تراکنش 3Z7NUfXW1N8V2icn...", "ONCHAIN_VERIFIED"],
    ["2026-12-19T21:45:05Z", "2026-12-20 01:15:05+03:30", "ساخت دومین توکن CATILITY توسط همین سازنده (BXjvZt...)", "۱۶امین توکن ساخته‌شده توسط CznPgJz4... در یک روز!", "ONCHAIN_VERIFIED"],
    ["2026-12-19T21:56:00Z", "2026-12-20 01:26:00+03:30", "زمان قطع تحقیق (Cutoff)", "نقدینگی ۰.۷۲۴ SOL ($87.09)، افت -۹۸.۶۸٪ از سقف", "VERIFIED"],
]
write_table(ws22, ["زمان (UTC)", "زمان (تهران)", "رویداد کلیدی", "تأثیر و شواهد", "سطح تأیید"], ke_rows, col_widths={1: 24, 2: 26, 3: 44, 4: 54, 5: 20})

# 23_Data_Quality
ws23 = make_sheet("23_Data_Quality", "کیفیت داده، پوشش بلاک‌چین و تطبیق با منابع خارجی (Reconciliation)")
dq_rows = [
    ["وضعیت تکمیل نهایی", "VERIFIED_COMPLETE", "پوشش ۱۰۰٪ امضاها و تراکنش‌ها تا زمان قطع"],
    ["زمان قطع مشترک (Cutoff)", "2026-12-19T21:56:00Z (Unix 1797717360)", "صفر تراکنش پس از قطع؛ فیلتر include_in_aggregates فعال"],
    ["تکمیل صفحه‌بندی (Pagination Complete)", "TRUE (Mint + Pool + Bonding Curve + Creator + Boost Vault)", "تمامی صفحات getSignaturesForAddress تا انتها خوانده شد"],
    ["تراکنش‌های بازیابی‌شده کامل (tx_cache.jsonl)", "4,256 / 4,256 (3,932 موفق توکن + 324 تاریخچه سازنده)", "۰ خطا، ۰ مقدار null، پشتیبانی از maxSupportedTransactionVersion=1"],
    ["تراکنش‌های ناموفق (Failed TXs)", cnt["failed_tx_count"], "ثبت شده در failed_transactions.csv و حذف‌شده از حجم اجراشده"],
    ["تطبیق Pump.fun با DexScreener", "آن‌چین: 23B/15S = 38 ($6,815.05) | DexScreener: 23B/15S = 38 ($6,802.77)", "تطبیق ۱۰۰٪ در تعداد، اختلاف ۰.۱۸٪ در دلار (نرخ کندل ۱دقیقه‌ای Coinbase)"],
    ["تطبیق PumpSwap با DexScreener", "آن‌چین: 708B+29Proto/734S ($30,406.90) | کاربری: $29,352.68 | DexScreener: 705B/734S ($29,182.38)", "تطبیق ۱۰۰٪ در فروش (۷۳۴)، اختلاف ۰.۵۸٪ در حجم کاربری"],
    ["تطبیق Boost Vault (Review 02)", "تأمین مالی: 17.584505298 SOL | هزینه ۲۹ بازخرید: 17.584505298 SOL | اختلاف: 0 Lamports", "تطبیق ۱۰۰٪ با shared/validation/review_02_validation.json"],
    ["تطبیق عرضه کل و سوزاندن", "1,000,000,000 - 28,496,083.868012 = 971,503,916.131988 | RPC: 971,503,916.131987", "اختلاف ۱ واحد خام (0.000001 توکن) ناشی از گرد کردن"],
    ["محدودیت‌های باقی‌مانده", "هزینه دلاری دقیق تبلیغات خارجی (@GemChaserSOL) و مالکیت خارج از زنجیره Bwdh18", "به‌صورت صریح UNKNOWN ثبت شده و هرگز ۰ فرض نشده است"],
]
write_table(ws23, ["شاخص کیفیت داده", "نتیجه تأیید شده", "توضیح تطبیق و محدودیت"], dq_rows, col_widths={1: 38, 2: 56, 3: 56})

# 24_Sources
ws24 = make_sheet("24_Sources", "منابع داده و مراجع تحقیق (فقط خواندنی و عمومی)")
src_rows = [
    ["Solana Mainnet RPC (PublicNode & Mainnet-Beta)", "getAccountInfo, getTokenSupply, getSignaturesForAddress, getTransaction (v1)", "https://solana-rpc.publicnode.com"],
    ["Pump.fun Official IDL (pump_amm.json)", "تأیید رسمی Discriminatorهای init_boost و boost_buy_and_burn", "https://github.com/pump-fun/pump-public-docs/blob/main/idl/pump_amm.json"],
    ["DEX Screener API", "جفت‌ارزها، حجم، نقدینگی و سفارش پولی tokenProfile", f"https://dexscreener.com/solana/{bundle['pool'].lower()}"],
    ["Coinbase Exchange API", "کندل‌های تاریخی ۱ دقیقه‌ای SOL/USD (۱۶۹ کندل)", "https://api.exchange.coinbase.com/products/SOL-USD/candles"],
    ["RugCheck API", "گزارش ریسک، دارندگان برتر و وضعیت LP", f"https://api.rugcheck.xyz/v1/tokens/{bundle['mint']}/report"],
    ["GeckoTerminal API", "اطلاعات استخر و کندل‌های ۱ دقیقه‌ای", f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{bundle['pool']}"],
    ["IPFS (Pinata Gateway)", "فایل متادیتای رسمی توکن CATILITY", "https://gateway.pinata.cloud/ipfs/bafkreibxg5wyvav4fnriign2cn5dwodzwhfns2bv7hshjbvxsgaxiwfxxq"],
    ["Public X / Web Search", "پست‌های @CatilityCoin و @GemChaserSOL و بررسی HTTP وب‌سایت catility.lol", "https://x.com/CatilityCoin"],
]
write_table(ws24, ["نام منبع", "داده‌های استخراج‌شده", "آدرس / لینک"], src_rows, col_widths={1: 40, 2: 58, 3: 64}, link_cols={3})

# 25_Conclusions
ws25 = make_sheet("25_Conclusions", "جمع‌بندی نهایی و پاسخ به ۱۵ پرسش کلیدی موفقیت و شکست")
pnl_sol_s = float(bundle["creator_financials"][5]["amount_sol"])
pnl_usd_s = bundle["creator_financials"][5]["amount_usd"]
conc_rows = [
    ["۱. در زمان راه‌اندازی چه اتفاقی افتاد؟", "VERIFIED", "سازنده (CznPgJz4...) با ۲۲ SOL (تأمین‌شده ۱ ثانیه قبل از DUcZCJLj...) ۴۵.۰۷٪ عرضه را در تراکنش ایجاد خرید و ظرف ۴ دقیقه و ۲۸ ثانیه به PumpSwap مهاجرت کرد."],
    ["۲. تقاضای اولیه از کجا نشأت گرفت؟", "VERIFIED", "در منحنی پیوند یک نهنگ (Bwdh18...) $4,437.78 خرید؛ پس از مهاجرت ۳ کیف‌پول بزرگ (GhRBFg, 2s4dVj, 5evQFP) جمعاً $10,131 خریدند و پروتکل نیز $1,054 بازخرید کرد."],
    ["۳. چه میزان سرمایه واقعی وارد بازار شد؟", "VERIFIED", "خالص نقدینگی WSOL در مهاجرت ۶۷.۴۱ SOL (+ ۱۷.۵۸ SOL خزانه Boost) بود؛ کل حجم خرید کاربری ~$18K در ۲.۵ ساعت بود که تقریباً تمام آن توسط سازنده و نهنگ اول خارج شد."],
    ["۴. چه نسبتی از حجم به‌طور مستقل قابل تأیید بود؟", "VERIFIED", "۹۷.۱۷٪ از حجم ($36,167.73) سواپ‌های غیرپروتکلی و ۲.۸۳٪ ($1,054.22) بازخرید رسمی پروتکل بود؛ اما ۸۷.۰۶٪ کل حجم تنها در اختیار ۵ کیف‌پول بود."],
    ["۵. آیا فعالیت بازار توزیع گسترده‌ای داشت؟", "VERIFIED", "خیر. با وجود ۷۰۷ کیف‌پول یکتا، HHI=0.1848 و ۵ کیف‌پول برتر ۸۷.۰۶٪ حجم را ایجاد کردند؛ حدود ۶۹۵ کیف‌پول خرد معاملات بسیار کوچک داشتند."],
    ["۶. آیا گروه کوچکی بر معاملات مسلط بود؟", "VERIFIED", "بله. دو کیف‌پول (Bwdh18 با ۳۱.۳۶٪ و سازنده با ۱۴.۴۶٪) تنها برندگان اصلی بودند و همراه با ۳ خریدار بزرگ متضرر ۸۷.۰۶٪ کل حجم را تشکیل دادند."],
    ["۷. آیا معاملات پس از دوره اولیه ادامه یافت؟", "VERIFIED", "خیر. پس از فروش نهایی سازنده در ۱۹:۴۲ UTC، فعالیت تقریباً متوقف شد و در ساعت آخر قبل از قطع تنها ۳ تا ۶ تراکنش خرد ($27) رخ داد."],
    ["۸. چه بر سر نقدینگی آمد؟", "VERIFIED", "با وجود سوزاندن ۱۰۰٪ LP، به‌دلیل فروش سنگین توکن‌ها به استخر (۹۶۷.۸۹M توکن = ۹۹.۶۳٪ عرضه در استخر)، ذخیره SOL از ۸۴.۹۹ به ۰.۷۲۴ SOL ($87.09 متقارن / -۹۸.۹۳٪) سقوط کرد."],
    ["۹. سازنده تأیید شده چه درآمدی کسب کرد؟", "VERIFIED", f"فروش ناخالص ۶۷.۸۰۳۵ SOL ($4,065.95) در برابر هزینه خرید ۲۲.۰۰ SOL ($1,317.36) -> سود خالص تحقق‌یافته +{pnl_sol_s:.4f} SOL (+{D}{pnl_usd_s})."],
    ["۱۰. چه بخشی از درآمد سازنده از کارمزد رسمی بود؟", "VERIFIED", f"تنها {float(cr_fee_sol):.6f} SOL ({D}{float(cr_fee_usd):.2f}) معادل کمتر از ۰.۱۵٪ سود خالص سازنده؛ ۹۹.۸۵٪ سود از فروش توکن بود."],
    ["۱۱. آیا مشارکت‌کنندگان اولیه سود کردند یا زیان؟", "VERIFIED", "به‌شدت نامتقارن: Bwdh18 (+$2,796) و سازنده (+$2,749) سود کردند، اما ۳ خریدار بزرگ پس از مهاجرت مجموعاً -$4,912.49 زیان محقق‌شده ثبت کردند."],
    ["۱۲. چه شواهدی تداوم فعالیت را توضیح می‌دهد؟", "VERIFIED", "هیچ تداوم پایداری وجود نداشت؛ موج کوتاه ۱۰ دقیقه‌ای صرفاً ناشی از بازخرید پروتکل، خرید ۳ نهنگ و پروفایل پولی DEX Screener بود."],
    ["۱۳. چه شواهدی افت شدید فعالیت را توضیح می‌دهد؟", "VERIFIED", "۱) فروش ۴۹.۹۲ SOL سازنده در دقیقه ۴ پس از مهاجرت، ۲) خروج کامل سازنده به موجودی ۰، ۳) سقوط نقدینگی به ۰.۷۲۴ SOL، ۴) وب‌سایت ۴۰۴ و راه‌اندازی مجدد توکن تکراری توسط همین سازنده."],
    ["۱۴. چه حقایق مهمی همچنان نامشخص (UNKNOWN) است؟", "UNKNOWN", "هویت واقعی پشت DUcZCJLj و CznPgJz4، هزینه خارج‌اززنجیره تبلیغات @GemChaserSOL، و اینکه آیا Bwdh18 به‌صورت خارج‌اززنجیره با سازنده هماهنگ بوده یا خیر."],
    ["۱۵. کدام نتیجه‌گیری‌ها با داده بلاک‌چین اثبات می‌شوند؟", "VERIFIED", "مدل «راه‌اندازی سریالی و تخلیه سریع» (۱۶ توکن در یک روز)، سود +۲۰۸٪ سازنده از تخلیه ۴۵٪ عرضه، بی‌اثر بودن سوزاندن LP در برابر تخلیه ذخایر SOL، و تفکیک کامل ۲۹ بازخرید پروتکل."],
]
write_table(ws25, ["پرسش فارنزیک", "طبقه‌بندی اطمینان", "نتیجه‌گیری مستند به شواهد آن‌چین"], conc_rows, col_widths={1: 38, 2: 18, 3: 84})

# 26: Protocol_Boost_Analysis
ws26 = make_sheet("Protocol_Boost_Analysis", "تحلیل کامل بازخرید و سوزاندن پروتکل PumpSwap (init_boost & boost_buy_and_burn)")
pbr = bundle["protocol_boost_reconciliation"]
pb_sum_rows = [
    ["خزانه Boost (Boost Vault)", pbr["boost_vault"], "وضعیت فعلی: بسته‌شده (Closed) با موجودی ۰ Lamports"],
    ["مرجع خزانه (Boost Vault Authority)", pbr["boost_vault_authority"], "کنترل‌شده توسط برنامه PumpSwap AMM"],
    ["منبع تأمین مالی (Funding Source)", pbr["funding_source_account"], "حساب WSOL استخر PumpSwap در تراکنش مهاجرت"],
    ["تراکنش init_boost (8ce9215e845ac28f)", pbr["migration_tx_signature"], "۱۷.۵۸۴۵۰۵۲۹۸ WSOL ($1,053.49) تأمین مالی اولیه"],
    ["تعداد اجراهای boost_buy_and_burn (694406af000723a2)", pbr["boost_buy_and_burn_count"], "مجموع ۲۹ تراکنش خرید و سوزاندن مستقیم از استخر"],
    ["کل هزینه بازخرید پروتکل (SOL)", float(pbr["total_buyback_spent_sol"]), f"{D}{pbr['total_buyback_spent_usd']} | اختلاف تطبیق: {pbr['reconciliation_diff_lamports']} Lamports (تطبیق ۱۰۰٪)"],
    ["کل توکن‌های سوزانده شده (CATILITY)", float(pbr["total_tokens_burned"]), f"Raw: {pbr['total_tokens_burned_raw']} (معادل ۲.۸۵٪ کل عرضه اولیه ۱ میلیاردی)"],
    ["سهم بازخرید پروتکل از حجم کل / PumpSwap", f"{m['protocol_share_of_total_vol_pct']}% کل | {m['protocol_share_of_pumpswap_vol_pct']}% PumpSwap", "این مبلغ نه سرمایه سازنده است، نه هزینه تبلیغات و نه حجم ارگانیک کاربران"],
]
r26 = write_table(ws26, ["پارامتر پروتکل Boost", "مقدار تأیید شده", "توضیحات و تطبیق"], pb_sum_rows, start_row=3, freeze=False, auto_filter=False, col_widths={1: 42, 2: 52, 3: 58})
b_headers = ["ردیف", "زمان (UTC)", "اسلات", "نوع دستور", "Discriminator", "مقدار SOL (Lamports)", "مقدار SOL", "ارزش (USD)", "توکن سوزانده شده (Raw)", "توکن سوزانده شده", "امضای تراکنش", "لینک Solscan"]
b_rows = [[i, b["utc"], fint(b["slot"]), b["type"], b["discriminator"], fint(b["sol_lamports"]), fnum(b["sol_qty"]), fnum(b["usd_value"]), fint(b.get("tokens_burned_raw", 0)), fnum(b.get("tokens_burned", 0)), b["signature"], f"https://solscan.io/tx/{b['signature']}"] for i, b in enumerate(boost_evts, 1)]
write_table(ws26, b_headers, b_rows, start_row=r26 + 3, freeze=False, auto_filter=True, link_cols={12})

wb.save(OUT_XLSX)
print(f"SAVED Excel workbook: {OUT_XLSX} | Sheets ({len(wb.sheetnames)}): {wb.sheetnames}")
