#!/usr/bin/env python3
"""SOL-Research-04 (RUCKUS): Generate Persian RTL PDF Report, summary.json, status.json,
compress raw/tx_cache.jsonl.gz + raw/manifest.json, and validate Excel formulas."""
import base64, csv, gzip, hashlib, json, os, shutil, subprocess, sys
from datetime import datetime, timezone

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
import pdf_helper

BASE = "/workspace/solana-intel/research/phase-01/04-RUCKUS"
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
EVID = os.path.join(BASE, "evidence")
REPORTS = os.path.join(BASE, "reports")
EXCEL_PATH = os.path.join(BASE, "excel", "04_RUCKUS_Forensic_Research.xlsx")
os.makedirs(REPORTS, exist_ok=True)

summary = json.load(open(os.path.join(PROC, "analytics_summary.json")))
ps = summary["pumpswap_complete"]
cn = summary["census"]
cf = summary["creator_financials"]
dx = summary["dexscreener_reconciliation"]
sc6 = summary["six_category_pumpswap"]

def img_b64(fname):
    p = os.path.join(EVID, fname)
    with open(p, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()

with open(os.path.join(PROC, "creator_ledger.csv"), encoding="utf-8") as f:
    cr_ledger = list(csv.DictReader(f))
with open(os.path.join(PROC, "protocol_boost_events.csv"), encoding="utf-8") as f:
    boost_rows = list(csv.DictReader(f))

cr_rows_html = ""
for r in cr_ledger:
    cls = "buy" if "BUY" in r["action"] or "FEE" in r["action"] else ("sell" if "SELL" in r["action"] else "")
    cr_rows_html += (
        "<tr>"
        f"<td class='ltr'>{r['utc_timestamp']}</td>"
        f"<td>{r['action']}</td>"
        f"<td class='ltr {cls}'>{r['sol_delta']}</td>"
        f"<td class='ltr'>{r['token_delta']}</td>"
        f"<td class='ltr'>{r['usd_delta']}</td>"
        f"<td class='ltr'>{r['signature'][:22]}...</td>"
        "</tr>"
    )

boost_sample_html = ""
for idx, r in enumerate(boost_rows[:8], 1):
    boost_sample_html += (
        "<tr>"
        f"<td>{idx}</td>"
        f"<td class='ltr'>{r['utc_timestamp']}</td>"
        f"<td>{r['event_type']}</td>"
        f"<td class='ltr'>{r['sol_qty']}</td>"
        f"<td class='ltr'>{r['usd_value']}</td>"
        f"<td class='ltr'>{r['burn_qty']}</td>"
        f"<td class='ltr'>{r['signature'][:22]}...</td>"
        "</tr>"
    )

def sc_row(label, key):
    d = sc6.get(key, {})
    return f"<tr><td>{label}</td><td>{d.get('events', 0)}</td><td class='ltr'>{d.get('sol', '0')}</td><td class='ltr'>USD {d.get('usd', '0')}</td></tr>"

six_cat_rows = (
    sc_row("(الف) بازخرید پروتکلی (Protocol Buybacks - BoostBuyAndBurn)", "PROTOCOL_BUYBACK")
    + sc_row("(ب) تراکنش‌های منتسب به خالق (Creator-Attributed)", "CREATOR_ATTRIBUTED")
    + sc_row("(ج) معاملات اشخاص ثالث مستقل (Third-Party Trading)", "THIRD_PARTY_TRADING")
    + sc_row("(د) فعالیت خودکار بدون انتساب (Unattributed Automated)", "UNATTRIBUTED_AUTOMATED")
    + sc_row("(هـ) عملیات نقدینگی (Liquidity Operations - Migration)", "LIQUIDITY_OPERATION")
    + "<tr><td>(و) تبلیغات و بوست پولی DEX Screener</td><td>0 (هزینه: UNKNOWN)</td><td class='ltr'>UNKNOWN</td><td class='ltr'>UNKNOWN</td></tr>"
)

body_html = f"""
<style>
  .cover {{ background: linear-gradient(135deg, #0b3d66 0%, #165b8c 100%); color: #fff; padding: 22px 26px; border-radius: 8px; margin-bottom: 16px; }}
  .cover h1 {{ color: #fff; margin: 0 0 6px 0; font-size: 20pt; }}
  .cover .sub {{ font-size: 10.5pt; opacity: 0.92; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 10px 0; }}
  .kpi {{ background: #f4f7fb; border: 1px solid #cbd8e6; border-right: 4px solid #0b3d66; border-radius: 5px; padding: 8px 10px; }}
  .kpi .lbl {{ font-size: 8.2pt; color: #4a5a6a; }}
  .kpi .val {{ font-size: 12pt; font-weight: bold; color: #0b3d66; direction: ltr; text-align: right; }}
  .badge-v {{ background: #e6f4ea; color: #0a7d22; padding: 1px 6px; border-radius: 3px; font-size: 8pt; font-weight: bold; }}
  .box {{ background: #f8fafc; border: 1px solid #d5e0ec; border-radius: 5px; padding: 10px 14px; margin: 10px 0; }}
  .chart-wrap {{ text-align: center; margin: 10px 0; page-break-inside: avoid; }}
  .chart-wrap img {{ border: 1px solid #d5e0ec; border-radius: 4px; max-height: 300px; }}
  .caption {{ font-size: 8.5pt; color: #555; margin-top: 3px; }}
  h2 {{ page-break-after: avoid; margin-top: 16px; }}
  table {{ page-break-inside: auto; }}
  tr {{ page-break-inside: avoid; }}
</style>

<div class="cover">
  <h1>گزارش پژوهش فارنزیک توکن RUCKUS (Ruckus)</h1>
  <div class="sub">پروژه هوش راه‌اندازی توکن‌های سولانا — فاز ۰۱ | عامل پژوهش مستقل: SOL-Research-04</div>
  <div class="sub" style="margin-top:6px;">
    زمان برش مشترک: <span class="ltr">2026-12-19T21:56:00Z</span> (<span class="ltr">2026-12-20 01:26:00+03:30</span> تهران) | نسخه اسکیما: v1.2.0
  </div>
</div>

<h2>۱. خلاصه اجرایی (Executive Summary)</h2>
<div class="kpi-grid">
  <div class="kpi"><div class="lbl">حجم عادی PumpSwap (۱۰۰٪ بازیابی)</div><div class="val">$41,282.47</div><div class="lbl">1,786 سوآپ | 689.88 SOL</div></div>
  <div class="kpi"><div class="lbl">بازخرید پروتکلی BoostBuyAndBurn</div><div class="val">$1,051.77</div><div class="lbl">29 رویداد | 52.37M سوزانده شد</div></div>
  <div class="kpi"><div class="lbl">اوج ارزش بازار / افت از اوج</div><div class="val">$25,484 / -84.23%</div><div class="lbl">نقدینگی برش: $2,817 (-65.1%)</div></div>
  <div class="kpi"><div class="lbl">خالص سود نقدی خالق (با کارمزد)</div><div class="val">+$277.20</div><div class="lbl">+4.6335 SOL (4.298 SOL کارمزد)</div></div>
</div>
<p>
  توکن <strong>Ruckus (RUCKUS)</strong> بر بستر استاندارد <strong>SPL Token-2022</strong> از طریق دستور <code>CreateV2</code> در پلتفرم <strong>Pump.fun</strong> (و ابزار uXento / <code>discord.gg/uxento</code>) در ساعت <span class="ltr">18:25:58 UTC</span> (<span class="ltr">21:55:58</span> تهران) راه‌اندازی شد و پس از ۸۶ دقیقه و ۲۳ ثانیه (۵٬۱۸۳ ثانیه) در ساعت <span class="ltr">19:52:21 UTC</span> به استخر کانونیکال <strong>PumpSwap</strong> مهاجرت کرد.
  بررسی ۱۰۰ درصدی تمام ۳٬۳۵۸ تراکنش موفق استخر PumpSwap تا زمان برش نشان داد که:
  (۱) خالق تاییدشده (<code>EArQZbNCTQ8JDHNbCsoFVJK9qESqeiHguGtTSuT8kAXR</code>) برخلاف وعده عمومی هولد در توییت ۴۴ ثانیه قبل از راه‌اندازی، ظرف <strong>۲۹ ثانیه نخست</strong> پس از ساخت، ۹۳٪ از دارایی اولیه خود (۸۹٫۶۷ میلیون توکن) را در ۵ تراکنش فروخت و سود فوری قفل کرد؛
  (۲) در لحظه مهاجرت، پروتکل PumpSwap به صورت خودکار <code>17.584505690 SOL</code> از ذخایر Bonding Curve را به خزانه <code>init_boost</code> منتقل کرد و در ۲۹ تراکنش <code>boost_buy_and_burn</code> دقیقاً <strong>۵۲٬۳۷۱٬۸۷۶٫۱۲۶۸۳۳ توکن</strong> (۵٫۲۳۷٪ عرضه) را بازخرید و سوزاند (سهم ۲٫۴۹٪ از کل حجم PumpSwap)؛
  (۳) بازار فاقد هرگونه معامله بالای ۵۰۰ دلار بود و به دلیل خروج خالص سرمایه، نقدینگی استخر با وجود قفل ۱۰۰٪ LP با افت <strong>-۶۵٫۱٪</strong> به ۲٬۸۱۷ دلار سقوط کرد و معاملات در ۱۰ دقیقه منتهی به برش عملاً متوقف شد (تنها ۳ تراکنش).
</p>

<h2>۲. شناسایی و مشخصات فنی توکن (Token Identification)</h2>
<table>
  <tr><th>مشخصه</th><th>مقدار تاییدشده آن‌چین</th><th>توضیح / وضعیت</th></tr>
  <tr><td>نام و نماد</td><td>Ruckus (RUCKUS)</td><td><span class="badge-v">VERIFIED</span> Token-2022 Metadata Extension</td></tr>
  <tr><td>آدرس مینت (Mint)</td><td class="ltr">9uNx3spzxySEvdqaBcVjuB46weTAruskQUKVkxyXpump</td><td>اعشار: 6 | برنامه: TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb</td></tr>
  <tr><td>استخر کانونیکال PumpSwap</td><td class="ltr">2urcbyRgXM94z44ZCmgmUqJULHFkPeQGu4jEoP22M7vW</td><td>تک‌استخر؛ بدون استخر ثانویه</td></tr>
  <tr><td>حساب Bonding Curve</td><td class="ltr">87sgSNfLUsou7tAsY6AXtRXtZNypBvttr5Za3pNcENqv</td><td>خالی‌شده در مهاجرت (85.0725 SOL)</td></tr>
  <tr><td>کیف‌پول خالق تاییدشده</td><td class="ltr">EArQZbNCTQ8JDHNbCsoFVJK9qESqeiHguGtTSuT8kAXR</td><td>هشدار Danger در RugCheck: سابقه راگ توکن‌های قبلی (Score: 107,115)</td></tr>
  <tr><td>عرضه اولیه / عرضه فعلی</td><td class="ltr">1,000,000,000 / 947,628,123.873166</td><td>کاهش دقیقاً برابر با 52,371,876.13 توکن سوزانده‌شده در BoostBuyAndBurn</td></tr>
  <tr><td>مجوزها (Authorities)</td><td>Mint: NULL | Freeze: NULL | Update: NULL</td><td>بدون Transfer Fee Extension | LP قفل/سوخته 100%</td></tr>
  <tr><td>قرارداد وستینگ</td><td class="ltr">DLdUya4PypcwS2G1yyMSqoP6uJ2cvHBnFpBeEnfq1DeT</td><td>Streamflow Lock: 17,085,000 RUCKUS (قفل‌شده ۳۱ دقیقه بعد از ساخت)</td></tr>
</table>

<h2>۳. تاریخچه کامل راه‌اندازی و خطوط زمانی A و B</h2>
<p>
  خالق توکن ۱۹ دقیقه پیش از ساخت (ساعت <span class="ltr">18:06:57 UTC</span>)، مبلغ <strong>۱۰٫۰۰ SOL</strong> از کیف‌پول <code>78N177fzNJpp8pG49xDv1efYcTMSzo9tPTKEA9mAVkh2</code> دریافت کرد.
  در ساعت <span class="ltr">18:25:14 UTC</span> (۴۴ ثانیه پیش از ساخت)، حساب X به نام <code>@sunshinenath0</code> اعلام کرد که توکن Ruckus را راه‌اندازی و به عنوان «bagworker» آن را هولد و مدیریت خواهد کرد.
  در ساعت <span class="ltr">18:25:58 UTC</span> (اسلات 483501240)، تراکنش ساخت و خرید اولیه خالق (۹۶٫۴۵ میلیون توکن برای ۳٫۰۳۶ SOL) به همراه ۳ اسنایپر هم‌اسلات اجرا شد.
  در خط زمانی B (پس از مهاجرت در <span class="ltr">19:52:21 UTC</span>)، حدود ۷۵٪ کل تراکنش‌های استخر در همان ۱۰ دقیقه نخست (بازه‌ی 19:50 تا 20:00 UTC با ۵٬۳۱۲ امضای استخر) متمرکز بود و سپس بازار وارد فرسایش مداوم شد.
</p>

<h2>۴. بررسی فاز پیش از مهاجرت (Bonding Curve Investigation)</h2>
<div class="box">
  <strong>کشف مهم فارنزیک درباره ۷۴٬۲۱۵ تراکنش مینت در فاز Bonding Curve:</strong>
  سرشماری کامل امضاهای مینت تا زمان برش نشان‌دهنده ۸۱٬۲۴۲ تراکنش بود (۷۴٬۲۱۵ تراکنش خارج از استخر PumpSwap).
  بررسی نمونه سیستماتیک ۲٬۹۹۶ تراکنش موفق فاز Bonding Curve (۶۰۰ تراکنش ابتدایی، ۶۰۰ تراکنش پایانی پیش از مهاجرت و ۱٬۸۰۰ تراکنش طبقه‌بندی‌شده در کل ۸۶ دقیقه) اثبات کرد که <strong>۸۷٫۶٪</strong> از این تراکنش‌ها متعلق به دو برنامه ربات سفارشی (<code>GcKJeQNPbM1TmLo5EYj3bLanbnHWHgvTZjfbzK5VgjNc</code> با ۴۹٫۲٪ و <code>8Tww5R7ZqEH1YNULRsPfhodvpePaeWSj7LiQnSiQ413y</code> با ۳۸٫۴٪) بوده و <strong>۹۹٫۸۹٪</strong> آن‌ها (۲٬۶۲۲ از ۲٬۶۲۵ تراکنش) دارای <strong>تغییر موجودی صفر (No-Op Arbitrage/MEV Probes)</strong> بوده‌اند!
  بنابراین تنها حدود ۵٪ تراکنش‌های فاز Bonding Curve معاملات واقعی Pump.fun بوده‌اند.
</div>

<h2>۵. تحلیل مهاجرت به PumpSwap و پروتکل Boost (الزام بازبینی مستقل ۰۲)</h2>
<p>
  در تراکنش مهاجرت (<code>NQs5NyyeZpfzxoSeEGsuE8zwuuvZ9ffjRn66nAjaowyWz2CDmMrGDbbG8Z45BbWWeoDtXoFrGBkwK6fYacfmxQu</code>، اسلات 483525110)، دستور <code>MigrateV2</code> مجموعاً <strong>85.072472214 SOL</strong> از حساب Bonding Curve خارج کرد که به صورت خودکار به دو بخش تقسیم شد:
  (۱) <strong>67.472966523 SOL</strong> + <strong>206,736,753.782716 RUCKUS</strong> به استخر جدید PumpSwap؛ و
  (۲) <strong>17.584505690 SOL</strong> به خزانه پروتکل Boost (<code>DzrHx9sWkiTvCoYiySXbyr3f4XocHWR5YgrYM81KwMwk</code> / ATA: <code>F9Ao6uuPmeFHwwyXqwf2YVfnZAN5Q1MBHQxzUyhv5SVi</code>) از طریق دستور رسمی <code>init_boost</code> (دیسکریمیناتور <code>8ce9215e845ac28f</code>).
</p>
<p>
  بلافاصله از ۱ ثانیه بعد (<span class="ltr">19:52:22 UTC</span>)، ۲۹ تراکنش متوالی <code>boost_buy_and_burn</code> (دیسکریمیناتور <code>694406af000723a2</code>) اجرا شد و کل <strong>17.584505690 SOL</strong> ($1,051.77 USD) را صرف بازخرید و سوزاندن <strong>52,371,876.126833 RUCKUS</strong> کرد.
  بررسی مستقیم حساب‌های خزانه Boost روی شبکه اصلی سولانا نشان داد هر دو حساب اکنون <strong>بسته و دارای مانده صفر (CLOSED / 0)</strong> هستند.
  این مبالغ نه سرمایه‌گذاری شخصی خالق، نه تبلیغات پولی DEX Screener و نه تقاضای ارگانیک بازار بوده‌اند، بلکه مکانیزم خودکار پروتکل PumpSwap از محل ذخایر خود Bonding Curve هستند (سهم ۲٫۴۹٪ از حجم کل PumpSwap).
</p>
<div class="chart-wrap">
  <img src="{img_b64('05_protocol_boost_burns.png')}" />
  <div class="caption">نمودار ۱: روند ۲۹ رویداد بازخرید و سوزاندن پروتکلی PumpSwap (مصرف 17.5845 SOL و سوزاندن 52.37M توکن)</div>
</div>
<table>
  <tr><th>#</th><th>زمان UTC</th><th>نوع رویداد</th><th>SOL</th><th>USD</th><th>توکن سوزانده‌شده</th><th>امضا (مختصر)</th></tr>
  {boost_sample_html}
</table>

<h2>۶. تحلیل فعالیت معاملاتی و تطبیق با DEX Screener</h2>
<p>
  بازیابی ۱۰۰ درصدی تمام ۳٬۳۵۸ تراکنش موفق استخر PumpSwap تا زمان برش نشان‌دهنده <strong>۱٬۷۸۶ معامله عادی</strong> (۹۹۰ خرید و ۷۹۶ فروش) به حجم <strong>۶۸۹٫۸۷۹۰ SOL ($41,282.47)</strong> است. با احتساب ۲۹ بازخرید پروتکلی Boost، حجم کل به <strong>۷۰۷٫۴۶۳۶ SOL ($42,334.24)</strong> می‌رسد.
  در مقایسه با اسنپ‌شات DEX Screener (۸۸۲ خرید و ۷۲۰ فروش، جمعاً ۱٬۶۰۲ معامله به حجم $36,413.28)، بازیابی آن‌چین ما <strong>+۱۸۴ معامله (+۱۱٫۵٪)</strong> و <strong>+$4,869.19</strong> کامل‌تر است.
  نکته کلیدی: <strong>هیچ معامله‌ای بالای ۵۰۰ دلار در کل تاریخچه این توکن ثبت نشده است</strong> (۷۳ معامله بالای ۱۰۰ دلار در PumpSwap با حجم ۱۲٬۹۲۶٫۶۱ دلار).
</p>
<div class="chart-wrap">
  <img src="{img_b64('02_volume_buy_sell_netflow.png')}" />
  <div class="caption">نمودار ۲: حجم معاملات دقیقه‌به‌دقیقه (خرید، فروش و بازخرید پروتکلی) و جریان خالص تجمعی در PumpSwap</div>
</div>

<h2>۷. تحقیقات فارنزیک خالق و تفکیک ۸ دسته مالی</h2>
<p>
  کیف‌پول خالق (<code>EArQZbNCTQ8JDHNbCsoFVJK9qESqeiHguGtTSuT8kAXR</code>) ۱۵ تراکنش مستقیم روی RUCKUS و ۷ تراکنش برداشت کارمزد خالق داشت.
  برخلاف وعده هولد در X، خالق ظرف ۶ تا ۲۹ ثانیه پس از ساخت، <strong>۸۹٬۶۶۷٬۸۳۷٫۰۲ توکن</strong> (۹۳٪ خرید اولیه) را برای <strong>۴٫۳۸۹۱ SOL ($264.09)</strong> فروخت، سپس ۶ خرید کوچک نمایشی (۱٫۰۱۶ SOL) انجام داد، ۱۷٫۰۸۵ میلیون توکن را در Streamflow قفل کرد، ۳ میلیون توکن را به کیف‌پول <code>BuKqctfDskAcmz9XTHqcjxm6rfWhroKUNAr4jHHeWeuh</code> انتقال داد و در ۷ نوبت <strong>۴٫۲۹۸۲ SOL ($256.85)</strong> کارمزد رسمی خالق برداشت کرد (نخستین برداشت ۳٫۳۶۹۱ SOL دقیقاً ۱۶ ثانیه پس از پست <code>@Ruckus_thecat</code> انجام شد).
  خالص جریان نقدی محقق‌شده خالق با احتساب کارمزدها <strong>+۴٫۶۳۳۵ SOL (+$277.20)</strong> است.
</p>
<table>
  <tr><th>زمان UTC</th><th>اقدام</th><th>تغییر SOL</th><th>تغییر RUCKUS</th><th>USD</th><th>امضا</th></tr>
  {cr_rows_html}
</table>
<div class="chart-wrap">
  <img src="{img_b64('06_creator_financials.png')}" />
  <div class="caption">نمودار ۳: جریان‌های نقدی تاییدشده خالق و تفکیک ۶گانه حجم فعالیت در PumpSwap</div>
</div>

<h2>۸. رفتار کیف‌پول‌ها، توزیع و معاملات خودکار</h2>
<p>
  در کل ۶۴۴ کیف‌پول یکتا پروفایل شدند (۵۷۲ معامله‌گر یکتا در PumpSwap). تمرکز معاملات خرد پایین بود (سهم ۵ کیف‌پول برتر تنها ۱۳٫۷۶٪ و ۱۰ برتر ۲۰٫۸۵٪)، اما ۳۶ کیف‌پول به عنوان ربات/اسنایپر/HFT و ۷ آدرس به عنوان پرداخت‌کننده کارمزد مشترک (Shared Fee Payer) تفکیک شدند تا کاربران مستقل اشتباهاً ادغام نشوند.
</p>
<div class="chart-wrap">
  <img src="{img_b64('04_participants_concentration.png')}" />
  <div class="caption">نمودار ۴: رشد شرکت‌کنندگان یکتا و ۱۰ کیف‌پول برتر بر اساس حجم در PumpSwap</div>
</div>

<h2>۹. تحلیل نقدینگی، قیمت و افت از اوج (Liquidity &amp; Price Behaviour)</h2>
<p>
  ارزش بازار RUCKUS پس از مهاجرت به اوج <strong>$25,484.23</strong> (قیمت <code>$0.0000259069</code>) رسید و سپس با افت شدید <strong>-84.23%</strong> در زمان برش به قیمت <code>$0.0000056685</code> رسید.
  نقدینگی استخر بدون هیچ برداشت LP (۱۰۰٪ قفل/سوخته)، صرفاً بر اثر فشار فروش خالص از <strong>$8,076.51</strong> (67.47 SOL) به <strong>$2,817.29</strong> (23.35 SOL) کاهش یافت (افت <strong>-65.1%</strong>).
</p>
<div class="chart-wrap">
  <img src="{img_b64('01_price_mcap_drawdown.png')}" />
  <div class="caption">نمودار ۵: روند ارزش بازار و افت از اوج (Drawdown) در فاز PumpSwap</div>
</div>
<div class="chart-wrap">
  <img src="{img_b64('03_liquidity_reserves.png')}" />
  <div class="caption">نمودار ۶: فرسایش نقدینگی دلاری و ذخیره SOL استخر PumpSwap تا زمان برش</div>
</div>

<h2>۱۰. سلامت بازار و تفکیک اکید ۶ دسته فعالیت (الزام بازبینی مستقل ۰۲)</h2>
<table>
  <tr><th>دسته فعالیت</th><th>تعداد رویداد (PumpSwap)</th><th>حجم SOL</th><th>ارزش USD</th></tr>
  {six_cat_rows}
</table>

<h2>۱۱. بازاریابی و عوامل بیرونی (Marketing &amp; External Factors)</h2>
<p>
  این توکن فاقد وب‌سایت مستقل، گیت‌هاب یا کانال تلگرام تاییدشده است و صرفاً بر حساب X (<code>@Ruckus_thecat</code>)، توییت راه‌اندازی <code>@sunshinenath0</code> و پروفایل ارتقایافته DEX Screener (تصویر و هدر) متکی بوده است. هزینه احتمالی پرداخت‌شده به DEX Screener در بلاکچین قابل مشاهده نیست و <code>UNKNOWN</code> ثبت شده است. همبستگی زمانی میان پست X در <span class="ltr">20:02:16 UTC</span> و برداشت کارمزد خالق در <span class="ltr">20:02:32 UTC</span> مشهود است، اما ادعای علیت بدون مدرک بیشتر مطرح نمی‌شود.
</p>

<h2>۱۲. عوامل موفقیت و شکست، محدودیت‌ها و نتیجه‌گیری نهایی</h2>
<p>
  <strong>جمع‌بندی:</strong> RUCKUS نمونه‌ای کلاسیک از راه‌اندازی خردِ کوتاه‌عمر در اکوسیستم Pump.fun است که با وجود قفل ۱۰۰٪ نقدینگی و توزیع نسبتاً گسترده میان ۵۷۲ معامله‌گر خرد، به دلیل (۱) فروش ۹۳٪ دارایی خالق در ۲۹ ثانیه نخست در تضاد با وعده عمومی، (۲) سابقه راگ خالق در RugCheck، (۳) فقدان سرمایه بزرگ (صفر معامله بالای ۵۰۰ دلار)، و (۴) اتمام سریع ۲۹ بازخرید پروتکلی Boost، نتوانست تقاضای پایدار ایجاد کند و ظرف ۲ ساعت پس از مهاجرت با افت -۸۴٫۲۳٪ قیمت و -۶۵٫۱٪ نقدینگی به رکود رسید. سود خالص خالق (+۴٫۶۳ SOL) عمدتاً از محل <strong>کارمزدهای رسمی خالق (۴٫۳۰ SOL)</strong> و فروش ۲۹ ثانیه اول حاصل شد.
</p>
<p>
  <strong>محدودیت‌ها و کیفیت داده (<span class="ltr">{summary['completion_classification']}</span>):</strong>
  پوشش فاز PumpSwap و فعالیت خالق <strong>۱۰۰٪ کامل و تاییدشده آن‌چین</strong> است. در فاز Bonding Curve به دلیل وجود ۷۴٬۲۱۵ امضا که ۸۷٫۶٪ آن‌ها پراب‌های بدون تغییر ربات‌های MEV بودند، نمونه‌برداری سیستماتیک ۲٬۹۹۶ تراکنش موفق (ابتدا، انتها و کل ۸۶ دقیقه) انجام شد و بنابراین طبقه‌بندی تکمیل کل پژوهش صادقانه <code>VERIFIED_PARTIAL</code> ثبت شده است.
</p>

<h2>۱۳. مراجع و منابع داده</h2>
<ul>
  <li>Solana Mainnet RPC (PublicNode &amp; Mainnet-Beta) — <span class="ltr">maxSupportedTransactionVersion=1</span></li>
  <li>Pump.fun Official AMM IDL (<code>shared/schemas/pump_amm_idl.json</code>) — <code>init_boost</code> &amp; <code>boost_buy_and_burn</code></li>
  <li>Coinbase Exchange 1-Minute SOL-USD Historical Candles</li>
  <li>DEX Screener Snapshot (<code>2026-12-19T21:58:14Z</code>) &amp; RugCheck API Report</li>
  <li>uXento Off-Chain Metadata &amp; X/Twitter Public Posts (<code>@sunshinenath0</code>, <code>@Ruckus_thecat</code>)</li>
</ul>
"""

out_pdf = os.path.join(REPORTS, "04_RUCKUS_Research_Report_FA.pdf")
pdf_helper.html_to_pdf(body_html, out_pdf, title="گزارش پژوهش فارنزیک توکن RUCKUS")
print(f"[1] Generated PDF: {out_pdf} ({os.path.getsize(out_pdf):,} bytes)", flush=True)

pdf_pages_dir = os.path.join(EVID, "pdf_preview")
os.makedirs(pdf_pages_dir, exist_ok=True)
subprocess.run(["pdftoppm", "-png", "-r", "120", out_pdf, os.path.join(pdf_pages_dir, "page")], check=True)
pages = sorted(os.listdir(pdf_pages_dir))
print(f"    Rendered {len(pages)} PDF pages for visual QA: {pages}", flush=True)

raw_jsonl = os.path.join(RAW, "tx_cache.jsonl")
raw_gz = os.path.join(RAW, "tx_cache.jsonl.gz")
if os.path.exists(raw_jsonl):
    with open(raw_jsonl, "rb") as f_in, gzip.open(raw_gz, "wb", compresslevel=6) as f_out:
        shutil.copyfileobj(f_in, f_out)
    os.remove(raw_jsonl)
    print(f"[2] Compressed tx_cache.jsonl -> tx_cache.jsonl.gz ({os.path.getsize(raw_gz):,} bytes)", flush=True)

manifest_files = []
for fn in sorted(os.listdir(RAW)):
    if fn in ("manifest.json", ".gitkeep"): continue
    fp = os.path.join(RAW, fn)
    if os.path.isfile(fp):
        h = hashlib.sha256()
        with open(fp, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""): h.update(chunk)
        manifest_files.append({"filename": fn, "bytes": os.path.getsize(fp), "sha256": h.hexdigest()})
json.dump({"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "files": manifest_files}, open(os.path.join(RAW, "manifest.json"), "w"), indent=2)
print(f"    Saved raw/manifest.json ({len(manifest_files)} files)", flush=True)

summary_json = {
    "schema_version": "1.2.0",
    "agent": "SOL-Research-04",
    "token": "RUCKUS",
    "mint": summary["mint"],
    "pool": summary["pool"],
    "cutoff": {"utc": summary["cutoff_utc"], "tehran": summary["cutoff_tehran"], "unix": summary["cutoff_unix"]},
    "creation_utc": summary["creation_utc"],
    "creator": summary["creator"],
    "graduation_utc": summary["migration_utc"],
    "pool_creation_utc": summary["migration_utc"],
    "total_txs": cn["full_txs_fetched_in_cache"],
    "total_census_sigs_in_cutoff": {"mint": cn["mint_sigs_in_cutoff"], "pool": cn["pool_sigs_in_cutoff"]},
    "total_swaps": ps["regular_swaps"],
    "protocol_boost_events": ps["protocol_boost_events"],
    "protocol_boost_vol_sol": float(ps["protocol_boost_vol_sol"]),
    "protocol_boost_vol_usd": float(ps["protocol_boost_vol_usd"]),
    "protocol_boost_burned_tokens": float(ps["protocol_boost_burned_tokens"]),
    "protocol_boost_share_pct": float(ps["protocol_share_of_pumpswap_vol_pct"]),
    "unique_wallets": 644,
    "unique_pumpswap_traders": ps["unique_pumpswap_traders"],
    "volume_usd": float(ps["regular_volume_usd"]),
    "volume_incl_boost_usd": float(ps["total_incl_boost_vol_usd"]),
    "peak_mcap_usd": float(ps["peak_mcap_usd"]),
    "max_drawdown": float(ps["max_drawdown_pct"]) / 100.0,
    "liquidity_initial_usd": float(ps["liquidity_initial_usd"]),
    "liquidity_cutoff_usd": float(ps["liquidity_cutoff_usd"]),
    "creator_fee_sol": float(cf["1_creator_fee_revenue"]["sol"]),
    "creator_sale_proceeds_sol": float(cf["2_gross_token_sale_proceeds"]["sol"]),
    "creator_net_realized_cashflow_sol": float(cf["6_realized_pnl"]["net_cashflow_incl_fees_sol"]),
    "completion": summary["completion_classification"],
    "data_quality": summary["data_quality"],
    "key_findings": [
        "100% of 3,358 succeeded PumpSwap pool transactions <= cutoff recovered: 1,786 regular swaps (USD 41,282.47) + 29 protocol boost_buy_and_burn events (USD 1,051.77, 2.49% share) burning 52,371,876.13 RUCKUS.",
        "Protocol boost vault (DzrHx9sWkiTvCoYiySXbyr3f4XocHWR5YgrYM81KwMwk) was funded with 17.584505690 SOL from bonding curve reserves during MigrateV2/InitBoost and is now CLOSED (0 balance).",
        "Verified creator (EArQZbNCTQ8JDHNbCsoFVJK9qESqeiHguGtTSuT8kAXR) bought 96.45M RUCKUS at creation and dumped 89.67M (93%) within 29 seconds for 4.3891 SOL, then claimed 4.2982 SOL (USD 256.85) in official creator fees across 7 txs (net realized cashflow +4.6335 SOL / +USD 277.20).",
        "87.6% of the 74,215 bonding-curve mint signatures were 99.89% zero-balance-change no-op probes by two custom MEV/arb bot programs (GcKJeQNP... and 8Tww5R7Z...).",
        "Zero trades exceeded USD 500; liquidity fell -65.1% (USD 8,076.51 -> USD 2,817.29) solely from net selling (LP 100% locked/burned) and price dropped -84.23% from peak."
    ],
}
json.dump(summary_json, open(os.path.join(BASE, "summary.json"), "w"), indent=2)

status_json = {
    "agent": "SOL-Research-04",
    "token": "RUCKUS",
    "mint": summary["mint"],
    "pool": summary["pool"],
    "folder": "research/phase-01/04-RUCKUS",
    "stage": "COMPLETED",
    "identity_verified": True,
    "historical_data": "PUMPSWAP_100PCT_BC_SAMPLED",
    "transaction_count": cn["full_txs_fetched_in_cache"],
    "pumpswap_regular_swaps": ps["regular_swaps"],
    "protocol_boost_events": ps["protocol_boost_events"],
    "wallet_analysis": "COMPLETED",
    "creator_investigation": "COMPLETED",
    "excel_status": "COMPLETED",
    "pdf_status": "COMPLETED",
    "data_quality": summary["data_quality"],
    "overall_status": "COMPLETED",
    "completion": summary["completion_classification"],
    "last_update_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "blockers": [],
}
json.dump(status_json, open(os.path.join(BASE, "status.json"), "w"), indent=2)
print("[3] Wrote summary.json & status.json", flush=True)

tmp_dir = "/tmp/ruckus_xlsx_qa"
os.makedirs(tmp_dir, exist_ok=True)
subprocess.run(["libreoffice", "--headless", "--convert-to", "xlsx", "--outdir", tmp_dir, EXCEL_PATH], check=True, capture_output=True, timeout=120)
import openpyxl
wb_qa = openpyxl.load_workbook(os.path.join(tmp_dir, "04_RUCKUS_Forensic_Research.xlsx"), data_only=True)
errs = []
for name in wb_qa.sheetnames:
    ws = wb_qa[name]
    for row in ws.iter_rows(values_only=False):
        for c in row:
            v = str(c.value or "")
            if any(err in v for err in ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "Err:")):
                errs.append((name, c.coordinate, v))
print(f"[4] Excel LibreOffice formula QA: {len(wb_qa.sheetnames)} sheets checked | formula errors = {len(errs)}", flush=True)
if errs: print("    ERRORS:", errs[:10])
print("    Recalc checks:",
      "01_Dashboard!B11=", wb_qa["01_Dashboard"]["B11"].value,
      "01_Dashboard!B14=", wb_qa["01_Dashboard"]["B14"].value,
      "19_Creator_Financials!B9=", wb_qa["19_Creator_Financials"]["B9"].value,
      "Protocol_Boost_Analysis!G34=", wb_qa["Protocol_Boost_Analysis"]["G34"].value,
      flush=True)
