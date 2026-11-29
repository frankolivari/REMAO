@echo off
rem REMAO en Windows: instala el paquete local de Myth Angels Online (REMAO_MAO_pack.zip) en esta carpeta.
rem El paquete no esta en el repositorio: lo pasa quien tiene el cliente original.
cd /d "%~dp0"
title REMAO - install the Myth Angels Online pack
set PACK=
if exist "%~dp0REMAO_MAO_pack.zip" set PACK=%~dp0REMAO_MAO_pack.zip
if not defined PACK if exist "%USERPROFILE%\Downloads\REMAO_MAO_pack.zip" set PACK=%USERPROFILE%\Downloads\REMAO_MAO_pack.zip
if not defined PACK (
  echo.
  echo REMAO_MAO_pack.zip was not found.
  echo Put it in your Downloads folder or in this folder, then double-click this file again.
  echo.
  pause
  exit /b 1
)
echo.
echo Installing the pack from:
echo   %PACK%
echo This copies about 4.4 GB and can take a few minutes. Please wait...
echo.
tar -xf "%PACK%" -C "%~dp0."
if errorlevel 1 (
  echo.
  echo Something went wrong while extracting. Check that the file finished downloading
  echo and that there are at least 5 GB free on this disk, then try again.
  echo.
  pause
  exit /b 1
)
if not exist "resources\index.sqlite" goto falta
if not exist "game\content\content.db" goto falta
echo.
echo Done! Now double-click play_windows.bat to play Myth Angels Online.
echo (You can delete REMAO_MAO_pack.zip now if you want the space back.)
echo.
pause
exit /b 0
:falta
echo.
echo The pack looks incomplete. Download REMAO_MAO_pack.zip again and retry.
echo.
pause
exit /b 1
