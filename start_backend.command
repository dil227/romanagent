#!/bin/zsh
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
    echo "Backend environment not found."
    echo "Run setup_backend.command once first."
    read "?Press Return to close..."
    exit 1
fi

if [ ! -f ".env" ]; then
    echo ".env is missing."
    echo "Run setup_backend.command first."
    read "?Press Return to close..."
    exit 1
fi

source .venv/bin/activate

echo "Starting Sam backend..."
echo "Simulator URL: http://127.0.0.1:8000"
echo
echo "Keep this window open while using the Xcode app."
echo "Press Control-C to stop Sam."
echo

python -m uvicorn main:app --host 0.0.0.0 --port 8000
