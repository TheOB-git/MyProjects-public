@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo Riordino export salute (Google Takeout Fit/Health o Fitbit)
echo.
where python >nul 2>nul
if errorlevel 1 (
  echo Python non trovato. Installa Python 3 da https://www.python.org/downloads/
  echo e spunta "Add python.exe to PATH", poi riprova.
  pause
  exit /b 1
)
set /p INPUT=Trascina qui lo ZIP del Takeout (o la cartella estratta) e premi Invio:
set INPUT=%INPUT:"=%
if "%INPUT%"=="" (
  echo Nessun file indicato.
  pause
  exit /b 1
)
python riordina_salute.py "%INPUT%" -o salute-riordinata --fuso Europe/Rome
echo.
echo Risultati nella cartella salute-riordinata: apri rapporto.html
pause
