#!/bin/bash
# Restores binary deliverables from base64/chunked repo storage (run inside research/phase-01/03-SANTARALLY)
# Review 03 reconciled checksums (0 lamports discrepancy)
set -e
for f in raw/sigs_creator.json raw/tx_cache.jsonl.gz.part00.b64 raw/tx_cache.jsonl.gz.part01.b64 raw/tx_cache.jsonl.gz.part02.b64 processed/events_all.csv; do [ -f "$f.chunk00" ] && cat "$f".chunk* > "$f" || true; done
if ls raw/tx_cache.jsonl.gz.part0?.b64 >/dev/null 2>&1; then for p in raw/tx_cache.jsonl.gz.part0?.b64; do base64 -d "$p"; done > raw/tx_cache.jsonl.gz; fi
cat "excel/03_SANTARALLY_Forensic_Research.xlsx.b64".chunk* > "excel/03_SANTARALLY_Forensic_Research.xlsx.b64"
base64 -d "excel/03_SANTARALLY_Forensic_Research.xlsx.b64" > "excel/03_SANTARALLY_Forensic_Research.xlsx"
base64 -d "reports/03_SANTARALLY_Research_Report_FA.pdf.b64" > "reports/03_SANTARALLY_Research_Report_FA.pdf"
for b in evidence/*.png.b64; do [ -f "$b" ] && base64 -d "$b" > "$(echo "$b" | sed "s/[.]b64$//")" || true; done
sha256sum -c <<'EOF'
5f32de46af00e446773f27beafde5d732cc1f14405d41158a502a0822fb79118  excel/03_SANTARALLY_Forensic_Research.xlsx
e40c985b930b5e246883482f76eec7a2e7d2ef0397241e703f3f592848e66fbd  reports/03_SANTARALLY_Research_Report_FA.pdf
EOF
