#!/bin/bash
# Restores original files from base64/gzip/chunked repo storage (run inside research/phase-01/02-CHIPS)
set -e
for f in raw/unique_sigs_census.json.gz.b64 raw/sigs_mint.json.gz.b64 excel/02_CHIPS_Forensic_Research.xlsx.b64; do cat "$f".chunk* > "$f"; rm "$f".chunk*; done
for b in $(find . -name '*.b64'); do base64 -d "$b" > "$(echo "$b" | sed 's/[.]b64$//')"; rm "$b"; done
for g in $(find . -name '*.gz' -not -path './raw/tx_parts/*'); do gunzip -f "$g"; done
python3 - <<'EOF'
import json,hashlib
m=json.load(open('raw/manifest.json')); bad=0
for r in m['binary_storage']['files']:
  h=hashlib.sha256(open(r['file'],'rb').read()).hexdigest(); ok=h==r['sha256']; bad+=not ok
  print('OK ' if ok else 'BAD',r['file'])
print('ALL SHA-256 VERIFIED' if not bad else '%d MISMATCH'%bad); exit(bad)
EOF
# NOTE: raw/tx_parts/part_000..005.jsonl.gz are not in the repo (see raw/manifest.json not_pushed_to_github)
