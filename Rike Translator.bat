@echo off
cd /d "%~dp0"
set "VENV=%USERPROFILE%\.rike-translator\venv"
if not exist "%VENV%\Scripts\pythonw.exe" (
  echo Rode o INSTALAR.bat primeiro.
  pause
  exit /b 1
)
start "" "%VENV%\Scripts\pythonw.exe" -m rike.app
