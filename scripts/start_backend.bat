@echo off
setlocal
pushd "%~dp0..\backend" || (
    echo Could not enter the AgentGuard backend directory. 1>&2
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
    echo Backend virtual environment is missing. See README.md for setup. 1>&2
    popd
    exit /b 1
)
".venv\Scripts\python.exe" -m app
set "AGENTGUARD_EXIT=%ERRORLEVEL%"
if not "%AGENTGUARD_EXIT%"=="0" echo AgentGuard exited with code %AGENTGUARD_EXIT%. 1>&2
popd
exit /b %AGENTGUARD_EXIT%
