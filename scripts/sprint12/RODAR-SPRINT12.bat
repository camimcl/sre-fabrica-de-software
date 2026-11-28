@echo off
cd /d "%~dp0..\.."
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-sprint12.ps1"
echo.
echo Pode fechar esta janela.
pause
