@echo off
chcp 65001 > nul
echo ==========================================================
echo   SINKRONISASI KODE SAUNG HADIS KE VPS (24/7 DASHBOARD)
echo ==========================================================
echo.

set KEY=C:\Users\Pyxis\.ssh\id_ed25519
set HOST=root@139.162.47.209

echo [1/3] Mengirim file server admin...
scp -i %KEY% -o BatchMode=yes admin/server.py %HOST%:/opt/saung-hadis/admin/

echo.
echo [2/3] Mengirim modul pipeline AI...
scp -i %KEY% -o BatchMode=yes pipeline/*.py %HOST%:/opt/saung-hadis/pipeline/
scp -i %KEY% -o BatchMode=yes pipeline/*.js %HOST%:/opt/saung-hadis/pipeline/
scp -i %KEY% -o BatchMode=yes pipeline/*.json %HOST%:/opt/saung-hadis/pipeline/

echo.
echo [3/3] Me-restart service di VPS (Zero Downtime)...
ssh -n -i %KEY% -o BatchMode=yes %HOST% "systemctl restart saung-dashboard"

echo.
echo ==========================================================
echo   SELESAI! Dashboard live: https://dashboard.saunghadis.web.id
echo ==========================================================
pause
