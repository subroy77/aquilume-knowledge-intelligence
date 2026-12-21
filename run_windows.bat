@echo off
cd /d %~dp0
py -3.11 -m venv .venv 2>nul
if not exist .venv\Scripts\activate.bat (
  echo Python 3.11 is required. Install it from https://www.python.org/downloads/windows/
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.port 8501
