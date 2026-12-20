# گزارش استخراج ساعت اول

- توکن: Rattle Client (RATTLE)
- Mint: `AGaMrsHMrdAJ6ZdFLQirUtFidMzAL8qufVfaDqnTpump`
- ایجاد UTC: 2026-12-18T23:17:15+00:00
- پنجره: 2026-12-18T23:17:15+00:00 تا قبل از 2026-12-19T00:17:15+00:00
- منبع اصلی: Birdeye
- منبع کمکی: Helius و کش RPC
- مدت اجرا: 113.034 ثانیه
- هزینه مالی: 0 دلار

## شمارش
- معاملات: 942 (خرید 555، فروش 387)
- انتقالات: 952
- کیف پول‌های درگیر: 204
- کیف پول‌های معامله‌گر یکتا: 197
- کیف پول‌های طرف انتقال: 203
- تراکنش‌های ناموفق: 13659
- حجم SOL: 517.325700262
- حجم USD Birdeye: 29854.35659383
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
- failed_transactions: VERIFIED_COMPLETE

## مغایرت‌ها
- تطبیق تعداد انتقال با API: True
- علت فاصله خرید سازنده در Birdeye: present
- در اعتبارسنجی قبلی، after_time برابر زمان ایجاد بود و قدیمی‌ترین معامله یک ثانیه بعد دیده شد. در این اجرا after_time یک ثانیه عقب‌تر گرفته شد و خرید ایجاد در Birdeye حاضر بود.
- روش انتقالات: time_split_no_cursor
- شاخص قدیمی Gecko روی دقیقه وابسته به ایجاد: 27
- شاخص اصلاح‌شده Gecko روی دقیقه UTC: 1
- امضاهای ممیزی فقط‌انتقال: 5
- اختلاف قبلی Birdeye و Gecko عمدتاً از مقایسه دقیقه‌های وابسته به زمان ایجاد با کندل‌های دقیقه UTC بود.
- 5umaeWWNnJPpGAm9pSo2bpnqi8Sdo81rkVhUNeZmidKxBDSiRjmnnNMLu3NX6snweDdmLX8fJpFU7VKnAUMR6HkA: 1 انتقال، مقدار 10000000.000000
- 5DcowCWHNRjSNVPtDadNPCnPvnL9QsabchpNwgHP1GfhkRw9Aee7eai5FF8pUhCqUJyvkVyVSMTEcSuuEdZohXvn: 2 انتقال، مقدار 16386806.770929, 19745992.292369
- 5VZgeM6ac8fgohYHGyb9RKdqKs3kqXt9nGFLhrtnpaduabM5MHiQEb4c6w17Eb8q4dstr7FeLVVyQBd4thcFmadS: 1 انتقال، مقدار 16386806.770929
- 5haD8Yr1y3J56vE5ux4BZZYCdKExLsros9ydeAuFQGYD5VpHj6Pk81xhipBAdCNaZp4YCgfAteDdkqDyBibB6dPT: 1 انتقال، مقدار 19745992.292369
- 4rcWqtLBPqSNdR1GY1vU6is9HfVPnA2NC1SAqN1T2uW4AR8NuCw6K3PWk6N5mkMxBw5cyUJT8j6B2d2vQ1cwAuVz: 1 انتقال، مقدار 49751.243781
- حساب Hn2fNFpydF3EVswwLkXH5p1u6LiRd9KxzDvvWhZAzT7T: برنامه TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb، نوع account، owner Hn2fNFpydF3EVswwLkXH5p1u6LiRd9KxzDvvWhZAzT7T، mint AGaMrsHMrdAJ6ZdFLQirUtFidMzAL8qufVfaDqnTpump
- امضای معاملات موجود در کش امضای RPC: 942 از 942
- تطبیق تراکنش‌های ناموفق با کش امضا: True
- دلیل پوشش معاملات: Birdeye pagination finished, but no independent enumeration of every on-chain trade exists.
- اعتبار Birdeye گزارش‌شده: 191
- اعتبار Helius ردیابی‌شده: 151

جریان نقدی خالص با سود تحقق‌یافته یکی نیست. موجودی پایان ساعت با برچسب OBSERVED_RECONSTRUCTED_BALANCE ثبت شده و موجودی قطعی بلاکچین نیست. موارد نامطمئن UNKNOWN هستند.
تطبیق شمارش انتقال با یک API، پوشش کامل creator یا transfers را ثابت نمی‌کند.
بدون شمارش مستقل همه معاملات زنجیره، پوشش معاملات VERIFIED_COMPLETE اعلام نشده است.
