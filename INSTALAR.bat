@echo off
cd /d "%~dp0"
set "VENV=%USERPROFILE%\.rike-translator\venv"
py -3.12 --version >nul 2>nul
if errorlevel 1 (
  echo Instalando o Python 3.12...
  winget install -e --id Python.Python.3.12
  echo Feche esta janela e rode o INSTALAR.bat de novo.
  pause
  exit /b 0
)
if not exist "%VENV%\Scripts\python.exe" py -3.12 -m venv "%VENV%" || goto :erro
"%VENV%\Scripts\python.exe" -m pip install --upgrade pip || goto :erro
rem Insiste em downloads grandes quando a internet falha.
set "NET=--timeout 60 --retries 10 --resume-retries 100"
if not exist "%USERPROFILE%\.rike-translator" mkdir "%USERPROFILE%\.rike-translator"
set "LOG=%USERPROFILE%\.rike-translator\instalacao.log"
"%VENV%\Scripts\python.exe" -m pip install %NET% --log "%LOG%" -r requirements.txt || goto :erro
where nvidia-smi >nul 2>nul
if errorlevel 1 (
  echo AVISO: placa NVIDIA nao encontrada. O app vai funcionar, mas bem mais lento.
) else (
  "%VENV%\Scripts\python.exe" -m pip install %NET% --log "%LOG%" -r requirements-nvidia.txt || goto :erro
)
echo.
echo Pronto. Agora abra o "RikeTranslator.bat"
pause
exit /b 0
:erro
echo A instalacao falhou. Se foi a internet, rode o INSTALAR.bat de novo.
echo Se continuar, mande este arquivo para quem te ajuda:
echo %LOG%
pause
exit /b 1
