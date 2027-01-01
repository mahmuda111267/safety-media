@echo off
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% --version >nul 2>nul || (echo Python 3 not found. Install from https://www.python.org/downloads/ and tick "Add Python to PATH". & pause & exit /b 1)
%PY% -m pip install --quiet pillow
%PY% app.py
