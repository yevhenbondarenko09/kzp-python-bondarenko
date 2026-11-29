@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 exit /b 1

if not exist ".venv\Scripts\python.exe" (
    python -c "import sys; sys.exit(sys.version_info < (3, 11))"
    if errorlevel 1 goto :python_error
    python -m venv .venv
    if errorlevel 1 goto :failed
)

".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3, 11))"
if errorlevel 1 goto :python_error
".venv\Scripts\python.exe" -m pip install -e ".[dev]"
if errorlevel 1 goto :failed
call ".venv\Scripts\activate.bat"
if errorlevel 1 goto :failed

echo.
echo Environment ready. Run:
echo   kzp-lab07 data\lab07.csv out\lab07-summary.txt
echo   kzp-lab06 data\lab06.csv out\lab06-summary.txt
echo   python -m pytest
echo Type exit to close the development shell.
cmd /d /k
exit /b %errorlevel%

:python_error
echo ERROR: Python 3.11+ is required. Check Python on PATH or the existing .venv.
exit /b 1

:failed
echo ERROR: Environment setup failed. See the command output above.
exit /b 1
