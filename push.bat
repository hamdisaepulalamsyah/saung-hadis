@echo off
echo ======================================================
echo   MENGUNGGAH PEMBARUAN SAUNG HADIS KE GITHUB (ONLINE)  
echo ======================================================
echo.
echo Menambahkan file kode dan aset baru...
git add index.html index.css tokens.css manifest.json app.js parallel_index.js test_takhrij_engine.js test_perawi_engine.js searchWorker.js sw.js rawi_bios.js rawi_bios.json status.json hadis_search_index_slim.json hadis_search_index_slim.js hadis_search_fts.js chunks/chunk_*.json chunks/chunk_*.js AGENTS.md brand/ push.bat

echo.
echo Membuat commit perubahan...
git commit -m "feat(perawi): perbaikan komprehensif ensiklopedia & profil perawi, multi-index biografi, jarh wa ta'dil, guru/murid & sinkronisasi dataset 20.446 perawi"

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
