#!/bin/bash
# Restores binary deliverables from base64/chunked repo storage (run inside research/phase-01/04-RUCKUS)
# Review 03 reconciled checksums (0 lamports discrepancy)
set -e
cat "excel/04_RUCKUS_Forensic_Research.xlsx.b64".chunk* > "excel/04_RUCKUS_Forensic_Research.xlsx.b64"
base64 -d "excel/04_RUCKUS_Forensic_Research.xlsx.b64" > "excel/04_RUCKUS_Forensic_Research.xlsx"
base64 -d "reports/04_RUCKUS_Research_Report_FA.pdf.b64" > "reports/04_RUCKUS_Research_Report_FA.pdf"
for b in evidence/*.png.b64; do [ -f "$b" ] && base64 -d "$b" > "$(echo "$b" | sed "s/[.]b64$//")" || true; done
sha256sum -c <<'EOF'
6a6be8861b1c0abb8cccc7d0d12c98ea6cf8239046e74b8c7ea5619bc10c8cf2  excel/04_RUCKUS_Forensic_Research.xlsx
f3616a046ed4e3ae0a36591f8aff2a60d4cf202dd5ce0e880bb415bf555f4e38  reports/04_RUCKUS_Research_Report_FA.pdf
EOF
