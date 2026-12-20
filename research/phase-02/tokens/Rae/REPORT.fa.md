# گزارش استخراج ساعت اول

- توکن: The Inucorn (Rae)
- Mint: `3Nyqcq8BUQ4qLp4aHG1b7b7qtHpfHrnpsSG3jmgKpump`
- ایجاد UTC: 2026-12-19T19:45:45+00:00
- پنجره: 2026-12-19T19:45:45+00:00 تا قبل از 2026-12-19T20:45:45+00:00
- منبع اصلی: Birdeye
- منبع کمکی: Helius و کش RPC
- مدت اجرا: 7.848 ثانیه
- هزینه مالی: 0 دلار

## شمارش
- معاملات: 3267 (خرید 1775، فروش 1492)
- انتقالات: 3345
- کیف پول‌های درگیر: 857
- کیف پول‌های معامله‌گر یکتا: 847
- کیف پول‌های طرف انتقال: 856
- تراکنش‌های ناموفق: 39702
- حجم SOL: 1500.875807531
- حجم USD Birdeye: 89805.23067226
- خرید اولیه سازنده تکمیل‌شده از زنجیره: 0
- رویداد غیرمعاملاتی Birdeye: 1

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
- تطبیق تعداد انتقال با API: True
- علت فاصله خرید سازنده در Birdeye: present
- در اعتبارسنجی قبلی، after_time برابر زمان ایجاد بود و قدیمی‌ترین معامله یک ثانیه بعد دیده شد. در این اجرا after_time یک ثانیه عقب‌تر گرفته شد و خرید ایجاد در Birdeye حاضر بود.
- روش انتقالات: time_split_no_cursor
- شاخص قدیمی Gecko روی دقیقه وابسته به ایجاد: 37
- شاخص اصلاح‌شده Gecko روی دقیقه UTC: 0
- امضاهای ممیزی فقط‌انتقال: 0
- اختلاف قبلی Birdeye و Gecko عمدتاً از مقایسه دقیقه‌های وابسته به زمان ایجاد با کندل‌های دقیقه UTC بود.
- امضای معاملات موجود در کش امضای RPC: 0 از 3267
- تطبیق تراکنش‌های ناموفق با کش امضا: False
- دلیل پوشش معاملات: Some Birdeye trade signatures are absent from the RPC signature cache.
- اعتبار Birdeye گزارش‌شده: 1
- اعتبار Helius ردیابی‌شده: 0

جریان نقدی خالص با سود تحقق‌یافته یکی نیست. موجودی پایان ساعت با برچسب OBSERVED_RECONSTRUCTED_BALANCE ثبت شده و موجودی قطعی بلاکچین نیست. موارد نامطمئن UNKNOWN هستند.
تطبیق شمارش انتقال با یک API، پوشش کامل creator یا transfers را ثابت نمی‌کند.
بدون شمارش مستقل همه معاملات زنجیره، پوشش معاملات VERIFIED_COMPLETE اعلام نشده است.
