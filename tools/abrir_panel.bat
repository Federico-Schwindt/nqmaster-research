@echo off
rem Abre el panel local de NQMaster. Dejar esta ventana abierta mientras se usa el panel (cerrarla lo apaga).
rem   abrir_panel.bat          arranca el panel y abre el navegador
rem   abrir_panel.bat fondo    arranca sin abrir el navegador (para el inicio de Windows)
rem   abrir_panel.bat demo     panel con datos de DEMOSTRACION, en otro puerto y con otra base
rem   abrir_panel.bat verificar  revisa punto por punto lo que escribio la estrategia (no cambia nada)
setlocal
title Panel NQMaster
cd /d "%~dp0.."
set "PYTHONUTF8=1"
set "PY=nqpanel\.venv\Scripts\python.exe"
if not exist "%PY%" goto :falta
if /i "%~1"=="demo" goto :demo
if /i "%~1"=="verificar" goto :verificar
set "MODO=open"
if /i "%~1"=="fondo" set "MODO=run"
"%PY%" -m nqpanel %MODO%
goto :fin
:demo
"%PY%" -m nqpanel demo --abrir
goto :fin
:verificar
"%PY%" -m nqpanel verificar %2 %3 %4 %5 %6
pause
goto :fin
:falta
echo Falta instalar el panel. En PowerShell:
echo   powershell -ExecutionPolicy Bypass -File "%~dp0instalar_panel.ps1"
pause
exit /b 1
:fin
if errorlevel 1 pause
endlocal
