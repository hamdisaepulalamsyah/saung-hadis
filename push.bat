@echo off
chcp 65001 > nul
set "PATH=C:\Program Files\Git\cmd;C:\Program Files\Git\ucrt64\bin;%PATH%"
title Update Saung Hadis ke Vercel (GitHub)
cls
echo ====================================================================
echo      UPDATE WEBSITE SAUNG HADIS KE HOSTING VERCEL / GITHUB
echo ====================================================================
echo.
cd /d "C:\Users\Kamila\Workspace_Hamdi\projects\saung-hadis"

echo [1/2] Memeriksa commit pembaruan yang siap diunggah:
git log -1 --oneline
echo.

echo [2/2] Mengirim commit ke GitHub (branch: main)...
echo       Jika muncul jendela browser, silakan klik tombol 'Authorize'.
echo.
git push origin main

if %errorlevel% equ 0 (
    echo.
    echo ====================================================================
    echo  BERHASIL! 
    echo  Commit terbaru sudah terkirim ke GitHub.
    echo  Vercel otomatis memperbarui saunghadis.com dalam 1-2 menit!
    echo ====================================================================
) else (
    echo.
    echo ====================================================================
    echo  Pengiriman belum selesai. 
    echo  Pastikan Bos sudah mengizinkan / authorize di browser.
    echo ====================================================================
)
echo.
pause
