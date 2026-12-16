@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Sunucu baslatiliyor... Tarayici birazdan acilacak.
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:5000"
.\venv\Scripts\python.exe run.py
pause
