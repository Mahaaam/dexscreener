#!/usr/bin/env python3
"""Step 09: Generate Persian RTL PDF Report, status.json, compress >5MB raw files, and write MANIFEST."""
import gzip, hashlib, json, os, shutil, sys
from datetime import datetime, timezone

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
from pdf_helper import html_to_pdf

BASE = "/workspace/solana-intel/research/phase-01/01-SixM"
RAW = f"{BASE}/raw"
PROC = f"{BASE}/processed"
EVID = f"{BASE}/evidence"
OUT_PDF = f"{BASE}/reports/01_SixM_Research_Report_FA.pdf"

summary = json.load(open(f"{BASE}/summary.json"))

def img_uri(fname):
    return "file://" + os.path.abspath(f"{EVID}/{fname}")

body_html = f"""
<div style="background:#0b3d66;color:#fff;padding:18px 22px;border-radius:6px;margin-bottom:16px;">
  <h1 style="color:#fff;margin:0 0 6px 0;font-size:20pt;">گزارش تحقیقات فارنزیک آنچین توکن SixM</h1>
  <div style="font-size:10.5pt;opacity:0.95;">پروژه اطلاعات لانچ توکن‌های سولانا — فاز ۰۱ | عامل مستقل: <span class="ltr">SOL-Research-01</span></div>
  <div style="font-size:9.5pt;margin-top:6px;opacity:0.9;">
    زمان برش مشترک: <span class="ltr">2026-12-19T21:56:00Z</span> (<span class="ltr">2026-12-20T01:26:00+03:30</span> تهران) | طبقه‌بندی تکمیل: <b>VERIFIED_PARTIAL</b>
  </div>
</div>

<h2>۱. خلاصه اجرایی (Executive Summary)</h2>
<p>این گزارش نتایج تحقیقات مستقل و مبتنی بر شواهد آنچین برای توکن <b>SixM</b> بر بستر بلاکچین سولانا را از لحظه ایجاد اولیه (<span class="ltr">2026-12-19T18:26:50Z</span>) تا زمان برش مشترک (<span class="ltr">2026-12-19T21:56:00Z</span>، معادل ۳ ساعت و ۲۹ دقیقه عمر) ارائه می‌دهد. تحقیقات فارنزیک پنج یافته کلیدی و مستند به امضای تراکنش را اثبات کرد:</p>
<ul>
  <li><b>سازنده واقعی و عدم فروش توکن [VERIFIED]:</b> سازنده واقعی کیف‌پول <code class="ltr">FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz</code> است (پلتفرم RugCheck به اشتباه PDA تنظیمات کارمزد را سازنده نمایش داده بود). سازنده هنگام ایجاد، ۱۰,۰۰۰,۰۰۰ واحد (۱٪ عرضه) را به ارزش <span class="ltr">0.283080 SOL</span> خریداری و ۶ دقیقه بعد مبلغ <span class="ltr">9,999,999.999999 SixM</span> را به حساب اسکرو/قفل <code class="ltr">8torN9gKpYwwwmm9SShYCRUfyChhnWJLJVKTfesJ3eXj</code> منتقل کرد و تا زمان برش <b>هیچ فروشی</b> انجام نداد.</li>
  <li><b>درآمد کارمزد رسمی سازنده [VERIFIED]:</b> از طریق سازوکار اشتراک کارمزد اجتماعی (<span class="ltr">Social Fee PDA: FL8qnATMjjXbjDeYxUE3DdSDsXhmwMwKgkCnJGrJvDNN</span>)، دقیقاً <b><span class="ltr">103.841441 SOL</span></b> (معادل <b><span class="ltr">USD 6,202.70</span></b> در نرخ دقیقه‌ای تاریخی) مختص SixM در ۷ تراکنش جارو و توسط <code class="ltr">De5f1AYp4Kj6JGvHf81RFXUCzwxrgYZbjmJTbhr5rEA5</code> برداشت شد (۸.۹۱۵۶ SOL متعلق به توکن‌های دیگر روی همین PDA کاملاً تفکیک و حذف شد). علاوه بر این، <b><span class="ltr">57.099482 SOL</span></b> کارمزد برداشت‌نشده در خزانه کارمزد PumpSwap (<code class="ltr">HxAWP6nxrbEZyFBmGVKB44VCe83zCgx2i5AArGeipkCk</code>) مشاهده شد.</li>
  <li><b>بوست رسمی پروتکل PumpSwap (<span class="ltr">InitBoost</span> و <span class="ltr">BoostBuyAndBurn</span>) [VERIFIED]:</b> در تراکنش مهاجرت، پروتکل Pump.fun مبلغ <b><span class="ltr">17.585260 SOL</span></b> از باندینگ کرو به خزانه بوست <code class="ltr">J8wnTWwbUnP2CAmPo7x1oe9jubA6KgyGBRGzEQ7jn9Ti</code> منتقل کرد. در ۲۸ تراکنش موفق (از ۳۳ تلاش) طی ۵ دقیقه و ۲۱ ثانیه، کل این مبلغ (معادل <b><span class="ltr">USD 1,048.47</span></b>، تنها ۰.۱۰٪ کل حجم PumpSwap) برای بازخرید و سوزاندن <b><span class="ltr">15,686,676.449562 SixM</span></b> (۹۹.۹۹۹۲٪ کل توکن‌های سوزانده‌شده) مصرف شد و موجودی خزانه به صفر رسید.</li>
  <li><b>رقابت شدید ربات‌ها و MEV [VERIFIED]:</b> سرشماری ۱۰۰٪ کامل امضاها نشان داد <b>۳۱,۲۲۲</b> تراکنش روی باندینگ کرو (۳۹.۷۶٪ ناموفق) و <b>۳۸۸,۷۲۶</b> تراکنش روی استخر PumpSwap تا زمان برش ثبت شده است که <b>۵۶.۱۷٪</b> آن‌ها ناموفق و <b>۹۸.۲۴٪</b> آن‌ها در اسلات‌های چندتراکنشی رخ داده‌اند.</li>
  <li><b>پایداری نقدینگی و بازیابی قیمت [SUPPORTED]:</b> با وجود افت ۸۰.۴۶٪ از سقف ارزش بازار (<span class="ltr">USD 291,026</span>)، نقدینگی استخر اصلی از <span class="ltr">USD 8,278</span> در زمان مهاجرت به <b><span class="ltr">USD 31,205</span></b> (+۲۷۷٪) در زمان برش افزایش یافت و توکن در ارزش بازار حدود ۲۰۰ هزار دلار و با توزیع گسترده دارندگان فعال باقی ماند.</li>
</ul>

<h2>۲. شناسایی فنی توکن (Token Identification)</h2>
<table>
  <tr><th>پارامتر</th><th>مقدار تأییدشده</th><th>وضعیت تأیید</th></tr>
  <tr><td>نام و نماد</td><td>SixM (<span class="ltr">SixM</span>)</td><td>VERIFIED</td></tr>
  <tr><td>آدرس Mint</td><td><code class="ltr">HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump</code></td><td>VERIFIED</td></tr>
  <tr><td>برنامه توکن و اعشار</td><td><code class="ltr">TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb</code> (Token-2022) — ۶ رقم اعشار</td><td>VERIFIED</td></tr>
  <tr><td>عرضه اولیه / فعلی</td><td><span class="ltr">1,000,000,000</span> اولیه | <span class="ltr">984,313,205.547590</span> فعلی (<span class="ltr">15,686,794.45</span> سوخته)</td><td>VERIFIED</td></tr>
  <tr><td>اختیارات Mint / Freeze / Metadata</td><td>هر سه لغو/تغییرناپذیر (<span class="ltr">null / immutable</span>) — بدون TransferFee</td><td>VERIFIED</td></tr>
  <tr><td>استخر اصلی PumpSwap</td><td><code class="ltr">5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts</code> (۱۰۰٪ LP قفل/سوخته)</td><td>VERIFIED</td></tr>
  <tr><td>استخرهای فرعی شناسایی‌شده</td><td>۴ استخر کوچک Meteora (مجموع نقدینگی کمتر از ۱۶۵ دلار) + ۳ جفت فرعی Pump.fun</td><td>API_REPORTED</td></tr>
</table>

<h2>۳. تاریخچه کامل لانچ و فاز پیش از مهاجرت (Bonding Curve)</h2>
<p>توکن SixM در اسلات <span class="ltr">483501476</span> و زمان <span class="ltr">2026-12-19T18:26:50Z</span> (<span class="ltr">21:56:50+03:30</span> تهران) با تراکنش <code class="ltr">2p7uyEd4USsR3Ld1ceucgsvo2dC1PFFwFxu3p8xVG7FubYVDvmVwNgoYzJ19XdmAo63svKJ5Zti1j7KEzjPpKPsc</code> ایجاد شد. منحنی باندینگ (<code class="ltr">HgrfaPJm1Mjp1q4BbhGmC3hNMZXkDp39kDGvq8YaHMya</code>) طی <b>۸۵۶ ثانیه (۱۴ دقیقه و ۱۶ ثانیه)</b> تکمیل شد و ۳۱,۲۲۲ امضا (۱۸,۸۰۹ موفق و ۱۲,۴۱۳ ناموفق) ثبت کرد. در همان اسلات، سازنده با تراکنش <code class="ltr">3sMoY4YvH25BhQoqBnWCcucKPrNxftarrd2rjKsQtsBW8ecrRAMabaSzwmuvzj7a7jMENLhze3k1AcVLejUFETjH</code> اشتراک کارمزد اجتماعی را فعال نمود.</p>

<h2>۴. تحلیل مهاجرت استخر (Pool Migration Analysis)</h2>
<p>مهاجرت در اسلات <span class="ltr">483505409</span> و زمان <span class="ltr">2026-12-19T18:41:06Z</span> (<span class="ltr">22:11:06+03:30</span> تهران) با تراکنش <code class="ltr">5AUSdEKtwpZAoxhJ1SNfbY9Gc34wnthnbtSQcyYMZw5yQSGZQXDpFbraVkp7CXGgxmpXFdqTdE46nUs2DaWsgx8Q</code> انجام شد. از مجموع <span class="ltr">87.099893461 SOL</span> خارج‌شده از باندینگ کرو، دقیقاً <b><span class="ltr">69.501142452 SOL</span></b> همراه با <b><span class="ltr">201,923,718.164176 SixM</span></b> به استخر PumpSwap منتقل شد (نقدینگی اولیه حدود <span class="ltr">USD 8,277.59</span>) و دقیقاً <b><span class="ltr">17.585259958 SOL</span></b> به خزانه بوست رسمی پروتکل (<span class="ltr">InitBoost</span>) واریز گردید.</p>

<h2>۵. تحلیل کامل بوست رسمی پروتکل PumpSwap (<span class="ltr">Protocol Boost Analysis</span>)</h2>
<p>بر اساس IDL رسمی <span class="ltr">pump_amm.json</span>، دستورالعمل‌های <code class="ltr">init_boost</code> (<span class="ltr">8ce9215e845ac28f</span>) و <code class="ltr">boost_buy_and_burn</code> (<span class="ltr">694406af000723a2</span>) رمزگشایی و ۱۰۰٪ تراکنش‌های خزانه بوست (<code class="ltr">J8wnTWwbUnP2CAmPo7x1oe9jubA6KgyGBRGzEQ7jn9Ti</code>) بررسی شدند. این عملیات سرمایه‌گذاری سازنده، تبلیغ پولی DexScreener یا حجم ارگانیک نیست:</p>
<table>
  <tr><th>شاخص بوست پروتکل</th><th>مقدار دقیق آنچین</th><th>توضیحات</th></tr>
  <tr><td>تأمین مالی اولیه خزانه بوست</td><td><span class="ltr">17.585259958 SOL</span> (<span class="ltr">17,585,259,958 lamports</span>)</td><td>منبع: باندینگ کرو SixM در تراکنش مهاجرت</td></tr>
  <tr><td>تعداد تراکنش‌های <span class="ltr">BoostBuyAndBurn</span></td><td>۳۳ تلاش (۲۸ موفق / ۵ ناموفق <span class="ltr">Custom: 6004</span>)</td><td>اجرا هر ~۱۱ ثانیه طی ۵ دقیقه و ۲۱ ثانیه اول</td></tr>
  <tr><td>کل ارزش بازخرید پروتکل</td><td><span class="ltr">17.585259958 SOL</span> | <b><span class="ltr">USD 1,048.47</span></b></td><td>مانده فعلی خزانه: <b>صفر</b> (حساب بسته شده)</td></tr>
  <tr><td>کل توکن سوزانده‌شده</td><td><b><span class="ltr">15,686,676.449562 SixM</span></b> (<span class="ltr">1.5687%</span> عرضه)</td><td>۹۹.۹۹۹۲٪ کل کاهش عرضه آنچین</td></tr>
  <tr><td>سهم از حجم کل PumpSwap</td><td><b>۰.۱۰٪</b> از حجم GeckoTerminal (<span class="ltr">USD 1,048,113</span>)</td><td>حجم بدون بوست پروتکل: <span class="ltr">USD 1,047,064.25</span></td></tr>
</table>
<p><img src="{img_uri('03_protocol_boost_buybacks.png')}" alt="Protocol Boost Buybacks"/></p>

<h2>۶. تحلیل فعالیت معاملاتی، قیمت و نقدینگی</h2>
<p>بر اساس ۱۹۶ کندل ۱ دقیقه‌ای کامل GeckoTerminal، حجم کل معاملات استخر PumpSwap تا زمان برش به <b><span class="ltr">USD 1,048,112.72</span></b> رسید (تطبیق نزدیک با DexScreener به میزان <span class="ltr">USD 961,724.74</span> و ۲۳,۴۶۱ معامله در اسنپ‌شات برش). قیمت پس از ثبت سقف ارزش بازار ۲۹۱ هزار دلار، افت ۸۰.۴۶٪ را تجربه کرد اما تا سطح ۲۰۰ هزار دلار در لحظه برش بازیابی شد و نقدینگی استخر به <span class="ltr">USD 31,204.80</span> رسید.</p>
<p><img src="{img_uri('01_price_mcap_drawdown.png')}" alt="Market Cap and Drawdown"/></p>
<p><img src="{img_uri('02_minute_volume_and_census.png')}" alt="Minute Volume and Census"/></p>

<h2>۷. تحقیقات سازنده، کیف‌پول‌های مرتبط و صورت مالی ۸ دسته</h2>
<p>تمامی ۳۷ تراکنش کیف‌پول سازنده (<code class="ltr">FiRXNvGST9SFQKq1KzmXxyYD2BFDj8QyGhazhfvAX7uz</code>) و تمامی ۱۸ تراکنش خزانه کارمزد اجتماعی (<code class="ltr">FL8qnATMjjXbjDeYxUE3DdSDsXhmwMwKgkCnJGrJvDNN</code>) به صورت ۱۰۰٪ بررسی شدند:</p>
<table>
  <tr><th>دسته مالی</th><th>مقدار (SOL)</th><th>معادل (USD)</th><th>تعداد تراکنش</th><th>توضیحات</th></tr>
  <tr><td>۱. درآمد کارمزد سازنده (برداشت‌شده)</td><td><span class="ltr">103.841441</span></td><td><span class="ltr">6,202.70</span></td><td>۷</td><td>مختص SixM (+ <span class="ltr">57.099482 SOL</span> برداشت‌نشده در خزانه HxAWP6..)</td></tr>
  <tr><td>۲. درآمد ناخالص فروش توکن</td><td><span class="ltr">0.000000</span></td><td><span class="ltr">0.00</span></td><td>۰</td><td>هیچ فروشی توسط سازنده انجام نشده است</td></tr>
  <tr><td>۳. هزینه تحصیل توکن</td><td><span class="ltr">0.283080</span></td><td><span class="ltr">16.90</span></td><td>۱</td><td>خرید اولیه ۱۰ میلیون SixM در CreateV2</td></tr>
  <tr><td>۴. هزینه‌های شبکه و راه‌اندازی</td><td><span class="ltr">0.370864</span></td><td><span class="ltr">22.15</span></td><td>۳</td><td>اجاره حساب‌ها، انعام Jito و راه‌اندازی اسکرو</td></tr>
  <tr><td>۵. جریان نقدی نقدینگی</td><td><span class="ltr">0.000000</span></td><td><span class="ltr">0.00</span></td><td>۰</td><td>مهاجرت خودکار توسط پروتکل Pump.fun</td></tr>
  <tr><td>۶. سود/زیان محقق‌شده خالص</td><td><span class="ltr">+103.187497</span></td><td><span class="ltr">+6,163.65</span></td><td>۱۰</td><td>صرفاً بر پایه کارمزد برداشت‌شده منهای هزینه‌ها</td></tr>
  <tr><td>۷. دارایی تحقق‌نیافته (اسکرو)</td><td><span class="ltr">~33.4</span></td><td><span class="ltr">~2,007</span></td><td>۱</td><td>۹,۹۹۹,۹۹۹.۹۹۹۹۹۹ SixM قفل در <code class="ltr">8torN9gK..</code></td></tr>
  <tr><td>۸. انتقالات بدون انتساب مشخص</td><td><span class="ltr">0.404088</span></td><td><span class="ltr">~24.14</span></td><td>۱</td><td>برداشت به <code class="ltr">AmhNVheF..</code> (مالک نهایی نامشخص)</td></tr>
</table>
<p><img src="{img_uri('04_creator_financials_and_holders.png')}" alt="Creator Financials and Holders"/></p>

<h2>۸. معاملات خودکار، تفکیک ۶ دسته بازیگر و سلامت بازار</h2>
<p>نرخ خطای ۵۶.۱۷٪ در استخر PumpSwap و وقوع ۹۸.۲۴٪ امضاها در اسلات‌های چندتراکنشی، حضور بسیار پررنگ ربات‌های MEV و آربیتراژ را اثبات می‌کند. در عین حال، توزیع دارندگان (بزرگ‌ترین دارنده غیر-استخر تنها ۲.۸۴٪ عرضه و امتیاز ریسک ۱ در RugCheck) و تفکیک ۶ دسته بازیگر نشان می‌دهد معاملات شخص ثالث مستقل نیز سهم قابل توجهی در حفظ نقدینگی داشته‌اند.</p>
<p><img src="{img_uri('05_actor_categories_and_bot_metrics.png')}" alt="Actor Categories and Bot Metrics"/></p>

<h2>۹. بازاریابی و عوامل بیرونی</h2>
<p>پروفایل DexScreener وب‌سایت <code class="ltr">https://benicoinrbh.lol/</code> و حساب X <code class="ltr">https://x.com/PlaySixM</code> را ثبت کرده است. هیچ بوست پولی DexScreener در پاسخ API مشاهده نشد (<span class="ltr">boosts: undefined</span>) و هزینه‌های احتمالی بازاریابی خارج از زنجیره در وضعیت <b>UNKNOWN</b> قرار دارد.</p>

<h2>۱۰. ارزیابی موفقیت/شکست، محدودیت‌ها و کیفیت داده</h2>
<p>توکن SixM در بازه مشاهده‌شده (۳ ساعت و ۲۹ دقیقه) نشانه‌های <b>پایداری نسبی</b> شامل رشد +۲۷۷٪ نقدینگی، بازیابی قیمت تا ارزش بازار ۲۰۰ هزار دلار، عدم فروش توسط سازنده و توزیع مناسب دارندگان را نشان داد؛ اما به دلیل کوتاه بودن عمر توکن، ریسک نوسان شدید (افت ۸۰.۵٪ قبلی) همچنان پابرجاست. <b>محدودیت کلیدی کیفیت داده:</b> با وجود صفحه‌بندی ۱۰۰٪ کامل تمامی ۴۱۹,۹۴۸ امضا و رمزگشایی ۱۰۰٪ تراکنش‌های سازنده، خزانه کارمزد و بوست پروتکل، رمزگشایی کامل تمام ۱۷۰,۳۸۹ تراکنش موفق PumpSwap از طریق RPC رایگان عمومی ممکن نبود و بر پایه نمونه طبقه‌بندی‌شده (۱,۳۴۷ تراکنش کامل + ۱۹۶ کندل ۱ دقیقه‌ای کامل GeckoTerminal) انجام شد؛ بنابراین طبقه‌بندی تکمیل <b>VERIFIED_PARTIAL</b> ثبت گردید.</p>

<h2>۱۱. مراجع و اسناد پشتیبان</h2>
<p>تمامی داده‌های خام، اسکریپت‌ها، فایل اکسل ۲۶ کاربرگی (<code class="ltr">excel/01_SixM_Forensic_Research.xlsx</code>) و داده‌های پردازش‌شده ماشین‌خوان (<code class="ltr">processed/</code>) برای بازبینی مستقل نگهداری شده‌اند. منابع اصلی: Solana Mainnet RPC، Pump.fun Official IDL، GeckoTerminal API v2، DexScreener API، RugCheck API v1 و Coinbase Exchange 1m SOL/USD.</p>
"""

html_to_pdf(body_html, OUT_PDF, title="گزارش تحقیقات فارنزیک توکن SixM")
print(f"PDF SAVED: {OUT_PDF} ({os.path.getsize(OUT_PDF)/1024:.1f} KB)")

status_obj = {
    "agent": "SOL-Research-01",
    "token": "SixM",
    "mint": "HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump",
    "pool": "5jUWCq5Z7RZGXuP6xt5cpPvwYB1zXPJPoii5fiNL7Kts",
    "folder": "research/phase-01/01-SixM",
    "stage": "COMPLETED",
    "identity_verified": True,
    "historical_data": "VERIFIED_PARTIAL",
    "transaction_count": summary["total_txs"],
    "census_signature_count": summary["total_census_sigs_le_cutoff"],
    "swap_event_count": summary["total_swaps"],
    "wallet_analysis": "COMPLETED",
    "creator_investigation": "COMPLETED",
    "protocol_boost_analysis": "COMPLETED",
    "excel_status": "COMPLETED",
    "pdf_status": "COMPLETED",
    "data_quality": "VERIFIED_PARTIAL",
    "overall_status": "COMPLETED",
    "completion": "VERIFIED_PARTIAL",
    "last_update_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "blockers": ["Public free Solana RPC rate limits prevent full getTransaction decode of all 189,198 succeeded signatures; complete signature census (419,948) + 100% creator/fee/boost/launch + 196m OHLCV + stratified decode completed (VERIFIED_PARTIAL)."]
}
with open(f"{BASE}/status.json", "w") as f:
    json.dump(status_obj, f, indent=2)

for fname in os.listdir(RAW):
    fpath = f"{RAW}/{fname}"
    if os.path.isfile(fpath) and not fname.endswith(".gz") and os.path.getsize(fpath) > 5 * 1024 * 1024:
        gz_path = fpath + ".gz"
        with open(fpath, "rb") as fin, gzip.open(gz_path, "wb", compresslevel=6) as fout:
            shutil.copyfileobj(fin, fout)
        os.remove(fpath)
        print(f"Compressed {fname} -> {os.path.basename(gz_path)} ({os.path.getsize(gz_path)/1024/1024:.2f} MB)")

manifest = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "files": []}
for fname in sorted(os.listdir(RAW)):
    if fname in (".gitkeep", "MANIFEST.json"): continue
    fpath = f"{RAW}/{fname}"
    if not os.path.isfile(fpath): continue
    h = hashlib.sha256()
    with open(fpath, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    manifest["files"].append({"filename": fname, "size_bytes": os.path.getsize(fpath), "sha256": h.hexdigest()})
with open(f"{RAW}/MANIFEST.json", "w") as f:
    json.dump(manifest, f, indent=2)
print(f"MANIFEST.json written with {len(manifest['files'])} raw files; max raw file size = {max(x['size_bytes'] for x in manifest['files'])/1024/1024:.2f} MB")
