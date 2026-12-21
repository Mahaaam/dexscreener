# Phase 04 — SixM full sequence checkpoint
Source commit a87d72569d6d7f64cdfb7ec0f9fba2e8bbf2bc68. All three CSV parts fetched and processed: 9000+9000+8273=26273 rows. Group by wallet, sort by slot (stable source order within slot; exact transaction order not independently established). Adjacent BUY then SELL matched by absolute token quantity difference <0.00001.
- nnnBBfA: 126 rows, 63 buys/63 sells, 63 equal-quantity adjacent pairs, median 6s, 19 <=2s, 2 >60s.
- kEFiAX3: 134 rows, 67 buys/67 sells, 67 equal-quantity adjacent pairs, median 23s, 4 <=2s, 16 >60s.
- GoneDvii: 279 rows, 24 buys/255 sells, only 1 adjacent equal-quantity pair (125s); requires inventory-based matching.
## Migration event
Window seconds from creation, trades, newly observed wallet addresses, gross SOL:
0-60: 240,108,201.83175
60-300:136,39,63.02824
300-600:95,22,55.32617
600-856:344,120,261.90347
856-916:1654,433,1555.92171
916-1200:6882,1396,4785.85942
1200-1800:4050,614,2140.05691
1800-3600:3955,400,2334.03115
3600-end:8917,1341,6772.21198
Newly observed addresses are not necessarily independent humans; routers and related wallets not removed. Migration at t=856s. First minute after migration compared with first minute after creation: 6.89x trades, 4.01x new addresses, 7.71x gross SOL. This is association not proof of causal trigger.
## Status
Observed variable-duration round trips, not a fixed 60s strategy. Exact decision rules, profitability after costs, cross-token recurrence and same-slot ordering remain unresolved. No new chain/API extraction or Grok/Cursor tasks.