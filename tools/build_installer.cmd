@echo off
setlocal

if exist "%~dp0..\release\Yandex Music Controller Setup.exe" (
    del /f /q "%~dp0..\release\Yandex Music Controller Setup.exe" >nul 2>nul
)

powershell -ExecutionPolicy Bypass -File "%~dp0build_installer.ps1"

if exist "%~dp0..\release\Yandex Music Controller Setup.exe" (
    exit /b 0
)

exit /b 1
