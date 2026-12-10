@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.10 or newer and enable "Add python.exe to PATH".
  pause
  exit /b 1
)
python -c "import sys; sys.exit(not (sys.version_info >= (3,10)))" >nul 2>&1
if errorlevel 1 (
  echo Python 3.10 or newer is required. Update the Python on PATH.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto failed
)
set "game_python=.venv\Scripts\python.exe"
"%game_python%" -c "import PIL,sys; sys.exit(PIL.__version__!='12.2.0')" >nul 2>&1
if errorlevel 1 (
  "%game_python%" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
"%game_python%" launcher.py
if errorlevel 1 goto failed
exit /b 0

:failed
echo Could not start the game. See the error above.
pause
exit /b 1
