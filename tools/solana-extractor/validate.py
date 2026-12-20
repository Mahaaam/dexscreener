#!/usr/bin/env python3
"""Validate file integrity and internal coverage counts; not a completeness proof."""
import csv
from collections import Counter
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import sys

def run(directory):
    summary=json.loads((directory/'coverage.json').read_text())
    start=datetime.fromisoformat(summary['start_utc'])
    end=datetime.fromisoformat(summary['end_exclusive_utc'])
    counts=summary['counts']
    def read(name):
        with (directory/(name+'.csv')).open(encoding='utf-8',newline='') as f:
            return list(csv.DictReader(f))
    audit=read('transactions')
    seen={r['signature']:r for r in audit}
    assert len(seen)==len(audit)==counts['unique_signatures']
    for name in ('trades','transfers','liquidity','wallets'):
        rows=read(name)
        assert len(rows)==counts[name], (name,len(rows),counts[name])
        if name=='wallets':
            assert len(set(r['wallet'] for r in rows))==len(rows)
            continue
        ids=Counter((r['signature'],r['event']) for r in rows)
        assert not ids or max(ids.values())==1, name
        for r in rows:
            assert start<=datetime.fromisoformat(r['block_time_utc'])<end
            if name=='trades':
                assert seen[r['signature']]['category']=='trade'
                assert r['side'] in ('buy','sell')
                if r['usd_estimate']:
                    assert abs(Decimal(r['usd_estimate'])-Decimal(r['sol_amount'])*Decimal(r['sol_usd_1m_close'])) <= Decimal('0.000000005')
            else:
                assert seen[r['signature']]['category'] not in ('failed','failed_index_only','missing_tx')
    assert (end-start).total_seconds()==3600
    print('CSV integrity and reconciliation: PASS (not a chain completeness check)')

if __name__=='__main__':
    run(Path(sys.argv[1]))
