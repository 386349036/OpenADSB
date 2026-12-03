@echo off
cd /d "%~dp0"
set "CONTROL_URL=http://127.0.0.1:8769/control"
curl.exe -fsS --max-time 2 "%CONTROL_URL%" -o NUL 2>NUL
if not errorlevel 1 (
  start "" "%CONTROL_URL%"
  exit /b
)
if not exist "runtime\python-path.txt" (
  echo Run Setup.ps1 first.
  pause
  exit /b 1
)
set /p "ADSB_PYTHON="<"runtime\python-path.txt"
start "" "%ADSB_PYTHON%" "%~dp0runtime\adsb-history.py"
for /L %%i in (1,1,15) do (
  curl.exe -fsS --max-time 1 "%CONTROL_URL%" -o NUL 2>NUL
  if not errorlevel 1 (
    start "" "%CONTROL_URL%"
    exit /b
  )
  timeout /t 1 /nobreak >NUL
)
echo Could not start the ADS-B control service.
pause
