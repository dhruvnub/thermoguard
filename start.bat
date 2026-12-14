@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" setup_local.py
) else (
  py -3.10 -V >nul 2>&1
  if not errorlevel 1 (
    py -3.10 setup_local.py
  ) else (
    py -3.11 -V >nul 2>&1
    if not errorlevel 1 (py -3.11 setup_local.py) else (python setup_local.py)
  )
)
if errorlevel 1 goto fail
".venv\Scripts\python.exe" run.py %*
if errorlevel 1 goto fail
exit /b 0
:fail
echo Could not launch. See README.md and check the error above.
pause
exit /b 1
