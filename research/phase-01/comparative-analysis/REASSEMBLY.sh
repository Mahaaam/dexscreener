#!/bin/bash
# Restores Phase 01 Comparative Analysis deliverables & charts from base64/chunked repo storage
# Run inside research/phase-01/comparative-analysis
set -e
base64 -d "excel/06_Solana_Comparative_Analysis.xlsx.b64" > "excel/06_Solana_Comparative_Analysis.xlsx"
cat "reports/06_Solana_Comparative_Report_FA.pdf.b64".chunk* > "reports/06_Solana_Comparative_Report_FA.pdf.b64"
base64 -d "reports/06_Solana_Comparative_Report_FA.pdf.b64" > "reports/06_Solana_Comparative_Report_FA.pdf"
base64 -d "evidence/01_protocol_boost_comparison.png.b64" > "evidence/01_protocol_boost_comparison.png"
base64 -d "evidence/02_liquidity_and_drawdown.png.b64" > "evidence/02_liquidity_and_drawdown.png"
base64 -d "evidence/03_creator_monetization.png.b64" > "evidence/03_creator_monetization.png"
base64 -d "evidence/04_elapsed_windows_migration.png.b64" > "evidence/04_elapsed_windows_migration.png"
base64 -d "evidence/05_six_category_separation.png.b64" > "evidence/05_six_category_separation.png"
base64 -d "evidence/06_graduation_vs_volume.png.b64" > "evidence/06_graduation_vs_volume.png"
sha256sum -c <<'EOF'
4c76590f0c2890be9e6e7c19113764aabbe094508e22686cb287baf55ae6fe6a  excel/06_Solana_Comparative_Analysis.xlsx
4d5ff9ae5014c68053c1188406525a797e19e985dc0d7a2fae4d19e6d5735539  reports/06_Solana_Comparative_Report_FA.pdf
99da4a122038c4357ccd8e43c343aa820dedc29060562bb7f76977182bbf8ed1  evidence/01_protocol_boost_comparison.png
7433a901f265bbd3bc722acdcace8ecdc16e8fdf71eccf3e89a08067bc8c3e7f  evidence/02_liquidity_and_drawdown.png
81ef019ab006c4b7159ada9a966d044c71888abfbaf8e3c50bafd362b02b182f  evidence/03_creator_monetization.png
9f5108b2aa502cc0637a52d155aba73fe23e52ea842ac158f520dc9b00da1820  evidence/04_elapsed_windows_migration.png
398241b55c1f57a6d3d5f2b6758a7726529f0616c28f69b0bb929f14a2274612  evidence/05_six_category_separation.png
b774b83f2cf3d4c6f2dd3778fd68663f107923fabe2fa3f5a00d76194dbbb30d  evidence/06_graduation_vs_volume.png
EOF
