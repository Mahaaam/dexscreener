# Phase 04 — strategy profitability checkpoint
Source a87d72569d6d7f64cdfb7ec0f9fba2e8bbf2bc68. All SixM 26273 rows and nine phase02 trade files processed. SixM gross sell-buy, recorded fees (swap per row + network once per signature), conditional net if fees extra, peak cumulative trade cash deficit, matched pair wins/losses:
nnnBBfA: 0.774306398,0.167355460,0.606950938,1.709616622,34/29; median gross pair return 0.3834%, worst -37.9123%.
kEFiAX3: 3.062397942,0.150909638,2.911488304,1.352193126,39/28; median 1.1084%, worst -32.6329%.
GoneDvii:17.348204169,0.408860208,16.939343961,15.940118751; only one equal adjacent pair, no valid win rate. Peak cash deficit is not actual capital requirement. Failed transaction costs and fee inclusion unresolved.
## Cross-token strict equal-quantity round trips
Wallet entire observed sequence must alternate buy/sell with exact raw token quantity and >=5 pairs. Sorted slot, transaction index, event index. Token, rows, qualifying wallets, pairs, gross SOL:
Rattle 942,12,87,3.896479342
RatX 8687,39,365,10.590269134
BarkLM 6143,24,172,6.701008779
CHIPS 5467,22,150,6.802497869
RUCKUS 1093,9,61,1.758283959
SANTARALLY 6283,1,5,-0.019042939
CATILITY 1502,0,0,0
Rae 3267,9,80,4.606405456
AppuBot 722,4,30,0.439237915
No transaction fee values populated in these nine CSVs; gross only. Cross-token examples: 9xAASAbWCvUntSDbeFxciQqm138vNCwxkArNR3boSyoV RatX 13 pairs +3.500426715, CHIPS 7 +2.427507791; J4kCBqHSbv7wpAtXPbTLVu1ugeG9oNqoDjyaKzZg8ZeR BarkLM 8 +1.136893015, Rae 11 +2.004352192. Same address not proof of autonomous bot. Strict filter excludes incomplete/open positions, creates selection bias. No best general strategy established. Price/flow trigger inference pending. No new extraction.