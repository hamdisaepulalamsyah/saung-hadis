@echo off
echo ======================================================
echo   MENGUNGGAH PEMBARUAN SAUNG HADIS KE GITHUB (ONLINE)  
echo ======================================================
echo.
echo Menambahkan file kode dan aset baru...
git add index.html index.css app.js sw.js manifest.json hadith_library_bg.webp icon_512.png .gitignore .vercelignore

echo.
echo Membuat commit perubahan...
git commit -m "Redesign: High-Precision Studio Dark UI, Command Deck, Symmetrical Kutubut Tis'ah, Abwab Chapter Tree, and SW v70"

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
