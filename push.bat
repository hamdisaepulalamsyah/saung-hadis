@echo off
echo ======================================================
echo   MENGUNGGAH PEMBARUAN SAUNG HADIS KE GITHUB (ONLINE)  
echo ======================================================
echo.
echo Menambahkan file kode dan aset baru...
git add index.html index.css app.js sw.js rawi_bios.js manifest.json perpustakaan_db.json perpustakaan_db.js status.json vercel.json hadith_library_bg.webp icon_512.png .gitignore .vercelignore admin/server.py chunks/jarh_*.json chunks/silsilah_*.json

echo.
echo Membuat commit perubahan...
git commit -m "feat(audit): Al-Kasyif 9Router Deep-Audit Console, fix Nabi/Malik rawi mapping, graceful fawaid, and v77"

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
