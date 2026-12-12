# tools/run_all_gates.ps1
# Gerbang Audit Tunggal Saung Hadis — WAJIB LULUS 100% sebelum commit/push.

$gates = @(
    "python tools/audit_crosscheck.py",
    "python tools/audit_zero_defect.py",
    "node tools/periksa-integritas-hadis.js --chunks-only",
    "node tools/periksa-artefak-data.js",
    "node test_perawi_engine.js",
    "node test_takhrij_engine.js",
    "node tools/audit_web_lite.js",
    "node tools/uji-akurasi-pencarian.js",
    "node tools/uji-skor-relevansi.js",
    "node tools/uji-saran-ejaan.js",
    "node tools/uji-worker-pencarian.js"
)

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  SAUNG HADIS — GERBANG AUDIT WAJIB (11 PEMERIKSAAN)" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

foreach ($cmd in $gates) {
    Write-Host "`n>>> MENJALANKAN: $cmd" -ForegroundColor Yellow
    Invoke-Expression $cmd
    if ($LASTEXITCODE -ne 0) {
        Write-Host "`n[GAGAL] Gerbang berhenti di: $cmd (EXIT $LASTEXITCODE)" -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

Write-Host "`n==========================================================" -ForegroundColor Green
Write-Host "  SEMUA 11 GERBANG AUDIT LULUS 100%!" -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Green
exit 0
