@echo off
setlocal
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe main_automate_windows.py
) else (
  py main_automate_windows.py
)
