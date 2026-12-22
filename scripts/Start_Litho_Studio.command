#!/bin/bash

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)" || {
    echo "Could not locate the Litho Studio project folder."
    read -r -p "Press Return to close this window..."
    exit 1
}

cd "$PROJECT_DIR" || {
    echo "Could not enter the Litho Studio project folder."
    read -r -p "Press Return to close this window..."
    exit 1
}

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 was not found. Install Python 3.12 or newer, then try again."
    read -r -p "Press Return to close this window..."
    exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
    echo "Litho Studio requires Python 3.12 or newer."
    read -r -p "Press Return to close this window..."
    exit 1
fi

if [ ! -e ".venv" ]; then
    echo "Creating the local Python environment..."
    if ! python3 -m venv .venv; then
        echo "Could not create .venv. Check that Python's venv support is installed."
        read -r -p "Press Return to close this window..."
        exit 1
    fi
elif [ ! -x ".venv/bin/python" ]; then
    echo "An existing .venv folder is not a usable macOS Python environment."
    echo "It was left unchanged. Rename or inspect it manually, then try again."
    read -r -p "Press Return to close this window..."
    exit 1
fi

if ! source ".venv/bin/activate"; then
    echo "Could not activate the .venv environment."
    read -r -p "Press Return to close this window..."
    exit 1
fi

if ! python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
    echo "The existing .venv uses an unsupported Python version. It was left unchanged."
    echo "Create a new environment with Python 3.12 or newer, then try again."
    read -r -p "Press Return to close this window..."
    exit 1
fi

echo "Checking and installing required packages..."
if ! python -m pip install -r requirements.txt; then
    echo "Dependency installation failed. Check your internet connection and try again."
    read -r -p "Press Return to close this window..."
    exit 1
fi

echo "Starting Litho Studio at http://127.0.0.1:8501"
python -m streamlit run app.py --server.address 127.0.0.1 --server.headless false
EXIT_CODE=$?
echo "Litho Studio has stopped (exit code: $EXIT_CODE)."
exit "$EXIT_CODE"
