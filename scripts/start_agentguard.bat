@echo off
setlocal
where node.exe >nul 2>&1
if errorlevel 1 (
    echo Node.js is required to check AgentGuard services. See README.md. 1>&2
    exit /b 1
)
call :launch backend start_backend.bat
if errorlevel 1 exit /b 1
call :launch frontend start_frontend.bat
if errorlevel 1 exit /b 1
node "%~dp0check_local_service.mjs" backend wait
if errorlevel 1 exit /b 1
node "%~dp0check_local_service.mjs" frontend wait
if errorlevel 1 exit /b 1
echo Open the frontend URL above. Check SQLite status in the workbench.
exit /b 0

:launch
node "%~dp0check_local_service.mjs" %~1 probe
if "%ERRORLEVEL%"=="0" exit /b 0
if not "%ERRORLEVEL%"=="10" exit /b 1
"%ComSpec%" /d /c exit 0
start "AgentGuard %~1" "%ComSpec%" /d /k call "%~dp0%~2"
if errorlevel 1 (
    echo Could not start the AgentGuard %~1 window. 1>&2
    exit /b 1
)
exit /b 0
