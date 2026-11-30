@echo off
setlocal
pushd "%~dp0..\frontend" || (
    echo Could not enter the AgentGuard frontend directory. 1>&2
    exit /b 1
)
where node.exe >nul 2>&1
if errorlevel 1 (
    echo Node.js was not found. See README.md for requirements. 1>&2
    popd
    exit /b 1
)
where npm.cmd >nul 2>&1
if errorlevel 1 (
    echo npm was not found. See README.md for requirements. 1>&2
    popd
    exit /b 1
)
if not exist "node_modules\.bin\vite.cmd" (
    echo Frontend dependencies are missing. Run npm ci in frontend. 1>&2
    popd
    exit /b 1
)
call npm.cmd run dev
set "AGENTGUARD_EXIT=%ERRORLEVEL%"
if not "%AGENTGUARD_EXIT%"=="0" echo Frontend exited with code %AGENTGUARD_EXIT%. 1>&2
popd
exit /b %AGENTGUARD_EXIT%
