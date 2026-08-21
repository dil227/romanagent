#!/bin/zsh
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "Setting up Sam backend..."

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi

source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo
    echo "Created backend/.env"
    echo "Add your OpenAI API key to this file:"
    echo "$SCRIPT_DIR/.env"
    open -e .env
else
    echo
    echo ".env already exists."
fi

echo
echo "Setup complete."
echo "Next time, double-click start_backend.command."
read "?Press Return to close..."
