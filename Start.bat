@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto run
py -3.12 -m venv .venv
if exist .venv\Scripts\python.exe goto run
python -m venv .venv
if errorlevel 1 goto fail
:run
echo Preparing CloudMedic Studio. First setup needs internet and may take several minutes.
.venv\Scripts\python.exe -c "import psutil; from sklearn.ensemble import IsolationForest" 2>nul
if not errorlevel 1 goto launch
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
:launch
if /i "%~1"=="docker" (
    .venv\Scripts\python.exe docker_lab.py
) else (
    .venv\Scripts\python.exe cloudmedic.py
)
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup or launch failed. Check the message above.
pause
