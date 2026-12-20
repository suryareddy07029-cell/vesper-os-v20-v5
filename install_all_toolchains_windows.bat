@echo off
title VESPER OS v14 - One-Click Windows Toolchain & AI Model Bootstrapper
echo =====================================================================
echo  VESPER OS v14 - Installing Compilers, Playwright, Arduino & Ollama
echo =====================================================================
echo.
echo [1/3] Installing multi-language compilers via Windows winget...
winget install -e --id Git.Git --silent --accept-package-agreements --accept-source-agreements
winget install -e --id OpenJS.NodeJS.LTS --silent --accept-package-agreements --accept-source-agreements
winget install -e --id Rustlang.Rustup --silent --accept-package-agreements --accept-source-agreements
winget install -e --id GoLang.Go --silent --accept-package-agreements --accept-source-agreements
winget install -e --id Kitware.CMake --silent --accept-package-agreements --accept-source-agreements
winget install -e --id LLVM.LLVM --silent --accept-package-agreements --accept-source-agreements
winget install -e --id ArduinoSA.CLI --silent --accept-package-agreements --accept-source-agreements
winget install -e --id BlenderFoundation.Blender --silent --accept-package-agreements --accept-source-agreements
winget install -e --id Gyan.FFmpeg --silent --accept-package-agreements --accept-source-agreements

echo.
echo [2/3] Installing optional Python bridges (Playwright, psutil, pyserial, capstone)...
pip install playwright psutil pyserial capstone pypdf
playwright install chromium

echo.
echo [3/3] Pulling offline Ollama AI models (Chat, Heavy Coding, Live Vision)...
ollama pull llama3.2:3b
ollama pull qwen2.5-coder:7b
ollama pull qwen2.5-vl

echo.
echo [VESPER] All Windows toolchains and offline AI models are ready!
pause
