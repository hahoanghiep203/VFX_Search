@echo off
setlocal enabledelayedexpansion

echo ===================================================
echo   VFX Search Thesis Markdown to DOCX Converter
echo ===================================================
echo.

:: Add typical installation paths to PATH locally
set "PATH=%PATH%;%USERPROFILE%\AppData\Local\Pandoc;%USERPROFILE%\AppData\Local\Programs\Lumi.Pandoc;C:\Program Files\Pandoc"

:: Check if Pandoc is installed
where pandoc >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Pandoc is not found on your system.
    echo.
    echo To convert Markdown files with editable equations directly into Word:
    echo Please install Pandoc by running the following command in a terminal:
    echo     winget install JohnMacFarlane.Pandoc
    echo.
    echo After installing, restart your terminal/IDE and run this script again.
    echo.
    pause
    exit /b 1
)

echo [INFO] Pandoc found. Starting conversion...
echo.

:: Convert Front Matter
if exist front_matter.md (
    echo Converting front_matter.md to front_matter.docx ...
    pandoc front_matter.md -o front_matter.docx
    if errorlevel 0 (echo   -> Success: front_matter.docx) else (echo   -> Failed!)
)

:: Convert Chapter 1
if exist chapter_01_introduction.md (
    echo Converting chapter_01_introduction.md to chapter_01_introduction.docx ...
    pandoc chapter_01_introduction.md -o chapter_01_introduction.docx
    if errorlevel 0 (echo   -> Success: chapter_01_introduction.docx) else (echo   -> Failed!)
)

:: Convert Chapter 2
if exist chapter_02_theoretical_background.md (
    echo Converting chapter_02_theoretical_background.md to chapter_02_theoretical_background.docx ...
    pandoc chapter_02_theoretical_background.md -o chapter_02_theoretical_background.docx
    if errorlevel 0 (echo   -> Success: chapter_02_theoretical_background.docx) else (echo   -> Failed!)
)

:: Convert References
if exist references.md (
    echo Converting references.md to references.docx ...
    pandoc references.md -o references.docx
    if errorlevel 0 (echo   -> Success: references.docx) else (echo   -> Failed!)
)

echo.
echo ===================================================
echo   Conversion completed!
echo   Editable Word documents (.docx) have been created
echo   with standard MS Word native equation objects (OMML).
echo ===================================================
echo.
pause
