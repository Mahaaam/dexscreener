# گزارش استخراج ساعت اول

- توکن: RatX (RatX)
- Mint: `6NDJtvGXBgsPE5xBDRYjoePkWxNrR5nm36cspjkMpump`
- ایجاد UTC: 2026-12-19T19:42:52+00:00
- پنجره: 2026-12-19T19:42:52+00:00 تا قبل از 2026-12-19T20:42:52+00:00
- منبع اصلی: Birdeye
- منبع کمکی: Helius و کش RPC
- مدت اجرا: 1002.197 ثانیه
- هزینه مالی: 0 دلار

## شمارش
- معاملات: 8687 (خرید 4864، فروش 3823)
- انتقالات: 8962
- کیف پول‌های درگیر: 1827
- کیف پول‌های معامله‌گر یکتا: 1767
- کیف پول‌های طرف انتقال: 1823
- تراکنش‌های ناموفق: 38178
- حجم SOL: 3250.104560276
- حجم USD Birdeye: 194596.42108143
- خرید اولیه سازنده تکمیل‌شده از زنجیره: 0
- رویداد غیرمعاملاتی Birdeye: 8

## پوشش
- token_info: VERIFIED_COMPLETE
- trades: VERIFIED_PARTIAL
- transfers: VERIFIED_PARTIAL
- wallets: VERIFIED_PARTIAL
- creator: VERIFIED_PARTIAL
- liquidity: VERIFIED_PARTIAL
- minute_analysis: VERIFIED_PARTIAL
- failed_transactions: VERIFIED_PARTIAL

## مغایرت‌ها
- تطبیق تعداد انتقال با API: False
- علت فاصله خرید سازنده در Birdeye: present
- در اعتبارسنجی قبلی، after_time برابر زمان ایجاد بود و قدیمی‌ترین معامله یک ثانیه بعد دیده شد. در این اجرا after_time یک ثانیه عقب‌تر گرفته شد و خرید ایجاد در Birdeye حاضر بود.
- روش انتقالات: time_split_no_cursor
- شاخص قدیمی Gecko روی دقیقه وابسته به ایجاد: 8
- شاخص اصلاح‌شده Gecko روی دقیقه UTC: 1
- امضاهای ممیزی فقط‌انتقال: 0
- اختلاف قبلی Birdeye و Gecko عمدتاً از مقایسه دقیقه‌های وابسته به زمان ایجاد با کندل‌های دقیقه UTC بود.
- امضای معاملات موجود در کش امضای RPC: 0 از 8687
- تطبیق تراکنش‌های ناموفق با کش امضا: False
- دلیل پوشش معاملات: Some Birdeye trade signatures are absent from the RPC signature cache.
- اعتبار Birdeye گزارش‌شده: 2688
- اعتبار Helius ردیابی‌شده: 501

جریان نقدی خالص با سود تحقق‌یافته یکی نیست. موجودی پایان ساعت با برچسب OBSERVED_RECONSTRUCTED_BALANCE ثبت شده و موجودی قطعی بلاکچین نیست. موارد نامطمئن UNKNOWN هستند.
تطبیق شمارش انتقال با یک API، پوشش کامل creator یا transfers را ثابت نمی‌کند.
بدون شمارش مستقل همه معاملات زنجیره، پوشش معاملات VERIFIED_COMPLETE اعلام نشده است.
