@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto ready
python -c "import sys; sys.exit(sys.version_info < (3, 14))" 2>nul && goto make
echo Pawdeck needs Python 3.14 or newer. Get it from python.org/downloads, then start this again.
pause
exit /b 1
:make
python -m venv .venv
:ready
.venv\Scripts\python.exe -c "import aiohttp, comtypes, psutil, segno, pycaw, winrt.windows.media.control, pyhap, PIL, winrt.windows.ui.notifications.management" 2>nul || .venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe desktop.py
.venv\Scripts\python.exe server.py
pause
