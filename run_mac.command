#!/bin/bash
set -e
cd "$(dirname "$0")"
PYTHON=""
for candidate in python3.12 python3.11; do
  if command -v "$candidate" >/dev/null 2>&1; then PYTHON="$candidate"; break; fi
done
if [ -z "$PYTHON" ]; then
  echo "AQUILUME requires Python 3.11 or newer (Python 3.12 recommended)."
  echo "Your system may currently be using Python 3.9. Install Python 3.12 with:"
  echo "  brew install python@3.12"
  echo "Then run this launcher again."
  read -r -p "Press Enter to close..."
  exit 1
fi
if [ ! -d ".venv" ]; then
  "$PYTHON" -m venv .venv
fi
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
