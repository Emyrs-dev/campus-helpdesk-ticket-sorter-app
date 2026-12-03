@echo off
title Campus Helpdesk Ticket Sorter
cd /d "%~dp0"

rem Find Python
set "PY=python"
python --version >nul 2>&1
if errorlevel 1 set "PY=py"
%PY% --version >nul 2>&1
if errorlevel 1 goto nopython

rem Install NumPy and Pandas the first time only
%PY% -c "import numpy, pandas" >nul 2>&1
if errorlevel 1 goto install
goto start

:install
echo Installing NumPy and Pandas. This happens only once and needs internet...
%PY% -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto installfailed

:start
echo Starting the Campus Helpdesk Ticket Sorter...
%PY% desktop_app.py
if errorlevel 1 pause
exit /b 0

:nopython
echo Python 3 is not installed on this computer.
echo Install it from https://www.python.org/downloads/
echo During installation, tick "Add python.exe to PATH", then run this file again.
pause
exit /b 1

:installfailed
echo Could not install NumPy and Pandas. Check the internet connection and try again.
pause
exit /b 1
