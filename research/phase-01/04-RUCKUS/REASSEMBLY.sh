#!/bin/bash
# Restores original files from base64/chunked repo storage. Run inside research/phase-01/04-RUCKUS
set -e
for f in raw/sigs_mint.json.gz.b64; do cat "$f".chunk* > "$f"; done
for b in $(find . -name '*.b64'); do base64 -d "$b" > "$(echo "$b" | sed 's/[.]b64$//')"; done
for g in raw/*.json.gz; do [ -f "$g" ] && gunzip -kf "$g"; done
python3 - <<'EOF'
import json,hashlib
m=json.load(open('raw/manifest.json')); bad=0
for r in m['binary_storage']['files']:
  h=hashlib.sha256(open(r['file'],'rb').read()).hexdigest(); ok=h==r['sha256']; bad+=not ok
  print('OK ' if ok else 'BAD',r['file'])
print('ALL OK' if not bad else 'MISMATCHES: %d'%bad)
EOF
# NOTE: raw/tx_cache.jsonl.gz is not in the repo (see raw/manifest.json not_pushed_to_github)
