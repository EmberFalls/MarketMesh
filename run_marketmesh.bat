@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo The project virtual environment was not found at:
    echo %CD%\.venv\Scripts\python.exe
    echo In PyCharm, set the interpreter to this path or create the environment first.
    pause
    exit /b 1
)

echo Starting MarketMesh from %CD%
".venv\Scripts\python.exe" -u app.py
set "exit_code=%ERRORLEVEL%"
echo.
echo MarketMesh stopped with exit code %exit_code%.
pause
exit /b %exit_code%
