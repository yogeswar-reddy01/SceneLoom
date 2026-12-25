@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" main.py --studio
) else (
  python main.py --studio
)
if errorlevel 1 pause
