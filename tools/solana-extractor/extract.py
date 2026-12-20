#!/usr/bin/env python3
"""Read-only Solana event/transfer extractor. Python 3.10+, standard library."""
import argparse
import base64
import concurrent.futures as cf
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import struct
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

RPC = 'https://api.mainnet-beta.solana.com'
PUMP = '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P'
AMM = 'pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA'
SOL = 'So11111111111111111111111111111111111111112'
A = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
LAYOUTS = json.loads(Path(__file__).with_name('event-layouts.json').read_text())
CPI = bytes.fromhex('e445a52e51cb9a1d')
OPTIONS = dict(commitment='finalized', encoding='jsonParsed', maxSupportedTransactionVersion=1)

def b58(value):
    n = int.from_bytes(value, 'big')
    s = ''
    while n:
        n, i = divmod(n, 58)
        s = A[i] + s
    return '1' * (len(value) - len(value.lstrip(b'\0'))) + s

def un58(value):
    n = 0
    for c in value:
        n = n * 58 + A.index(c)
    return b'\0' * (len(value) - len(value.lstrip('1'))) + n.to_bytes((n.bit_length()+7)//8, 'big')

def utc(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat() if t is not None else ''

def scale(n, decimals):
    return str(Decimal(n).scaleb(-decimals)) if n is not None else ''

def http(url, body=None):
    req = Request(url, body, {'Content-Type':'application/json','User-Agent':'solana-extractor/1'})
    with urlopen(req, timeout=30) as response:
        return json.load(response)

class Rpc:
    def __init__(self, url, cache):
        self.url, self.cache = url, cache
        self.cache.mkdir(parents=True, exist_ok=True)
        self.stats = Counter()

    def call(self, requests):
        body = [dict(jsonrpc='2.0', id=i, method=m, params=p) for i,(m,p) in enumerate(requests)]
        for retry in range(3):
            try:
                self.stats['http_attempts'] += 1
                result = http(self.url, json.dumps(body if len(body)>1 else body[0]).encode())
                if isinstance(result, dict):
                    result = [result]
                by_id = {r.get('id'):r for r in result}
                if any((by_id.get(i,{}).get('error') or {}).get('code') in (429,-32005) for i in range(len(body))):
                    self.stats['rate_limit_responses'] += 1
                    raise ValueError('provider rate limit')
                return [by_id.get(i,{}).get('result') for i in range(len(body))]
            except HTTPError as e:
                if e.code==429: self.stats['rate_limit_responses'] += 1
                delay=e.headers.get('Retry-After','')
                time.sleep(min(30,max(1+2*retry,int(delay))) if delay.isdigit() else 1+2*retry)
            except (ValueError,OSError):
                time.sleep(1+2*retry)
        return [None]*len(body)

    def history(self, address, start, end, max_pages, before=None):
        rows, cursor, duplicates, unknown, pages = {}, before, 0, 0, 0
        reason, earliest, latest = 'page_limit', None, None
        for _ in range(max_pages):
            opts = dict(limit=1000, commitment='finalized')
            if cursor:
                opts['before'] = cursor
            result, = self.call([('getSignaturesForAddress',[address,opts])])
            if result is None:
                reason = 'rpc_error'
                break
            pages += 1
            if not result:
                reason = 'index_exhausted'
                break
            oldest = []
            for row in result:
                t = row.get('blockTime')
                if t is None:
                    unknown += 1
                else:
                    oldest.append(t)
                    earliest = min(earliest,t) if earliest is not None else t
                    latest = max(latest,t) if latest is not None else t
                if t is None or (start is None or t >= start) and (end is None or t < end):
                    duplicates += row['signature'] in rows
                    rows[row['signature']] = row
            if start is not None and oldest and max(oldest) < start:
                reason = 'crossed_start'
                break
            next_cursor = result[-1]['signature']
            if next_cursor == cursor:
                reason = 'non_advancing_cursor'
                break
            cursor = next_cursor
        return rows, dict(address=address,pages=pages,stop=reason,matched=len(rows),
                          duplicates=duplicates,unknown_time=unknown,earliest_utc=utc(earliest),latest_utc=utc(latest))

    def transactions(self, sigs, batch, workers):
        def fetch(ss):
            out, pending = {}, []
            for s in ss:
                f = self.cache / (s+'.json')
                if f.exists():
                    out[s] = json.loads(f.read_text())
                else:
                    pending.append(s)
            if pending:
                reqs = [('getTransaction',[s,OPTIONS]) for s in pending]
                responses = self.call(reqs)
                # Some public endpoints disable JSON-RPC batch. Retry individually.
                if len(pending)>1 and all(t is None for t in responses):
                    responses = [self.call([entry])[0] for entry in reqs]
                for s,t in zip(pending,responses):
                    if t and (t.get('transaction') or {}).get('signatures',[None])[0] == s:
                        (self.cache/(s+'.json')).write_text(json.dumps(t,separators=(',',':')))
                        out[s] = t
                    else:
                        out[s] = None
            return out
        sigs = list(dict.fromkeys(sigs))
        with cf.ThreadPoolExecutor(max_workers=workers) as pool:
            for part in pool.map(fetch, (sigs[i:i+batch] for i in range(0,len(sigs),batch))):
                yield from part.items()

def decode(program, raw):
    schema = LAYOUTS.get(program,{}).get(raw[:8].hex())
    if not schema:
        return None
    name,fields = schema
    offset, data = 8, {}
    for k, typ in fields:
        if name=='CreateEvent' and k not in ('name','symbol','uri','mint','bonding_curve','user','creator','timestamp'):
            required=32 if typ=='pubkey' else 8 if typ=='u64' else 1
            if len(raw)<offset+required: break
        if typ == 'pubkey':
            if len(raw) < offset+32:
                raise ValueError('truncated public key')
            v, offset = b58(raw[offset:offset+32]), offset+32
        elif typ == 'string':
            n, = struct.unpack_from('<I',raw,offset)
            offset += 4
            if offset+n > len(raw):
                raise ValueError('truncated string')
            v, offset = raw[offset:offset+n].decode(), offset+n
        else:
            fmt = dict(u64='Q',i64='q',u16='H',u8='B',bool='?')[typ]
            v, = struct.unpack_from('<'+fmt,raw,offset)
            offset += struct.calcsize(fmt)
        data[k] = v
    return name,data

def instructions(tx):
    meta = tx['meta']
    parts = {g['index']:g.get('instructions',[]) for g in meta.get('innerInstructions') or []}
    for idx,ins in enumerate(tx['transaction']['message']['instructions']):
        yield str(idx),ins
        for j,inner in enumerate(parts.get(idx,[])):
            yield f'{idx}.{j}',inner

def events(tx):
    seen = Counter()
    for pos,i in instructions(tx):
        p = i.get('programId')
        if p in LAYOUTS and i.get('data'):
            b = un58(i['data'])
            if b.startswith(CPI):
                seen[p,b[8:]] += 1
                yield 'cpi:'+pos,p,b[8:]
    stack, counts = [], Counter()
    for idx,l in enumerate(tx['meta'].get('logMessages') or []):
        m = re.match(r'Program (\S+) invoke \[(\d+)\]',l)
        if m:
            depth = int(m[2]); stack = stack[:depth-1] + [m[1]]
        elif re.match(r'Program \S+ (success|failed:)',l):
            if stack:
                stack.pop()
        elif stack and stack[-1] in LAYOUTS and l.startswith('Program data: '):
            try:
                raw = base64.b64decode(l.split()[-1],validate=True)
            except ValueError:
                continue
            key = stack[-1],raw
            counts[key] += 1
            if counts[key] > seen[key]:
                yield f'log:{idx}',*key

def balances(tx):
    msg = tx['transaction']['message']
    keys = [k['pubkey'] if isinstance(k,dict) else k for k in msg['accountKeys']]
    return {keys[b['accountIndex']]:b for name in ('preTokenBalances','postTokenBalances')
            for b in tx['meta'].get(name) or [] if b['accountIndex'] < len(keys)}

def decoded(tx):
    for pos,p,b in events(tx):
        try:
            d = decode(p,b)
        except (ValueError,struct.error):
            yield pos,p,'decode_error',{}
            continue
        if d:
            yield pos,p,*d

def creation(tx,mint):
    if not tx or not tx.get('meta') or tx['meta'].get('err') is not None:
        return None
    for pos,p,name,d in decoded(tx):
        if name == 'CreateEvent' and d.get('mint') == mint and tx.get('blockTime') is not None:
            return dict(d,slot=tx['slot'],block_time=tx['blockTime'],
                        signature=tx['transaction']['signatures'][0],event=pos)
    return None

def token_transfers(tx,mint,b):
    for pos,i in instructions(tx):
        if i.get('program') not in ('spl-token','spl-token-2022'):
            continue
        parsed = i.get('parsed') or {}
        if parsed.get('type') not in ('transfer','transferChecked','transferCheckedWithFee'):
            continue
        d = parsed.get('info') or {}
        src,dst = d.get('source'),d.get('destination')
        left,right = b.get(src,{}),b.get(dst,{})
        if d.get('mint',left.get('mint',right.get('mint'))) != mint:
            continue
        q = d.get('tokenAmount') or {}
        amount = q.get('amount',d.get('amount'))
        if amount is None:
            continue
        yield dict(event=pos,source_account=src,destination_account=dst,
                   source_wallet=left.get('owner',''),destination_wallet=right.get('owner',''),
                   authority=d.get('authority',d.get('multisigAuthority','')),token_raw=amount,
                   withheld_fee_raw=(d.get('feeAmount') or {}).get('amount','') if isinstance(d.get('feeAmount'),dict) else d.get('feeAmount',''))

def candle_prices(start):
    base = 'https://api.exchange.coinbase.com/products/SOL-USD/candles'
    return {int(c[0]):Decimal(str(c[4])) for c in http(base+f'?granularity=60&start={utc(start-start%60)}&end={utc(start+3660)}'.replace('+','%2B'))}

def put(path,rows,fields):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields.split(),extrasaction='ignore'); w.writeheader(); w.writerows(rows)

def run(args):
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    rpc=Rpc(args.rpc,Path(args.cache))
    addrs=list(dict.fromkeys([args.mint]+args.address))
    summary=dict(mint=args.mint,coverage_status='partial_unverified',histories=[],creation=None,
                 pricing='not_requested',window_seconds=3600)
    if args.creation_signature:
        _,tx=next(rpc.transactions([args.creation_signature],1,1))
        start=creation(tx,args.mint)
    else:
        sigs,info=rpc.history(args.mint,None,None,args.max_pages)
        summary['creation_search']=info
        oldest=sorted(sigs,key=lambda s:sigs[s]['slot'])[:args.creation_candidates]
        start=next((d for _,t in rpc.transactions(oldest,args.batch,args.workers) if (d:=creation(t,args.mint))),None)
    if not start:
        summary['coverage_status']='creation_not_verified'
        summary['counts']={}
        (out/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
        return 2
    summary['creation']=start
    t0=start['block_time']; end=t0+3600
    summary.update(start_utc=utc(t0),end_exclusive_utc=utc(end))
    conf, = rpc.call([('getTokenSupply',[args.mint,{'commitment':'finalized'}])])
    decimals=args.decimals if args.decimals is not None else (conf or {}).get('value',{}).get('decimals')
    if decimals is None:
        raise SystemExit('Mint decimals unavailable. Supply verified --decimals.')
    summary['decimals']=decimals
    addrs=list(dict.fromkeys(addrs+[start['bonding_curve']]))
    pool_hints=set(args.pool)
    addrs=list(dict.fromkeys(addrs+args.pool))
    cursors=dict(p.split('=',1) for p in args.before)
    default_cursor=None
    if args.end_anchor_slot is not None:
        block,=rpc.call([('getBlock',[args.end_anchor_slot,dict(commitment='finalized',
            transactionDetails='signatures',rewards=False,maxSupportedTransactionVersion=1)])])
        if not block or block.get('blockTime',0)<end or not block.get('signatures'):
            raise SystemExit('End anchor is unavailable or inside the window.')
        default_cursor=block['signatures'][-1]
        summary['end_anchor']=dict(slot=args.end_anchor_slot,block_time_utc=utc(block['blockTime']),signature=default_cursor)
    for address,signature in cursors.items():
        _,tx=next(rpc.transactions([signature],1,1))
        if not tx or (tx.get('blockTime') or 0)<end:
            raise SystemExit('An address cursor could not be verified outside the window.')

    seed=start['signature']
    allrows={seed:dict(signature=start['signature'],slot=start['slot'],blockTime=t0,err=None)}
    txs,pools,counts={},{},Counter()
    requested=set()
    def scan(addresses):
        with cf.ThreadPoolExecutor(max_workers=min(args.workers,4)) as workers:
            results=workers.map(lambda a:rpc.history(a,t0,end,args.max_pages,cursors.get(a,default_cursor)),addresses)
            for rows,info in results:
                summary['histories'].append(info)
                print(f"Index {info['address']}: {info['matched']} time-matched rows ({info['stop']})",file=sys.stderr,flush=True)
                counts['duplicates_within_index']+=info['duplicates']
                counts['cross_index_duplicates']+=sum(s in allrows for s in rows)
                allrows.update(rows)
        fresh=sorted((s for s in allrows if s not in requested and allrows[s].get('err') is None),
            key=lambda s:(allrows[s]['slot'],allrows[s].get('transactionIndex',-1),s))
        if args.max_details and fresh:
            n=max(0,args.max_details-len(requested))
            first=[seed] if seed in fresh and n else []
            if first:
                fresh.remove(seed)
            n=min(n-len(first),len(fresh))
            fresh=first+[fresh[(len(fresh)-1)*i//max(1,n-1)] for i in range(n)]
        print(f'Fetching {len(fresh)} successful or unknown transactions',file=sys.stderr,flush=True)
        requested.update(fresh)
        txs.update(rpc.transactions(fresh,args.batch,args.workers))
    scan(addrs)
    # Migration events can reveal a canonical pool not supplied as a hint.
    for _ in range(2):
        extra=set()
        for tx in txs.values():
            if not tx or not tx.get('meta') or tx['meta'].get('err') is not None:
                continue
            for _,_,name,d in decoded(tx):
                if name=='CompletePumpAmmMigrationEvent' and d.get('mint')==args.mint:
                    extra.add(d['pool']); pools[d['pool']]=d.get('quote_mint',SOL)
                if name=='CreatePoolEvent' and d.get('base_mint')==args.mint:
                    extra.add(d['pool']); pools[d['pool']]=d['quote_mint']
        extra-=set(addrs)
        if not extra: break
        scan(sorted(extra)); addrs+=sorted(extra)
    # Optional bounded follow-up of discovered token accounts to find unchecked transfers.
    for _ in range(args.transfer_rounds):
        candidates=sorted({a for tx in txs.values() if tx and tx.get('meta')
                       for a,b in balances(tx).items() if b.get('mint')==args.mint}-set(addrs))
        if not candidates: break
        extra=candidates[:max(0,args.max_transfer_accounts-counts['extra_token_accounts'])]
        if not extra: break
        counts['extra_token_accounts']+=len(extra);scan(extra);addrs+=extra

    if args.migration_signature:
        _,tx=next(rpc.transactions([args.migration_signature],1,1))
        found=[]
        if tx and tx.get('meta') and tx['meta'].get('err') is None:
            found=[dict(d,signature=args.migration_signature,slot=tx['slot'],event=pos,
                block_time_utc=utc(tx.get('blockTime')),within_first_hour=t0<=(tx.get('blockTime') or 0)<end)
                for pos,_,name,d in decoded(tx) if name=='CompletePumpAmmMigrationEvent' and d['mint']==args.mint]
        summary['migration_signature_check']=found or 'not_verified'
    prices={}
    if args.coinbase_usd:
        try:
            prices=candle_prices(t0);summary['pricing']='Coinbase Exchange SOL-USD 1m close; estimate'
        except (OSError,ValueError,TypeError):
            summary['pricing']='Coinbase minute data unavailable'
    trades,transfers,liquidity,audit=[],[],[],[]
    wallets=defaultdict(Counter)
    first,last=None,None
    for sig in sorted(allrows,key=lambda s:(allrows[s]['slot'],allrows[s].get('transactionIndex',-1),s)):
        indexed=allrows[sig]; tx=txs.get(sig)
        t=(tx or {}).get('blockTime',indexed.get('blockTime'))
        base=dict(signature=sig,slot=indexed['slot'],block_time_utc=utc(t))
        fails=not tx or tx.get('meta') is None
        if t is None or not t0<=t<end:
            category='unknown_time' if t is None else 'outside_window'
        elif fails:
            category=('failed_index_only' if indexed.get('err') is not None else
                        'detail_not_requested' if sig not in requested else 'missing_tx')
        elif tx['meta'].get('err') is not None:
            category='failed'
        else:
            first=t if first is None else min(first,t)
            last=t if last is None else max(last,t)
            tb=balances(tx); n0,l0=len(trades),len(liquidity)
            suspect=False
            for pos,p,name,d in decoded(tx):
                duser=d.get('user') or d.get('creator')
                b=tb.get(d.get('user_base_token_account'),{})
                q=tb.get(d.get('user_quote_token_account'),{})
                if name=='decode_error':
                    counts['event_decode_errors']+=1; suspect=True; continue
                marked=d.get('mint',d.get('base_mint'))==args.mint
                related=p==AMM and (b.get('mint')==args.mint or d.get('pool') in pools or d.get('pool') in pool_hints)
                if p==AMM and b.get('mint') not in (None,args.mint) and not marked:
                    continue
                if not marked and not related: continue
                quote=d.get('quote_mint') or q.get('mint') or pools.get(d.get('pool'))
                if p==PUMP and not quote and name in ('TradeEvent','CompletePumpAmmMigrationEvent'):
                    quote=start.get('quote_mint') or SOL  # Legacy SOL-only creation layouts.
                    if args.non_sol_curve: quote=''
                if quote=='11111111111111111111111111111111': quote=SOL
                row=dict(base,event=pos,program=p,wallet=duser,pool=d.get('pool') or d.get('bonding_curve',''),quote_mint=quote)
                if name in ('TradeEvent','PostCompleteBuyEvent','BuyEvent','SellEvent'):
                    buy=name in ('PostCompleteBuyEvent','BuyEvent') or (name=='TradeEvent' and d['is_buy'])
                    if name=='TradeEvent':
                        tok,amount=d['token_amount'],d['sol_amount']
                    elif name=='PostCompleteBuyEvent':
                        tok,amount=d['base_out'],d['quote_in']
                    else:
                        tok=d['base_amount_out' if buy else 'base_amount_in']
                        amount=d['quote_amount_in' if buy else 'quote_amount_out']
                    sol=Decimal(amount).scaleb(-9) if quote==SOL else None
                    price=prices.get(t-t%60)
                    side='buy' if buy else 'sell'
                    trades.append(dict(row,side=side,token_raw=tok,token_amount=scale(tok,decimals),
                        quote_raw=amount,sol_amount=sol if sol is not None else '',
                        usd_estimate=round(price*sol,8) if price is not None and sol is not None else '',
                        sol_usd_1m_close=price if price is not None and sol is not None else ''))
                    if duser:
                        w=wallets[duser];w[side+'_events']+=1;w[side+'_token_raw']+=tok
                        if sol is not None:w[side+'_lamports']+=amount
                    continue
                if name in ('DepositEvent','WithdrawEvent','CreatePoolEvent','CompletePumpAmmMigrationEvent'):
                    action={'DepositEvent':'add','WithdrawEvent':'remove','CreatePoolEvent':'pool_create','CompletePumpAmmMigrationEvent':'migrate'}[name]
                    tok=d.get('base_amount_in',d.get('base_amount_out',d.get('mint_amount')))
                    amount=d.get('quote_amount_in',d.get('quote_amount_out',d.get('sol_amount')))
                    liquidity.append(dict(row,action=action,token_raw=tok,token_amount=scale(tok,decimals),quote_raw=amount,
                        sol_amount=scale(amount,9) if quote==SOL else '',lp_raw=d.get('lp_token_amount_out',d.get('lp_token_amount_in',''))))
            moved=list(token_transfers(tx,args.mint,tb))
            potential_swap=(bool(moved) or any(b.get('mint')==args.mint for b in tb.values())) and any(
                i.get('programId') in LAYOUTS for _,i in instructions(tx))
            category=('trade' if len(trades)>n0 else 'liquidity_or_migration' if len(liquidity)>l0
                      else 'creation' if sig==start['signature'] else 'review' if suspect or potential_swap
                      else 'transfer_or_other_program' if moved else 'non_trade')
            for row in moved:
                transfers.append(dict(base,row_context=category,token_amount=scale(row['token_raw'],decimals),**row))
                for k,suffix in [('source_wallet','out'),('destination_wallet','in')]:
                    if row[k]: wallets[row[k]][f'transfer_{suffix}_raw']+=int(row['token_raw'])
        audit.append(dict(base,category=category,error=json.dumps((tx or {}).get('meta',{}).get('err') if (tx or {}).get('meta') else indexed.get('err'),ensure_ascii=False)))
        counts[category]+=1
    base='signature slot block_time_utc'
    e=base+' event program wallet pool quote_mint'
    put(out/'trades.csv',trades,e+' side token_raw token_amount quote_raw sol_amount sol_usd_1m_close usd_estimate')
    put(out/'transfers.csv',transfers,base+' event row_context source_account destination_account source_wallet destination_wallet authority token_raw token_amount withheld_fee_raw')
    put(out/'liquidity.csv',liquidity,e+' action token_raw token_amount quote_raw sol_amount lp_raw')
    wallet_fields='buy_events sell_events buy_token_raw sell_token_raw buy_lamports sell_lamports transfer_in_raw transfer_out_raw'
    put(out/'wallets.csv',(dict(wallet=k,creator=(k==start['creator']),**{f:w[f] for f in wallet_fields.split()})
        for k,w in sorted(wallets.items())), 'wallet creator '+wallet_fields)
    put(out/'transactions.csv',audit,base+' category error')
    summary.update(counts=dict(counts,unique_signatures=len(audit),trades=len(trades),transfers=len(transfers),
        liquidity=len(liquidity),wallets=len(wallets),usd_estimates=sum(x['usd_estimate']!='' for x in trades)),
        detail_sample_limit=args.max_details or None,detail_transactions_requested=len(requested),
        observed_success_span_seconds=last-first if first is not None else None,
        first_observed_utc=utc(first),last_observed_utc=utc(last),migration_events=[l for l in liquidity if l['action']=='migrate'],
        rpc_http_attempts=rpc.stats['http_attempts'],rpc_rate_limit_responses=rpc.stats['rate_limit_responses'],coverage_warning='An observed time span is not a completeness percentage. Address indexing can miss unchecked transfers and other venues.')
    (out/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary['counts'],ensure_ascii=False))
    return 0

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mint'); p.add_argument('--rpc',default=os.getenv('SOLANA_RPC_URL',RPC))
    p.add_argument('--creation-signature');p.add_argument('--migration-signature');p.add_argument('--pool',action='append',default=[])
    p.add_argument('--address',action='append',default=[])
    p.add_argument('--end-anchor-slot',type=int,help='Finalized block at or just after the exclusive end; accelerates address history')
    p.add_argument('--before',action='append',default=[],help='ADDRESS=SIGNATURE; use only a verified cursor after the first-hour end')
    p.add_argument('--out',default='output');p.add_argument('--cache',default='.rpc-cache')
    p.add_argument('--max-pages',type=int,default=120);p.add_argument('--creation-candidates',type=int,default=12)
    p.add_argument('--max-details',type=int,default=0,help='Optional partial run: cap and spread detail requests by slot; 0 means no cap')
    p.add_argument('--batch',type=int,default=10);p.add_argument('--workers',type=int,default=2)
    p.add_argument('--transfer-rounds',type=int,default=0);p.add_argument('--max-transfer-accounts',type=int,default=40)
    p.add_argument('--decimals',type=int);p.add_argument('--non-sol-curve',action='store_true')
    p.add_argument('--coinbase-usd',action='store_true')
    a=p.parse_args()
    for address in [a.mint,*a.pool,*a.address]:
        if not re.fullmatch(r'[1-9A-HJ-NP-Za-km-z]{32,44}',address) or len(un58(address))!=32:
            p.error('invalid Solana address')
    for sig in [a.creation_signature,a.migration_signature]:
        if sig and (not re.fullmatch(r'[1-9A-HJ-NP-Za-km-z]{80,90}',sig) or len(un58(sig))!=64):
            p.error('invalid signature')
    if a.max_details<0 or min(a.batch,a.workers,a.max_pages,a.creation_candidates)<1 or a.workers>8 or a.batch>25: p.error('invalid RPC limits')
    return run(a)

if __name__=='__main__':
    sys.exit(main())
