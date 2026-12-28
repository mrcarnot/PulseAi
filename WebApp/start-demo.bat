@echo off
rem Double-click to run the PulseAI website with sample data. The first run installs the libraries.
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe python -m venv .venv || goto :failed
.venv\Scripts\python -c "import django, whitenoise, dotenv, google.cloud.bigquery" 2>nul || .venv\Scripts\python -m pip install --prefer-binary -r WebApp\PulseAI\requirements.txt || goto :failed
cd WebApp\PulseAI
..\..\.venv\Scripts\python run_demo.py
:failed
pause
