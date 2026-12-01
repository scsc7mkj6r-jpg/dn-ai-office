@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Бірінші іске қосу: орнатып жатыр...
  python -m venv .venv || goto :err
  .venv\Scripts\python.exe -m pip install -q -r requirements.txt || goto :err
)
if not exist .env copy .env.example .env >nul
.venv\Scripts\python.exe server.py
pause
exit /b
:err
echo Қате: Python 3.10+ орнатылғанын тексеріңіз.
pause
