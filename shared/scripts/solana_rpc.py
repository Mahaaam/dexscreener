"""Rate-limited Solana JSON-RPC client with backoff + fallback, and transaction parsers.
Read-only. Endpoints verified 2026-12-20: api.mainnet-beta.solana.com, solana-rpc.publicnode.com (both HTTP 200).
solana.drpc.org free plan rejects Solana (HTTP 400)."""
import json, time, urllib.request, urllib.error
RPCS = ["https://solana-rpc.publicnode.com", "https://api.mainnet-beta.solana.com"]
PUMP_FUN = "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"
PUMP_AMM = "pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA"
WSOL = "So11111111111111111111111111111111111111112"
LAMPORTS = 1_000_000_000
class RPC:
    def __init__(self, endpoints=None, min_interval=0.25, max_retries=8):
        self.eps = endpoints or RPCS; self.i = 0; self.min_interval = min_interval
        self.max_retries = max_retries; self._last = 0.0; self.calls = 0
    def call(self, method, params):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        for a in range(self.max_retries):
            ep = self.eps[self.i % len(self.eps)]
            wait = self.min_interval - (time.time() - self._last)
            if wait > 0: time.sleep(wait)
            self._last = time.time(); self.calls += 1
            try:
                req = urllib.request.Request(ep, body, {"Content-Type": "application/json", "User-Agent": "solana-intel-research"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    d = json.loads(r.read())
                if "error" in d:
                    if d["error"].get("code") in (-32005, 429, -32429): raise urllib.error.HTTPError(ep, 429, "rl", None, None)
                    raise RuntimeError(d["error"])
                return d["result"]
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ConnectionError) as e:
                self.i += 1; time.sleep(min(30, 1.5 * 2 ** a))
        raise RuntimeError(f"RPC {method} failed after retries")
    def signatures(self, address, until_ts=None, before=None, limit=1000, max_pages=10**6):
        """Paginate getSignaturesForAddress newest->oldest. Yields all signature records (incl. failed)."""
        pages = 0
        while pages < max_pages:
            opts = {"limit": limit}
            if before: opts["before"] = before
            res = self.call("getSignaturesForAddress", [address, opts])
            if not res: return
            for s in res: yield s
            before = res[-1]["signature"]; pages += 1
            if len(res) < limit: return
    def tx(self, sig):
        return self.call("getTransaction", [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0, "commitment": "finalized"}])
def account_keys(tx):
    return [k["pubkey"] if isinstance(k, dict) else k for k in tx["transaction"]["message"]["accountKeys"]]
def signers(tx):
    return [k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"] if isinstance(k, dict) and k.get("signer")]
def fee_payer(tx): return account_keys(tx)[0]
def sol_diffs(tx):
    """Lamport delta per account (post-pre), in SOL."""
    m = tx["meta"]; keys = account_keys(tx)
    return {keys[i]: (m["postBalances"][i] - m["preBalances"][i]) / LAMPORTS for i in range(len(keys)) if m["postBalances"][i] != m["preBalances"][i]}
def token_diffs(tx, mint=None):
    """{(owner, mint): ui_delta} from pre/postTokenBalances (owner = token-account owner)."""
    m = tx["meta"]; out = {}
    def amt(b): return float(b["uiTokenAmount"]["uiAmountString"] or 0)
    for b in m.get("preTokenBalances") or []:
        if mint and b["mint"] != mint: continue
        out[(b.get("owner"), b["mint"])] = out.get((b.get("owner"), b["mint"]), 0) - amt(b)
    for b in m.get("postTokenBalances") or []:
        if mint and b["mint"] != mint: continue
        out[(b.get("owner"), b["mint"])] = out.get((b.get("owner"), b["mint"]), 0) + amt(b)
    return {k: v for k, v in out.items() if abs(v) > 0}
def fees(tx):
    """Network fee in SOL split into base (5000 lamports/signature) and priority (remainder)."""
    total = tx["meta"]["fee"] / LAMPORTS
    base = 5000 * len(tx["transaction"]["signatures"]) / LAMPORTS
    return {"network_fee_sol": total, "base_fee_sol": base, "priority_fee_sol": max(0.0, total - base)}
def programs_invoked(tx):
    ps = set()
    for ix in tx["transaction"]["message"]["instructions"]: ps.add(ix.get("programId"))
    for inner in tx["meta"].get("innerInstructions") or []:
        for ix in inner["instructions"]: ps.add(ix.get("programId"))
    return ps
def extract_swaps(tx, mint, pool=None, bonding_curve=None):
    """Classify mint balance changes into swap events.
    A swap event = an owner whose mint balance changes opposite to the market account (pool or bonding curve).
    Market side: owner == pool (PumpSwap) or bonding_curve (Pump.fun). SOL leg: market's WSOL delta (PumpSwap)
    or bonding-curve lamport delta (Pump.fun). Returns list of dicts; ambiguous/multi-leg txs flagged."""
    if tx is None or tx["meta"] is None: return []
    td = token_diffs(tx); sd = sol_diffs(tx); progs = programs_invoked(tx); out = []
    for market, platform in ((pool, "PumpSwap"), (bonding_curve, "Pump.fun")):
        if not market: continue
        mk = td.get((market, mint))
        if mk is None: continue
        sol_leg = -td.get((market, WSOL), 0) if platform == "PumpSwap" else -sd.get(market, 0)
        traders = [(o, d) for (o, mm), d in td.items() if mm == mint and o != market and d * mk < 0]
        side = "BUY" if mk < 0 else "SELL"
        out.append({"platform": platform, "market": market, "side": side, "token_qty": abs(mk), "sol_qty": abs(sol_leg),
                    "token_recipients": [o for o, d in traders if d > 0], "token_senders": [o for o, d in traders if d < 0],
                    "multi_party": len(traders) > 1, "routed": len(progs - {PUMP_AMM, PUMP_FUN, "11111111111111111111111111111111", "ComputeBudget111111111111111111111111111111", "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb", "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"}) > 0})
    return out
def solscan_tx(sig): return f"https://solscan.io/tx/{sig}"
def solscan_account(a): return f"https://solscan.io/account/{a}"
