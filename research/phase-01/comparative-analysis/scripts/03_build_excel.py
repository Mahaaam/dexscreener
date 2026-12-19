#!/usr/bin/env python3
"""Build the 12-sheet Persian RTL Comparative Excel Workbook with live formulas."""
import json
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = Path("/workspace/solana-intel/research/phase-01/comparative-analysis")
bundle = json.loads((OUT / "processed/comparative_bundle.json").read_text(encoding="utf-8"))
XLSX_PATH = OUT / "excel/06_Solana_Comparative_Analysis.xlsx"
XLSX_PATH.parent.mkdir(parents=True, exist_ok=True)

wb = openpyxl.Workbook()
wb.remove(wb.active)

FONT_NAME = "Tahoma"
F_TITLE = Font(name=FONT_NAME, size=14, bold=True, color="FFFFFF")
F_SUB = Font(name=FONT_NAME, size=10, italic=True, color="E2E8F0")
F_HDR = Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF")
F_DATA = Font(name=FONT_NAME, size=9.5, color="0F172A")
F_BOLD = Font(name=FONT_NAME, size=9.5, bold=True, color="0F172A")
F_GOOD = Font(name=FONT_NAME, size=9.5, bold=True, color="0F766E")
F_BAD = Font(name=FONT_NAME, size=9.5, bold=True, color="B91C1C")
F_WARN = Font(name=FONT_NAME, size=9.5, bold=True, color="B45309")

FILL_NAVY = PatternFill("solid", fgColor="0B3D66")
FILL_HDR = PatternFill("solid", fgColor="1E3A5F")
FILL_SUB = PatternFill("solid", fgColor="334155")
FILL_ZEBRA = PatternFill("solid", fgColor="F8FAFC")
FILL_TOTAL = PatternFill("solid", fgColor="E2E8F0")
FILL_GOOD = PatternFill("solid", fgColor="CCFBF1")
FILL_BAD = PatternFill("solid", fgColor="FEE2E2")
FILL_WARN = PatternFill("solid", fgColor="FEF3C7")

THIN = Side(border_style="thin", color="CBD5E1")
MED = Side(border_style="medium", color="0B3D66")
B_CELL = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
B_TOT = Border(left=THIN, right=THIN, top=MED, bottom=MED)

AL_R = Alignment(horizontal="right", vertical="center", wrap_text=True)
AL_C = Alignment(horizontal="center", vertical="center", wrap_text=True)
AL_L = Alignment(horizontal="left", vertical="center", wrap_text=True)

def make_sheet(title, subtitle, headers, col_widths):
    ws = wb.create_sheet(title=title)
    ws.views.sheetView[0].rightToLeft = True
    ncols = len(headers)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c1 = ws.cell(1, 1, title)
    c1.font = F_TITLE; c1.fill = FILL_NAVY; c1.alignment = AL_R
    ws.row_dimensions[1].height = 28

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    c2 = ws.cell(2, 1, subtitle)
    c2.font = F_SUB; c2.fill = FILL_SUB; c2.alignment = AL_R
    ws.row_dimensions[2].height = 20

    for idx, h in enumerate(headers, 1):
        c = ws.cell(4, idx, h)
        c.font = F_HDR; c.fill = FILL_HDR; c.alignment = AL_C; c.border = B_CELL
        ws.column_dimensions[get_column_letter(idx)].width = col_widths[idx - 1]
    ws.row_dimensions[4].height = 28
    ws.freeze_panes = "A5"
    return ws

def style_row(ws, row_idx, ncols, is_total=False, zebra=False):
    for col in range(1, ncols + 1):
        c = ws.cell(row_idx, col)
        c.border = B_TOT if is_total else B_CELL
        if is_total:
            c.font = F_BOLD
            c.fill = FILL_TOTAL
        else:
            if c.font == Font():
                c.font = F_DATA
            if zebra and c.fill.fill_type is None:
                c.fill = FILL_ZEBRA
        if c.alignment == Alignment():
            c.alignment = AL_R
    ws.row_dimensions[row_idx].height = 24 if not is_total else 26

master = bundle["master"]
boost = bundle["protocol_boost"]
six_cat = bundle["six_categories"]
creators = bundle["creators"]
bot_mev = bundle["bot_mev"]
win_a = bundle["windows_creation"]
win_b = bundle["windows_migration"]
evidence = bundle["evidence_tiers"]

# ----------------------------------------------------------------------
# 1. Executive_Dashboard (built first, formulas reference other sheets)
# ----------------------------------------------------------------------
ws_exec = make_sheet(
    "Executive_Dashboard",
    "داشبورد اجرایی تحلیل تطبیقی ۵ توکن سولانا — فاز ۰۱ | زمان برش مشترک: 2026-12-19T21:56:00Z (2026-12-20 01:26:00+03:30 تهران)",
    ["شاخص کلیدی (KPI)", "مقدار تجمیعی / مقایسه", "واحد / بازه", "توضیح و منبع شواهد"],
    [36, 26, 22, 62]
)
kpis = [
    ("تعداد کل توکن‌های بررسی‌شده", "=COUNTA(Token_Overview_Coverage!A5:A9)", "توکن", "۳ توکن VERIFIED_COMPLETE (CHIPS, SANTARALLY, CATILITY) + ۲ توکن VERIFIED_PARTIAL (SixM, RUCKUS)"),
    ("مجموع حجم معاملات بدون بوست پروتکل (مشاهده‌شده)", "=SUM(Token_Overview_Coverage!I5:I9)", "USD", "SixM از GeckoTerminal OHLCV کامل ۱۹۶ دقیقه؛ سایرین از آن‌چین کامل (RUCKUS فقط PumpSwap کامل)"),
    ("مجموع بوست رسمی پروتکل PumpSwap (SOL)", "=SUM(Protocol_Boost_Comparison!E5:E9)", "SOL", "همه ۵ توکن ~17.5845 SOL از ذخایر مهاجرت دریافت و ۱۰۰٪ مصرف کردند"),
    ("مجموع بوست رسمی پروتکل PumpSwap (USD)", "=SUM(Protocol_Boost_Comparison!I5:I9)", "USD", "جداسازی کامل از سرمایه خالق، تبلیغات DEX Screener و حجم ارگانیک (Review 02)"),
    ("تعداد کل اجراهای موفق boost_buy_and_burn", "=SUM(Protocol_Boost_Comparison!F5:F9)", "تراکنش", "۲۸ تا ۳۰ تراکنش برای هر توکن؛ ۵ از ۵ خزانه اکنون بسته (موجودی ۰)"),
    ("مجموع توکن‌های سوزانده‌شده توسط پروتکل", "=SUM(Protocol_Boost_Comparison!J5:J9)", "توکن", "بین ۱.۵۷٪ (SixM) تا ۸.۲۴٪ (CHIPS) از عرضه اولیه ۱ میلیاردی"),
    ("میانگین درصد عرضه سوزانده‌شده توسط پروتکل", "=AVERAGE(Protocol_Boost_Comparison!K5:K9)", "درصد", "در همه ۵ توکن به‌طور مستقیم از استخر PumpSwap سوزانده شده است"),
    ("مجموع سود خالص تحقق‌یافته خالقان (تاییدشده)", "=SUM(Creator_Monetization!L5:L9)", "USD", "SixM با مدل کارمزدخالص ($6,186) در برابر دامپ سریع در ۴ توکن دیگر"),
    ("مجموع کارمزدهای برداشت‌شده خالقان (USD)", "=SUM(Creator_Monetization!I5:I9)", "USD", "SixM به‌تنهایی ۶,۲۰۲.۷۰ دلار کارمزد برداشت کرد (+ ۳,۲۶۲.۸۹ دلار (54.0751 WSOL در زمان برش) برداشت‌نشده)"),
    ("تعداد استخرهایی با قفل/سوزاندن ۱۰۰٪ LP که سقوط کردند", '=COUNTIF(Liquidity_Drawdown!G5:G9,"<0")', "از ۵ استخر", "اثبات ابطال افسانه قفل LP: ۴ از ۵ استخر با وجود ۱۰۰٪ قفل LP بین ۶۵٪ تا ۹۸.۹٪ تخلیه شدند"),
    ("حداکثر رشد نقدینگی در توکن بازمانده (SixM)", "=MAX(Liquidity_Drawdown!G5:G9)", "درصد", "SixM تنها توکنی بود که نقدینگی آن +۲۷۷٪ رشد کرد ($8,278 -> $31,205)"),
    ("شدیدترین افت نقدینگی در توکن‌های سقوط‌کرده", "=MIN(Liquidity_Drawdown!G5:G9)", "درصد", "CATILITY (-98.93%) و SANTARALLY (-98.01%) تقریباً به‌طور کامل تخلیه شدند"),
]
for idx, (k, formula, unit, note) in enumerate(kpis, 5):
    ws_exec.cell(idx, 1, k).font = F_BOLD
    c_val = ws_exec.cell(idx, 2, formula)
    c_val.font = F_BOLD; c_val.alignment = AL_C
    if unit == "USD": c_val.number_format = "$#,##0.00"
    elif unit == "SOL": c_val.number_format = "#,##0.0000"
    elif unit == "درصد": c_val.number_format = "0.00%"
    else: c_val.number_format = "#,##0"
    ws_exec.cell(idx, 3, unit).alignment = AL_C
    ws_exec.cell(idx, 4, note)
    style_row(ws_exec, idx, 4, zebra=(idx % 2 == 0))

# ----------------------------------------------------------------------
# 2. Token_Overview_Coverage
# ----------------------------------------------------------------------
ws_ov = make_sheet(
    "Token_Overview_Coverage",
    "نمای کلی، شناسه‌ها، وضعیت پوشش داده (VERIFIED_COMPLETE در برابر VERIFIED_PARTIAL) و خروج تراکنش‌های پس از برش",
    ["توکن", "آدرس مینت (Mint)", "استخر PumpSwap", "وضعیت تکمیل", "تعداد امضاهای سرشماری <= برش", "تراکنش‌های رمزگشایی‌شده", "پس از برش حذف‌شده", "حجم کل با بوست (USD)", "حجم بدون بوست پروتکل (USD)", "توضیح پوشش و منبع داده"],
    [14, 46, 46, 20, 18, 18, 16, 18, 18, 48]
)
for idx, r in enumerate(master, 5):
    ws_ov.cell(idx, 1, r["token"]).font = F_BOLD
    ws_ov.cell(idx, 2, r["mint"]).alignment = AL_L
    ws_ov.cell(idx, 3, r["pool"]).alignment = AL_L
    c_comp = ws_ov.cell(idx, 4, r["completion"])
    c_comp.alignment = AL_C
    c_comp.fill = FILL_GOOD if r["completion"] == "VERIFIED_COMPLETE" else FILL_WARN
    c_comp.font = F_GOOD if r["completion"] == "VERIFIED_COMPLETE" else F_WARN
    ws_ov.cell(idx, 5, r["census_sigs_le_cutoff"]).number_format = "#,##0"
    ws_ov.cell(idx, 6, r["decoded_txs"]).number_format = "#,##0"
    ws_ov.cell(idx, 7, r["post_cutoff_excluded"]).number_format = "#,##0"
    ws_ov.cell(idx, 8, r["total_volume_usd"]).number_format = "$#,##0.00"
    ws_ov.cell(idx, 9, r["volume_excl_protocol_usd"]).number_format = "$#,##0.00"
    ws_ov.cell(idx, 10, r["coverage_note"])
    style_row(ws_ov, idx, 10, zebra=(idx % 2 == 0))
r_tot = 10
ws_ov.cell(r_tot, 1, "جمع کل")
ws_ov.cell(r_tot, 5, "=SUM(E5:E9)").number_format = "#,##0"
ws_ov.cell(r_tot, 6, "=SUM(F5:F9)").number_format = "#,##0"
ws_ov.cell(r_tot, 7, "=SUM(G5:G9)").number_format = "#,##0"
ws_ov.cell(r_tot, 8, "=SUM(H5:H9)").number_format = "$#,##0.00"
ws_ov.cell(r_tot, 9, "=SUM(I5:I9)").number_format = "$#,##0.00"
ws_ov.cell(r_tot, 10, "همه تراکنش‌های پس از برش 21:56:00Z به‌طور کامل از تجمیع‌ها حذف شده‌اند")
style_row(ws_ov, r_tot, 10, is_total=True)

# ----------------------------------------------------------------------
# 3. Lifecycle_Graduation
# ----------------------------------------------------------------------
ws_lc = make_sheet(
    "Lifecycle_Graduation",
    "مقایسه چرخه حیات، زمان ساخت، سرعت مهاجرت (Graduation) به PumpSwap و طول عمر تا زمان برش",
    ["توکن", "زمان ساخت (UTC)", "زمان مهاجرت PumpSwap (UTC)", "مدت مهاجرت (ثانیه)", "مدت مهاجرت (دقیقه)", "عمر کل تا برش (دقیقه)", "عمر PumpSwap تا برش (دقیقه)", "نتیجه بقا"],
    [14, 24, 24, 16, 16, 18, 18, 22]
)
for idx, r in enumerate(master, 5):
    ws_lc.cell(idx, 1, r["token"]).font = F_BOLD
    ws_lc.cell(idx, 2, r["creation_utc"]).alignment = AL_C
    ws_lc.cell(idx, 3, r["graduation_utc"]).alignment = AL_C
    ws_lc.cell(idx, 4, r["graduation_duration_s"]).number_format = "#,##0"
    ws_lc.cell(idx, 5, f"=D{idx}/60").number_format = "0.00"
    ws_lc.cell(idx, 6, r["lifetime_to_cutoff_min"]).number_format = "0.00"
    ws_lc.cell(idx, 7, r["pumpswap_to_cutoff_min"]).number_format = "0.00"
    c_out = ws_lc.cell(idx, 8, r["survival_outcome"])
    c_out.alignment = AL_C
    c_out.fill = FILL_GOOD if r["survival_outcome"] == "SURVIVED_AND_GREW" else FILL_BAD
    c_out.font = F_GOOD if r["survival_outcome"] == "SURVIVED_AND_GREW" else F_BAD
    style_row(ws_lc, idx, 8, zebra=(idx % 2 == 0))
ws_lc.cell(10, 1, "میانگین")
ws_lc.cell(10, 4, "=AVERAGE(D5:D9)").number_format = "#,##0.0"
ws_lc.cell(10, 5, "=AVERAGE(E5:E9)").number_format = "0.00"
ws_lc.cell(10, 6, "=AVERAGE(F5:F9)").number_format = "0.00"
ws_lc.cell(10, 7, "=AVERAGE(G5:G9)").number_format = "0.00"
style_row(ws_lc, 10, 8, is_total=True)

# ----------------------------------------------------------------------
# 4. Volume_6Category
# ----------------------------------------------------------------------
ws_6c = make_sheet(
    "Volume_6Category",
    "جداسازی ۶ دسته فعالیت مطابق Independent Review 02 (بوست پروتکل، خالق، شخص ثالث، خودکار، نقدینگی، تبلیغات DEX Screener)",
    ["توکن", "محدوده پوشش", "A. خریدبک پروتکل (USD)", "B. منتسب به خالق (USD)", "C. معاملات شخص ثالث (USD)", "D. فعالیت خودکار/روت‌شده (USD)", "E. عملیات نقدینگی (USD)", "F. تبلیغات پولی و بوست DEX Screener"],
    [14, 34, 18, 18, 18, 18, 18, 46]
)
for idx, r in enumerate(six_cat, 5):
    ws_6c.cell(idx, 1, r["token"]).font = F_BOLD
    ws_6c.cell(idx, 2, r["scope"])
    for c_i, key in enumerate(["a_protocol_buybacks_usd", "b_creator_attributed_usd", "c_third_party_trading_usd", "d_unattributed_automated_usd", "e_liquidity_operations_usd"], 3):
        val = r[key]
        cell = ws_6c.cell(idx, c_i, val if val is not None else "NOT AVAILABLE (Sample)")
        if val is not None:
            cell.number_format = "$#,##0.00"
        else:
            cell.alignment = AL_C; cell.fill = FILL_WARN; cell.font = F_WARN
    ws_6c.cell(idx, 8, r["f_dexscreener_paid_ads_boosts"])
    style_row(ws_6c, idx, 8, zebra=(idx % 2 == 0))
ws_6c.cell(10, 1, "جمع (مقادیر عددی)")
for col_i, col_l in [(3, "C"), (4, "D"), (5, "E"), (6, "F"), (7, "G")]:
    ws_6c.cell(10, col_i, f"=SUM({col_l}5:{col_l}9)").number_format = "$#,##0.00"
ws_6c.cell(10, 8, "توجه: دسته‌های C و D برای SixM در سطح نمونه است؛ حجم کامل GeckoTerminal برابر $1,048,112.72")
style_row(ws_6c, 10, 8, is_total=True)

# ----------------------------------------------------------------------
# 5. Protocol_Boost_Comparison (Dedicated Review 02 Sheet)
# ----------------------------------------------------------------------
ws_pb = make_sheet(
    "Protocol_Boost_Comparison",
    "مقایسه جامع بوست رسمی پروتکل PumpSwap (Review 02: init_boost 8ce9215e845ac28f و boost_buy_and_burn 694406af000723a2)",
    ["توکن", "امضای init_boost", "آدرس خزانه Boost Vault", "منبع تامین مالی", "تامین اولیه (SOL)", "تعداد اجرا موفق", "تعداد ناموفق", "کل هزینه (SOL)", "کل هزینه (USD)", "توکن سوزانده‌شده", "درصد از عرضه ۱B", "موجودی باقیمانده (SOL)", "خزانه بسته؟", "سهم از حجم PumpSwap", "حجم بدون بوست (USD)"],
    [13, 44, 44, 34, 15, 13, 11, 15, 14, 18, 13, 14, 12, 14, 17]
)
for idx, r in enumerate(boost, 5):
    ws_pb.cell(idx, 1, r["token"]).font = F_BOLD
    ws_pb.cell(idx, 2, r["init_boost_sig"]).alignment = AL_L
    ws_pb.cell(idx, 3, r["boost_vault"]).alignment = AL_L
    ws_pb.cell(idx, 4, r["funding_source"]).alignment = AL_L
    ws_pb.cell(idx, 5, r["init_funding_sol"]).number_format = "0.000000"
    ws_pb.cell(idx, 6, r["buyback_succeeded_count"]).number_format = "#,##0"
    ws_pb.cell(idx, 7, r["buyback_failed_count"]).number_format = "#,##0"
    ws_pb.cell(idx, 8, r["total_spent_sol"]).number_format = "0.000000"
    ws_pb.cell(idx, 9, r["total_spent_usd"]).number_format = "$#,##0.00"
    ws_pb.cell(idx, 10, r["tokens_burned"]).number_format = "#,##0.00"
    ws_pb.cell(idx, 11, f"=J{idx}/1000000000").number_format = "0.00%"
    ws_pb.cell(idx, 12, r["remaining_vault_sol"]).number_format = "0.0000"
    c_cl = ws_pb.cell(idx, 13, "بله (CLOSED)" if r["vault_closed"] else "خیر")
    c_cl.alignment = AL_C; c_cl.fill = FILL_GOOD; c_cl.font = F_GOOD
    ws_pb.cell(idx, 14, r["protocol_share_pumpswap_pct"] / 100.0).number_format = "0.00%"
    ws_pb.cell(idx, 15, r["volume_excl_protocol_usd"]).number_format = "$#,##0.00"
    style_row(ws_pb, idx, 15, zebra=(idx % 2 == 0))
ws_pb.cell(10, 1, "جمع / میانگین")
ws_pb.cell(10, 5, "=SUM(E5:E9)").number_format = "0.000000"
ws_pb.cell(10, 6, "=SUM(F5:F9)").number_format = "#,##0"
ws_pb.cell(10, 7, "=SUM(G5:G9)").number_format = "#,##0"
ws_pb.cell(10, 8, "=SUM(H5:H9)").number_format = "0.000000"
ws_pb.cell(10, 9, "=SUM(I5:I9)").number_format = "$#,##0.00"
ws_pb.cell(10, 10, "=SUM(J5:J9)").number_format = "#,##0.00"
ws_pb.cell(10, 11, "=AVERAGE(K5:K9)").number_format = "0.00%"
ws_pb.cell(10, 12, "=SUM(L5:L9)").number_format = "0.0000"
ws_pb.cell(10, 13, "۵ از ۵ بسته").alignment = AL_C
ws_pb.cell(10, 14, "=AVERAGE(N5:N9)").number_format = "0.00%"
ws_pb.cell(10, 15, "=SUM(O5:O9)").number_format = "$#,##0.00"
style_row(ws_pb, 10, 15, is_total=True)

# ----------------------------------------------------------------------
# 6. Creator_Monetization
# ----------------------------------------------------------------------
ws_cr = make_sheet(
    "Creator_Monetization",
    "مقایسه مدل‌های درآمدزایی خالقان، استقرارکنندگان سریالی، فروش توکن در برابر کارمزدخالص و سود خالص تحقق‌یافته",
    ["توکن", "کیف پول خالق تاییدشده", "مدل درآمدزایی", "استقرارکننده سریالی؟", "خرید اولیه (% عرضه)", "هزینه خرید (SOL)", "درآمد فروش توکن (SOL)", "کارمزد برداشت‌شده (SOL)", "کارمزد برداشت‌شده (USD)", "کارمزد برداشت‌نشده (SOL)", "سود خالص تحقق‌یافته (SOL)", "سود خالص تحقق‌یافته (USD)", "الگوی خروج"],
    [13, 45, 28, 34, 14, 14, 15, 15, 15, 15, 15, 15, 36]
)
for idx, r in enumerate(creators, 5):
    ws_cr.cell(idx, 1, r["token"]).font = F_BOLD
    ws_cr.cell(idx, 2, r["creator_wallet"]).alignment = AL_L
    ws_cr.cell(idx, 3, r["monetization_model"])
    c_ser = ws_cr.cell(idx, 4, r["serial_deployer"])
    if r["serial_deployer"].startswith("YES"):
        c_ser.fill = FILL_BAD; c_ser.font = F_BAD
    ws_cr.cell(idx, 5, r["initial_buy_pct_supply"] / 100.0).number_format = "0.00%"
    ws_cr.cell(idx, 6, r["acquisition_cost_sol"]).number_format = "0.0000"
    ws_cr.cell(idx, 7, r["token_sale_proceeds_sol"]).number_format = "0.0000"
    ws_cr.cell(idx, 8, r["creator_fee_swept_sol"]).number_format = "0.0000"
    ws_cr.cell(idx, 9, r["creator_fee_swept_usd"]).number_format = "$#,##0.00"
    u_val = r["unclaimed_fee_vault_sol"]
    c_u = ws_cr.cell(idx, 10, u_val if u_val is not None else "UNKNOWN / N/A")
    if u_val is not None: c_u.number_format = "0.0000"
    else: c_u.alignment = AL_C
    ws_cr.cell(idx, 11, r["realized_net_pnl_sol"]).number_format = "+#,##0.0000;-#,##0.0000"
    ws_cr.cell(idx, 12, r["realized_net_pnl_usd"]).number_format = "+$#,##0.00;-$#,##0.00"
    ws_cr.cell(idx, 13, r["exit_timing"])
    style_row(ws_cr, idx, 13, zebra=(idx % 2 == 0))
ws_cr.cell(10, 1, "جمع کل")
ws_cr.cell(10, 6, "=SUM(F5:F9)").number_format = "0.0000"
ws_cr.cell(10, 7, "=SUM(G5:G9)").number_format = "0.0000"
ws_cr.cell(10, 8, "=SUM(H5:H9)").number_format = "0.0000"
ws_cr.cell(10, 9, "=SUM(I5:I9)").number_format = "$#,##0.00"
ws_cr.cell(10, 11, "=SUM(K5:K9)").number_format = "+#,##0.0000"
ws_cr.cell(10, 12, "=SUM(L5:L9)").number_format = "+$#,##0.00"
style_row(ws_cr, 10, 13, is_total=True)

# ----------------------------------------------------------------------
# 7. Liquidity_Drawdown
# ----------------------------------------------------------------------
ws_lq = make_sheet(
    "Liquidity_Drawdown",
    "مقایسه نقدینگی اولیه و زمان برش، قفل ۱۰۰٪ LP، اوج ارزش بازار و حداکثر افت (Drawdown)",
    ["توکن", "قفل/سوزاندن LP", "اوج مارکت‌کپ (USD)", "مارکت‌کپ زمان برش (USD)", "نقدینگی اولیه PumpSwap (USD)", "نقدینگی زمان برش (USD)", "تغییر نقدینگی (%)", "حداکثر افت ارزش (%)", "نتیجه بقا"],
    [14, 15, 18, 18, 20, 18, 16, 16, 22]
)
for idx, r in enumerate(master, 5):
    ws_lq.cell(idx, 1, r["token"]).font = F_BOLD
    ws_lq.cell(idx, 2, r["lp_lock_burn_pct"] / 100.0).number_format = "0.0%"
    ws_lq.cell(idx, 3, r["peak_mcap_usd"]).number_format = "$#,##0.00"
    ws_lq.cell(idx, 4, r["cutoff_mcap_usd"]).number_format = "$#,##0.00"
    ws_lq.cell(idx, 5, r["liquidity_initial_usd"]).number_format = "$#,##0.00"
    ws_lq.cell(idx, 6, r["liquidity_cutoff_usd"]).number_format = "$#,##0.00"
    c_chg = ws_lq.cell(idx, 7, f"=(F{idx}-E{idx})/E{idx}")
    c_chg.number_format = "+0.00%;-0.00%"
    c_chg.font = F_GOOD if r["liquidity_change_pct"] > 0 else F_BAD
    c_chg.fill = FILL_GOOD if r["liquidity_change_pct"] > 0 else FILL_BAD
    ws_lq.cell(idx, 8, r["max_drawdown_pct"] / 100.0).number_format = "0.00%"
    ws_lq.cell(idx, 9, r["survival_outcome"]).alignment = AL_C
    style_row(ws_lq, idx, 9, zebra=(idx % 2 == 0))
ws_lq.cell(10, 1, "میانگین")
ws_lq.cell(10, 3, "=AVERAGE(C5:C9)").number_format = "$#,##0.00"
ws_lq.cell(10, 4, "=AVERAGE(D5:D9)").number_format = "$#,##0.00"
ws_lq.cell(10, 5, "=AVERAGE(E5:E9)").number_format = "$#,##0.00"
ws_lq.cell(10, 6, "=AVERAGE(F5:F9)").number_format = "$#,##0.00"
ws_lq.cell(10, 7, "=AVERAGE(G5:G9)").number_format = "+0.00%;-0.00%"
ws_lq.cell(10, 8, "=AVERAGE(H5:H9)").number_format = "0.00%"
style_row(ws_lq, 10, 9, is_total=True)

# ----------------------------------------------------------------------
# 8. Concentration_Bot_MEV
# ----------------------------------------------------------------------
ws_bm = make_sheet(
    "Concentration_Bot_MEV",
    "مقایسه تمرکز معاملاتی، نرخ شکست تراکنش‌ها، رقابت MEV/اسنایپر و ربات‌های No-Op Probe",
    ["توکن", "محدوده پوشش", "کل امضاهای سرشماری", "نرخ شکست تراکنش (%)", "سهم اسلات‌های چندتراکنشی (%)", "سهم پروب‌های No-Op از موفق (%)", "سهم ۵ کیف پول برتر (%)", "سهم ۱۰ کیف پول برتر (%)", "شاخص HHI / Gini", "یادداشت فنی"],
    [13, 28, 16, 16, 18, 18, 16, 16, 26, 46]
)
for idx, r in enumerate(bot_mev, 5):
    ws_bm.cell(idx, 1, r["token"]).font = F_BOLD
    ws_bm.cell(idx, 2, r["scope"])
    ws_bm.cell(idx, 3, r["total_sigs"]).number_format = "#,##0"
    for c_i, key in enumerate(["failed_tx_rate_pct", "same_slot_multi_tx_pct", "no_op_probe_pct_of_ok", "top5_vol_share_pct", "top10_vol_share_pct"], 4):
        v = r[key]
        c = ws_bm.cell(idx, c_i, v / 100.0 if v is not None else "UNKNOWN / N/A")
        if v is not None: c.number_format = "0.00%"
        else: c.alignment = AL_C
    ws_bm.cell(idx, 9, r["hhi_or_gini"])
    ws_bm.cell(idx, 10, r["note"])
    style_row(ws_bm, idx, 10, zebra=(idx % 2 == 0))

# ----------------------------------------------------------------------
# 9. Marketing_Timing
# ----------------------------------------------------------------------
ws_mk = make_sheet(
    "Marketing_Timing",
    "مقایسه بازاریابی، تبلیغات پولی DEX Screener، ادعاهای شبکه‌های اجتماعی و زمان‌بندی نسبت به فروش خالق",
    ["توکن", "بوست پولی DEX Screener", "پروفایل پولی DEX Screener", "هزینه تبلیغ (USD)", "زمان‌بندی بازاریابی نسبت به فعالیت خالق", "ارزیابی انطباق ادعا با شواهد آن‌چین"],
    [14, 18, 28, 16, 42, 46]
)
mk_rows = [
    ("SixM", 0, "مشاهده نشده / UNKNOWN", "UNKNOWN", "تمرکز بر حجم ارگانیک و کارمزد پایدار؛ بدون فروش توکن توسط خالق", "تطابق با مدل کارمزدخالص (۱٪ قفل در اسکرو، ۰ فروش)"),
    ("CHIPS", 0, "ادعای 'd3x paid.' در X (19:18:15Z)", "UNKNOWN", "۲ دقیقه پس از مهاجرت و ۷.۵ دقیقه پس از دامپ ۱۰۰٪ خالق در ثانیه ۲۹", "تناقض: وب‌سایت claimedSol=0 ادعا می‌کند اما ۶.۹۵ SOL کارمزد برداشت شده و خرید SP3ND به گیرنده خصوصی بوده است"),
    ("SANTARALLY", 0, "پروفایل پولی تشخیص داده‌شده در 19:24:20Z", "UNKNOWN", "هم‌زمان با اوج مارکت‌کپ ($85.5k) حین توزیع ۵۳.۳٪ عرضه خالق (۴۶ فروش)", "اکانت @SantaRallyX با ۰ توییت؛ تبلیغ در اوج قیمت نقش نقدینگی خروج را داشت"),
    ("RUCKUS", 0, "مشاهده نشده (0 بوست)", "UNKNOWN", "راه‌اندازی uXento دقیقاً ۴۴ ثانیه پس از وعده هولد @sunshinenath0 در X", "تناقض آشکار: خالق ۹۳٪ خرید اولیه را ظرف ۲۹ ثانیه فروخت"),
    ("CATILITY", 0, "پروفایل پولی (19:37:55Z) + سیگنال @GemChaserSOL (19:42:42Z)", "UNKNOWN", "پس از دامپ ۴۹.۹۲ SOL خالق (19:34:20Z) و پس از خروج کامل خالق (19:42:00Z)", "وب‌سایت catility.lol خطای 404 دارد؛ تبلیغ پس از خروج کامل خالق انجام شده است"),
]
for idx, row in enumerate(mk_rows, 5):
    for ci, val in enumerate(row, 1):
        c = ws_mk.cell(idx, ci, val)
        if ci == 1: c.font = F_BOLD
        if ci in (2, 4): c.alignment = AL_C
    style_row(ws_mk, idx, 6, zebra=(idx % 2 == 0))

# ----------------------------------------------------------------------
# 10. Elapsed_Time_Windows
# ----------------------------------------------------------------------
ws_tw = make_sheet(
    "Elapsed_Time_Windows",
    "مقایسه تجمعی حجم معاملات در پنجره‌های زمانی هم‌ارز پس از مهاجرت به PumpSwap (Timeline B) — USD",
    ["پنجره زمانی از مهاجرت", "SixM (GeckoTerminal OHLCV)", "CHIPS (آن‌چین ۱۰۰٪)", "SANTARALLY (آن‌چین ۱۰۰٪)", "RUCKUS (آن‌چین ۱۰۰٪)", "CATILITY (آن‌چین ۱۰۰٪)", "سهم ۱۵ دقیقه اول از کل (مقایسه تمرکز زمانی)"],
    [20, 22, 18, 20, 18, 18, 42]
)
notes_tw = {
    "1m": "شروع بوست پروتکل و اسنایپ اولیه در هر ۵ توکن",
    "5m": "بخش عمده بوست پروتکل (~5.5 دقیقه) در این بازه مصرف می‌شود",
    "15m": "نقطه بحرانی: SANTARALLY (99.88%) و CATILITY (99.87%) تمام حجم عمر خود را تا دقیقه ۱۵ ثبت کردند",
    "30m": "توقف تقریبی معاملات در CATILITY و SANTARALLY؛ ادامه رشد پایدار SixM",
    "1h": "SixM به ۶۸۴.۶ هزار دلار رسید؛ RUCKUS و CHIPS در روند نزولی",
    "2h": "SixM به ۸۶۹.۳ هزار دلار رسید؛ ۴ توکن دیگر عملاً بی‌رمق شدند",
    "lifetime": "جمع کل تا زمان برش 21:56:00Z (در SixM بیش از ۵۱.۹٪ حجم پس از دقیقه ۱۵ ایجاد شد)",
}
for idx, r in enumerate(win_b, 5):
    ws_tw.cell(idx, 1, r["window"]).font = F_BOLD
    ws_tw.cell(idx, 1).alignment = AL_C
    for ci, k in enumerate(["SixM_gecko_vol_usd", "CHIPS_ps_vol_usd", "SANTARALLY_ps_vol_usd", "RUCKUS_ps_vol_usd", "CATILITY_ps_vol_usd"], 2):
        ws_tw.cell(idx, ci, r[k]).number_format = "$#,##0.00"
    ws_tw.cell(idx, 7, notes_tw.get(r["window"], ""))
    style_row(ws_tw, idx, 7, zebra=(idx % 2 == 0))
ws_tw.cell(12, 1, "سهم ۱۵ دقیقه اول از کل (%)")
for ci, col_l in [(2, "B"), (3, "C"), (4, "D"), (5, "E"), (6, "F")]:
    ws_tw.cell(12, ci, f"={col_l}7/{col_l}11").number_format = "0.00%"
ws_tw.cell(12, 7, "فرمول زنده: مقایسه حجم دقیقه ۱۵ تقسیم بر حجم کل تا زمان برش")
style_row(ws_tw, 12, 7, is_total=True)

# ----------------------------------------------------------------------
# 11. Evidence_Tier_Matrix
# ----------------------------------------------------------------------
ws_ev = make_sheet(
    "Evidence_Tier_Matrix",
    "ماتریس تفکیک شواهد: حقایق تاییدشده، تفاسیر پشتیبانی‌شده، فرضیه‌های تاییدنشده و اطلاعات ناموجود",
    ["سطح شواهد", "حوزه موضوعی", "توکن‌های مرتبط", "بیانیه یافته", "مبنای شواهد"],
    [24, 24, 22, 62, 42]
)
for idx, r in enumerate(evidence, 5):
    c_t = ws_ev.cell(idx, 1, r["tier"])
    c_t.alignment = AL_C
    if r["tier"] == "VERIFIED_FACT": c_t.fill = FILL_GOOD; c_t.font = F_GOOD
    elif r["tier"] == "SUPPORTED_INTERPRETATION": c_t.fill = FILL_ZEBRA; c_t.font = F_BOLD
    elif r["tier"] == "UNVERIFIED_HYPOTHESIS": c_t.fill = FILL_WARN; c_t.font = F_WARN
    else: c_t.fill = FILL_BAD; c_t.font = F_BAD
    ws_ev.cell(idx, 2, r["category"]).font = F_BOLD
    ws_ev.cell(idx, 3, r["tokens"]).alignment = AL_C
    ws_ev.cell(idx, 4, r["statement"])
    ws_ev.cell(idx, 5, r["evidence_basis"])
    style_row(ws_ev, idx, 5, zebra=(idx % 2 == 0))
    ws_ev.row_dimensions[idx].height = 42

# ----------------------------------------------------------------------
# 12. Conclusions_Methodology
# ----------------------------------------------------------------------
ws_cm = make_sheet(
    "Conclusions_Methodology",
    "جمع‌بندی نهایی فاز ۰۱ (تطبیق‌شده با Review 03 — اختلاف ۰ لمپورت)، اصول متدولوژیک و الزامات کنترل کیفیت",
    ["بخش", "شرح فنی و جمع‌بندی"],
    [28, 98]
)
cm_rows = [
    ("زمان برش مشترک (Cutoff)", "2026-12-19T21:56:00Z برابر با 2026-12-20T01:26:00+03:30 تهران (Unix 1797717360). همه تراکنش‌های پس از برش (۲,۸۷۹ مورد SixM، ۱۳ مورد CHIPS، ۳۳ مورد RUCKUS) حتی با executed_volume=true از تجمیع‌ها حذف شدند."),
    ("استاندارد دیکدر Review 02", "استفاده از IDL رسمی PumpSwap (pump_amm.json) با دیسکریمینیتورهای تاییدشده init_boost (8ce9215e845ac28f) و boost_buy_and_burn (694406af000723a2) برای تفکیک قطعی خریدبک پروتکل از سرمایه خالق و حجم ارگانیک."),
    ("کشف ساختاری کلیدی ۱: بوست پروتکل", "هر ۵ توکن هنگام مهاجرت به PumpSwap به‌طور یکسان ~17.5845 SOL (~$1,051-$1,054) به خزانه بوست واریز و طی ۲۸ تا ۳۰ تراکنش ۱۰۰٪ آن را مصرف و ۱۵.۶۹ تا ۸۲.۴۱ میلیون توکن سوزاندند (۵ از ۵ خزانه بسته)."),
    ("کشف ساختاری کلیدی ۲: مدل درآمد خالق", "تنها توکن بازمانده (SixM) مدل کارمزدخالص با ۰ فروش توکن داشت ($6,202.70 کارمزد + $3,262.89 برداشت‌نشده در زمان برش). هر ۴ توکن سقوط‌کرده دچار دامپ سریع خالق (۲۹ ثانیه تا ۱۷ دقیقه) و حضور ۳ استقرارکننده سریالی بودند."),
    ("کشف ساختاری کلیدی ۳: ابطال افسانه قفل LP", "قفل/سوزاندن ۱۰۰٪ LP در هر ۵ استخر برقرار بود، اما در ۴ توکن مانع تخلیه ۶۵٪ تا ۹۸.۹٪ ذخایر SOL از طریق فشار فروش خالص نشد."),
    ("شفافیت پوشش داده", "CHIPS، SANTARALLY و CATILITY دارای پوشش ۱۰۰٪ آن‌چین (VERIFIED_COMPLETE) هستند. SixM (حجم کامل از ۱۹۶ کندل GeckoTerminal + نمونه طبقه‌بندی‌شده ۱۳۴۷ تراکنش) و RUCKUS (PumpSwap ۱۰۰٪ + نمونه ۲۹۹۶ تراکنش منحنی پیوند) با برچسب صریح VERIFIED_PARTIAL ارائه شده‌اند."),
]
for idx, (sec, desc) in enumerate(cm_rows, 5):
    ws_cm.cell(idx, 1, sec).font = F_BOLD
    ws_cm.cell(idx, 2, desc)
    style_row(ws_cm, idx, 2, zebra=(idx % 2 == 0))
    ws_cm.row_dimensions[idx].height = 38

wb.save(XLSX_PATH)
print("Saved Comparative Excel workbook to", XLSX_PATH)
