@echo off
echo ========================================
echo  Watermark Remover - Windows Build
echo ========================================
echo.

echo [1/3] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo [2/3] Building executable...
pyinstaller --clean --noconfirm build.spec
if errorlevel 1 (
    echo Build failed.
    pause
    exit /b 1
)

echo.
echo [3/3] Build complete!
echo.
echo Executable is located in: dist\WatermarkRemover.exe
echo.
pause
