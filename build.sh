#!/bin/bash

echo "========================================"
echo " Watermark Remover - macOS Build"
echo "========================================"
echo ""

echo "[1/3] Installing dependencies..."
pip3 install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "Failed to install dependencies."
    exit 1
fi

echo ""
echo "[2/3] Building application..."
pyinstaller --clean --noconfirm build.spec
if [ $? -ne 0 ]; then
    echo "Build failed."
    exit 1
fi

echo ""
echo "[3/3] Build complete!"
echo ""
echo "Application is located in: dist/WatermarkRemover.app"
echo ""
