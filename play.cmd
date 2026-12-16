@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto ready
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  python -m venv .venv
  if errorlevel 1 goto failed
  goto ready
)
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
  goto ready
)
uv venv --seed --python ">=3.10" --no-python-downloads .venv
if errorlevel 1 goto failed
:ready
set "game_python=.venv\Scripts\python.exe"
"%game_python%" -c "import sys; sys.exit(sys.version_info < (3,10))"
if errorlevel 1 goto failed
"%game_python%" -c "import PIL,sys; sys.exit(PIL.__version__!='12.2.0')" >nul 2>&1
if errorlevel 1 (
  "%game_python%" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
"%game_python%" -X utf8 play.py --menu
if errorlevel 1 goto failed
exit /b 0

:failed
echo Check Python 3.10+ and Pillow. See the error above.
pause
exit /b 1
