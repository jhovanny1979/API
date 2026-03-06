@echo off
set /p URL=Pegue aqui la URL /exec del Web App de Google Sheets: 
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0configurar-google-write-url.ps1" -GoogleWriteUrl "%URL%"
pause
