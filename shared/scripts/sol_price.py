"""Historical SOL/USD 1-minute price fetcher with local cache.
Primary: Coinbase Exchange candles (SOL-USD, 60s, up to 300/request, any historical range).
Fallback: Kraken OHLC (SOLUSD, interval=1; only last ~720 minutes).
Binance is HTTP 451 (geo-restricted) from this box; CoinGecko free API is rate-limited (429).
Rate used for a trade = CLOSE of the UTC minute candle containing the trade (documented in common_schema.json)."""
import json, os, time, urllib.request
CACHE = "/workspace/solana-intel/shared/cache/sol_usd_cache.json"
UA = {"User-Agent": "Mozilla/5.0 solana-intel-research"}
def _get(url):
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.loads(r.read())
        except Exception:
            time.sleep(2 * (a + 1))
    raise RuntimeError("fetch failed: " + url)
def _load():
    return json.load(open(CACHE)) if os.path.exists(CACHE) else {}
def _save(c):
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(c, open(CACHE, "w"))
def fetch_range(start_ts, end_ts):
    """Fill cache with minute candles [start_ts, end_ts]. Keys: minute unix ts (str) -> {o,h,l,c,v,src}."""
    c = _load(); s = start_ts - start_ts % 60
    while s <= end_ts:
        e = min(s + 299 * 60, end_ts)
        if all(str(t) in c for t in range(s, e + 1, 60)):
            s = e + 60; continue
        from datetime import datetime, timezone
        iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            rows = _get(f"https://api.exchange.coinbase.com/products/SOL-USD/candles?granularity=60&start={iso(s)}&end={iso(e)}")
            for t, lo, hi, op, cl, v in rows:
                c[str(t)] = {"o": op, "h": hi, "l": lo, "c": cl, "v": v, "src": "coinbase"}
        except Exception:
            d = _get(f"https://api.kraken.com/0/public/OHLC?pair=SOLUSD&interval=1&since={s-60}")
            for row in list(d["result"].values())[0]:
                c[str(int(row[0]))] = {"o": float(row[1]), "h": float(row[2]), "l": float(row[3]), "c": float(row[4]), "v": float(row[6]), "src": "kraken"}
        _save(c); time.sleep(0.4); s = e + 60
    return c
def sol_usd_at(ts, cache=None):
    """Return (rate, source, minute_ts). Walks back up to 10 minutes if a minute had no trades (no candle)."""
    c = cache or _load(); m = int(ts) - int(ts) % 60
    for back in range(0, 11):
        k = str(m - back * 60)
        if k in c:
            return float(c[k]["c"]), c[k]["src"] + ("" if back == 0 else f"_prev{back}m"), int(k)
    c = fetch_range(m - 600, m + 60)
    for back in range(0, 11):
        k = str(m - back * 60)
        if k in c: return float(c[k]["c"]), c[k]["src"], int(k)
    return None, "UNKNOWN", m
if __name__ == "__main__":
    print(sol_usd_at(1797717360))
