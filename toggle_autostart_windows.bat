@echo off
title VESPER OS v11 - Windows Auto-Start Toggle
set "KEY=HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
set "NAME=VesperOS"
set "CMD=\"%~dp0start_windows.bat\""

reg query "%KEY%" /v "%NAME%" >nul 2>&1
if %errorlevel%==0 (
  reg delete "%KEY%" /v "%NAME%" /f >nul
  echo [VESPER] Windows Boot Auto-Start DISABLED.
) else (
  reg add "%KEY%" /v "%NAME%" /t REG_SZ /d "%CMD%" /f >nul
  echo [VESPER] Windows Boot Auto-Start ENABLED.
)
pause
