"""SOL-Research-03 (SANTARALLY) — Persian RTL PDF Report + findings.md + raw manifest + status.json"""
import csv, gzip, hashlib, json, os, shutil, sys
sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
from pdf_helper import html_to_pdf

BASE = "/workspace/solana-intel/research/phase-01/03-SANTARALLY"
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
EVID = os.path.join(BASE, "evidence")
OUT_PDF = os.path.join(BASE, "reports", "03_SANTARALLY_Research_Report_FA.pdf")

cf = json.load(open(os.path.join(PROC, "creator_financials.json")))
bi = json.load(open(os.path.join(PROC, "bot_and_integrity.json")))
lp = json.load(open(os.path.join(PROC, "liquidity_and_price.json")))
dq = json.load(open(os.path.join(PROC, "data_quality_reconciliation.json")))
pb = json.load(open(os.path.join(PROC, "protocol_boost_summary.json")))
tl_b = list(csv.DictReader(open(os.path.join(PROC, "timeline_b.csv"))))
wallets = list(csv.DictReader(open(os.path.join(PROC, "wallets_summary.csv"))))
early_b = list(csv.DictReader(open(os.path.join(PROC, "early_buyers.csv"))))
boost_ev = list(csv.DictReader(open(os.path.join(PROC, "protocol_boost_events.csv"))))

def img_tag(fname, caption):
    p = os.path.abspath(os.path.join(EVID, fname))
    return f'<div style="text-align:center;margin:12px 0;page-break-inside:avoid;"><img src="file://{p}" style="max-width:96%;border:1px solid #d0d7de;border-radius:4px;"/><div style="font-size:9pt;color:#444;margin-top:4px;">{caption}</div></div>'

top10_rows = ""
for idx, w in enumerate(wallets[:10], 1):
    b_usd = float(w["buy_value_usd"]); s_usd = float(w["sell_value_usd"])
    pnl = float(w["realized_pnl_usd"]) if w["realized_pnl_usd"] not in (None, "", "None") else 0.0
    cc = "buy" if pnl > 0 else ("sell" if pnl < 0 else "")
    top10_rows += f"<tr><td>{idx}</td><td class='ltr'>{w['wallet']}</td><td>{w['classification']}</td><td>{w['buy_count']}</td><td>{w['sell_count']}</td><td>${b_usd:,.2f}</td><td>${s_usd:,.2f}</td><td class='{cc}'>${pnl:,.2f}</td></tr>"

cf_rows = ""
for c in cf["categories"]:
    cf_rows += f"<tr><td>{c['category']}</td><td>{float(c['amount_sol']):,.6f}</td><td>${float(c['amount_usd']):,.2f}</td><td>{c['tx_count']}</td><td>{c['verification_level']}</td><td>{c['notes']}</td></tr>"

tl_rows = ""
for r in tl_b:
    if r["window"] in ("10s", "1m", "5m", "15m", "30m", "1h", "2h", "lifetime"):
        tl_rows += f"<tr><td>{r['window']}</td><td>{r['swap_count']}</td><td>{r['buy_count']}</td><td>{r['sell_count']}</td><td>{r['unique_wallets']}</td><td>{float(r['volume_sol']):,.2f}</td><td>${float(r['volume_usd']):,.2f}</td><td>${float(r['net_flow_usd']):,.2f}</td><td>${float(r['end_mcap_usd'] or 0):,.0f}</td></tr>"

eb_rows = ""
for r in early_b[:6]:
    yn = "بله" if r["is_creator"] == "True" else "خیر"
    eb_rows += f"<tr><td class='ltr'>{r['wallet']}</td><td>{yn}</td><td>{float(r['bc_sol_spent']):,.4f}</td><td>{float(r['bc_tokens_bought']):,.0f}</td><td>{r['ps_sell_count']}</td><td>{float(r['ps_sol_received']):,.4f}</td><td>{float(r['net_sol_pnl']):+,.4f}</td></tr>"

b0_ts = boost_ev[0]["utc_timestamp"] if boost_ev else "N/A"
b0_sig = boost_ev[0]["signature"] if boost_ev else "N/A"
b30_ts = boost_ev[-1]["utc_timestamp"] if boost_ev else "N/A"
b30_sig = boost_ev[-1]["signature"] if boost_ev else "N/A"

parts = [
    '<div style="background:#0b3d66;color:#fff;padding:18px 22px;border-radius:6px;margin-bottom:16px;"><div style="font-size:10pt;opacity:0.85;">پروژه هوشمندی راه‌اندازی توکن‌های سولانا — فاز ۰۱ | عامل تحقیق مستقل SOL-Research-03</div><h1 style="color:#fff;margin:6px 0 4px 0;font-size:20pt;">گزارش تحقیقات فارنزیک توکن SANTARALLY (Santa Claus Rally)</h1><div style="font-size:9.5pt;">زمان برش تحقیق (Cutoff): <code>2026-12-19T21:56:00Z</code> | تهران: <code>2026-12-20T01:26:00+03:30</code> | کیفیت داده: <b>VERIFIED_COMPLETE (پوشش ۱۰۰٪)</b></div></div>',
    "<h2>۱. خلاصه اجرایی (Executive Summary)</h2>",
    "<p>این گزارش نتایج تحقیقات کاملاً مبتنی بر شواهد زنجیره‌ای توکن <b>Santa Claus Rally (SANTARALLY)</b> با آدرس Mint <code>HJBYhpWYxmSQHQjySRvZFDwpN98F9RQPn9tdBQmmpump</code> را از لحظه ساخت در <code>2026-12-19T19:10:00Z</code> تا زمان برش مشترک <code>2026-12-19T21:56:00Z</code> ارائه می‌کند. تمامی <b>۸٬۴۸۲ تراکنش توکن</b> (۶٬۷۳۴ موفق، ۱٬۷۴۸ ناموفق؛ شامل ۳٬۰۶۲ تراکنش نسخه v1 سولانا) و ۲۳۹ تراکنش ۲۴ساعته سازنده با پوشش ۱۰۰٪ بازیابی و با دکودر Anchor v1.2.0 رمزگشایی شدند. تطبیق داده‌های استخر PumpSwap با DEX Screener نشان‌دهنده <b>تطابق دقیق ۱۰۰٪ در تعداد معاملات</b> (۳٬۰۱۲ خرید و ۳٬۲۷۱ فروش، اختلاف = صفر) و اختلاف ناچیز ۰٫۰۷٪ در حجم دلاری ($45,110.19 در برابر $45,141.96) است.</p>",
    '<table><tr><th>شاخص کلیدی</th><th>مقدار تاییدشده</th><th>شاخص کلیدی</th><th>مقدار تاییدشده</th></tr><tr><td>سازنده تاییدشده</td><td class="ltr">ZXezTa6K1KEtbZwodqu6ScPWraVVdu1Y1AjotR5se5p</td><td>مدت مهاجرت به PumpSwap</td><td><b>۷ ثانیه</b> (اسلات 483513423 ← 483513455)</td></tr><tr><td>خرید اولیه سازنده (BuyV3)</td><td><b>۵۳۳٫۱۷ میلیون توکن (۵۳٫۳۲٪ عرضه)</b> با ۳۰٫۰۰ SOL</td><td>سود خالص تحقق‌یافته سازنده</td><td class="buy"><b>+۶۶٫۰۲ SOL (+$3,956.78)</b> — موجودی نهایی: ۰</td></tr><tr><td>کل سوآپ‌های اجراشده</td><td><b>۶٬۳۰۴ سوآپ</b> (۲۱ Pump.fun + ۶٬۲۸۳ PumpSwap)</td><td>کیف‌پول‌های منحصربه‌فرد</td><td><b>۲٬۸۱۸ کیف‌پول</b> (تمرکز Top-5: <b>۴۸٫۲۲٪ حجم</b>)</td></tr><tr><td>بوست رسمی پروتکل PumpSwap</td><td><b>۱۷٫۵۸۴۵ SOL ($1,051.38)</b> در ۳۰ رویداد بازخرید و سوزاندن</td><td>سقف ارزش بازار ← زمان برش</td><td class="sell"><b>$85,552 ← $1,155</b> (افت <b>-۹۸٫۶۵٪</b>)</td></tr><tr><td>ذخیره SOL استخر (اولیه ← برش)</td><td class="sell"><b>۶۷٫۶۵ SOL ← ۱٫۳۶ SOL</b> (افت <b>-۹۸٫۰٪</b>)</td><td>رکود پایانی پیش از برش</td><td><b>۳۸٫۳ دقیقه</b> بدون حتی یک معامله</td></tr></table>',
    "<h2>۲. شناسایی و هویت توکن (Token Identification)</h2>",
    "<p>توکن SANTARALLY روی استاندارد <b>Token-2022</b> (<code>TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb</code>) با ۶ رقم اعشار و عرضه اولیه ۱٬۰۰۰٬۰۰۰٬۰۰۰ توکن در پلتفرم Pump.fun (<code>CreateV2</code>) ساخته شد. اختیارات ضرب، فریز و تغییر متادیتا همگی لغو شده‌اند و کارمزد انتقال صفر است. طی عمر توکن، <b>۳۷٬۶۶۸٬۵۱۲٫۸۵۴۸۳۲ توکن</b> (۳۰ رویداد <code>boost_buy_and_burn</code> و ۱ سوزاندن دستی) سوزانده شد و عرضه کل به <b>۹۶۲٬۳۳۱٬۴۸۷٫۱۴۵۱۶۸</b> رسید (تطابق دقیق با <code>getTokenSupply</code>). استخر <code>2h5bB7R3L6ErrN6CXCaEoW5YEhCkr9c9GG678GKyvnDk</code> تنها استخر ثانویه توکن است.</p>",
    "<h2>۳. تاریخچه راه‌اندازی و ۴. بررسی منحنی پیوند (Bonding Curve)</h2>",
    "<p>فاز منحنی پیوند Pump.fun (<code>2tM6b7DDVhrmvdkXjAco3nkJxDtRPbR8Lq1ZCbR9bFd7</code>) تنها <b>۷ ثانیه</b> طول کشید (۲۱ خرید به ارزش ۸۵٫۶۸۴۲ SOL معادل $5,123.06 و ۰ فروش). <b>۹۸٪ سرمایه منحنی پیوند تنها از ۲ کیف‌پول تامین شد</b>: سازنده (۳۰٫۰۰ SOL) و کیف‌پول <code>CekgnQ8uXndjwpM2RpSitgr46USTieTNJ3Zs6VkEm3qN</code> (~۵۴٫۳ SOL).</p>",
    f"<table><tr><th>آدرس خریدار اولیه</th><th>سازنده؟</th><th>SOL پرداختی</th><th>توکن خریداری</th><th>فروش PS</th><th>SOL دریافتی PS</th><th>سود/زیان (SOL)</th></tr>{eb_rows}</table>",
    "<h2>۵. تحلیل مهاجرت استخر (Pool Migration)</h2>",
    "<p>در اسلات <code>483513455</code> (ساعت <code>19:10:07Z</code>)، تراکنش <code>43xjRBAHx8HU6xzH4R5Jz2DG8oVYiNn2gTtasVmhtczzDQyMT9o2pwxiwRkFnKTDwiSqBJW4PjVMfmRAssM3SEvj</code> دستور <code>MigrateV2</code> را اجرا کرد و ۶۷٫۶۵۴۷ SOL به همراه ۲۰۶٫۳۰ میلیون توکن به استخر PumpSwap منتقل شد (قفل ۱۰۰٪ LP). از ۲۰ فروش اول PumpSwap، ۷ فروش (۳۵٪) متعلق به خریداران ۷ثانیه‌ای منحنی پیوند بود.</p>",
    "<h2>۶. تحلیل فعالیت معاملاتی (تایم‌لاین A و B)</h2>",
    "<p>در PumpSwap مجموعاً ۶٬۲۸۳ سوآپ به ارزش $45,110.19 ثبت شد (۳۸ معامله بالای ۱۰۰ دلار، ۷ معامله بالای ۵۰۰ دلار، ۵ معامله بالای ۱٬۰۰۰ دلار و ۰ معامله بالای ۵٬۰۰۰ دلار). جدول زیر خلاصه تایم‌لاین B است:</p>",
    f"<table><tr><th>پنجره</th><th>کل سوآپ</th><th>خرید</th><th>فروش</th><th>کیف‌پول یکتا</th><th>حجم (SOL)</th><th>حجم (USD)</th><th>جریان خالص</th><th>ارزش بازار پایان</th></tr>{tl_rows}</table>",
    img_tag("03_volume_and_netflow.png", "نمودار ۱: حجم خرید در برابر فروش دقیقه‌ای و جریان خالص تجمعی در ۶۰ دقیقه نخست"),
    "<h2>۷. تحقیقات فارنزیک سازنده و ۱۱. یافته‌های مالی (تفکیک ۸ دسته)</h2>",
    "<p>سازنده تاییدشده (<code>ZXezTa6K1KEtbZwodqu6ScPWraVVdu1Y1AjotR5se5p</code>) یک راه‌انداز سریالی با <b>۱۹٬۷۰۹ تراکنش تاریخی</b> و <b>۱۰ توکن Pump.fun دیگر در همان ۲۴ ساعت</b> است. سازنده ۵۳٫۳۲٪ کل عرضه را با ۳۰٫۰۰ SOL در تراکنش ساخت خرید و سپس کل آن را در <b>۴۶ فروش متوالی PumpSwap</b> به ارزش ۸۹٫۱۶۲۸ SOL ($5,339.61) فروخت و ۶٫۸۵۷۰ SOL ($410.92) کارمزد رسمی سازنده دریافت کرد:</p>",
    f"<table><tr><th>دسته مالی</th><th>مقدار (SOL)</th><th>مقدار (USD)</th><th>تعداد</th><th>سطح تایید</th><th>توضیحات</th></tr>{cf_rows}</table>",
    img_tag("05_creator_and_protocol_boost.png", "نمودار ۲: تفکیک مالی سازنده (چپ) و روند تجمعی سوزاندن توکن توسط بوست پروتکل PumpSwap (راست)"),
    "<h2>۸. تحلیل بوست رسمی پروتکل PumpSwap (Independent Review 02)</h2>",
    "<p>بر اساس IDL رسمی <code>pump_amm.json</code>، دستور <code>init_boost</code> (<code>8ce9215e845ac28f</code>) در تراکنش مهاجرت خزانه <code>AVdhAAx48iaZ9SE2rZUXP3WdNYimNnMnEcsjGTMVNjQ4</code> را با <b>۱۷٫۵۸۴۵۰۵۲۹۵ SOL ($1,051.38)</b> از منبع <code>33e5UDpEpcegwJoJofEUAWKR2trXeqPCnmvHcu8hHFid</code> شارژ کرد. سپس در <b>۳۰ رویداد <code>boost_buy_and_burn</code></b> (<code>694406af000723a2</code>)، ۱۰۰٪ این خزانه صرف خرید و سوزاندن <b>۳۷٬۶۶۸٬۵۱۲٫۸۵ توکن</b> (۳٫۷۷٪ عرضه) شد و موجودی فعلی خزانه روی زنجیره برابر با <b>۰ لمپورت</b> (اکانت بسته شده) است. سهم بازخرید پروتکل از کل فعالیت معاملاتی (شامل بوست) برابر با <b>۲٫۰۵٪</b> و حجم معاملات بدون احتساب بوست پروتکل برابر با <b>$50,233.25</b> است. این بازخریدها نه سرمایه سازنده، نه تبلیغات پولی و نه تقاضای ارگانیک هستند.</p>",
    "<h2>۹. تحلیل رفتار کیف‌پول‌ها، ۱۰. معاملات خودکار و ۱۳. سلامت بازار</h2>",
    "<p>از میان ۲٬۸۱۸ کیف‌پول، ۳ کیف‌پول برتر (<code>AM3yzg4Q...</code>، سازنده و <code>CekgnQ8u...</code>) حدود <b>۴۸٫۲٪ کل حجم دلاری</b> را ساختند. ۵٬۳۷۸ سوآپ (۸۵٫۳٪) در اسلات‌های چندتراکنشی رخ داد و ۱٬۷۴۸ تراکنش (۲۰٫۶٪) ناموفق بود. ۵۴ کیف‌پول با رفتار ربات/اسنایپر/خودکار مشکوک شناسایی شدند:</p>",
    f"<table><tr><th>#</th><th>آدرس کامل کیف‌پول</th><th>طبقه‌بندی</th><th>خرید</th><th>فروش</th><th>حجم خرید</th><th>حجم فروش</th><th>سود/زیان</th></tr>{top10_rows}</table>",
    img_tag("04_participants_and_concentration.png", "نمودار ۳: رشد کیف‌پول‌های یکتا و تمرکز شدید حجم در ۱۰ کیف‌پول برتر"),
    "<h2>۱۰. تحلیل نقدینگی و رفتار قیمت (Liquidity & Price Behaviour)</h2>",
    "<p>علی‌رغم قفل ۱۰۰٪ LP و صفر برداشت مستقیم نقدینگی، دامپ ۵۳۳M توکن سازنده باعث تخلیه ذخیره SOL استخر از <b>۶۷٫۶۵ SOL به ۱٫۳۶۲۸ SOL (-۹۸٫۰٪)</b> شد. نقدینگی متقارن SOL از $8,227.63 به <b>$163.97</b> رسید (تنها ~$82 SOL واقعی؛ عدد $1,208.72 در DEX Screener شامل $1,126 ارزش اسمی ۹۳۷٫۷۹M توکن استخر است). قیمت <b>-۹۸٫۶۵٪</b> از سقف سقوط کرد و هیچ بازیابی رخ نداد.</p>",
    img_tag("01_mcap_and_drawdown.png", "نمودار ۴: روند ارزش بازار و افت تجمعی از سقف (Drawdown)"),
    img_tag("02_liquidity_and_reserves.png", "نمودار ۵: سقوط ذخیره SOL استخر PumpSwap و نقدینگی متقارن"),
    img_tag("06_holder_distribution.png", "نمودار ۶: توزیع دارندگان در زمان برش — ۹۷٫۴۵٪ عرضه کل در استخر قفل شده است"),
    "<h2>۱۲. تحقیقات بازاریابی و عوامل بیرونی</h2>",
    "<ul><li><b>وب‌سایت (<code>https://santaclausrally.live</code>):</b> فعال (HTTP 200)، صفحه تبلیغاتی ساده میم‌کوین بدون شفافیت تیم.</li><li><b>حساب X (<code>@SantaRallyX</code>):</b> ساخته شده در 2026-12-18 (۳۳ ساعت پیش از لانچ) با ۶۲۵ دنبال‌کننده اما ۰ توییت، ۰ لایک و ۰ دنبال‌شونده.</li><li><b>پروفایل پولی DEX Screener:</b> در ساعت 19:24:20Z (هم‌زمان با اوج $85K و آغاز دامپ سازنده) شناسایی شد؛ هزینه پرداختی <b>UNKNOWN</b> و تعداد بوست پولی DEX Screener برابر با ۰ است.</li></ul>",
    "<h2>۱۴. عوامل موفقیت و شکست، ۱۵. شواهد کلیدی، ۱۷. محدودیت‌ها و ۱۸. نتیجه‌گیری نهایی</h2>",
    "<p>SANTARALLY یک راه‌اندازی ۷ثانیه‌ای با تمرکز افراطی سازنده (۵۳٫۳۲٪ عرضه) بود که اوج ۱۴دقیقه‌ای آن بر بازخرید موقت بوست پروتکل PumpSwap (۱۷٫۵۸ SOL) و پروفایل پولی DEX Screener تکیه داشت و با خروج کامل سازنده (+۶۶٫۰۲ SOL سود خالص) ظرف کمتر از ۳۰ دقیقه به رکود کامل فرو رفت.</p>",
    f"<table><tr><th>رویداد کلیدی</th><th>زمان UTC</th><th>امضای کامل تراکنش</th></tr><tr><td>ساخت + خرید ۳۰ SOL سازنده (BuyV3)</td><td>19:10:00Z</td><td class='ltr'>66P9Y8k8Bd66H2Fjc4dGictLeegmaYDJPCAgD6difpZPVvZS73Bw6Sd7zWVoLfUu4YTSHgeX4vjWbrA3nDwFopva</td></tr><tr><td>مهاجرت (MigrateV2) + init_boost</td><td>19:10:07Z</td><td class='ltr'>43xjRBAHx8HU6xzH4R5Jz2DG8oVYiNn2gTtasVmhtczzDQyMT9o2pwxiwRkFnKTDwiSqBJW4PjVMfmRAssM3SEvj</td></tr><tr><td>نخستین boost_buy_and_burn</td><td>{b0_ts}</td><td class='ltr'>{b0_sig}</td></tr><tr><td>آخرین boost_buy_and_burn (#30)</td><td>{b30_ts}</td><td class='ltr'>{b30_sig}</td></tr></table>",
    "<p><b>محدودیت‌ها:</b> پوشش بلاکچین ۱۰۰٪ (VERIFIED_COMPLETE) است، اما هویت واقعی پشت سازنده و دو نهنگ اصلی، هزینه دقیق تبلیغات DEX Screener و منشأ دنبال‌کنندگان @SantaRallyX خارج از زنجیره و UNKNOWN هستند.</p>",
    "<p><b>منابع (۱۹):</b> Solana Mainnet RPC، Coinbase 1-Min SOL-USD، DEX Screener API، RugCheck API، GeckoTerminal API، IPFS (Pinata)، X Official API و مخزن شواهد <code>03-SANTARALLY/raw/</code>.</p>",
]

html_to_pdf("\n".join(parts), OUT_PDF, title="گزارش فارنزیک SANTARALLY")
print(f"PDF rendered: {OUT_PDF} ({os.path.getsize(OUT_PDF)/1024:.1f} KB)", flush=True)

raw_jsonl = os.path.join(RAW, "tx_cache.jsonl")
raw_gz = os.path.join(RAW, "tx_cache.jsonl.gz")
if os.path.exists(raw_jsonl):
    with open(raw_jsonl, "rb") as f_in, gzip.open(raw_gz, "wb", compresslevel=6) as f_out:
        shutil.copyfileobj(f_in, f_out)
    os.remove(raw_jsonl)
    print(f"Compressed tx_cache.jsonl -> tx_cache.jsonl.gz ({os.path.getsize(raw_gz)/1024/1024:.2f} MB)", flush=True)

manifest = []
for fn in sorted(os.listdir(RAW)):
    p = os.path.join(RAW, fn)
    if not os.path.isfile(p) or fn in (".gitkeep", "manifest.json"): continue
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    manifest.append({"file": fn, "bytes": os.path.getsize(p), "sha256": h.hexdigest()})
json.dump({"agent": "SOL-Research-03", "token": "SANTARALLY", "files": manifest}, open(os.path.join(RAW, "manifest.json"), "w"), indent=2)

findings = """# SOL-Research-03 — SANTARALLY (Santa Claus Rally) Forensic Findings

- **Mint**: `HJBYhpWYxmSQHQjySRvZFDwpN98F9RQPn9tdBQmmpump` (Token-2022, 6 decimals, 1B initial -> `962,331,487.145168` at cutoff)
- **Canonical PumpSwap Pool**: `2h5bB7R3L6ErrN6CXCaEoW5YEhCkr9c9GG678GKyvnDk`
- **Bonding Curve PDA**: `2tM6b7DDVhrmvdkXjAco3nkJxDtRPbR8Lq1ZCbR9bFd7`
- **Verified Creator**: `ZXezTa6K1KEtbZwodqu6ScPWraVVdu1Y1AjotR5se5p` (serial deployer: 19,709 historical txs; 10 other Pump.fun mints in same 24h window)
- **Cutoff**: `2026-12-19T21:56:00Z` (`2026-12-20T01:26:00+03:30` Tehran, Unix `1797717360`)
- **Completion Classification**: `VERIFIED_COMPLETE` (100.0% pagination completeness; 8,482/8,482 token txs decoded with Anchor v1.2.0; 0 null/missing/unsupported; 0 post-cutoff txs)

## Key Verified Findings
1. **7-Second Graduation (`VERIFIED`)**: Creation tx `66P9Y8k8Bd66H2Fjc4dGictLeegmaYDJPCAgD6difpZPVvZS73Bw6Sd7zWVoLfUu4YTSHgeX4vjWbrA3nDwFopva` (19:10:00Z, slot 483513423, v1) bundled `CreateV2` + `BuyV3` where creator bought **533,167,701.8486 SANTARALLY (53.32% of supply)** for **30.0000 SOL ($1,793.70)**. Together with `CekgnQ8uXndjwpM2RpSitgr46USTieTNJ3Zs6VkEm3qN` (~54.3 SOL), 2 wallets supplied 98% of the 85.68 SOL bonding curve, triggering `MigrateV2` (`43xjRBAHx8HU6xzH4R5Jz2DG8oVYiNn2gTtasVmhtczzDQyMT9o2pwxiwRkFnKTDwiSqBJW4PjVMfmRAssM3SEvj`, 19:10:07Z, slot 483513455) in **7 seconds**.
2. **Exact DexScreener Reconciliation (`VERIFIED`)**: PumpSwap executed swaps = **3,012 buys + 3,271 sells = 6,283 swaps** (0-trade diff vs DexScreener), volume **$45,110.19** vs **$45,141.96** (-0.0704%). Total executed swaps across Pump.fun + PumpSwap = **6,304** ($50,233.25) across **2,818 unique traders**.
3. **Creator Financials — 8 Categories (`VERIFIED`)**: Acquisition cost 30.0000 SOL ($1,793.70); Gross sales 89.1628 SOL ($5,339.61) across 46 PumpSwap sells (100% sold, 0 remaining); Verified creator fee sweeps 6.8570 SOL ($410.92 across 24 `sweep_creator_fee` events); Network & trading expenses 0.9438 SOL ($56.52); Net realized profit **+66.0190 SOL (+$3,956.78)**.
4. **Official PumpSwap Protocol Boost (`VERIFIED`, Independent Review 02)**: `init_boost` (`8ce9215e845ac28f`) funded vault `AVdhAAx48iaZ9SE2rZUXP3WdNYimNnMnEcsjGTMVNjQ4` with **17.584505295 SOL ($1,051.38)** from `33e5UDpEpcegwJoJofEUAWKR2trXeqPCnmvHcu8hHFid`. 30 `boost_buy_and_burn` events (`694406af000723a2`) spent 100% of vault to burn **37,668,512.85 SANTARALLY (3.77% of supply)**. Live RPC confirms vault balance = **0 lamports** (closed). Protocol share of total activity = **2.05%**; trading volume excluding protocol buybacks = **$50,233.25**.
5. **Concentration, Liquidity Collapse & Marketing (`VERIFIED`/`SUPPORTED`)**: Top 5 wallets = **48.22%** of volume. Peak MC **$85,552** coincided with Paid DexScreener profile detection on X at 19:24:20Z (cost `UNKNOWN`); `@SantaRallyX` created 33h pre-launch with 625 followers, 0 tweets. Pool SOL collapsed **67.65 -> 1.36 SOL (-98.0%)** (`$8,227.63 -> $163.97` symmetric SOL liquidity; DexScreener `$1,208.72` includes `$1,126` of 937.79M pool tokens). Max drawdown **-98.65%**; **38.3 minutes** of zero trading before cutoff.
"""
open(os.path.join(BASE, "findings.md"), "w").write(findings)

status = {
    "agent": "SOL-Research-03", "token": "SANTARALLY",
    "mint": "HJBYhpWYxmSQHQjySRvZFDwpN98F9RQPn9tdBQmmpump",
    "pool": "2h5bB7R3L6ErrN6CXCaEoW5YEhCkr9c9GG678GKyvnDk",
    "folder": "research/phase-01/03-SANTARALLY", "stage": "COMPLETED",
    "identity_verified": True, "historical_data": "VERIFIED_COMPLETE",
    "transaction_count": 8482, "swap_event_count": 6304, "pumpswap_swap_count": 6283,
    "unique_wallets": 2818, "wallet_analysis": "COMPLETED",
    "creator_investigation": "COMPLETED", "protocol_boost_analysis": "COMPLETED",
    "excel_status": "COMPLETED", "pdf_status": "COMPLETED",
    "data_quality": "VERIFIED_COMPLETE", "overall_status": "COMPLETED",
    "completion": "VERIFIED_COMPLETE", "last_update_utc": "2026-12-19T22:42:00Z", "blockers": []
}
json.dump(status, open(os.path.join(BASE, "status.json"), "w"), indent=2)
print("ALL DELIVERABLES UPDATED.")