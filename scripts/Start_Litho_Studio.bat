@echo off
setlocal

pushd "%~dp0.." >nul
if errorlevel 1 goto path_error
set "PROJECT_PUSHED=1"

set "PYTHON_COMMAND=python"
where py >nul 2>nul
if not errorlevel 1 set "PYTHON_COMMAND=py -3"

%PYTHON_COMMAND% --version >nul 2>nul
if errorlevel 1 goto python_missing
%PYTHON_COMMAND% -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul
if errorlevel 1 goto python_version

if not exist ".venv" (
    echo Creating the local Python environment...
    %PYTHON_COMMAND% -m venv .venv
    if errorlevel 1 goto venv_create_error
) else (
    if not exist ".venv\Scripts\python.exe" goto invalid_venv
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto venv_activate_error
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul
if errorlevel 1 goto venv_version

echo Checking and installing required packages...
python -m pip install -r requirements.txt
if errorlevel 1 goto dependency_error

echo Starting Litho Studio at http://127.0.0.1:8501
python -m streamlit run app.py --server.address 127.0.0.1 --server.headless false
set "APP_EXIT_CODE=%ERRORLEVEL%"
echo Litho Studio has stopped. Press any key to close this window.
pause
popd
exit /b %APP_EXIT_CODE%

:path_error
echo Could not locate the Litho Studio project folder.
goto error_exit

:python_missing
echo Python 3.12 or newer was not found. Install Python and try again.
goto error_exit

:python_version
echo Litho Studio requires Python 3.12 or newer.
goto error_exit

:venv_create_error
echo Could not create .venv. Check that Python's venv support is installed.
goto error_exit

:invalid_venv
echo An existing .venv folder is not a usable Windows Python environment.
echo It was left unchanged. Inspect or rename it manually, then try again.
goto error_exit

:venv_activate_error
echo Could not activate the .venv environment.
goto error_exit

:venv_version
echo The existing .venv uses an unsupported Python version. It was left unchanged.
echo Create a new environment with Python 3.12 or newer, then try again.
goto error_exit

:dependency_error
echo Dependency installation failed. Check your internet connection and try again.
goto error_exit

:error_exit
echo.
pause
if defined PROJECT_PUSHED popd
exit /b 1
