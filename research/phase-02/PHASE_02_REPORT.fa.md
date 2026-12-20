# گزارش فاز ۰۲ — انتخاب توکن و جمع‌آوری داده ساعت اول

وضعیت تحویل: `PHASE_02_PARTIAL`

این گزارش جمع‌آوری داده است. نتیجه‌گیری رفتاری، شاخص پیش‌بینی یا مدل معاملاتی ندارد.

## دامنه
- خط پایه فاز ۰۲A: `cafc6931a01dfa025a6d978c92e2684665e6a9e0`
- خط پایه پذیرفته‌شده فاز قبل: `b726576ca49568a8da632f481b1bec69933e0794`
- وضعیت فاز ۰۱ حفظ شد: `ACCEPTED_FOR_RESEARCH — VERIFIED_PARTIAL`
- هفت نمونه تکمیل‌شده دوباره استخراج نشدند.
- پژوهش فاز ۰۱ تغییر نکرد.
- بازه هر استخراج: `[Creation Time, Creation Time + 3600 Seconds)`
- موجودی کیف پول‌ها: `OBSERVED_RECONSTRUCTED_BALANCE`
- جریان نقدی با سود تحقق‌یافته یکی گرفته نشد.
- جریان خالص خرید و فروش ورود سرمایه جدید فرض نشد.
- `CreateEvent.creator` و `CreateEvent.user` دو فیلد مستقل‌اند و معادل فرض نشدند.

## نمونه‌های انتخاب‌شده
افق ارزیابی همه نمونه‌ها ۲۴ ساعت پس از ایجاد است. آستانه‌ها قبل از انتخاب نهایی در `selection_methodology.fa.md` ثبت شد.

دسته D با عنوان `D_SHORT_LIVED_POST_MIGRATION_ACTIVITY` ثبت شد. این دسته به معنای تقریباً بدون معامله نیست. معیار تقریبی فعلی: مهاجرت‌کرده و حداکثر ۶ کندل ساعتی PumpSwap داخل افق ۲۴ ساعته.

| دسته | توکن | Mint | حجم تقریبی ۲۴ساعته | استخراج ساعت اول |
|---|---|---|---|---|
| A | SixM | `HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump` | 2016362.99 USD | شروع شد؛ در سقف Birdeye ۱۵۰۰۰ متوقف شد |
| A | Rattle Client | `AGaMrsHMrdAJ6ZdFLQirUtFidMzAL8qufVfaDqnTpump` | 1357484.79 USD | داده فاز ۰۱ استفاده شد |
| B | RatX | `6NDJtvGXBgsPE5xBDRYjoePkWxNrR5nm36cspjkMpump` | 193651.47 USD | انجام شد |
| B | BarkLM | `7Nvx3fLbaJ5VKLFALPBdFxMckN8HmPD393azk87npump` | 159228.62 USD | انجام شد |
| C | CHIPS | `EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump` | 130013.75 USD | انجام شد |
| C | RUCKUS | `9uNx3spzxySEvdqaBcVjuB46weTAruskQUKVkxyXpump` | 95207.09 USD | انجام شد |
| D | SANTARALLY | `HJBYhpWYxmSQHQjySRvZFDwpN98F9RQPn9tdBQmmpump` | 50053.98 USD | انجام شد |
| D | CATILITY | `Ry9DXCANFh5kkdw2jTWg9fKngqYan1jLjQvqkAbpump` | 33940.35 USD | آزمایش ابزار و استخراج |
| E | Rae | `3Nyqcq8BUQ4qLp4aHG1b7b7qtHpfHrnpsSG3jmgKpump` | 98914.03 USD | انجام شد |
| E | AppuBot | `BeqyLFDFbW9yxUig6NwHfdzaXux44wHMupuqgFZopump` | 93100.98 USD | انجام شد |

حجم بالا موفقیت اقتصادی حساب نشد. نقدینگی و ارزش بازار در لحظه cutoff برای همه نمونه‌ها `UNKNOWN` ماند. تعداد معامله افق ۲۴ساعته هم `UNKNOWN` است. حجم افق از کندل ساعتی GeckoTerminal تقریبی است. نقدینگی تاریخی فاز ۰۱ برای SixM وارد فیلد cutoff ۲۴ساعته نشد.

## آزمایش ابزار
توکن آزمایشی CATILITY بود.
- زمان ایجاد، سازنده و Bonding Curve خودکار شناسایی شد.
- بازه دقیقاً ۳۶۰۰ ثانیه بود.
- خرید اولیه سازنده در خروجی ماند.
- مهاجرت داخل ساعت اول رخ داد و معاملات `pump_dot_fun` و `pump_amm` دریافت شد.
- صفحه‌بندی انتقال در ثانیه‌های پرتراکم ناقص بود. منطق عمومی با تکمیل همان ثانیه‌ها از Helius اصلاح شد و شمار انتقال با عدد API برابر ۱۴۸۴ شد.
- شمارش تراکنش ناموفق ابتدا فقط منحنی را می‌دید. پس از اصلاح، استخرهای معامله هم پرس‌وجو شد و پوشش ناموفق `VERIFIED_PARTIAL` ماند.
- در Rae، `CreateEvent.creator` با `CreateEvent.user` فرق دارد. هر دو فیلد جدا ثبت شد.
- هیچ آدرس Rattle در منطق عمومی Extractor ثابت نشده است.

## نتیجه ساعت اول
نمونه‌های تکمیل‌شده: ۹ از ۱۰.

| توکن | معاملات | معامله‌گر یکتا | کیف پول درگیر | انتقال | حجم SOL | پوشش معامله |
|---|---:|---:|---:|---:|---:|---|
| Rattle Client | 942 | 197 | 204 | 952 | 517.325700262 | VERIFIED_PARTIAL |
| CHIPS | 5467 | 1359 | 1393 | 5676 | 2062.677193211 | VERIFIED_PARTIAL |
| RUCKUS | 1093 | 298 | 313 | 1148 | 530.658012990 | VERIFIED_PARTIAL |
| SANTARALLY | 6283 | 2823 | 2830 | 6322 | 859.110783234 | VERIFIED_PARTIAL |
| CATILITY | 1502 | 709 | 714 | 1484 | 619.474731343 | VERIFIED_PARTIAL |
| Rae | 3267 | 847 | 857 | 3345 | 1500.875807531 | VERIFIED_PARTIAL |
| AppuBot | 722 | 197 | 203 | 730 | 333.379692051 | VERIFIED_PARTIAL |
| BarkLM | 6143 | 1289 | 1320 | 6346 | 2001.756730207 | VERIFIED_PARTIAL |
| RatX | 8687 | 1767 | 1827 | 8962 | 3250.104560276 | VERIFIED_PARTIAL |
| SixM | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | NOT_EXTRACTED_BIRDEYE_CAP |

`token_info` برای نمونه‌های استخراج‌شده `VERIFIED_COMPLETE` است. بقیه مجموعه‌ها `VERIFIED_PARTIAL` هستند، به‌جز تراکنش ناموفق Rattle که در فاز ۰۱ با کش RPC تطبیق شده بود. داده ناقص کامل معرفی نشد. نبود داده صفر فرض نشد.

کنترل کیفیت داخلی روی ۹ نمونه استخراج‌شده اجرا شد: بازه زمانی، نبود تکرار معامله، ترتیب اجرا، جمع خرید و فروش، تطبیق حجم کیف پول، خرید اولیه سازنده، تطبیق شمار انتقال با API، و تفکیک انتقال وابسته به معامله از انتقال مستقل. برای BarkLM موردی ثبت نشد. برای RatX شمار انتقال جمع‌آوری‌شده ۸۹۶۲ و عدد API ۸۹۶۰ است؛ پوشش انتقال `VERIFIED_PARTIAL` ماند. این کنترل اثبات پوشش کامل زنجیره نیست.

در ثانیه پرتراکم `1797710008` مربوط به RatX، Birdeye عدد ۱۰۶ و Helius عدد ۱۰۸ را برگرداند. این اختلاف حفظ و مستند شد.

CHIPS در ساعت اول علاوه بر Pump.fun و PumpSwap، معامله `meteora_damm_v2` هم دارد. BarkLM و RatX هم پس از مهاجرت معامله Meteora دارند. این موارد ثبت شد.

استخراج SixM با کش سازگار فاز ۰۱ برای تراکنش ایجاد شروع شد. صفحه‌بندی معامله تا ۱۴۶۹ ردیف پیش رفت و قبل از نوشتن خروجی استاندارد به‌خاطر سقف Birdeye متوقف شد. Checkpoint خروجی تکمیل‌شده نیست و در GitHub ثبت نشد. داده خارج از ساعت اول وارد خروجی نشد.

## CreateEvent
فیلدها از کش تراکنش ایجاد پر شد، بدون استخراج دوباره هفت نمونه قبلی.
- Rattle، CATILITY، AppuBot، RUCKUS، SANTARALLY، CHIPS، BarkLM، RatX: `creator` و `user` یکسان‌اند.
- Rae: `create_event_creator` = `AEJUsGevvBKxwZPW2cUiBCLqYXtpukebPoH2WiFi7zZ3` و `create_user` = `4HXb7ivgvjbHC3TBesmmD9LovH8tmTv9DZsq12GMvEpU`.
- SixM: خروجی استاندارد نوشته نشد؛ فیلدهای فعالیت سازنده `UNKNOWN` ماند.

## کیف پول مشترک
تطبیق روی ۹ توکن استخراج‌شده انجام شد. SixM به‌خاطر نبود خروجی ساعت اول وارد شمارش نشد.
- کیف پول یکتا در این مجموعه: ۷۷۴۴
- فقط در یک توکن: ۶۵۰۱؛ از این تعداد ۶۳۷۲ معامله‌گر و ۱۲۹ فقط‌انتقال
- مشترک بین چند توکن: ۱۲۴۳؛ از این تعداد ۱۲۳۲ معامله‌گر در حداقل یک توکن و ۱۱ فقط‌انتقال در همه توکن‌های دیده‌شده
- کیف پول شناخته‌شده `ARu4n5mFdZogZAravu7CcizaojWnS6oqka37gdLT5SZn` با برچسب `CROSS_TOKEN_BOT_SUSPECTED` در هر ۹ توکن استخراج‌شده فقط به‌صورت `transfer_only` دیده شد، بدون معامله در ساعت اول. در داده خام ماند و در مقایسه جدا نمایش داده شد.
- ارتباط انتقال مستقل با سازنده برای ۳ کیف پول ثبت شد.
- فعالیت مشترک یا پرتکرار به‌تنهایی اثبات دست‌کاری یا مالکیت مشترک نیست.

## زمان و اعتبار
- سقف تجمعی Birdeye فاز ۰۲ از ۵۰۰۰ به ۱۵۰۰۰ افزایش یافت. مصرف قبلی صفر نشد.
- سقف Helius ۲۰۰۰۰ ماند.
- کنترل سقف قبل از هر درخواست بدون کش انجام شد، نه فقط قبل از شروع هر توکن.
- شمارنده اعتبار و زمان Resume بازنویسی نشد.
- مصرف تجمعی Birdeye فاز: ۱۵۰۰۱ واحد. خط پایه شروع استخراج ۲۰۶۸ بود. شمارنده حساب ۱۷۰۶۹ است.
- اعتبار باقی‌مانده حساب Birdeye: ۱۲۹۳۱
- مصرف تجمعی Helius فاز: ۲۴۴۸، زیر سقف ۲۰۰۰۰
- هزینه مالی: ۰
- سرویس پولی فعال نشد.

زمان ثبت‌شده هر توکن در `comparative/extraction_costs.csv` است. برای CATILITY و Rae، عدد اجرای اول جدا از شمارنده بازنویسی‌شده resume ثبت شد. برای BarkLM و RatX شمارنده‌ها تجمعی‌اند.

## مشکلات باقی‌مانده
- SixM به‌خاطر سقف Birdeye ۱۵۰۰۰ استخراج ساعت اول را تمام نکرد.
- پوشش ساعت اول کامل زنجیره نیست.
- شمار انتقال RatX با عدد API یکی نیست.
- نقدینگی، ارزش بازار و تعداد معامله در cutoff افق ۲۴ساعته UNKNOWN است.
- تغییر قیمت RUCKUS و SANTARALLY در انتخاب UNKNOWN ماند.
- مقایسه UTC Gecko برای بعضی دقیقه‌ها اختلاف دارد و جدا از شاخص قدیمی creation-relative نگه داشته شد.
- شمار تراکنش ناموفق بدون تطبیق مستقل کش RPC جزئی می‌ماند.

## فایل‌ها و ثبت GitHub
داده و کد این فاز در commit `00eaaabe2b77ff0e5241966b6686910e715f89d0` ثبت شد.
- https://github.com/Mahaaam/dexscreener/tree/00eaaabe2b77ff0e5241966b6686910e715f89d0/research/phase-02
- https://github.com/Mahaaam/dexscreener/blob/00eaaabe2b77ff0e5241966b6686910e715f89d0/research/phase-02/token_selection.csv
- https://github.com/Mahaaam/dexscreener/blob/00eaaabe2b77ff0e5241966b6686910e715f89d0/research/phase-02/selection_methodology.fa.md
- https://github.com/Mahaaam/dexscreener/tree/00eaaabe2b77ff0e5241966b6686910e715f89d0/research/phase-02/tokens
- https://github.com/Mahaaam/dexscreener/tree/00eaaabe2b77ff0e5241966b6686910e715f89d0/research/phase-02/comparative
- https://github.com/Mahaaam/dexscreener/blob/00eaaabe2b77ff0e5241966b6686910e715f89d0/research/phase-02/PHASE_02_REPORT.fa.md
- https://github.com/Mahaaam/dexscreener/blob/00eaaabe2b77ff0e5241966b6686910e715f89d0/research/phase-02/credit_ledger.json
- https://github.com/Mahaaam/dexscreener/tree/00eaaabe2b77ff0e5241966b6686910e715f89d0/research/phase-02/tokens/BarkLM
- https://github.com/Mahaaam/dexscreener/tree/00eaaabe2b77ff0e5241966b6686910e715f89d0/research/phase-02/tokens/RatX
