@echo off
echo ======================================================
echo   MENGUNGGAH PEMBARUAN SAUNG HADIS KE GITHUB (ONLINE)  
echo ======================================================
echo.
echo Menambahkan file kode dan aset baru...
git add index.html index.css tokens.css manifest.json app.js searchWorker.js sw.js rawi_bios.js status.json hadis_search_index_slim.json hadis_search_index_slim.js hadis_search_fts.js chunks/chunk_*.json chunks/chunk_*.js pipeline/apply_batch_c10_pillars_and_mubhamat.py pipeline/sync_db_to_web.py pipeline/regenerate_search_indices.py AGENTS.md brand/ tools/generate_brand_assets.py push.bat

echo.
echo Membuat commit perubahan...
git commit -m "feat(database): pengayaan pilar utama sanad (Batch C10), perbaikan Al-A'masy, normalisasi mubhamat & sinkronisasi 30.762 hadis chunks"

echo.
echo Mengirim ke GitHub (branch: main)...
git push origin main
if %errorlevel% neq 0 (
    echo.
    echo Mencoba mengirim ke branch master...
    git push origin master
)

echo.
echo ======================================================
echo Selesai! Web Anda akan daring kembali dalam 1-2 menit.
echo ======================================================
pause
