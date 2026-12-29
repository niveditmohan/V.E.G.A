@echo off
cd /d "%~dp0"
echo Installing the CAD engine (build123d) for Vega into its own isolated environment (.venv_cad)...
set PY=
where py >nul 2>nul && set PY=py -3
if "%PY%"=="" (where python >nul 2>nul && set PY=python)
if "%PY%"=="" goto nopy
%PY% -c "import sys; sys.exit(0 if (3,11)<=sys.version_info[:2]<=(3,14) else 1)"
if errorlevel 1 goto badpy
if not exist ".venv_cad\Scripts\python.exe" %PY% -m venv .venv_cad
if errorlevel 1 goto fail
".venv_cad\Scripts\python.exe" -m pip install --upgrade pip
".venv_cad\Scripts\python.exe" -m pip install -r requirements-cad.txt
if errorlevel 1 goto fail
".venv_cad\Scripts\python.exe" -c "import build123d; print('build123d', build123d.__version__, 'is installed.')"
echo.
echo Running the CAD smoke test (builds a 40x30x20 mm box with the real engine)...
".venv_cad\Scripts\python.exe" tests\smoke_build123d.py
if errorlevel 1 goto fail
echo.
echo Done. Restart Vega with start_vega.bat. You can close this window.
pause
exit /b
:nopy
echo Python was not found.
echo Install Python 3.12 from https://www.python.org/downloads/ and tick "Add python.exe to PATH", then run this file again.
pause
exit /b 1
:badpy
echo build123d 0.14 needs Python 3.11 to 3.14. Install Python 3.12 from https://www.python.org/downloads/ and run this file again.
pause
exit /b 1
:fail
echo Setup did not finish. Scroll up for the error message.
pause
exit /b 1
