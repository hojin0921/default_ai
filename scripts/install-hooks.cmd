@echo off
cd /d "%~dp0.."
python -I "%~dp0install_hooks.py" %*
exit /b %ERRORLEVEL%
