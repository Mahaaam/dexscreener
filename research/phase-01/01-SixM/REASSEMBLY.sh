#!/bin/bash
# Restores original binary files from base64/chunked repo storage (run inside research/phase-01/01-SixM)
set -e
for f in raw/tx_full_sample.jsonl.gz.b64 raw/sigs_bonding_curve.json.gz.b64; do cat "$f".chunk* > "$f"; done
for b in excel/*.b64 reports/*.b64 evidence/*.b64 raw/*.b64; do base64 -d "$b" > "$(echo "$b" | sed 's/[.]b64$//')"; done
sha256sum excel/*.xlsx reports/*.pdf evidence/*.png raw/*.gz
# Compare against raw/MANIFEST.json -> binary_storage.files[].sha256
# NOTE: raw/sigs_pumpswap_pool.json.gz is not in the repo (see raw/MANIFEST.json not_pushed_to_github)
