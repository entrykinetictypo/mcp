@echo off
setlocal
cd /d "%~dp0"
echo Python 3.12 x64 will be selected or installed automatically.
echo 1. Build and analyze locally (Python only)
echo 2. Full install with Codex MCP, benchmark and vocal tools
choice /C 12 /M "Select"
if errorlevel 3 exit /b 1
set "MODE=basic"
if errorlevel 2 set "MODE=full"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows.ps1" -Mode %MODE%
set "RESULT=%ERRORLEVEL%"
if errorlevel 1 echo Setup failed. See the message above.
pause
exit /b %RESULT%
