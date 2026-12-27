@echo off
cd /d "%~dp0"
set "VENV=%USERPROFILE%\.rike-translator\venv"
if not exist "%VENV%\Scripts\pythonw.exe" (
  echo Rode o INSTALAR.bat primeiro.
  pause
  exit /b 1
)
"%VENV%\Scripts\python.exe" -c "import customtkinter, pystray, PIL, rapidocr, onnxruntime, py3langid" >nul 2>nul
if errorlevel 1 (
  echo Instalando os componentes novos desta versao. So na primeira vez...
  "%VENV%\Scripts\python.exe" -m pip install --timeout 60 --retries 10 --log "%USERPROFILE%\.rike-translator\instalacao.log" -r requirements.txt || goto :erro
)
start "" "%VENV%\Scripts\pythonw.exe" -m rike.launch
exit /b 0
:erro
echo Nao consegui instalar. Confira a internet e abra de novo.
pause
exit /b 1
