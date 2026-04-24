@echo off
setlocal

if exist "%~dp0..\release\Yandex Music Controller\Yandex Music Controller.exe" (
    del /f /q "%~dp0..\release\Yandex Music Controller\Yandex Music Controller.exe" >nul 2>nul
)

powershell -ExecutionPolicy Bypass -File "%~dp0build_release.ps1"

if exist "%~dp0..\release\Yandex Music Controller\Yandex Music Controller.exe" (
    exit /b 0
)

exit /b 1
