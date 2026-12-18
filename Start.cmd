@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if exist ".venv\handstudio-ready" if exist "%PY%" goto run
echo Preparing Hand Studio for Python 3.11 ...
python -c "import sys; assert sys.version_info[:2] == (3,11)" 2>nul
if errorlevel 1 (
    py -3.11 -m venv .venv || goto fail
) else (
    python -m venv .venv || goto fail
)
"%PY%" -m pip install --only-binary=:all: -r requirements.txt || goto fail
echo ready>.venv\handstudio-ready
:run
"%PY%" -B app.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Could not start Hand Studio. Check Python 3.11 and the messages above.
pause
exit /b 1
