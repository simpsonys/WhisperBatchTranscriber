@echo off
setlocal

if not exist .venv (
  py -3.11 -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt

REM Build with dark theme
pyinstaller --noconfirm --clean ^
  --windowed ^
  --name WhisperBatchTranscriber ^
  --collect-all faster_whisper ^
  --collect-all ctranslate2 ^
  --collect-all av ^
  --collect-all onnxruntime ^
  --hidden-import=faster_whisper ^
  --hidden-import=av ^
  --hidden-import=tkinter ^
  --hidden-import=ctranslate2 ^
  --hidden-import=onnxruntime ^
  app.py

echo.
echo Build complete. EXE is under dist\WhisperBatchTranscriber\
pause
