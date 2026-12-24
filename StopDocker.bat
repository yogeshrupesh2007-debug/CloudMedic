@echo off
setlocal
cd /d "%~dp0"
set "CM_LAB_KEY=cleanup"
echo This stops the CloudMedic V12 Compose project only.
docker compose -p cloudmedic-v12 -f compose.yaml down
pause
