# گزارش فاز ۰۲ — انتخاب توکن و جمع‌آوری داده ساعت اول

وضعیت تحویل: `PHASE_02_READY_FOR_INDEPENDENT_REVIEW`

این گزارش جمع‌آوری داده است. نتیجه‌گیری رفتاری، شاخص پیش‌بینی یا مدل معاملاتی ندارد.

## دامنه
- خط پایه تأییدشده: `b726576ca49568a8da632f481b1bec69933e0794`
- وضعیت فاز قبل حفظ شد: `ACCEPTED_FOR_RESEARCH — VERIFIED_PARTIAL`
- داده ساعت اول Rattle Client دوباره استخراج نشد.
- پژوهش فاز ۰۱ تغییر نکرد.
- بازه هر استخراج: `[Creation Time, Creation Time + 3600 Seconds)`
- موجودی کیف پول‌ها: `OBSERVED_RECONSTRUCTED_BALANCE`
- جریان نقدی با سود تحقق‌یافته یکی گرفته نشد.
- جریان خالص خرید و فروش ورود سرمایه جدید فرض نشد.

## نمونه‌های انتخاب‌شده
افق ارزیابی همه نمونه‌ها ۲۴ ساعت پس از ایجاد است. آستانه‌ها قبل از انتخاب نهایی در `selection_methodology.fa.md` ثبت شد.

| دسته | توکن | Mint | حجم تقریبی ۲۴ساعته | استخراج ساعت اول |
|---|---|---|---|---|
| A | SixM | `HHZ7Mq8rGp8jSeFHqAB7KeC2RY3hzWfjsueGsJ6rpump` | 2016362.99 USD | انجام نشد؛ سقف Birdeye |
| A | Rattle Client | `AGaMrsHMrdAJ6ZdFLQirUtFidMzAL8qufVfaDqnTpump` | 1357484.79 USD | داده فاز ۰۱ استفاده شد |
| B | RatX | `6NDJtvGXBgsPE5xBDRYjoePkWxNrR5nm36cspjkMpump` | 193651.47 USD | انجام نشد؛ سقف Birdeye |
| B | BarkLM | `7Nvx3fLbaJ5VKLFALPBdFxMckN8HmPD393azk87npump` | 159228.62 USD | انجام نشد؛ سقف Birdeye |
| C | CHIPS | `EyrxoJbqA8CB9mpMFJCG7jPPo3zwTTiXBSueZa8bpump` | 130013.75 USD | انجام شد |
| C | RUCKUS | `9uNx3spzxySEvdqaBcVjuB46weTAruskQUKVkxyXpump` | 95207.09 USD | انجام شد |
| D | SANTARALLY | `HJBYhpWYxmSQHQjySRvZFDwpN98F9RQPn9tdBQmmpump` | 50053.98 USD | انجام شد |
| D | CATILITY | `Ry9DXCANFh5kkdw2jTWg9fKngqYan1jLjQvqkAbpump` | 33940.35 USD | آزمایش ابزار و استخراج |
| E | Rae | `3Nyqcq8BUQ4qLp4aHG1b7b7qtHpfHrnpsSG3jmgKpump` | 98914.03 USD | انجام شد |
| E | AppuBot | `BeqyLFDFbW9yxUig6NwHfdzaXux44wHMupuqgFZopump` | 93100.98 USD | انجام شد |

حجم بالا موفقیت اقتصادی حساب نشد. نقدینگی و ارزش بازار در لحظه cutoff برای همه نمونه‌ها `UNKNOWN` ماند. تعداد معامله افق ۲۴ساعته هم `UNKNOWN` است. حجم افق از کندل ساعتی GeckoTerminal تقریبی است.

## آزمایش ابزار
توکن آزمایشی CATILITY بود.
- زمان ایجاد، سازنده و Bonding Curve خودکار شناسایی شد.
- بازه دقیقاً ۳۶۰۰ ثانیه بود.
- خرید اولیه سازنده در خروجی ماند.
- مهاجرت داخل ساعت اول رخ داد و معاملات `pump_dot_fun` و `pump_amm` دریافت شد.
- صفحه‌بندی انتقال در ثانیه‌های پرتراکم ناقص بود. منطق عمومی با تکمیل همان ثانیه‌ها از Helius اصلاح شد و شمار انتقال با عدد API برابر ۱۴۸۴ شد.
- شمارش تراکنش ناموفق ابتدا فقط منحنی را می‌دید. پس از اصلاح، استخرهای معامله هم پرس‌وجو شد و پوشش ناموفق `VERIFIED_PARTIAL` ماند.
- در Rae، `CreateEvent.creator` با کیف پول سازنده/خریدار اولیه فرق داشت. کیف پول سازنده به `CreateEvent.user` اصلاح شد و خرید اولیه در داده ماند.
- هیچ آدرس Rattle در منطق عمومی Extractor ثابت نشده است.

## نتیجه ساعت اول نمونه‌های استخراج‌شده

| توکن | معاملات | معامله‌گر یکتا | کیف پول درگیر | انتقال | حجم SOL | پوشش معامله |
|---|---:|---:|---:|---:|---:|---|
| Rattle Client | 942 | 197 | 204 | 952 | 517.325700262 | VERIFIED_PARTIAL |
| CHIPS | 5467 | 1359 | 1393 | 5676 | 2062.677193211 | VERIFIED_PARTIAL |
| RUCKUS | 1093 | 298 | 313 | 1148 | 530.658012990 | VERIFIED_PARTIAL |
| SANTARALLY | 6283 | 2823 | 2830 | 6322 | 859.110783234 | VERIFIED_PARTIAL |
| CATILITY | 1502 | 709 | 714 | 1484 | 619.474731343 | VERIFIED_PARTIAL |
| Rae | 3267 | 847 | 857 | 3345 | 1500.875807531 | VERIFIED_PARTIAL |
| AppuBot | 722 | 197 | 203 | 730 | 333.379692051 | VERIFIED_PARTIAL |
| SixM / RatX / BarkLM | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | NOT_EXTRACTED_BIRDEYE_CAP |

`token_info` برای نمونه‌های استخراج‌شده `VERIFIED_COMPLETE` است. بقیه مجموعه‌ها `VERIFIED_PARTIAL` هستند، به‌جز تراکنش ناموفق Rattle که در فاز ۰۱ با کش RPC تطبیق شده بود. داده ناقص کامل معرفی نشد. نبود داده صفر فرض نشد.

کنترل کیفیت داخلی روی ۷ نمونه استخراج‌شده پاس شد: بازه زمانی، نبود تکرار معامله، ترتیب اجرا، جمع خرید و فروش، تطبیق حجم کیف پول، خرید اولیه سازنده، تطبیق شمار انتقال با API، و تفکیک انتقال وابسته به معامله از انتقال مستقل. این کنترل اثبات پوشش کامل زنجیره نیست.

CHIPS در ساعت اول علاوه بر Pump.fun و PumpSwap، معامله `meteora_damm_v2` هم دارد. این مورد ثبت شد.

## کیف پول مشترک
تطبیق فقط روی ۷ توکن استخراج‌شده انجام شد.
- کیف پول یکتا در این مجموعه: ۶۰۰۸
- فقط در یک توکن: ۵۶۴۹
- مشترک بین چند توکن: ۳۵۹
- کیف پول شناخته‌شده `ARu4n5mFdZogZAravu7CcizaojWnS6oqka37gdLT5SZn` با برچسب `CROSS_TOKEN_BOT_SUSPECTED` در هر ۷ توکن فقط به‌صورت `transfer_only` دیده شد، بدون معامله در ساعت اول. در داده خام ماند و در مقایسه جدا نمایش داده شد.
- ارتباط انتقال مستقل با سازنده برای ۳ کیف پول ثبت شد.
- فعالیت مشترک یا پرتکرار به‌تنهایی اثبات دست‌کاری یا مالکیت مشترک نیست.

## زمان و اعتبار
- استخراج جدید فاز ۰۲ حدود ۲۱۹۱ ثانیه طول کشید. Rattle دوباره اجرا نشد.
- مصرف Birdeye فاز تا قبل از BarkLM: ۵۷۲۸ واحد، بالاتر از سقف ۵۰۰۰. استخراج SixM و RatX و BarkLM شروع نشد.
- شمارنده Birdeye حساب پس از توقف و چند خواندن اعتبار به ۷۸۰۰ رسید. خط پایه شروع استخراج ۲۰۶۸ بود.
- شمارنده Helius در لحظه توقف: ۱۳۶۵، زیر سقف ۲۰۰۰۰. این شمارنده برای CATILITY و Rae پس از resume کمتر از اجرای اول است.
- هزینه مالی: ۰
- سرویس پولی فعال نشد.

زمان ثبت‌شده هر توکن در `comparative/extraction_costs.csv` است. برای CATILITY و Rae، اجرای resume شمارنده اعتبار داخل `coverage.json` را بازنویسی کرد؛ عدد اجرای اول جدا ثبت شد.

## مشکلات باقی‌مانده
- سه توکن انتخاب‌شده به‌خاطر سقف Birdeye استخراج نشدند.
- پوشش ساعت اول کامل زنجیره نیست.
- نقدینگی، ارزش بازار و تعداد معامله در cutoff افق ۲۴ساعته UNKNOWN است.
- تغییر قیمت RUCKUS و SANTARALLY در انتخاب UNKNOWN ماند.
- `CreateEvent.creator` فقط برای Rae از استخراج بعدی ثبت شد؛ برای بقیه نمونه‌های زودتر UNKNOWN است.
- مقایسه UTC Gecko برای بعضی دقیقه‌ها اختلاف دارد و جدا از شاخص قدیمی creation-relative نگه داشته شد.
- شمار تراکنش ناموفق Rae ۳۹۷۰۲ است و بدون تطبیق مستقل کش RPC جزئی می‌ماند.

## فایل‌ها و ثبت GitHub
داده و کد این فاز در commit `dbefef15f52ac47ce0e3de5af1a2652a6f65e283` ثبت شد.
- https://github.com/Mahaaam/dexscreener/tree/dbefef15f52ac47ce0e3de5af1a2652a6f65e283/research/phase-02
- https://github.com/Mahaaam/dexscreener/blob/dbefef15f52ac47ce0e3de5af1a2652a6f65e283/research/phase-02/token_selection.csv
- https://github.com/Mahaaam/dexscreener/blob/dbefef15f52ac47ce0e3de5af1a2652a6f65e283/research/phase-02/selection_methodology.fa.md
- https://github.com/Mahaaam/dexscreener/tree/dbefef15f52ac47ce0e3de5af1a2652a6f65e283/research/phase-02/tokens
- https://github.com/Mahaaam/dexscreener/tree/dbefef15f52ac47ce0e3de5af1a2652a6f65e283/research/phase-02/comparative
- https://github.com/Mahaaam/dexscreener/blob/dbefef15f52ac47ce0e3de5af1a2652a6f65e283/research/phase-02/PHASE_02_REPORT.fa.md
