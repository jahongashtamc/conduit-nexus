@echo off
rem Nexus Studio ishga tushirish. Yo'l skriptning o'z papkasidan olinadi —
rem avval bu yerda begona mashinaning mutlaq yo'li yozilgan edi (58-bo'lim).
chcp 65001 >nul
set "ROOT=%~dp0"
if exist "%ROOT%.venv\Scripts\pythonw.exe" (
  start "" "%ROOT%.venv\Scripts\pythonw.exe" "%ROOT%conduit_app.py"
) else (
  start "" pythonw "%ROOT%conduit_app.py"
)
