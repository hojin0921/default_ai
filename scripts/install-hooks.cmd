@echo off
setlocal
cd /d "%~dp0.."
rem Prefer the py launcher (py -3); fall back to python.
set "PY=python"
py -3 -c "" >nul 2>nul && set "PY=py -3"
%PY% -I "%~dp0install_hooks.py" %*
exit /b %ERRORLEVEL%
