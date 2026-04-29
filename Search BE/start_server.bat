@echo off
setlocal

cd /d "%~dp0"

set "HOST=127.0.0.1"
set "PORT=8008"

if not "%~1"=="" set "HOST=%~1"
if not "%~2"=="" set "PORT=%~2"

echo Starting Search BE server on http://%HOST%:%PORT%

where python >nul 2>nul
if %errorlevel%==0 (
    python "main.py" serve --host %HOST% --port %PORT%
) else (
    py -3 "main.py" serve --host %HOST% --port %PORT%
)

endlocal
