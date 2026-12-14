@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto packages
where python3.11 >nul 2>nul
if not errorlevel 1 python3.11 -m venv .venv
if exist ".venv\Scripts\python.exe" goto packages
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -m venv .venv
if exist ".venv\Scripts\python.exe" goto packages
:python
python -m venv .venv
if not exist ".venv\Scripts\python.exe" goto problem
:packages
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import streamlit,requests; from google import genai" 2>nul
if not errorlevel 1 goto launch
echo Paketler kuruluyor...
"%PY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto problem
:launch
echo Bu pencereyi acik tut.
"%PY%" -m streamlit run app.py --server.address=127.0.0.1 --server.headless=false --browser.serverAddress=127.0.0.1 --browser.gatherUsageStats=false
if not errorlevel 1 exit /b 0
:problem
echo Python kurulumunu ve internet baglantini kontrol et.
pause
exit /b 1
