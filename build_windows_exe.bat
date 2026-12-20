@echo off
echo === Building standalone VesperOS.exe for Windows 10/11 ===
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt pyinstaller pystray pillow zeroconf
pyinstaller --noconfirm --onefile --windowed --name VesperOS --add-data "web;web" --add-data "vault;vault" vesper_tray.py
echo Done! Your standalone executable is at dist\VesperOS.exe
pause
