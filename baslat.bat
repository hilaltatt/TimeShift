@echo off
chcp 65001 >nul
title TimeShift
cd /d "%~dp0"
echo Eski TimeShift/Streamlit oturumlari kapatiliyor...
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8501,8502,8503 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }"
if not exist ".venv\Scripts\activate.bat" (
  echo .venv bulunamadi. README - Kurulum adimlarini uygulayin.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
start "" cmd /c "timeout /t 6 >nul & start http://localhost:8501"
streamlit run app.py --server.port 8501
pause
