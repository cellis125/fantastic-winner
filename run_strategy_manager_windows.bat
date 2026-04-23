@echo off
setlocal
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe Strategy_app_EURUSD_windows.py
) else (
  py Strategy_app_EURUSD_windows.py
)
