#!/bin/bash
# Restores binary deliverables from base64/chunked repo storage (run inside research/phase-01/01-SixM)
# Review 03 reconciled checksums (0 lamports discrepancy)
set -e
base64 -d "excel/01_SixM_Forensic_Research.xlsx.b64" > "excel/01_SixM_Forensic_Research.xlsx"
base64 -d "reports/01_SixM_Research_Report_FA.pdf.b64" > "reports/01_SixM_Research_Report_FA.pdf"
for b in evidence/*.png.b64; do [ -f "$b" ] && base64 -d "$b" > "$(echo "$b" | sed "s/[.]b64$//")" || true; done
sha256sum -c <<'EOF'
a5471c56cc966e0f0d29b98dd8d595efa8c9b481c2587b340f6fb26a55976afd  excel/01_SixM_Forensic_Research.xlsx
e782b263d0834303ce677365e8dae2c85ee8edf31abab86a755a51ea03a3bf10  reports/01_SixM_Research_Report_FA.pdf
EOF
