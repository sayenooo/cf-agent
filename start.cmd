@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1 || (echo Python 3 is required on Windows. Install it from python.org. & exit /b 1)
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || exit /b 1
".venv\Scripts\python.exe" -m cf_agent.wsl_runner
set "CF_AGENT_DEFAULT_BACKEND=wsl"
".venv\Scripts\python.exe" -m cf_agent.dashboard --open-browser
