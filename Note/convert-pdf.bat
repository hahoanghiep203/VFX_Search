@echo off
setlocal

:: Convert all HTML notes to PDF using Prince
:: Usage: convert-pdf.bat            (all files)
::        convert-pdf.bat file.html  (single file)

where prince >nul 2>&1
if errorlevel 1 (
    echo Prince not found. Install from https://www.princexml.com/download/
    echo Or use the PDF button in the browser to print to PDF.
    pause
    exit /b 1
)

set "OUT=pdf"
if not exist "%OUT%" mkdir "%OUT%"

if not "%~1"=="" (
    echo Converting %~1 ...
    prince "%~1" -o "%OUT%\%~n1.pdf"
    echo   -^> %OUT%\%~n1.pdf
    goto :done
)

echo Converting root pages...
for %%f in (*.html) do (
    if /I not "%%f"=="index.html" (
        echo   %%f
        prince "%%f" -o "%OUT%\%%~nf.pdf"
    )
)

echo Converting Research Paper...
if not exist "%OUT%\Research Paper" mkdir "%OUT%\Research Paper"
for %%f in ("Research Paper\*.html") do (
    echo   %%f
    prince "%%f" -o "%OUT%\Research Paper\%%~nf.pdf"
)

:done
echo.
echo Done. PDFs in: %OUT%\
pause
