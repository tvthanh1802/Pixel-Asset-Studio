@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run START.cmd once to install dependencies.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m unittest discover -s tests -v
if errorlevel 1 goto fail
.venv\Scripts\python.exe release_v10.py
if errorlevel 1 goto fail
.venv\Scripts\python.exe smoke_v200.py
if errorlevel 1 goto fail
echo Local checks passed. Complete Windows and Godot checks in USER_GUIDE.md.
pause
exit /b 0
:fail
echo Checks failed.
pause
exit /b 1
