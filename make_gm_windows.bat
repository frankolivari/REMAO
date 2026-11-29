@echo off
rem REMAO en Windows: le da GM a una cuenta (para entrar al CMS en /cms).
cd /d "%~dp0"
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY (
  where python >nul 2>nul && set PY=python
)
if not defined PY (
  echo Python was not found. Install it from https://www.python.org/downloads/ first.
  pause
  exit /b 1
)
set /p CUENTA=Account name to make Game Master: 
%PY% game\server\cms.py gm "%CUENTA%"
pause
