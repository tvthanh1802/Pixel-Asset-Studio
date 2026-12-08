@echo off
cd /d "%~dp0"
if exist "dist\v7000\PixelAssetStudio" (
  echo Existing V7000 build found. Move or back it up before rebuilding.
  goto fail
)
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt "pyinstaller>=6,<7"
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m unittest discover -s tests -v
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m PyInstaller --distpath dist\v7000 --add-data "src/resources;src/resources" --onedir --windowed --name PixelAssetStudio app.py
if errorlevel 1 goto fail
echo Build ready: dist\v7000\PixelAssetStudio\PixelAssetStudio.exe
echo Data stays next to the executable. Copy existing workspace separately if needed.
pause
exit /b 0
:fail
echo Build failed. Check output above.
pause
exit /b 1
