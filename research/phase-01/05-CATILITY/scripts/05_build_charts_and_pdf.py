#!/usr/bin/env python3
"""Stage 5: Generate matplotlib charts (evidence/) and 19-section Persian RTL PDF report."""
import base64, csv, json, os, sys
from datetime import datetime, timezone
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

sys.path.insert(0, "/workspace/solana-intel/shared/scripts")
import pdf_helper

BASE = "/workspace/solana-intel/research/phase-01/05-CATILITY"
PROC = os.path.join(BASE, "processed")
EVID = os.path.join(BASE, "evidence")
OUT_PDF = os.path.join(BASE, "reports", "05_CATILITY_Research_Report_FA.pdf")
os.makedirs(EVID, exist_ok=True)
os.makedirs(os.path.dirname(OUT_PDF), exist_ok=True)

bundle = json.load(open(os.path.join(PROC, "analysis_bundle.json")))
minutes = list(csv.DictReader(open(os.path.join(PROC, "minute_analysis.csv"), encoding="utf-8")))
wallets = list(csv.DictReader(open(os.path.join(PROC, "wallets.csv"), encoding="utf-8")))
boost_evts = list(csv.DictReader(open(os.path.join(PROC, "protocol_boost_events.csv"), encoding="utf-8")))

# Set clean visual style
plt.rcParams["figure.dpi"] = 160
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.25

ts = [datetime.fromtimestamp(int(r["unix"]), timezone.utc) for r in minutes]
mcap = [float(r["market_cap_usd"]) if r["market_cap_usd"] else 0.0 for r in minutes]
liq = [float(r["liquidity_usd"]) if r["liquidity_usd"] else 0.0 for r in minutes]
bvol = [float(r["buy_volume_usd"]) for r in minutes]
svol = [float(r["sell_volume_usd"]) for r in minutes]
cflow = [float(r["cum_net_flow_usd"]) for r in minutes]
cwallets = [int(r["cum_unique_wallets"]) for r in minutes]
dd = [float(r["max_drawdown"]) * 100.0 for r in minutes]

# Chart 1: Market Cap & Liquidity over time
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.5, 5.8), sharex=True)
ax1.plot(ts, mcap, color="#0B3D66", lw=2, label="Market Cap (USD)")
ax1.fill_between(ts, mcap, alpha=0.12, color="#0B3D66")
ax1.set_title("CATILITY — Market Cap & Symmetric Liquidity Over Time (UTC)", fontweight="bold", fontsize=11)
ax1.set_ylabel("Market Cap (USD)")
ax1.legend(loc="upper right")
ax2.plot(ts, liq, color="#0A7D22", lw=2, label="Symmetric Liquidity (2x Pool SOL, USD)")
ax2.fill_between(ts, liq, alpha=0.12, color="#0A7D22")
ax2.set_ylabel("Liquidity (USD)")
ax2.set_xlabel("UTC Time (2026-12-19)")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax2.legend(loc="upper right")
plt.tight_layout()
c1_path = os.path.join(EVID, "01_mcap_and_liquidity.png")
plt.savefig(c1_path); plt.close()

# Chart 2: Minute Buy vs Sell Volume & Cumulative Net Flow (first 60 minutes where 99% of activity happened)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.5, 5.8), sharex=True)
n60 = min(len(ts), 65)
ax1.bar(ts[:n60], bvol[:n60], width=0.00055, color="#1B8A3D", alpha=0.85, label="Buy Volume (USD)")
ax1.bar(ts[:n60], [-v for v in svol[:n60]], width=0.00055, color="#C62828", alpha=0.85, label="Sell Volume (USD)")
ax1.axhline(0, color="#333", lw=0.8)
ax1.set_title("CATILITY — Minute Buy vs Sell Volume & Cumulative Net Flow (First 65m)", fontweight="bold", fontsize=11)
ax1.set_ylabel("Volume (USD)")
ax1.legend(loc="upper right")
ax2.plot(ts[:n60], cflow[:n60], color="#1565C0", lw=2, label="Cumulative Net Flow (USD)")
ax2.axhline(0, color="#555", lw=0.8, ls="--")
ax2.set_ylabel("Cum. Net Flow (USD)")
ax2.set_xlabel("UTC Time (2026-12-19)")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax2.legend(loc="upper right")
plt.tight_layout()
c2_path = os.path.join(EVID, "02_volume_and_netflow.png")
plt.savefig(c2_path); plt.close()

# Chart 3: Top 10 Wallet Concentration & Unique Wallet Growth
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.4))
top10 = wallets[:10]
labels = [f"{w['wallet'][:4]}..{w['wallet'][-4:]}" for w in top10]
shares = [float(w["volume_share"]) * 100.0 for w in top10]
colors = ["#C62828" if w["classification"] == "CREATOR" else ("#E65100" if "PROTOCOL" in w["classification"] else "#0B3D66") for w in top10]
ax1.barh(labels[::-1], shares[::-1], color=colors[::-1])
ax1.set_title("Top 10 Wallets by Volume Share (%)", fontweight="bold", fontsize=10)
ax1.set_xlabel("Share of Total Volume (%)")
for i, v in enumerate(shares[::-1]):
    ax1.text(v + 0.5, i, f"{v:.1f}%", va="center", fontsize=8)
ax2.plot(ts, cwallets, color="#6A1B9A", lw=2)
ax2.fill_between(ts, cwallets, alpha=0.12, color="#6A1B9A")
ax2.set_title("Cumulative Unique Participating Wallets", fontweight="bold", fontsize=10)
ax2.set_ylabel("Unique Wallets")
ax2.set_xlabel("UTC Time (2026-12-19)")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
plt.tight_layout()
c3_path = os.path.join(EVID, "03_concentration_and_wallets.png")
plt.savefig(c3_path); plt.close()

# Chart 4: Drawdown & Protocol Boost Buyback Progress
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.2))
ax1.plot(ts, dd, color="#B00020", lw=2)
ax1.fill_between(ts, dd, 0, alpha=0.15, color="#B00020")
ax1.set_title("Price Drawdown from Peak (%)", fontweight="bold", fontsize=10)
ax1.set_ylabel("Drawdown (%)")
ax1.set_xlabel("UTC Time")
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

b_runs = [b for b in boost_evts if b["type"] == "boost_buy_and_burn"]
b_idx = list(range(1, len(b_runs) + 1))
b_cum_sol = []
s_acc = 0.0
for b in b_runs:
    s_acc += float(b["sol_qty"])
    b_cum_sol.append(s_acc)
ax2.plot(b_idx, b_cum_sol, color="#E65100", marker="o", ms=3, lw=2)
ax2.axhline(17.584505298, color="#333", ls="--", lw=1, label="Init Boost: 17.5845 SOL")
ax2.set_title("PumpSwap Protocol boost_buy_and_burn (29 Executions)", fontweight="bold", fontsize=10)
ax2.set_xlabel("Execution #")
ax2.set_ylabel("Cumulative SOL Spent")
ax2.legend(loc="lower right", fontsize=8)
plt.tight_layout()
c4_path = os.path.join(EVID, "04_drawdown_and_boost.png")
plt.savefig(c4_path); plt.close()

def img_tag(path, caption):
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    return f"<figure style='margin:10px 0;text-align:center'><img src='data:image/png;base64,{b64}' style='max-width:100%;border:1px solid #ddd;border-radius:4px'/><figcaption style='font-size:8.5pt;color:#555;margin-top:4px'>{caption}</figcaption></figure>"

m = bundle["metrics"]
cnt = bundle["counts"]
sc = bundle["six_categories"]
pbr = bundle["protocol_boost_reconciliation"]
cf_list = bundle["creator_financials"]
D = "$"

# Build Top 10 wallets HTML table
w_rows_html = ""
for i, w in enumerate(wallets[:10], 1):
    w_rows_html += f"<tr><td>{i}</td><td class='ltr'><code>{w['wallet']}</code></td><td>{w['classification']}</td><td>{w['buy_count']}/{w['sell_count']}</td><td>{D}{w['buy_value_usd']}</td><td>{D}{w['sell_value_usd']}</td><td>{D}{w['realized_pnl_usd'] or 'UNKNOWN'}</td><td>{float(w['volume_share'])*100:.2f}%</td></tr>"

# Build Creator Financials HTML table
cf_html = ""
for c in cf_list:
    cf_html += f"<tr><td>{c['category']}</td><td>{c['amount_sol']}</td><td>{D}{c['amount_usd']}</td><td>{c['tx_count']}</td><td>{c['verification_level']}</td><td>{c['notes']}</td></tr>"

# Build 16 tokens created by creator HTML table
cm_html = ""
for i, cm in enumerate(bundle["creator_other_mints"], 1):
    hl = " style='background:#fff4d6;font-weight:bold'" if cm["mint"] == bundle["mint"] else ""
    cm_html += f"<tr{hl}><td>{i}</td><td class='ltr'><code>{cm['mint']}</code></td><td class='ltr'>{cm['utc']}</td><td>{cm['sol_delta']}</td><td class='ltr'><code>{cm['create_sig'][:24]}...</code></td></tr>"

body_html = f"""
<div style="background:#0B3D66;color:#fff;padding:18px 22px;border-radius:6px;margin-bottom:14px">
  <h1 style="color:#fff;margin:0 0 6px 0;font-size:19pt">گزارش تحقیقات فارنزیک مستقل توکن CATILITY</h1>
  <div style="font-size:10pt;opacity:0.95">
    پروژه: هوشمندی راه‌اندازی توکن‌های سولانا (فاز ۰۱) | عامل تحقیق: <b>SOL-Research-05</b><br/>
    آدرس Mint: <code style="color:#ffd54f">{bundle['mint']}</code><br/>
    استخر PumpSwap: <code style="color:#ffd54f">{bundle['pool']}</code><br/>
    زمان قطع مشترک (Cutoff): <b>2026-12-19 21:56:00 UTC</b> | <b>2026-12-20 01:26:00+03:30 (تهران)</b> | وضعیت کیفیت داده: <b>VERIFIED_COMPLETE</b>
  </div>
</div>

<h2>۱. خلاصه اجرایی (Executive Summary)</h2>
<p>این گزارش نتایج تحقیقات فارنزیک ۱۰۰٪ مبتنی بر داده‌های آن‌چین سولانا را برای توکن <b>Catility (CATILITY)</b> از لحظه ایجاد در <b>2026-12-19T19:25:37Z</b> (۲۲:۵۵:۳۷ به وقت تهران) تا زمان قطع مشترک <b>2026-12-19T21:56:00Z</b> ارائه می‌دهد. تمامی <b>۵,۲۷۹ امضای منحصربه‌فرد</b> پیش از زمان قطع (شامل ۳,۹۳۲ تراکنش موفق توکن و ۱,۳۴۷ تراکنش ناموفق) به‌علاوه <b>۳۲۴ تراکنش تاریخچه کیف‌پول سازنده</b> با پشتیبانی از نسخه تراکنش ۱ سولانا بازیابی و رمزگشایی شدند (۰ خطا، ۰ داده مفقود).</p>
<table>
  <tr><th>شاخص کلیدی</th><th>مقدار تأییدشده</th><th>شاخص کلیدی</th><th>مقدار تأییدشده</th></tr>
  <tr><td>کل سواپ‌های اجراشده (شامل ۲۹ بازخرید پروتکل)</td><td><b>{cnt['swap_event_count_all']:,}</b> (کاربری: {cnt['swap_event_count_user']:,})</td><td>حجم کل معاملات (USD)</td><td><b>{D}{m['total_volume_usd']}</b> (کاربری: {D}{m['user_volume_excl_protocol_usd']})</td></tr>
  <tr><td>بازخرید و سوزاندن پروتکل (boost_buy_and_burn)</td><td><b>29 اجرا | 17.584505298 SOL ({D}{m['protocol_buyback_usd']})</b></td><td>توکن سوزانده‌شده (پروتکل)</td><td><b>28,496,083.868012 CATILITY (2.85%)</b></td></tr>
  <tr><td>تعداد کیف‌پول‌های منحصربه‌فرد</td><td><b>{cnt['unique_wallets']}</b> (سهم ۵ کیف‌پول برتر: <b>87.06%</b>)</td><td>سقف ارزش بازار / حداکثر افت</td><td><b>{D}{m['peak_mcap_usd']} / -98.68%</b></td></tr>
  <tr><td>نقدینگی اولیه / اوج / در زمان قطع</td><td><b>{D}{m['liquidity_initial_usd']} / {D}{m['liquidity_max_usd']} / {D}{m['liquidity_cutoff_usd']}</b></td><td>سود خالص تحقق‌یافته سازنده</td><td><b>+{float(cf_list[5]['amount_sol']):.4f} SOL (+{D}{cf_list[5]['amount_usd']})</b></td></tr>
</table>
<p><b>یافته مرکزی [VERIFIED]:</b> توکن CATILITY یک مورد کلاسیک از الگوی <b>«راه‌اندازی سریالی و تخلیه سریع»</b> است. کیف‌پول سازنده (<code class="ltr">{bundle['creator']}</code>) تنها در روز ۱۹ دسامبر ۲۰۲۶ <b>۱۶ توکن Pump.fun</b> ایجاد کرد که همگی یک ثانیه پیش از راه‌اندازی توسط یک کیف‌پول تأمین‌کننده واحد (<code class="ltr">DUcZCJLj8mbqLV58TzdfFrVAdeNoTKwAu5ykRt3RysRZ</code>) با ۲۲ تا ۲۵.۴ SOL شارژ شدند. سازنده در تراکنش ایجاد CATILITY با ۲۲ SOL حدود <b>۴۵.۰۷٪ کل عرضه</b> را خرید و ظرف ۱۷ دقیقه تمامی موجودی خود را در ۱۴ تراکنش به مبلغ ۶۷.۸۰۳۵ SOL فروخت (+۲۰۸٪ بازدهی)، در حالی که سه خریدار بزرگ پس از مهاجرت مجموعاً <b>-$4,912.49</b> زیان محقق‌شده متحمل شدند و نقدینگی استخر به ۰.۷۲۴ SOL سقوط کرد.</p>

<h2>۲. شناسایی و هویت توکن (Token Identification)</h2>
<ul>
  <li><b>نام و نماد:</b> Catility (CATILITY) — استاندارد <b>SPL Token-2022</b> (<code class="ltr">TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb</code>)، ۶ رقم اعشار.</li>
  <li><b>عرضه:</b> عرضه اولیه ۱,۰۰۰,۰۰۰,۰۰۰ واحد؛ عرضه فعلی در زمان قطع <b>۹۷۱,۵۰۳,۹۱۶.۱۳۱۹۸۷</b> واحد (دقیقاً ۲۸,۴۹۶,۰۸۳.۸۶۸۰۱۲ واحد از طریق ۲۹ اجرای <code>boost_buy_and_burn</code> سوزانده شد).</li>
  <li><b>اختیارات قرارداد:</b> <code>MintAuthority = null</code>، <code>FreezeAuthority = null</code>، <code>UpdateAuthority = null</code> (متادیتا غیرقابل تغییر)، بدون Transfer Fee.</li>
  <li><b>استخرها:</b> استخر رسمی PumpSwap (<code class="ltr">{bundle['pool']}</code>) با سوزاندن ۱۰۰٪ توکن‌های LP و منحنی پیوند Pump.fun (<code class="ltr">{bundle['bonding_curve']}</code>). هیچ استخر ثانویه دیگری وجود ندارد.</li>
  <li><b>تفکیک از توکن‌های همنام:</b> دو ساعت و بیست دقیقه پس از این توکن، همین سازنده توکن دومی با همین نام و نماد (<code class="ltr">BXjvZtEhdt7FXcwbheV2qZnEPNEoJiPcquX2yW5pump</code>) ایجاد کرد که در این تحقیق به‌طور کامل تفکیک و حذف شده است.</li>
</ul>

<h2>۳. تاریخچه کامل راه‌اندازی (Complete Launch History)</h2>
<p>تراکنش ایجاد (<code class="ltr">koRRKNVUFTbRBXbfD5otiEKynhqZRFEgM9WJNuNVEdy5WKVnhGD7pahrY78kn6HhmUiSvi7Vm7GiynmtEcRftDL</code>) در اسلات <b>483517737</b> و ساعت <b>19:25:37 UTC</b> اجرا شد و شامل دو دستور اصلی بود: <code>CreateV2</code> و <code>BuyV3</code> که طی آن سازنده ۲۲.۰۰ SOL پرداخت کرد و ۴۵۰,۷۱۱,۲۱۷.۱۶۲۹۷۸ توکن دریافت نمود. در همان ۲ ثانیه نخست بیش از ۲,۳۰۰ تراکنش کاوشگر/اسنایپر بدون سواپ روی آدرس Mint ثبت شد.</p>

<h2>۴. بررسی فاز منحنی پیوند (Bonding Curve Investigation)</h2>
<p>فاز منحنی پیوند دقیقاً <b>۲۶۸ ثانیه (۴ دقیقه و ۲۸ ثانیه)</b> طول کشید و تنها <b>۳۸ سواپ اجراشده</b> (۲۳ خرید و ۱۵ فروش) با حجم کل <b>$6,815.05</b> داشت (تطبیق ۱۰۰٪ با تعداد ۳۸ تراکنش گزارش‌شده در DexScreener). نکته کلیدی: پیش از مهاجرت، سازنده ۱۲ فروش پله‌ای (مجموع ۱۴.۱۵ SOL) انجام داد و کیف‌پول <code class="ltr">Bwdh18LjinKvmaaygPVukBpjisPy1VkrnzKUAYuzHuNc</code> با خرید $4,437.78 منحنی پیوند را تکمیل و آماده مهاجرت کرد.</p>

<h2>۵. تحلیل مهاجرت به PumpSwap (Pool Migration Analysis)</h2>
<p>مهاجرت در ساعت <b>19:30:05 UTC</b> با تراکنش <code class="ltr">293QYEPfRdcTFcJQULVYv8RMuqU2LEdQZyC49f4q8LRdyfx8zVhbWTmD4AHkNfCbMhfqGjGMA4jX8E1YDYqWbmTD</code> انجام شد: ۲۰۶,۹۰۰,۰۰۰ توکن CATILITY و ۸۴.۹۹۰۳۵۹۱۰۳ WSOL به استخر PumpSwap واریز شد، ۱۰۰٪ توکن‌های LP (۴,۱۹۳,۳۸۸,۲۸۳,۶۶۴ واحد) سوزانده شد و همزمان دستور رسمی <code>init_boost</code> مبلغ <b>۱۷.۵۸۴۵۰۵۲۹۸ WSOL ($1,053.49)</b> را از حساب WSOL استخر به خزانه Boost منتقل کرد (ذخیره خالص اولیه استخر: ۶۷.۴۰۵۹ WSOL معادل نقدینگی متقارن ~$8,106.39).</p>

<h2>۶. تحلیل فعالیت معاملاتی و تفکیک ۶گانه (Trading Activity & 6-Category Breakdown)</h2>
<p>مطابق الزامات بازبینی مستقل ۰۲، کل فعالیت‌های آن‌چین و خارج‌اززنجیره به ۶ طبقه مجزا تفکیک شدند:</p>
<table>
  <tr><th>طبقه فعالیت</th><th>تعداد</th><th>حجم (SOL)</th><th>حجم (USD)</th><th>سهم از کل حجم</th></tr>
  <tr><td>(a) بازخریدهای کنترل‌شده توسط پروتکل (Protocol Buybacks)</td><td>{sc['a_protocol_buybacks']['count']}</td><td>{sc['a_protocol_buybacks']['sol']}</td><td>{D}{sc['a_protocol_buybacks']['usd']}</td><td>{m['protocol_share_of_total_vol_pct']}%</td></tr>
  <tr><td>(b) تراکنش‌های منتسب به سازنده (Creator-Attributed)</td><td>{sc['b_creator_attributed']['count']}</td><td>{sc['b_creator_attributed']['sol']}</td><td>{D}{sc['b_creator_attributed']['usd']}</td><td>14.46%</td></tr>
  <tr><td>(c) معاملات اشخاص ثالث (Third-Party Trading)</td><td>{sc['c_third_party_trading']['count']}</td><td>{sc['c_third_party_trading']['sol']}</td><td>{D}{sc['c_third_party_trading']['usd']}</td><td>81.40%</td></tr>
  <tr><td>(d) فعالیت خودکار بدون انتساب (Unattributed Automated)</td><td>{sc['d_unattributed_automated']['count']}</td><td>{sc['d_unattributed_automated']['sol']}</td><td>{D}{sc['d_unattributed_automated']['usd']}</td><td>1.30%</td></tr>
  <tr><td>(e) عملیات نقدینگی و تأسیس Boost</td><td>{sc['e_liquidity_and_boost_init']['count']}</td><td>{sc['e_liquidity_and_boost_init']['sol']}</td><td>{D}{sc['e_liquidity_and_boost_init']['usd']}</td><td>غیرحجمی</td></tr>
  <tr><td>(f) تبلیغات و Boost پولی DEX Screener</td><td>1 (Profile) / 0 (Boost)</td><td>0</td><td>UNKNOWN</td><td>خارج از زنجیره</td></tr>
</table>
{img_tag(c2_path, "شکل ۱: حجم دقیقه‌ای خرید در برابر فروش و روند جریان خالص تجمعی در ۶۵ دقیقه نخست")}

<h2>۷. تحلیل تخصصی بازخرید و سوزاندن پروتکل (Protocol Boost Analysis)</h2>
<p>بر اساس IDL رسمی PumpSwap (<code>pump_amm.json</code>)، دو دستور <code>init_boost</code> (<code>8ce9215e845ac28f</code>) و <code>boost_buy_and_burn</code> (<code>694406af000723a2</code>) به‌طور کامل روی خزانه <code class="ltr">{pbr['boost_vault']}</code> تطبیق داده شدند:</p>
<ul>
  <li><b>تأمین مالی اولیه:</b> 17.584505298 WSOL ({D}{pbr['initial_funding_usd']}) از حساب WSOL استخر (<code class="ltr">{pbr['funding_source_account']}</code>) در تراکنش مهاجرت.</li>
  <li><b>اجراهای بازخرید و سوزاندن:</b> دقیقاً <b>۲۹ تراکنش</b> با مجموع هزینه <b>17.584505298 WSOL ({D}{pbr['total_buyback_spent_usd']})</b> — اختلاف تطبیق: <b>۰ Lamports</b>.</li>
  <li><b>توکن‌های سوزانده‌شده:</b> <b>28,496,083.868012 CATILITY</b> (۲۸,۴۹۶,۰۸۳,۸۶۸,۰۱۲ واحد خام)، معادل ۲.۸۵٪ عرضه اولیه.</li>
  <li><b>وضعیت نهایی خزانه:</b> حساب خزانه بسته شده (Closed) و موجودی باقی‌مانده ۰ Lamports است. <b>تأکید فارنزیک:</b> این مبلغ سرمایه سازنده، هزینه تبلیغات یا تقاضای ارگانیک بازار نیست.</li>
</ul>
{img_tag(c4_path, "شکل ۲: افت قیمت از سقف (Drawdown) و روند تجمعی ۲۹ اجرای بازخرید و سوزاندن پروتکل")}

<h2>۸. تحقیقات فارنزیک سازنده (Creator Forensic Investigation)</h2>
<p>بررسی کامل ۳۳۷ تراکنش پیش از قطع کیف‌پول سازنده (<code class="ltr">{bundle['creator']}</code>) نشان داد که این آدرس یک <b>راه‌انداز سریالی حرفه‌ای</b> است که در بازه ۰۸:۱۶ تا ۲۱:۴۵ UTC روز ۱۹ دسامبر ۲۰۲۶ دقیقاً <b>۱۶ توکن Pump.fun</b> ایجاد کرده و در هر ۱۶ مورد، یک ثانیه قبل از ایجاد توکن، مبلغ ۲۲ تا ۲۵.۴ SOL از آدرس <code class="ltr">DUcZCJLj8mbqLV58TzdfFrVAdeNoTKwAu5ykRt3RysRZ</code> دریافت کرده است. جدول زیر فهرست کامل ۱۶ توکن راه‌اندازی‌شده در همان روز را نشان می‌دهد:</p>
<table>
  <tr><th>#</th><th>آدرس Mint</th><th>زمان ایجاد (UTC)</th><th>تغییر SOL سازنده</th><th>امضای تراکنش</th></tr>
  {cm_html}
</table>

<h2>۹. تحلیل رفتار کیف‌پول‌ها و تمرکز بازار (Wallet Behaviour & Concentration)</h2>
<p>در مجموع <b>۷۰۷ کیف‌پول منحصربه‌فرد</b> در معاملات مشارکت داشتند، اما توزیع حجم به‌شدت متمرکز بود: <b>کیف‌پول اول ۳۱.۳۶٪</b>، <b>۵ کیف‌پول برتر ۸۷.۰۶٪</b> و <b>۱۰ کیف‌پول برتر ۹۱.۶۳٪</b> کل حجم را تولید کردند (شاخص HHI = 0.1848). جدول زیر ۱۰ کیف‌پول برتر را نشان می‌دهد:</p>
<table>
  <tr><th>#</th><th>آدرس کیف‌پول</th><th>طبقه‌بندی</th><th>خرید/فروش</th><th>خرید (USD)</th><th>فروش (USD)</th><th>سود/زیان (USD)</th><th>سهم حجم</th></tr>
  {w_rows_html}
</table>
{img_tag(c3_path, "شکل ۳: تمرکز حجم در ۱۰ کیف‌پول برتر و رشد تجمعی کیف‌پول‌های منحصربه‌فرد")}

<h2>۱۰. تحلیل معاملات خودکار و ربات‌ها (Automated Trading Analysis)</h2>
<p>شواهد آن‌چین سه لایه فعالیت خودکار را تأیید می‌کند: (۱) <b>بازخرید خودکار تأییدشده پروتکل</b> (۲۹ اجرا، ۲.۸۳٪ حجم)، (۲) <b>فعالیت کاوشگری و اسنایپینگ شدید</b> شامل ۲,۳۶۳ تراکنش غیرسواپ روی آدرس Mint، ۵۲ تراکنش صرفاً ایجاد ATA و ۱,۳۴۷ تراکنش ناموفق (۲۵.۵٪ نرخ شکست)، و (۳) <b>کیف‌پول‌های رفت‌وبرگشت سریع و اسنایپر</b> ({cnt['automated_wallets']} کیف‌پول، ۴۰ سواپ معادل ۱.۳۰٪ حجم، {cnt['same_slot_swaps']} سواپ هم‌اسلات و {cnt['jito_tipped_swaps']} تراکنش دارای Jito Tip).</p>

<h2>۱۱. تحلیل نقدینگی و رفتار قیمت (Liquidity & Price Analysis)</h2>
<p>بازار CATILITY پس از مهاجرت ظرف ۴ دقیقه به اوج ارزش بازار <b>{D}{m['peak_mcap_usd']}</b> و اوج نقدینگی متقارن <b>{D}{m['liquidity_max_usd']}</b> رسید، اما بلافاصله پس از فروش ۴۹.۹۲ SOL سازنده در ساعت 19:34:20 UTC سقوط کرد و به حداکثر افت <b>-98.68%</b> رسید. با وجود سوزاندن ۱۰۰٪ LP، فروش مستمر توکن‌ها باعث شد ۹۹.۶۳٪ عرضه باقی‌مانده (۹۶۷.۸۹ میلیون توکن) در استخر انباشته شود و ذخیره واقعی SOL به تنها <b>۰.۷۲۴ SOL</b> (نقدینگی متقارن $87.09 / سمت quote معادل $43.55) کاهش یابد. (اختلاف با رقم $1,157.63 در DexScreener ناشی از محاسبه ارزش اسمی توکن‌های درون استخر است، نه SOL قابل برداشت.)</p>
{img_tag(c1_path, "شکل ۴: روند ارزش بازار و نقدینگی متقارن استخر PumpSwap در طول عمر مشاهده‌شده")}

<h2>۱۲. یافته‌های مالی تفکیک‌شده سازنده (Financial Findings — 8 Categories)</h2>
<table>
  <tr><th>طبقه مالی</th><th>مبلغ (SOL)</th><th>مبلغ (USD)</th><th>تعداد</th><th>سطح تأیید</th><th>توضیحات</th></tr>
  {cf_html}
</table>

<h2>۱۳. بررسی بازاریابی و عوامل خارجی (External Marketing Investigation)</h2>
<ul>
  <li><b>اکانت X (<code class="ltr">@CatilityCoin</code>):</b> ساخته‌شده در ۲۳ دسامبر ۲۰۲۵ (اکانت قدیمی با تنها ۲۲ دنبال‌کننده). پست معرفی در 13:04:52 UTC (۶.۳ ساعت قبل از ایجاد توکن) منتشر شد.</li>
  <li><b>وب‌سایت (<code class="ltr">https://www.catility.lol</code>):</b> در زمان بررسی خطای <b>HTTP 404 (Vercel DEPLOYMENT_NOT_FOUND)</b> برمی‌گرداند.</li>
  <li><b>تبلیغات پولی DEX Screener:</b> یک سفارش پولی <code>tokenProfile</code> در <b>19:37:55 UTC</b> (۳.۵ دقیقه پس از فروش سنگین ۴۹.۹۲ SOL سازنده!) تأیید شد؛ هیچ سفارش Boost ثبت نشده است.</li>
  <li><b>سیگنال پولی در X:</b> اکانت <code class="ltr">@GemChaserSOL</code> در <b>19:42:42 UTC</b> پیام «PAID DEX SIGNAL $CATILITY» را منتشر کرد — دقیقاً <b>۴۲ ثانیه پس از خروج کامل سازنده به موجودی صفر</b>! هزینه دقیق این تبلیغ <b>UNKNOWN</b> است.</li>
</ul>

<h2>۱۴. یافته‌های سلامت بازار (Market-Integrity Findings)</h2>
<p>الگوی همزمانی فروش ۴۹.۹۲ SOL سازنده در 19:34:20، تأیید پروفایل پولی DEX Screener در 19:37:55، خروج کامل سازنده در 19:42:00 و انتشار سیگنال پولی در 19:42:42 نشان‌دهنده ریسک بسیار بالای سلامت بازار (خروج نقدینگی سازنده همزمان با تبلیغ بیرونی) است. همچنین راه‌اندازی توکن همنام دوم توسط همین سازنده دو ساعت بعد، الگوی تکرارپذیر بهره‌برداری کوتاه‌مدت را تأیید می‌کند.</p>

<h2>۱۵. عوامل موفقیت و شکست (Success & Failure Factors)</h2>
<p>CATILITY از نظر پایداری بازار یک <b>شکست کامل</b> پس از موج کوتاه ۱۰ دقیقه‌ای بود: (۱) تملک ۴۵.۰۷٪ عرضه در بلاک صفر توسط سازنده، (۲) تخلیه کامل موجودی سازنده ظرف ۱۷ دقیقه، (۳) تمرکز ۸۷.۰۶٪ حجم در ۵ کیف‌پول، (۴) نبود جامعه واقعی (۲۲ فالوئر، بدون تلگرام، وب‌سایت ۴۰۴)، و (۵) تخلیه ۹۸.۹۳٪ ذخیره SOL استخر که امکان بازیابی بازار را عملاً از بین برد.</p>

<h2>۱۶. شواهد تراکنش‌های کلیدی (Important Transaction Evidence)</h2>
<table>
  <tr><th>رویداد</th><th>زمان (UTC)</th><th>امضای کامل تراکنش</th></tr>
  <tr><td>ایجاد + خرید ۲۲ SOL سازنده</td><td class="ltr">2026-12-19T19:25:37Z</td><td class="ltr"><code>koRRKNVUFTbRBXbfD5otiEKynhqZRFEgM9WJNuNVEdy5WKVnhGD7pahrY78kn6HhmUiSvi7Vm7GiynmtEcRftDL</code></td></tr>
  <tr><td>مهاجرت + init_boost (17.5845 SOL)</td><td class="ltr">2026-12-19T19:30:05Z</td><td class="ltr"><code>293QYEPfRdcTFcJQULVYv8RMuqU2LEdQZyC49f4q8LRdyfx8zVhbWTmD4AHkNfCbMhfqGjGMA4jX8E1YDYqWbmTD</code></td></tr>
  <tr><td>فروش سنگین سازنده (49.92 SOL)</td><td class="ltr">2026-12-19T19:34:20Z</td><td class="ltr"><code>5byJRhCZKpRs9zMjs9qAqbmDxNade425A56Fto5kNhvhU6qin2kS45pivpKrZXwAa4kT6bZUx24VgJ85EGdh3Cz9</code></td></tr>
  <tr><td>اولین بازخرید پروتکل</td><td class="ltr">2026-12-19T19:30:35Z</td><td class="ltr"><code>{pbr['first_buyback_signature']}</code></td></tr>
  <tr><td>آخرین بازخرید پروتکل</td><td class="ltr">2026-12-19T19:45:10Z</td><td class="ltr"><code>{pbr['last_buyback_signature']}</code></td></tr>
</table>

<h2>۱۷. محدودیت‌ها و اطلاعات نامشخص (Limitations)</h2>
<p>تمامی داده‌های آن‌چین با پوشش ۱۰۰٪ بازیابی شده‌اند، اما موارد خارج از زنجیره زیر به‌عنوان <b>UNKNOWN</b> ثبت می‌شوند: (۱) هویت واقعی پشت کیف‌پول‌های CznPgJz4 و DUcZCJLj، (۲) وجود یا نبود هماهنگی خارج از زنجیره بین سازنده و کیف‌پول Bwdh18، و (۳) مبلغ دقیق دلاری پرداخت‌شده برای سیگنال‌های تبلیغاتی در شبکه X.</p>

<h2>۱۸. نتیجه‌گیری نهایی (Final Conclusions)</h2>
<p>تحقیقات فارنزیک CATILITY با سطح تکمیل <b>VERIFIED_COMPLETE</b> نشان می‌دهد که در راه‌اندازی‌های Pump.fun، سوزاندن ۱۰۰٪ LP و وجود مکانیزم بازخرید خودکار پروتکل (Boost Buy & Burn) به‌هیچ‌وجه مانع سقوط ۹۹ درصدی نقدینگی و قیمت در برابر تملک اولیه بالا توسط سازنده (۴۵٪ عرضه) نمی‌شود. سود خالص سازنده (+45.87 SOL) تقریباً به‌طور کامل (۹۹.۸۵٪) از فروش توکن حاصل شد و نه از کارمزد رسمی پروتکل.</p>

<h2>۱۹. منابع و مراجع (Source References)</h2>
<p>Solana Mainnet RPC (PublicNode & Mainnet-Beta, v1 tx support) | Pump.fun Official IDL (<code>pump_amm.json</code>) | DEX Screener API | Coinbase Exchange 1m SOL-USD Candles | RugCheck API | GeckoTerminal API | IPFS Metadata (Pinata) | Public X Posts (<code>@CatilityCoin</code>, <code>@GemChaserSOL</code>).</p>
"""

pdf_helper.html_to_pdf(body_html, OUT_PDF, title="گزارش تحقیقات فارنزیک توکن CATILITY")
print("SAVED PDF:", OUT_PDF, "size:", os.path.getsize(OUT_PDF), "bytes")
