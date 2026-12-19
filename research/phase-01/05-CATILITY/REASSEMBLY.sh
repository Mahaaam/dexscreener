#!/bin/bash
# Restores binary deliverables from base64/chunked repo storage (run inside research/phase-01/05-CATILITY)
# Review 03 reconciled checksums (0 lamports discrepancy)
set -e
base64 -d "excel/05_CATILITY_Forensic_Research.xlsx.b64" > "excel/05_CATILITY_Forensic_Research.xlsx"
base64 -d "reports/05_CATILITY_Research_Report_FA.pdf.b64" > "reports/05_CATILITY_Research_Report_FA.pdf"
for b in evidence/*.png.b64; do [ -f "$b" ] && base64 -d "$b" > "$(echo "$b" | sed "s/[.]b64$//")" || true; done
sha256sum -c <<'EOF'
e59fdebd34e729b4501dd858644b89b32514f7d080abf23ef58683f09d6da2b7  excel/05_CATILITY_Forensic_Research.xlsx
2d5ea1c465abf65ace6a2cc2d1e73cd64397d8f8a1e6460b18cad34f6d10c7dd  reports/05_CATILITY_Research_Report_FA.pdf
EOF
