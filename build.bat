@echo off
title CS2 ESP - Build
echo ========================================
echo        CS2 ESP - EXE Builder
echo ========================================
echo.

echo [1/3] Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: Failed to install dependencies!
    pause
    exit /b 1
)
echo.

echo [2/3] Installing PyInstaller...
pip install pyinstaller
echo.

echo [3/3] Building CS2ESP.exe...
pyinstaller --onefile --noconsole --name CS2ESP --collect-all glfw CS2ESP.py
if %errorlevel% neq 0 (
    echo ERROR: Build failed!
    pause
    exit /b 1
)

echo.
echo ========================================
echo   BUILD COMPLETE!
echo   CS2ESP.exe is in the dist\ folder
echo ========================================
echo.
pause
