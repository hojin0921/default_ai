@echo off
cd /d "%~dp0.."
python -I "%~dp0new_project.py" %*
exit /b %ERRORLEVEL%
