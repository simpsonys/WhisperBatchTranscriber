@echo off
REM Whisper Batch Transcriber - Python 직접 실행 스크립트

cd /d "%~dp0"

if not exist .venv (
  echo Creating virtual environment...
  py -3.11 -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt

echo Running Whisper Batch Transcriber...
python main.py

pause
