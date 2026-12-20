#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "Reassembling SixM_Complete_Transactions.xlsx from 12 base64 chunks..."
cat SixM_Complete_Transactions.xlsx.b64.part_* | base64 -d > SixM_Complete_Transactions.xlsx

echo "Verifying SHA-256 checksums of all 3 Review 04 deliverables..."
sha256sum -c <<'EOF'
9187db5057232c1a04e5dca63bfd1be2a36a402b91adc97d859cbc6933cc5500  SixM_Complete_Transactions.xlsx
34141e560fea16ca9abefb8f7640117d560f7ae2c74630a6eea21f323a41712e  SixM_Wallet_Analysis.csv
05b09b9039334584d8d77ab1218ce90c598a3154db94f1bd4e1a2c93c856d796  SixM_Review_04_Findings.md
EOF
echo "ALL 3 REVIEW 04 DELIVERABLES VERIFIED BYTE-EXACT!"
