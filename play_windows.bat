@echo off
rem REMAO en Windows: doble clic para arrancar el servidor y abrir el juego en el navegador.
cd /d "%~dp0"
title REMAO
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY (
  where python >nul 2>nul && set PY=python
)
if not defined PY (
  echo.
  echo Python was not found.
  echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
  echo then double-click this file again.
  echo.
  pause
  exit /b 1
)
echo.
echo Starting REMAO. Keep this window open while you play; close it to stop the game.
echo The first start takes a few seconds longer.
echo.
start "" /min powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 8; Start-Process 'http://127.0.0.1:8095/'"
%PY% game\server\main.py
echo.
echo REMAO stopped.
pause
