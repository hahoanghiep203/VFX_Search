@echo off
setlocal

cd /d "%~dp0"

set "HOST=127.0.0.1"
set "PORT=8008"
set "DATABASE_PATH=database.converted.json"
set "LLM_PROVIDER=google_ai_studio"

if not "%~1"=="" set "HOST=%~1"
if not "%~2"=="" set "PORT=%~2"

where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo Python was not found. Install Python or add it to PATH.
        exit /b 1
    ) else (
        set "PYTHON_CMD=py -3"
    )
) else (
    set "PYTHON_CMD=python"
)

echo Creating Search BE database with online model...
echo Output database: %DATABASE_PATH%
%PYTHON_CMD% "main.py" convert --provider %LLM_PROVIDER% --output "%DATABASE_PATH%"
if errorlevel 1 (
    echo Database creation failed. Server was not started.
    exit /b 1
)

echo Starting Search BE server on http://%HOST%:%PORT%
%PYTHON_CMD% "main.py" serve --host %HOST% --port %PORT% --database-path "%DATABASE_PATH%" --llm-provider %LLM_PROVIDER%

endlocal
