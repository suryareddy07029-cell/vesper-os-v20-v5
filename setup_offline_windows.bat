@echo off
echo === Preparing VESPER OS v4 for 100% Offline Operation ===
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
pip install pyttsx3 pyautogui pillow
if not exist .env copy .env.example .env
where ollama >nul 2>nul && (
  ollama pull qwen3.5:9b
  ollama pull llama3.2-vision
) || (
  echo Install Ollama from https://ollama.com/download then run: ollama pull qwen3.5:9b
)
echo Done! You can now disconnect from the internet and run start_windows.bat
pause
