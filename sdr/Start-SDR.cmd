@echo off
cd /d "%~dp0"
if not exist "local\app-path.txt" (
  pwsh -NoProfile -File "%~dp0Setup-SDR.ps1"
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
set /p "SDR_EXE="<"local\app-path.txt"
if not exist "%SDR_EXE%" (
  echo Run Setup-SDR.ps1 again after moving this directory.
  pause
  exit /b 1
)
for %%I in ("%SDR_EXE%") do start "" /D "%%~dpI" "%%~fI"
