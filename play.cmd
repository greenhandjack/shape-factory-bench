@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.10 or newer and enable "Add python.exe to PATH".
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
echo Calibration: [1] SF-001 Belt   [3] SF-003 Rotate   [6] SF-006 Stack
echo Optional diagnostics: [2] SF-002 Cut   [4] SF-004 Paint   [5] SF-005 Fuse
echo [7] SF-007 Split Crown   [8] SF-008 Shapez 23   [9] SF-009 Shapez 24
echo [R] SF-010 Shift Change (repair)
echo [I] SF-011 Iris Junction   [O] SF-012 Onyx Junction
echo [Q] SF-013 Quality Retrofit
echo Candidates SF-014 to SF-023: A B C D E F G H J K respectively
choice /c 123456789RIOQABCDEFGHJK /n /m "Choose a level [1-9/R/I/O/Q/A-H/J/K]: "
set "level=%errorlevel%"
set "number=00%level%"
"%game_python%" play.py --level SF-%number:~-3%
if errorlevel 1 goto failed
exit /b 0

:failed
echo Could not start the game. See the error above.
pause
exit /b 1
