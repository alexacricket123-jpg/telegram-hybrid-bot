@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
python smart_hybrid_bot.py
pause
