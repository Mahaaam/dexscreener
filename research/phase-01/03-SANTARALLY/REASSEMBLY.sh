#!/bin/bash
# Restores original files from chunked/base64 repo storage (run inside research/phase-01/03-SANTARALLY)
set -e
for f in raw/sigs_creator.json raw/tx_cache.jsonl.gz.part00.b64 raw/tx_cache.jsonl.gz.part01.b64 raw/tx_cache.jsonl.gz.part02.b64 processed/events_all.csv; do cat "$f".chunk* > "$f"; done
for p in raw/tx_cache.jsonl.gz.part0?.b64; do base64 -d "$p"; done > raw/tx_cache.jsonl.gz
for b in excel/*.b64 reports/*.b64 evidence/*.b64; do base64 -d "$b" > "$(echo "$b" | sed 's/[.]b64$//')"; done
sha256sum excel/*.xlsx reports/*.pdf evidence/*.png raw/tx_cache.jsonl.gz
