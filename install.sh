#!/bin/bash
set -e

echo "=========================================="
echo "🚀 Ablite-Web Automatic Installation Wizard"
echo "=========================================="

echo "[1/4] Creating Python Virtual Environment..."
if [ ! -d "env" ]; then
    python3 -m venv env
    echo "✅ Virtual environment (env) created."
else
    echo "✅ Virtual environment already exists."
fi

echo "[2/4] Activating virtual environment and upgrading pip..."
source env/bin/activate
pip install --upgrade pip

echo "[3/4] Installing required libraries (This may take a few minutes)..."
pip install -e .
echo "✅ Libraries installed successfully."

echo "[4/4] Installation Complete!"
echo ""
echo "🔥 To start Ablite, just run this command:"
echo "   ./env/bin/ablite"
echo ""
echo "Or activate the virtual environment and run:"
echo "   source env/bin/activate"
echo "   ablite"
echo ""
echo "=========================================="
