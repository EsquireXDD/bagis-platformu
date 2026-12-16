@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   Umut Bagis Platformu - Canli HTTPS Tunel ile Yayinlama
echo ============================================================
echo.
echo [1/2] Yerel Flask sunucusu baslatiliyor...
start "Umut Flask Sunucusu" cmd /k "cd /d "%~dp0" && .\venv\Scripts\python.exe run.py"
timeout /t 2 /nobreak >nul
echo [2/2] Canli HTTPS tunel aciliyor... Asagida cikacak
echo       https://....serveousercontent.com linkini paylasabilirsin!
echo.
ssh -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 -R 80:127.0.0.1:5000 serveo.net
pause
