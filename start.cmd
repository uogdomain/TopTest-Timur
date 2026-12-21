@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || goto error
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || goto error
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto error
exit /b 0
:error
echo Check Python 3.12 x64 and see README.md
pause
exit /b 1
