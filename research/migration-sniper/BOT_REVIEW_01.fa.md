# بررسی ربات‌های Migration Sniper سولانا
تاریخ بررسی: 2026-12-25 (تهران)
وضعیت: STATIC_REVIEW — بررسی منابع عمومی، ساختار مخزن‌ها و فایل‌های منتخب؛ بدون نصب، اجرای کد، اتصال کیف پول یا معامله واقعی.

## هدف و دامنه
تشخیص خودکار مهاجرت توکن‌های مستقل Pump.fun به PumpSwap، ثبت قیمت و نقدینگی در لحظه مهاجرت و سنجش اقتصادی فرضیه خرید پس از مهاجرت و خروج پس از تقریباً یک دقیقه. این مطالعه از تحقیقات عرضه توکن جداست. هیچ سودآوری یا سرعت اجرایی برای راهبرد موردنظر تأیید نشده است.

## محصولات موجود
| محصول | قابلیت مستند | هزینه سرویس | محدودیت |
|---|---|---|---|
| GMGN | خرید هنگام مهاجرت، TP/SL | ۱٪ هر معامله | باید توکن را پیشاپیش انتخاب و سفارش ثبت کرد |
| Axiom | خرید هنگام مهاجرت توکن انتخابی | ۱٪ پایه؛ ۰٫۷۵–۰٫۹۵٪ پس از cashback بر اساس رتبه | انتخاب دستی توکن، فروش ثابت دقیق ۶۰ ثانیه تأیید نشده |
| Bloom | Migration Sniper با توکن یا سازنده انتخاب‌شده، AFK با فیلتر، Auto Orders | ۱٪؛ با معرف ۰٫۹٪ | خودکار بودن AFK برای همه مهاجرت‌های PumpSwap در یک تنظیم مشخص نیازمند بررسی مستقل |
| Trojan | مشاهده توکن‌های در حال مهاجرت، سفارش اسنایپ و Auto Sell | ۱٪، مستند جدیدتر ۲۰٪ cashback | اجرای کامل مدل بدون انتخاب دستی و خروج ۶۰ ثانیه تأیید نشده |
| GoldDigger | صفحه محصول فروش پس از مهاجرت و فروش زمان‌دار/حد سود را شرح می‌دهد | ۱۹۰۰ دلار قیمت اعلامی | خرید خودکار تمام مهاجرت‌ها از این صفحه اثبات نمی‌شود؛ باز کردن مستقیم صفحه ناموفق و اطلاعات از نتیجه نمایه‌شده |
| Sniperoo | زیرساخت خرید/فروش خودکار؛ API در نمونه digbenjamins | وب‌سایت ۰٫۸۴۵٪ اعلام می‌کند؛ نرخ دقیق API نامشخص | وضعیت دسترسی عمومی/پایداری API مستقلاً آزموده نشده |

منابع:
- https://docs.gmgn.ai/index/auto-trading-migrated-snipe
- https://docs.gmgn.ai/index/gmgn-fees-settings
- https://axiompro.app/pump-fun/
- https://axiom.trade/docs/getting-started/fees
- https://docs.bloombot.app/solana/miscellaneous/faqs
- https://docs.bloombot.app/grow-with-bloom/fees-structure
- https://docs.trojanonsolana.com/telegram-bot-user-guide/trenches
- https://docs.trojanonsolana.com/advanced-features/auto-sell
- https://docs.trojanonsolana.com/about-trojan-on-solana/using-trojan-on-solana
- https://pumpfunbot.dev/pumpfun-copy-trading-bot/migration-sniper-for-pumpswap/
- https://www.sniperoo.app/

## بررسی شش مخزن عمومی
فهرست فایل‌ها از GitHub API خوانده شد؛ بازبینی فایل‌های منتخب، نه ممیزی کامل امنیتی یا اجرای برنامه.

1. cutupdev/PumpSwap-Migration-Sniper-Bot: ۱۸ فایل، ۱۳ فایل Rust. Cargo.toml فقط نام و نسخه و edition دارد و وابستگی‌های مورد استفاده تعریف نشده‌اند. فایل موسوم به pumpswap.rs با برنامه و منحنی Pump.fun کار می‌کند. ماژول‌های ارجاع‌شده در main نیز در فهرست فایل‌ها کامل نیستند. نسخه عمومی به صورت موجود قابل اتکا برای اجرا نیست.
   - https://github.com/cutupdev/PumpSwap-Migration-Sniper-Bot/blob/main/Cargo.toml
   - https://github.com/cutupdev/PumpSwap-Migration-Sniper-Bot/blob/main/src/main.rs
   - https://github.com/cutupdev/PumpSwap-Migration-Sniper-Bot/blob/main/src/dex/pumpswap.rs
2. m8s-lab/solana-sniping-bot: ۴۰ فایل TypeScript؛ کد تشخیص مهاجرت و خرید PumpSwap موجود است. در handle-migrate.ts شاخه فروش صرفاً توضیح/جای خالی است؛ watch-pools.ts رکورد را حذف می‌کند بدون اینکه فروش را فراخوانی کند. در وضعیت فعلی محصول خرید/فروش کامل نیست.
   - https://github.com/m8s-lab/solana-sniping-bot/blob/main/src/handler/handle-migrate.ts
   - https://github.com/m8s-lab/solana-sniping-bot/blob/main/src/cron/watch-pools.ts
3. digbenjamins/SolanaTokenSniper: ۱۳ فایل TypeScript؛ تشخیص رویداد و بررسی توکن موجود، اما خرید و فروش خودکار به API Sniperoo واگذار می‌شود. حالت simulation صرفاً سفارش را نفرستاده و پیام ثبت می‌کند، نه محاسبه سود و زیان یک معامله آزمایشی. مستقل نیست.
   - https://github.com/digbenjamins/SolanaTokenSniper/blob/main/src/index.ts
   - https://github.com/digbenjamins/SolanaTokenSniper/blob/main/src/utils/handlers/sniperooHandler.ts
4. FaceOFWood/SniperBot-Solana-PumpSwap: ۳۷ فایل Rust؛ دو فایل engine/token_selling.rs و engine/enhanced_token_trader.rs صفر بایت؛ dex/mod.rs فقط pump_fun را معرفی می‌کند. ادعای README با تمام امکانات عملی اثبات نمی‌شود.
   - https://github.com/FaceOFWood/SniperBot-Solana-PumpSwap/tree/main/src/engine
   - https://github.com/FaceOFWood/SniperBot-Solana-PumpSwap/blob/main/src/dex/mod.rs
5. Phoenix-dev11/Solana-Copy-Sniper-Bot: ۳۶ فایل Rust، ساختار مجزا برای DEX، تحلیل تراکنش، ریسک و فروش. README شاخه dev صراحتاً PumpSwap را در وضعیت پیش‌فرض notify-only می‌خواند. اجرای خرید و فروش مستقل پس از مهاجرت تست نشده و مجوز بازاستفاده از فایل ریشه مشاهده نشد.
   - https://github.com/Phoenix-dev11/Solana-Copy-Sniper-Bot/tree/dev
6. D3AD-E/Solana-sniper-bot: Rust و TypeScript، مجوز Apache-2.0، مستندات معماری، آزمون و حالت آزمایشی. هدف اصلی ورود نزدیک ساخت توکن است، نه دقیقاً بعد از مهاجرت. GOLIVE.md آزمون‌های مستقل توسعه‌دهنده را ذکر می‌کند ولی آزمون زنده مسیر مورد بحث و پیش‌نیازهای زیرساختی ناتمام بوده‌اند؛ کد مستقلاً اجرا نشده است. برای نمونه مطالعاتی مناسب، نه اجرای مستقیم با دارایی واقعی.
   - https://github.com/D3AD-E/Solana-sniper-bot
   - https://github.com/D3AD-E/Solana-sniper-bot/blob/main/GOLIVE.md

## زیرساخت و هزینه
- PumpPortal: دریافت رویداد جدید و مهاجرت رایگان؛ داده معاملات ۰٫۰۱ SOL به ازای ۱۰ هزار رویداد و نیازمند API key و حداقل ۰٫۰۲ SOL در کیف پول پیوندی. API معامله محلی ۰٫۵٪ و Lightning یک درصد جدا از شبکه و پروتکل. گزینه تحقیق کم‌هزینه؛ بدون ایجاد کیف پول یا پرداخت در این مرحله.
- Helius: Free صفر دلار/ماه، یک میلیون اعتبار، ۱۰ درخواست/ثانیه؛ Developer ۴۹ دلار/ماه؛ Business ۴۹۹ دلار/ماه با gRPC شبکه اصلی؛ Professional ۹۹۹ دلار/ماه. مصرف داده ممکن است موجب هزینه بیشتر شود. سرعت تضمین نشده.
- Jito: هزینه اولویت/انعام غیرثابت است؛ حداقل tip بسته ۱۰۰۰ lamports معادل ۰٫۰۰۰۰۰۱ SOL است و تضمین پذیرش تراکنش نیست.
- PumpSwap canonical SOL pools: برای ارزش بازار ۰–۴۲۰ SOL، کارمزد کل ۱٫۲۵٪؛ ۴۲۰–۱۴۷۰ SOL، ۱٫۲۰٪؛ نرخ دیگر پله‌ها متفاوت. هزینه رابط Pump.fun با اجرای مستقیم قرارداد جداست.
- مدل نمونه با کارمزد نسبتی فرضی ثابت ۱٫۲۵٪ در هر سمت: سربه‌سر نظری ۲٫۵۵٪ افزایش قیمت، پیش از هزینه شبکه، اسلیپیج و تأثیر سفارش. با هزینه سرویس اضافی ۱٪ (جمع فرضی ۲٫۲۵٪ هر سمت)، سربه‌سر حدود ۴٫۶۶٪. فرمول 1/(1-f)^2-1. این نرخ‌ها نمونه‌اند، نه پیش‌بینی نتیجه.
منابع:
- https://www.pumpportal.fun/data-api/real-time/
- https://pumpportal.fun/fees/
- https://www.helius.dev/pricing
- https://www.helius.dev/docs/rpc/websocket
- https://docs.jito.wtf/lowlatencytxnsend/
- https://pump.fun/docs/fees

## شواهد تجربی
- Bitquery، بازه ۳۰ اکتبر ۲۰۲۵ تا ۳۰ ژوئن ۲۰۲۶: ۲۵٬۸۸۲ کیف پول طبقه‌بندی‌شده به عنوان اسنایپر، ۴۴۰ میلیون دلار خرید، ۳۱٫۵ میلیون دلار سود بخش فروخته‌شده پس از کارمزد پروتکل/شبکه، ۱۵٫۲ میلیون دلار با صفر فرض کردن مانده فروخته‌نشده (حدود ۳٫۴۵٪ تجمیعی نسبت به خریدها). ۵۴٪ کیف پول‌ها مثبت؛ Jito tips لحاظ نشده‌اند. تعریف مطالعه شامل خرید در سه بلاک نخست پس از عرضه اولیه از حداقل ۱۰ سازنده است و نتیجه به مهاجرت PumpSwap یا فروش ۶۰ ثانیه‌ای قابل تعمیم مستقیم نیست.
  https://www.bitquery.io/investigations/pump-fun-snipers-bundles
- Chrisymcsoup/solana-launch-study: مطالعه خودمنتشرشده روی ۸٬۵۸۷ ایجاد توکن در حدود ۸ ساعت؛ ۴۸ ترکیب راهبرد خروج آزمایش‌شده بدون نتیجه مثبت. داده خام در مخزن منتشر نشده و یافته‌ها مستقلاً بازتولید نشدند؛ موضوع عرضه اولیه است نه فقط مهاجرت.
  https://github.com/Chrisymcsoup/solana-launch-study
- مقاله کنفرانسی Sydney Banking and Financial Stability Conference، نمونه ۶٬۰۰۰ پروژه و تفکیک گروه‌های معاملاتی اولیه و تحلیل اثر بازار. تعریف آن نیز ورود نزدیک ایجاد است و سند سودآوری راهبرد مهاجرت نیست.
  https://sbfc.sydney.edu.au/2025/papers/SBFC2025_4G3_P154.pdf

## نتیجه و آزمون بعدی
امکان فنی تشخیص مهاجرت تأیید شده اما بهترین روش اقتصادی و سود مورد انتظار خروج ۶۰ ثانیه پس از مهاجرت UNKNOWN است. پیشنهاد تحقیق: ابتدا ثبت زنده ۱۰۰ مهاجرت متوالی، بدون انتخاب پس از مشاهده نتیجه و بدون معامله واقعی؛ ثبت زمان دریافت اعلان و زمان بلاک، قیمت قابل معامله، وضعیت استخر، هزینه‌های واقعی و سناریوهای خروج در فواصل زمانی منتخب. در صورت کافی نبودن نمونه، گسترش بر اساس نیاز. شبیه‌سازی باید تأخیر و شکست سفارش، نقدینگی و اثر مبلغ سفارش و هزینه را لحاظ کند. از داده قبلی برای آشنایی با الگوها و اعتبارسنجی استفاده شود، نه فرض تضمین رشد. هیچ هزینه مالی، نصب کد ثالث، دسترسی به کلید خصوصی یا اجرای سفارش در این بررسی انجام نشده است.
