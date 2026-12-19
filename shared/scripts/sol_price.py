"""Historical SOL/USD 1-minute price fetcher with local cache and Decimal precision.
Primary: Coinbase Exchange candles (SOL-USD, 60s, up to 300/request, any historical range).
Fallback: Kraken OHLC (SOLUSD, interval=1; last ~720 minutes only).
Binance is HTTP 451 (geo-restricted) from this box; CoinGecko free API is rate-limited (429).
Rate used for a trade = CLOSE of the UTC minute candle containing the trade (Decimal).
Missing prices return None (never 0); previous-minute fallbacks are explicitly flagged is_estimated=True."""
from decimal import Decimal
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
    c = _load()
    s = int(start_ts) - int(start_ts) % 60
    end_ts = int(end_ts)
    while s <= end_ts:
        e = min(s + 299 * 60, end_ts)
        if all(str(t) in c for t in range(s, e + 1, 60)):
            s = e + 60
            continue
        from datetime import datetime, timezone
        iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            rows = _get(f"https://api.exchange.coinbase.com/products/SOL-USD/candles?granularity=60&start={iso(s)}&end={iso(e)}")
            for t, lo, hi, op, cl, v in rows:
                c[str(int(t))] = {"o": str(op), "h": str(hi), "l": str(lo), "c": str(cl), "v": str(v), "src": "coinbase"}
        except Exception:
            d = _get(f"https://api.kraken.com/0/public/OHLC?pair=SOLUSD&interval=1&since={s-60}")
            for row in list(d["result"].values())[0]:
                c[str(int(row[0]))] = {"o": str(row[1]), "h": str(row[2]), "l": str(row[3]), "c": str(row[4]), "v": str(row[6]), "src": "kraken"}
        _save(c)
        time.sleep(0.4)
        s = e + 60
    return c

def sol_usd_at_decimal(ts, cache=None):
    """Return (Decimal | None, price_source, minute_ts, is_estimated).
    Exact minute match -> is_estimated=False. Previous-minute fallback (up to 10m) -> is_estimated=True.
    Missing -> (None, 'UNKNOWN', minute_ts, False)."""
    if ts is None:
        return None, "UNKNOWN", None, False
    c = cache if cache is not None else _load()
    m = int(ts) - int(ts) % 60
    for back in range(0, 11):
        k = str(m - back * 60)
        if k in c:
            src = c[k]["src"] + ("" if back == 0 else f"_prev{back}m")
            return Decimal(str(c[k]["c"])), src, int(k), (back > 0)
    c = fetch_range(m - 600, m + 60)
    for back in range(0, 11):
        k = str(m - back * 60)
        if k in c:
            src = c[k]["src"] + ("" if back == 0 else f"_prev{back}m")
            return Decimal(str(c[k]["c"])), src, int(k), (back > 0)
    return None, "UNKNOWN", m, False

def sol_usd_at(ts, cache=None):
    """Backward-compatible wrapper returning (Decimal | None, source, minute_ts)."""
    rate, src, m, _ = sol_usd_at_decimal(ts, cache=cache)
    return rate, src, m

if __name__ == "__main__":
    print(sol_usd_at_decimal(1797717360))
