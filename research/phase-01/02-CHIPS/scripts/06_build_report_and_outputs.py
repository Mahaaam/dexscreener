#!/usr/bin/env python3
"""Step 6: Generate Persian RTL PDF Report (19 sections + 10 charts), findings.md, summary.json, status.json."""
import csv, json, os, sys, time
from datetime import datetime, timezone

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
import pdf_helper

t0 = time.time()
BASE = "/workspace/solana-intel/research/phase-01/02-CHIPS"
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
EVID = os.path.join(BASE, "evidence")
PDF_OUT = os.path.join(BASE, "reports", "02_CHIPS_Research_Report_FA.pdf")
os.makedirs(os.path.dirname(PDF_OUT), exist_ok=True)

rq = json.load(open(os.path.join(PROC, "reconciliation_and_quality.json")))
cf = json.load(open(os.path.join(PROC, "creator_forensics.json")))
pb = json.load(open(os.path.join(PROC, "protocol_boost_summary.json")))
rug = json.load(open(os.path.join(RAW, "rugcheck.json")))
tl_a = list(csv.DictReader(open(os.path.join(PROC, "timeline_a.csv"))))
tl_b = list(csv.DictReader(open(os.path.join(PROC, "timeline_b.csv"))))
boost_evs = list(csv.DictReader(open(os.path.join(PROC, "protocol_boost_events.csv"))))

def img_tag(fname, caption):
    p = os.path.abspath(os.path.join(EVID, fname))
    return f"<figure style='margin:10px 0;text-align:center;page-break-inside:avoid'><img src='file://{p}' style='max-width:96%;border:1px solid #ddd;border-radius:4px'><figcaption style='font-size:8.5pt;color:#444;margin-top:4px'>{caption}</figcaption></figure>"

ib = pb["init_boost"]
mig = rq["migration_tx"]

tl_rows_html = ""
for r_a, r_b in zip(tl_a, tl_b):
    tl_rows_html += f"<tr><td>{r_a['window']}</td><td>{r_a['swap_count']}</td><td>&#36;{r_a['volume_usd']}</td><td>{r_a['unique_wallets']}</td><td>{r_b['swap_count']}</td><td>&#36;{r_b['volume_usd']}</td><td>{r_b['unique_wallets']}</td></tr>"

th_html = ""
for k in ["gte_0", "gte_10", "gte_50", "gte_100", "gte_500", "gte_1000", "gte_5000"]:
    t = rq["thresholds"][k]
    th_html += f"<tr><td>&ge; &#36;{t['threshold_usd']:,}</td><td>{t['swap_count']:,}</td><td class='buy'>{t['buy_count']:,}</td><td class='sell'>{t['sell_count']:,}</td><td>&#36;{float(t['volume_usd']):,.2f}</td><td>{float(t['volume_sol']):,.2f}</td><td>{t['unique_wallets']:,}</td></tr>"

cf_html = ""
for c in cf["categories"]:
    cf_html += f"<tr><td class='ltr'>{c['category']}</td><td>{float(c['amount_sol']):,.6f}</td><td>&#36;{float(c['amount_usd']):,.2f}</td><td>{c['tx_count']}</td><td>{c['verification_level']}</td><td>{c['notes']}</td></tr>"

mi_html = ""
cat_fa = {
    "PROTOCOL_CONTROLLED_BUYBACK": "۱. خرید و سوزاندن تحت کنترل پروتکل (PumpSwap Boost)",
    "CREATOR_ATTRIBUTED": "۲. تراکنش‌های منتسب به خالق و خزانه",
    "THIRD_PARTY_TRADING": "۳. معاملات اشخاص ثالث (مستقل/مستقیم)",
    "UNATTRIBUTED_AUTOMATED_OR_ROUTED": "۴. فعالیت خودکار / مسیریابی‌شده / هم‌اسلات",
    "LIQUIDITY_OPERATION": "۵. عملیات نقدینگی و مهاجرت",
    "OTHER_NON_SWAP": "۶. سایر رویدادهای غیرسواپ (کارمزد، انتقال، ایجاد)",
}
for k, lbl in cat_fa.items():
    st = rq["activity_categories"].get(k, {"count": 0, "sol": "0", "usd": "0"})
    mi_html += f"<tr><td>{lbl}</td><td>{st['count']:,}</td><td>{float(st['sol']):,.4f}</td><td>&#36;{float(st['usd']):,.2f}</td></tr>"

body_html = f"""
<div style='background:#0b3d66;color:#fff;padding:18px 20px;border-radius:6px;margin-bottom:14px'>
  <h1 style='color:#fff;margin:0 0 6px 0;font-size:19pt'>گزارش پژوهش فارنزیک مستقل — توکن CHIPS (فاز ۰۱)</h1>
  <div style='font-size:10pt;opacity:0.95'>عامل پژوهشی: <b>SOL-Research-02</b> | نسخه اسکیما: <b>v1.2.0</b> (منطبق با بازبینی‌های مستقل ۰۱ و ۰۲) | وضعیت پوشش: <b>VERIFIED_COMPLETE (۱۰۰.۰۰٪)</b></div>
  <div style='font-size:9pt;margin-top:6px'>زمان برش مشترک پژوهش: <span class='ltr'>2026-12-19T21:56:00Z</span> (تهران: <span class='ltr'>2026-12-20T01:26:00+03:30</span> | Unix <span class='ltr'>1797717360</span>)</div>
</div>

<h2>۱. خلاصه اجرایی (Executive Summary)</h2>
<p>توکن <b>CHIPS</b> با استاندارد <b>SPL Token-2022</b> در ساعت <span class='ltr'>19:10:44 UTC</span> (۲۲:۴۰:۴۴ به وقت تهران) روز ۱۹ دسامبر ۲۰۲۶ روی پلتفرم <b>Pump.fun</b> توسط کیف‌پول خالق تاییدشده <code class='ltr'>6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o</code> ایجاد شد و پس از تنها <b>۵ دقیقه و ۵۷ ثانیه</b> (۳۵۷ ثانیه) در ساعت <span class='ltr'>19:16:41 UTC</span> به استخر <b>PumpSwap</b> (<code class='ltr'>q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a</code>) مهاجرت کرد. این پژوهش با استخراج <b>۱۰۰.۰۰٪</b> از ۲۵٬۹۴۹ تراکنش موفق پیش از زمان برش (و سرشماری کامل ۵۴٬۳۱۳ امضای یکتا با ۰ خطا و ۰ دیسکریمیناتور ناشناخته) پنج یافته محوری را به‌صورت آن‌چین اثبات می‌کند:</p>
<ul>
  <li><b>خروج ۲۹ ثانیه‌ای خالق (VERIFIED):</b> خالق در تراکنش ایجاد، ۳۴٬۶۱۲٬۹۰۳.۲۳ توکن (۳.۴۶٪ عرضه) را با هزینه ۱.۰۰ SOL خریداری کرد، در همان اسلات کارمزد خالق را به پیکربندی <code class='ltr'>FeeSharingConfig</code> منتقل نمود و تنها <b>۲۷ تا ۲۹ ثانیه پس از ایجاد</b>، ۱۰۰٪ سهم خود را از طریق مسیریاب GMGN در دو تراکنش به مبلغ ۴.۱۷۴۷ SOL خالص فروخت (سود تحقق‌یافته خالص <b>+۳.۱۴۲۱ SOL</b> معادل <b>+187.87 USD</b>، بازده +۳۰۴٪).</li>
  <li><b>خرید و سوزاندن تحت کنترل پروتکل (VERIFIED — بازبینی ۰۲):</b> در تراکنش مهاجرت، پروتکل Pump.fun مبلغ <b>۱۷.۵۸۴۵۰۶ SOL</b> (1,050.85 USD) از وجوه منحنی پیوند را به خزانه <b>PumpSwap Protocol Boost</b> (<code class='ltr'>8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d</code>) هدایت کرد. این خزانه طی ۵ دقیقه و ۲۶ ثانیه (۱۹:۱۶:۴۳ تا ۱۹:۲۲:۰۹ UTC) از طریق <b>۳۰ تراکنش <code class='ltr'>boost_buy_and_burn</code></b> به‌طور کامل تخلیه شد (موجودی فعلی آن‌چین: <b>0 SOL / 0 WSOL</b>)، <b>۸۲٬۴۰۸٬۲۰۷.۰۷ CHIPS</b> (۸.۲۴٪ عرضه اولیه) را سوزاند و ۱.۴۹٪ از حجم PumpSwap را تشکیل داد. این خریدها نه سرمایه‌گذاری خالق و نه تقاضای ارگانیک بودند.</li>
  <li><b>غلبه ترافیک ربات‌های MEV (VERIFIED):</b> از ۵۴٬۳۱۳ امضای پیش از برش، <b>۲۸٬۳۶۴ تراکنش (۵۲.۲٪) ناموفق</b> و <b>۲۰٬۱۶۷ تراکنش موفق دیگر (۷۷.۷٪ موفق‌ها) کاوشگر بی‌اثر ربات‌های آربیتراژ (No-Op Probes)</b> بودند. تعداد کل سواپ‌های واقعی تاییدشده ۵٬۷۲۱ عدد (۵٬۶۹۱ بدون خرید پروتکل) به حجم کل <b>131,093.59 USD</b> (130,041.07 USD بدون پروتکل) در میان ۱٬۴۱۳ کیف‌پول یکتا بود.</li>
  <li><b>افت شدید نقدینگی و قیمت (VERIFIED):</b> پس از اوج ارزش بازار <b>34,041.64 USD</b> در ۱۹:۱۷:۰۷ UTC (۲۶ ثانیه پس از مهاجرت)، قیمت تا لحظه برش افت حداکثری <b>-۹۴.۹۱٪</b> را تجربه کرد و ذخیره SOL استخر PumpSwap از <b>۷۹.۱۷ SOL</b> (9,463 USD) به <b>۹.۴۲ SOL</b> (1,137 USD، افت ۸۸.۱٪) سقوط نمود.</li>
  <li><b>روایت بازاریابی در برابر واقعیت آن‌چین (SUPPORTED):</b> پروژه با وب‌سایت شفاف <code class='ltr'>weshipchips.fun</code> و وعده ارسال چیپس به NVIDIA HQ معرفی شد و در ۱۹:۱۸:۱۵ UTC پرداخت پروفایل DEX Screener (<i>d3x paid</i>) را اعلام کرد؛ با این حال تا لحظه برش کارمزد ادعایی خالق در وب‌سایت <code class='ltr'>claimedSol=0</code> بوده و تنها یک سفارش ۲۱.۷۵ USDC از محل واریز دستی ۰.۵۰۶ SOL برای «گیرنده شخصی در سانتاکلارا» (و نه دفتر NVIDIA) ثبت شده است.</li>
</ul>

<h2>۲. شناسایی و هویت توکن (Token Identification)</h2>
<table>
  <tr><th>ویژگی</th><th>مقدار تاییدشده آن‌چین</th><th>وضعیت اعتبار</th></tr>
  <tr><td>نام / نماد / برنامه توکن</td><td>CHIPS / CHIPS / <code class='ltr'>TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb</code> (Token-2022)</td><td>ONCHAIN_VERIFIED</td></tr>
  <tr><td>آدرس مینت (Mint)</td><td class='ltr'>EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump</td><td>ONCHAIN_VERIFIED</td></tr>
  <tr><td>اعشار / عرضه اولیه / عرضه برش</td><td>6 اعشار | 1,000,000,000.000000 اولیه | <b>917,591,515.734068</b> در برش (تطابق ۱۰۰٪ با RPC)</td><td>ONCHAIN_VERIFIED</td></tr>
  <tr><td>اختیارات Mint / Freeze / Metadata</td><td>هر سه لغوشده (Revoked / Immutable)؛ بدون کارمزد انتقال (Transfer Fee = 0)</td><td>ONCHAIN_VERIFIED</td></tr>
  <tr><td>استخر رسمی و استخرهای فرعی</td><td>رسمی: PumpSwap <code class='ltr'>q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a</code> | فرعی: Meteora <code class='ltr'>27MGSbZM...</code> (نقدینگی 0.39 USD)</td><td>ONCHAIN_VERIFIED</td></tr>
  <tr><td>امتیاز RugCheck</td><td>Score: {rug.get('score')} (Normalised: {rug.get('score_normalised')}/100)</td><td>API_REPORTED</td></tr>
</table>

<h2>۳. تاریخچه کامل راه‌اندازی و خطوط زمانی A و B</h2>
<p>خط زمانی A از لحظه ایجاد توکن (<span class='ltr'>19:10:44 UTC</span>) و خط زمانی B از لحظه ایجاد استخر PumpSwap (<span class='ltr'>19:16:41 UTC</span>) محاسبه شده‌اند. جدول زیر عملکرد تجمعی هر ۱۴ پنجره زمانی را نمایش می‌دهد:</p>
<table>
  <tr><th>بازه</th><th>سواپ (A)</th><th>حجم دلار (A)</th><th>کیف‌پول (A)</th><th>سواپ (B: PumpSwap)</th><th>حجم دلار (B)</th><th>کیف‌پول (B)</th></tr>
  {tl_rows_html}
</table>

<h2>۴. بررسی فاز پیش از مهاجرت — منحنی پیوند Pump.fun</h2>
<p>در طول ۵ دقیقه و ۵۷ ثانیه فعالیت منحنی پیوند (<code class='ltr'>GFxEJS3njhzXW3nBstugP2JaJpdjAB5t6F41QxzhDoMk</code>)، مجموعاً <b>۲٬۲۴۸ سواپ تاییدشده</b> (۱٬۳۳۳ خرید و ۹۱۵ فروش) به حجم <b>60,428.18 USD</b> (۱٬۰۱۰.۷۷ SOL) ثبت شد. نکته فنی مهم در بازیابی آن‌چین این بود که دستورهای فروش منحنی پیوند (<code class='ltr'>sell / sell_v2 / sell_v3</code>) انتقال SOL را مستقیماً با تغییر لامپورت و بدون CPI به SystemProgram انجام می‌دهند که در پارسر ما با دقت لامپورت کامل بازیابی شدند. در ۱۰ ثانیه اول پس از ایجاد، {rq['first10s_swap_count']} سواپ انجام شد و منحنی با جذب خالص ۹۶.۷۷ SOL به تکمیل رسید.</p>

<h2>۵. تحلیل مهاجرت استخر به PumpSwap</h2>
<p>در اسلات <b>۴۸۳۵۱۵۲۶۷</b> (<span class='ltr'>19:16:41 UTC</span>، تراکنش <code class='ltr'>{mig['signature']}</code>)، دستور <code class='ltr'>MigrateV2</code> مبلغ <b>۹۶.۷۷۴۰۲۲ SOL</b> را از منحنی پیوند خارج کرد: <b>۷۹.۱۷۴۵۱۶ SOL</b> به‌همراه <b>۱۸۱٬۷۳۵٬۰۵۰.۷۵ CHIPS</b> وارد استخر PumpSwap شد (نقدینگی اولیه <b>9,462.94 USD</b>، قیمت اولیه 0.00002603 USD، ارزش بازار اولیه 26,034.77 USD) و هم‌زمان <b>۱۷.۵۸۴۵۰۶ SOL</b> از طریق <code class='ltr'>init_boost</code> به خزانه Boost پروتکل واریز گردید.</p>

<h2>۶. تحلیل فعالیت معاملاتی و توزیع آستانه‌های دلاری</h2>
<table>
  <tr><th>آستانه دلاری</th><th>تعداد سواپ</th><th>خرید</th><th>فروش</th><th>حجم (USD)</th><th>حجم (SOL)</th><th>کیف‌پول یکتا</th></tr>
  {th_html}
</table>
{img_tag("10_usd_thresholds.png", "نمودار ۱: توزیع تعداد سواپ و حجم دلاری در آستانه‌های اندازه معامله")}

<h2>۷. تحلیل اختصاصی PumpSwap Protocol Boost (بازبینی مستقل ۰۲)</h2>
<p>بر اساس IDL رسمی <code class='ltr'>pump_amm.json</code>، دو دستور <code class='ltr'>init_boost</code> (دیسکریمیناتور <code class='ltr'>8ce9215e845ac28f</code>) و <code class='ltr'>boost_buy_and_burn</code> (دیسکریمیناتور <code class='ltr'>694406af000723a2</code>) به‌طور کامل شناسایی و راستی‌آزمایی شدند:</p>
<ul>
  <li><b>تامین مالی اولیه:</b> در تراکنش مهاجرت <code class='ltr'>{ib['signature']}</code>، مبلغ دقیق <b>۱۷.۵۸۴۵۰۵۸۰۳ SOL</b> (1,050.85 USD) از منحنی پیوند به خزانه <code class='ltr'>8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d</code> (حساب WSOL: <code class='ltr'>3nux5AHJAPBfKGafDDGTMHh89zyqQQkB3f8MUWfZbken</code>) واریز شد. این وجوه بخشی از مکانیک پروتکل است و نباید به‌عنوان سرمایه‌گذاری خالق یا تبلیغ پولی تلقی شود.</li>
  <li><b>اجراهای خرید و سوزاندن:</b> دقیقاً <b>۳۰ تراکنش</b> بین <span class='ltr'>{pb['first_boost_utc']}</span> تا <span class='ltr'>{pb['last_boost_utc']}</span> (۵ دقیقه و ۲۶ ثانیه) انجام شد که <b>۱۷.۵۸۴۵۰۶ SOL</b> (1,052.55 USD) هزینه کرد و <b>۸۲٬۴۰۸٬۲۰۷.۰۶۷۶۲۹ CHIPS</b> (۸.۲۴۰۸٪ عرضه اولیه) را سوزاند.</li>
  <li><b>موجودی باقی‌مانده آن‌چین:</b> استعلام مستقیم RPC تایید کرد که موجودی فعلی خزانه برابر با <b>0 SOL و 0 WSOL</b> است (تخلیه ۱۰۰.۰۰٪).</li>
  <li><b>تفکیک حجم:</b> سهم خرید پروتکل معادل <b>۱.۴۹٪</b> از حجم PumpSwap و <b>۰.۸۰٪</b> از حجم کل است. حجم معاملات <b>بدون احتساب خرید پروتکل</b> برابر با <b>69,612.89 USD</b> در PumpSwap (۳٬۴۴۳ سواپ) و <b>130,041.07 USD</b> در کل چرخه عمر (۵٬۶۹۱ سواپ) است.</li>
</ul>
{img_tag("07_protocol_boost_buybacks.png", "نمودار ۲: ۳۰ اجرای BoostBuyAndBurn پروتکل PumpSwap (SOL مصرف‌شده و میلیون CHIPS سوزانده‌شده)")}

<h2>۸. تحقیقات فارنزیک خالق و کیف‌پول‌های مرتبط</h2>
<p>کیف‌پول خالق <code class='ltr'>6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o</code> در کل تاریخچه خود تنها ۱۶۶ امضا (۱۰ موفق و ۱۵۶ ناموفق) دارد که ۱۰۰٪ تراکنش‌های موفق آن بررسی شد: دریافت ۱.۴۹۱۵ SOL در ۱۸:۵۹:۱۶ UTC از <code class='ltr'>iGdFcQ...</code>، ایجاد توکن و خرید ۳۴.۶۱M CHIPS در ۱۹:۱۰:۴۴، راه‌اندازی <code class='ltr'>FeeSharingConfig</code> (<code class='ltr'>4xTKE3...</code>) در همان اسلات، فروش ۵۰٪ اول در ۱۹:۱۱:۱۱ (+۲.۲۲۱۶ SOL) و ۵۰٪ دوم در ۱۹:۱۱:۱۳ (+۱.۹۵۳۱ SOL)، و انتقال خالص ۴.۱۳۱۲ SOL به <code class='ltr'>8LjA1U...</code> پیش از مهاجرت (رابطه: <b>STRONGLY SUPPORTED</b>). خالق در لحظه برش <b>۰ CHIPS</b> در اختیار دارد.</p>
{img_tag("09_creator_cashflows.png", "نمودار ۳: جریان‌های نقدی تاییدشده خالق با تفکیک دقیق دسته‌های مالی")}

<h2>۹. تحلیل رفتار کیف‌پول‌ها و توزیع دارندگان</h2>
<p>مجموعاً <b>۱٬۴۱۳ کیف‌پول یکتا</b> در معاملات مشارکت داشتند. سهم ۱۰ کیف‌پول برتر از حجم معاملات <b>۱۷.۶۶٪</b> و ضریب جینی حجم <b>۰.۷۴۱۷</b> است. با وجود نبود یک نهنگ منفرد مسلط، پس از خروج سریع اسنایپرها، اکثریت کیف‌پول‌های باقی‌مانده در زیان تحقق‌نیافته قرار گرفتند.</p>
{img_tag("04_participant_growth.png", "نمودار ۴: رشد تجمعی معامله‌گران یکتا در برابر دارندگان فعال")}
{img_tag("06_concentration_and_holders.png", "نمودار ۵: تمرکز حجم معاملات در ۱۵ کیف‌پول برتر")}

<h2>۱۰. تحلیل معاملات خودکار، ربات‌ها و ترافیک MEV</h2>
<p>بزرگ‌ترین ناهنجاری شبکه در CHIPS حجم عظیم ترافیک غیرارگانیک بود: <b>۲۸٬۳۶۴ تراکنش ناموفق</b> (۵۲.۲٪) و <b>۲۰٬۱۶۷ کاوشگر بی‌اثر موفق</b> (۷۷.۷٪ از کل موفق‌ها) توسط برنامه‌های آربیتراژ اختصاصی (مانند <code class='ltr'>6nXeJg2M...</code> و <code class='ltr'>GcKJeQNP...</code>). در میان سواپ‌های واقعی نیز <b>{rq['same_slot_swaps_3plus']:,} سواپ</b> در اسلات‌های شلوغ (&ge;۳ سواپ هم‌زمان) و <b>{rq['routed_swap_count']:,} سواپ</b> از طریق مسیریاب‌ها انجام شد.</p>
{img_tag("08_tx_composition_integrity.png", "نمودار ۶: ترکیب واقعی ۵۴٬۳۱۳ امضای پیش از برش CHIPS")}

<h2>۱۱. تحلیل نقدینگی، قیمت و افت از اوج</h2>
<p>ارزش بازار پس از مهاجرت به اوج <b>34,041.64 USD</b> (<span class='ltr'>19:17:07 UTC</span>) رسید، اما فشار فروش ممتد باعث شد ذخیره SOL استخر از ۷۹.۱۷ SOL به ۹.۴۲ SOL کاهش یابد (افت ۸۸.۱٪) و قیمت با حداکثر افت <b>-۹۴.۹۱٪</b> در محدوده ارزش بازار ~1,700 تا 2,500 USD متوقف شود.</p>
{img_tag("01_price_and_mcap.png", "نمودار ۷: روند ارزش بازار دقیقه‌به‌دقیقه CHIPS")}
{img_tag("02_liquidity_and_reserves.png", "نمودار ۸: روند نقدینگی واقعی (۲ برابر ذخیره SOL) در منحنی پیوند و PumpSwap")}
{img_tag("03_minute_volume_buy_sell.png", "نمودار ۹: حجم خرید در برابر فروش دقیقه‌ای و جریان خالص تجمعی")}
{img_tag("05_drawdown_and_recovery.png", "نمودار ۱۰: منحنی افت قیمت از اوج (Max Drawdown -94.91%)")}

<h2>۱۲. یافته‌های مالی خالق (تفکیک ۸گانه استاندارد)</h2>
<table>
  <tr><th>دسته مالی</th><th>SOL</th><th>USD</th><th>تعداد</th><th>اعتبار</th><th>توضیحات</th></tr>
  {cf_html}
</table>

<h2>۱۳. تحقیقات بازاریابی و عوامل بیرونی</h2>
<p>وب‌سایت <code class='ltr'>https://weshipchips.fun/</code> با طراحی اختصاصی و خروجی JSON زنده راه‌اندازی شد و حساب X (<code class='ltr'>@WeShipChips</code>، ایجادشده در ۲۰۲۶-۰۹-۰۶) ۳۱ ثانیه پیش از ایجاد توکن پست معرفی را منتشر کرد. در <span class='ltr'>19:18:15 UTC</span> پیام «d3x paid.» منتشر شد (هزینه پرداختی: UNKNOWN؛ تعداد DEX Screener Boosts: صفر). خزانه اعلام‌شده (<code class='ltr'>9m83NDPU...</code>) در ۱۹:۳۶:۴۵ UTC واریز دستی ۰.۵۰۶ SOL دریافت کرد و در ۱۹:۴۳:۰۹ UTC مبلغ ۲۱.۷۵ USDC به SP3ND پرداخت نمود، اما سفارش برای «گیرنده شخصی در سانتاکلارا» ثبت شد و هیچ محموله‌ای به دفتر NVIDIA ارسال نگردید.</p>

<h2>۱۴. یافته‌های سلامت بازار (تفکیک ۶گانه — بازبینی ۰۲)</h2>
<table>
  <tr><th>دسته فعالیت</th><th>تعداد رویداد</th><th>حجم (SOL)</th><th>حجم (USD)</th></tr>
  {mi_html}
</table>

<h2>۱۵. عوامل موفقیت و شکست (جمع‌بندی ۱۵ پرسش کلیدی)</h2>
<p>CHIPS نمونه کلاسیک یک راه‌اندازی با <b>روایت طنزآمیز جذاب اما ساختار انگیزشی شکننده</b> است: سرعت تکمیل منحنی (۵ دقیقه ۵۷ ثانیه) نشان از کشش اولیه روایت و ورود اسنایپرها داشت، اما (۱) فروش ۱۰۰٪ سهم خالق در ۲۹ ثانیه اول (VERIFIED)، (۲) تخلیه سریع خزانه Boost پروتکل طی ۵.۵ دقیقه بدون تداوم تقاضای ارگانیک (VERIFIED)، (۳) تسلط ربات‌های MEV بر ترافیک شبکه (VERIFIED)، و (۴) عدم تحقق وعده ارسال به NVIDIA HQ (SUPPORTED) منجر به افت ۸۸.۱٪ ذخیره SOL استخر و افت -۹۴.۹۱٪ قیمت از اوج شد. پاسخ تفصیلی هر ۱۵ پرسش در برگه <code class='ltr'>25_Conclusions</code> فایل اکسل ارائه شده است.</p>

<h2>۱۶. شواهد تراکنش‌های کلیدی (امضای کامل)</h2>
<table>
  <tr><th>رویداد</th><th>زمان UTC</th><th>امضای کامل تراکنش</th></tr>
  <tr><td>ایجاد توکن + خرید اولیه خالق</td><td>19:10:44</td><td class='ltr'>34GT2zTgzeA1dcUB9jku4wmMuEgAGBDeYWf5H8mJMsNLt2Kq53oBt9ePHFWqYnaVRy2uTW6srZ4FkrrVzPihtvsn</td></tr>
  <tr><td>تنظیم FeeSharingConfig</td><td>19:10:44</td><td class='ltr'>onruKrYgq3x97KWTbtysTEjDeKMWKpH926K2sUvgkmZLz4AvVAAcVcBH1zFkXU2uG2sfZQKYTFQXYTcm3iF1kcM</td></tr>
  <tr><td>فروش ۵۰٪ اول خالق (GMGN)</td><td>19:11:11</td><td class='ltr'>2uWAQe1zwnkasSxSSBbXtqRnR449erCNWagiyDr52BHPkTPweHAYGm8Yur3QqnaEkXF18MTKiZVNPE1QYykRmHP9</td></tr>
  <tr><td>فروش ۵۰٪ دوم خالق (GMGN)</td><td>19:11:13</td><td class='ltr'>2kMmgvcWArpG63txjKB7JRKshwkmVZfsXU8UkwYtJjSWXHMEJXqh1Ex5egJxAKCkuGoXbSAnT8yyXfdmqT8TRK6d</td></tr>
  <tr><td>مهاجرت PumpSwap + InitBoost</td><td>19:16:41</td><td class='ltr'>{mig['signature']}</td></tr>
  <tr><td>اولین BoostBuyAndBurn پروتکل</td><td>19:16:43</td><td class='ltr'>{boost_evs[0]['signature']}</td></tr>
  <tr><td>سفارش شخصی SP3ND (#001)</td><td>19:43:09</td><td class='ltr'>3zQ9AZ7Mtvqis3929wofNDdSwdxZo7qvAP8MsPqRGuG4vVBvwM72NjtznLwbJpbhoFZ5MSbCG4K17bgvEBAajQ3X</td></tr>
</table>

<h2>۱۷. کیفیت داده، تطبیق منابع و محدودیت‌ها</h2>
<p>وضعیت تکمیل: <b>VERIFIED_COMPLETE</b>. پوشش ۱۰۰.۰۰٪ از ۲۵٬۹۴۹ تراکنش موفق پیش از برش (۶۷.۹٪ نسخه ۱ سولانا) با ۰ تراکنش Null، ۰ خطای دریافت و ۰ دیسکریمیناتور ناشناخته. تمامی ۱۳ تراکنش پس از برش حذف شدند. حجم PumpSwap بدون پروتکل (69,612.89 USD؛ ۳٬۴۴۳ سواپ) ۱۰۸.۴٪ آمار DEX Screener (64,159.90 USD؛ ۳٬۱۷۶ سواپ) را پوشش می‌دهد. عرضه پس از ۳۵ رویداد سوزاندن (۹۱۷٬۵۹۱٬۵۱۵.۷۳۴۰۶۸) تا ۶ رقم اعشار با RPC زنده یکسان است. <b>محدودیت‌ها:</b> هزینه‌های تبلیغاتی خارج از زنجیره (از جمله هزینه دقیق d3x paid)، مالکیت نهایی کیف‌پول <code class='ltr'>8LjA1U...</code> و تحولات پس از زمان برش <code class='ltr'>21:56:00 UTC</code> در وضعیت <b>UNKNOWN</b> باقی می‌مانند.</p>

<h2>۱۸. نتیجه‌گیری نهایی و مراجع</h2>
<p>پژوهش مستقل CHIPS نشان می‌دهد که حتی در حضور وب‌سایت شفاف، عرضه کاهش‌یافته از طریق سوزاندن ۸.۲۴٪ توسط پروتکل، و نبود نهنگ منفرد، <b>خروج فوری خالق در ۲۹ ثانیه اول و اتکا به خرید کوتاه‌مدت پروتکل به‌جای تقاضای پایدار</b> مانع از پایداری بازار می‌شود. <b>مراجع:</b> Solana Mainnet JSON-RPC (PublicNode / Mainnet-Beta)، DEX Screener API، GeckoTerminal API، RugCheck API، Coinbase 1m SOL-USD، PumpSwap Official IDL، <code class='ltr'>weshipchips.fun/data/state.json</code>، و <code class='ltr'>x.com/WeShipChips</code>.</p>
"""

pdf_helper.html_to_pdf(body_html, PDF_OUT, title="گزارش پژوهش فارنزیک توکن CHIPS")
pdf_sz = os.path.getsize(PDF_OUT) / (1024 * 1024)
print(f"Generated PDF: {PDF_OUT} ({pdf_sz:.2f} MB) in {time.time()-t0:.1f}s")

findings_md = f"""# SOL-Research-02 — CHIPS Independent Forensic Research Findings (Phase 01, Schema v1.2.0)

- **Token:** CHIPS (EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump, SPL Token-2022, 6 decimals)
- **Canonical PumpSwap Pool:** q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a (Additional dust pool: Meteora 27MGSbZMDr3A6GX6vgNoVLGBD7S4ciUeW4yiJ1Qsv4xF, liq 0.39 USD)
- **Bonding Curve PDA:** GFxEJS3njhzXW3nBstugP2JaJpdjAB5t6F41QxzhDoMk
- **Verified Creator:** 6fPQCxC9Q4hy2pHJCupRbKfvqnymwftsCzvQqw4UPr2o
- **Fee Sharing Config:** 4xTKE3E1zaW6QwzstcMZJuqbzbLqbJvzW4dUbY4twUXm
- **Disclosed Website Treasury:** 9m83NDPUrYXomrE2X3ipPugn1x15ZRprcKJzjtdtYjVj (https://weshipchips.fun/)
- **PumpSwap Protocol Boost Vault:** 8bVp3eR2XyDXftvk4sY38tNriosd9FiTjC8pPezG6T7d (WSOL: 3nux5AHJAPBfKGafDDGTMHh89zyqQQkB3f8MUWfZbken)
- **Common Cutoff:** 2026-12-19T21:56:00Z | Tehran 2026-12-20T01:26:00+03:30 | Unix 1797717360
- **Completion Classification:** VERIFIED_COMPLETE (100.00% of 25,949 successful pre-cutoff txs decoded; 0 nulls; 0 fetch errors; 0 unknown discriminators; 13 post-cutoff txs excluded)

## Key Verified Findings
1. **Launch & 29-Second Creator Dump (VERIFIED):** Created at 2026-12-19T19:10:44Z (slot 483513625, tx v1 34GT2zTgzeA1dcUB9jku4wmMuEgAGBDeYWf5H8mJMsNLt2Kq53oBt9ePHFWqYnaVRy2uTW6srZ4FkrrVzPihtvsn). Creator bought 34,612,903.225805 CHIPS (3.4613% of 1B supply) for 1.000860 SOL (1.027985 SOL incl. fees/rent), immediately set up FeeSharingConfig (onruKrYg...) in the same slot, and sold 100% of holdings 27-29s later via GMGN (2uWAQe1z..., 2kMmgvcW...) for 4.239436 SOL gross (4.174738 SOL net), realizing **+3.1421 SOL (+187.87 USD, +304% ROI)**. Creator holds 0 CHIPS at cutoff.
2. **Migration & PumpSwap Protocol Boost (VERIFIED — Independent Review 02):** Graduated in 357s (5m 57s) at 2026-12-19T19:16:41Z (slot 483515267, sCVedZWY...). 96.7740 SOL exited the bonding curve: 79.1745 SOL + 181,735,050.75 CHIPS seeded PumpSwap (9,462.94 USD initial liquidity), and **17.584505803 SOL (1,050.85 USD)** funded the **PumpSwap Protocol Boost Vault** via init_boost (8ce9215e845ac28f). Over 5m 26s (19:16:43Z-19:22:09Z), 30 boost_buy_and_burn (694406af000723a2) executions spent **17.584506 SOL (1,052.55 USD)**, burned **82,408,207.067629 CHIPS (8.2408% of initial supply)**, and exhausted the vault to **0 SOL / 0 WSOL** on-chain. Protocol buybacks represented **1.49%** of PumpSwap volume (0.80% of total volume). Combined with 5 tiny user burns (277.198303 CHIPS), reconstructed cutoff supply (917,591,515.734068) matches live RPC to 6 decimal places.
3. **Trading Activity & DEX Screener Reconciliation (VERIFIED):**
   - Total pre-cutoff signatures: **54,313** (25,949 succeeded, 28,364 failed [52.2%]; 20,167 of succeeded txs [77.7%] were zero-event MEV/arb no-op probes).
   - Combined verified swaps (incl. protocol): **5,721** (131,093.59 USD, 2,191.84 SOL) across **1,413 unique wallets** (Top-10 volume share: 17.66%, Gini: 0.7417).
   - Combined verified swaps (excl. protocol buybacks): **5,691** (130,041.07 USD, 2,174.26 SOL).
   - PumpSwap excl. protocol: **3,443 swaps** (69,612.89 USD) vs DexScreener snapshot (3,176 swaps, 64,159.90 USD — 108.4% on-chain recovery). Bonding curve: **2,248 swaps** (60,428.18 USD).
4. **Market Deterioration (VERIFIED):** Peak market cap 34,041.64 USD at 19:17:07Z (26s post-migration); max drawdown **-94.91%**; PumpSwap SOL reserve fell **88.1%** from 79.17 SOL (9,462.94 USD) to 9.42 SOL (1,137.14 USD real 2x SOL liquidity at cutoff).
5. **Marketing vs Reality (SUPPORTED):** @WeShipChips posted 31s pre-mint and announced 'd3x paid.' at 19:18:15Z (exact spend UNKNOWN; DEX Screener boosts = 0). weshipchips.fun reports claimedSol=0 and one manual 0.505956 SOL deposit used for a 21.75 USDC SP3ND order (3zQ9AZ7M...) to a private recipient in Santa Clara, not NVIDIA HQ.
"""
with open(os.path.join(BASE, "findings.md"), "w", encoding="utf-8") as f:
    f.write(findings_md)

summary_json = {
    "schema_version": "1.2.0",
    "agent": "SOL-Research-02",
    "token": "CHIPS",
    "mint": "EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump",
    "pool": "q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a",
    "bonding_curve": "GFxEJS3njhzXW3nBstugP2JaJpdjAB5t6F41QxzhDoMk",
    "cutoff": {"utc": rq["research_cutoff_utc"], "tehran": rq["research_cutoff_tehran"], "unix": rq["research_cutoff_unix"]},
    "creation_utc": rq["creation_utc"],
    "creator": cf["creator_wallet"],
    "graduation_utc": rq["pool_creation_utc"],
    "pool_creation_utc": rq["pool_creation_utc"],
    "graduation_duration_s": rq["graduation_duration_s"],
    "total_txs": rq["signature_census"]["unique_pre_cutoff"],
    "total_ok_txs": rq["total_ok_txs_decoded"],
    "total_failed_txs": rq["signature_census"]["failed_pre_cutoff"],
    "no_op_bot_probe_txs": rq["no_op_bot_probe_txs"],
    "total_swaps": rq["total_verified_swaps_incl_protocol"],
    "total_swaps_excl_protocol": rq["total_verified_swaps_excl_protocol"],
    "unique_wallets": rq["unique_wallets"],
    "volume_usd": float(rq["combined_swaps_incl_protocol"]["volume_usd"]),
    "volume_usd_excl_protocol": float(rq["combined_swaps_excl_protocol"]["volume_usd"]),
    "pumpswap_volume_usd": float(rq["pumpswap_swaps_incl_protocol"]["volume_usd"]),
    "pumpswap_volume_usd_excl_protocol": float(rq["pumpswap_swaps_excl_protocol"]["volume_usd"]),
    "bonding_curve_volume_usd": float(rq["bonding_curve_swaps"]["volume_usd"]),
    "peak_mcap_usd": float(rq["price_and_mcap"]["peak_mcap_usd"]),
    "max_drawdown": float(rq["price_and_mcap"]["max_drawdown"]),
    "liquidity_initial_usd": 9462.94,
    "liquidity_cutoff_usd": float(rq["price_and_mcap"]["cutoff_liquidity_usd"]),
    "creator_fee_sol": float(cf["sweep_creator_fee_sol"]),
    "creator_sale_proceeds_sol": 4.239436,
    "creator_realized_pnl_sol": 3.142100,
    "protocol_boost": {
        "init_boost_sig": ib["signature"],
        "boost_vault_owner": ib.get("boost_vault_owner"),
        "boost_vault_wsol_account": ib.get("boost_vault_wsol_account"),
        "funded_sol": 17.584505803,
        "spent_sol": float(pb["total_protocol_buyback_sol"]),
        "spent_usd": float(pb["total_protocol_buyback_usd"]),
        "buyback_count": pb["boost_buy_and_burn_count"],
        "tokens_burned": float(pb["protocol_tokens_burned"]),
        "remaining_wsol": 0.0,
        "share_of_pumpswap_volume_pct": 1.49,
        "share_of_total_volume_pct": 0.80,
    },
    "completion": "VERIFIED_COMPLETE",
    "data_quality": "VERIFIED_COMPLETE",
    "key_findings": [
        "Creator bought 34.61M CHIPS (3.46% supply) for 1.0009 SOL at creation and dumped 100% 27-29s later via GMGN for +3.1421 SOL net realized profit (+304% ROI).",
        "PumpSwap Protocol Boost Vault received 17.5845 SOL from migration (init_boost) and executed 30 boost_buy_and_burn txs burning 82.41M CHIPS (8.24% supply, 1.49% of PumpSwap volume); vault is 100% exhausted (0 WSOL remaining).",
        "52.2% of all 54,313 pre-cutoff signatures failed and 77.7% of succeeded txs (20,167) were zero-event MEV/arb bot probes.",
        "Peak market cap reached 34,041.64 USD 26s post-migration before collapsing -94.91%; PumpSwap SOL reserve fell 88.1% (79.17 SOL -> 9.42 SOL).",
        "Disclosed website treasury (9m83ND...) spent 21.75 USDC on a personal Santa Clara chip order (not NVIDIA HQ) from a manual 0.506 SOL deposit; claimedSol=0."
    ]
}
with open(os.path.join(BASE, "summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary_json, f, indent=2)

status_json = {
    "agent": "SOL-Research-02",
    "token": "CHIPS",
    "mint": "EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump",
    "pool": "q733wPfBJonY3HXtbY2mwtdkxhbxZicCSHLYUVD4Y6a",
    "folder": "research/phase-01/02-CHIPS",
    "stage": "COMPLETED",
    "identity_verified": True,
    "historical_data": "VERIFIED_COMPLETE",
    "transaction_count": rq["signature_census"]["unique_pre_cutoff"],
    "swap_count": rq["total_verified_swaps_incl_protocol"],
    "wallet_analysis": "COMPLETED",
    "creator_investigation": "COMPLETED",
    "protocol_boost_analysis": "COMPLETED",
    "excel_status": "COMPLETED",
    "pdf_status": "COMPLETED",
    "data_quality": "VERIFIED_COMPLETE",
    "overall_status": "COMPLETED",
    "completion": "VERIFIED_COMPLETE",
    "last_update_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "blockers": [],
}
with open(os.path.join(BASE, "status.json"), "w", encoding="utf-8") as f:
    json.dump(status_json, f, indent=2)

print("Wrote findings.md, summary.json, status.json successfully.")