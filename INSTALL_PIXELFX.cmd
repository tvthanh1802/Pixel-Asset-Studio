@echo off
setlocal
cd /d "%~dp0"
where git >nul 2>nul || (echo Install Git for Windows first. & pause & exit /b 1)
where node >nul 2>nul || (echo Install Node.js 18+ first. & pause & exit /b 1)
if exist "pixelfx" (
  echo pixelfx folder already exists. No files changed.
  echo Select this folder in VFX Studio if it contains a complete trusted checkout.
  pause
  exit /b 0
)
git clone https://github.com/patch-gg/pixelfx.git pixelfx
if errorlevel 1 goto fail
git -C pixelfx checkout --detach 5294518ce7c72e48b6100a744596e0acf57f2826
if errorlevel 1 goto fail
echo Installed upstream Pixelfx MIT source. Select the pixelfx folder in VFX Studio.
pause
exit /b 0
:fail
echo Installation failed. Inspect the pixelfx folder before retrying.
pause
exit /b 1
