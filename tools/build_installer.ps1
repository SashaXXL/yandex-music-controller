param(
    [string]$PythonExe = "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$releaseDir = Join-Path $projectRoot "release"
$portableDir = Join-Path $releaseDir "Yandex Music Controller"
$installerBuildDir = Join-Path $env:TEMP "YandexMusicControllerInstaller"
$payloadDir = Join-Path $installerBuildDir "payload"
$setupTempExe = Join-Path $installerBuildDir "YandexMusicControllerSetup.exe"
$setupExe = Join-Path $releaseDir "Yandex Music Controller Setup.exe"
$iexpressExe = Join-Path $env:WINDIR "System32\iexpress.exe"

if (-not (Test-Path -LiteralPath $iexpressExe)) {
    throw "IExpress was not found: $iexpressExe"
}

& (Join-Path $PSScriptRoot "build_release.ps1") -PythonExe $PythonExe

if (-not (Test-Path -LiteralPath $portableDir)) {
    throw "Portable release was not built: $portableDir"
}

if (Test-Path -LiteralPath $installerBuildDir) {
    Remove-Item -LiteralPath $installerBuildDir -Recurse -Force
}

New-Item -ItemType Directory -Path $payloadDir -Force | Out-Null
Remove-Item -LiteralPath $setupExe -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $setupTempExe -Force -ErrorAction SilentlyContinue

$zipPath = Join-Path $payloadDir "app.zip"
Compress-Archive -Path (Join-Path $portableDir "*") -DestinationPath $zipPath -Force

$installScript = @'
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$packageRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$zipPath = Join-Path $packageRoot "app.zip"
$installDir = Join-Path $env:LOCALAPPDATA "Programs\Yandex Music Controller"
$startMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Yandex Music Controller"
$desktopShortcut = Join-Path ([Environment]::GetFolderPath("Desktop")) "Yandex Music Controller.lnk"
$appExe = Join-Path $installDir "Yandex Music Controller.exe"
$iconFile = Join-Path $installDir "x3581823-786340619.ico"

if (Test-Path -LiteralPath $installDir) {
    Remove-Item -LiteralPath $installDir -Recurse -Force
}

New-Item -ItemType Directory -Path $installDir -Force | Out-Null
Expand-Archive -LiteralPath $zipPath -DestinationPath $installDir -Force

New-Item -ItemType Directory -Path $startMenuDir -Force | Out-Null

$shell = New-Object -ComObject WScript.Shell

$appShortcut = $shell.CreateShortcut((Join-Path $startMenuDir "Yandex Music Controller.lnk"))
$appShortcut.TargetPath = $appExe
$appShortcut.WorkingDirectory = $installDir
$appShortcut.IconLocation = $iconFile
$appShortcut.Description = "Yandex Music Controller"
$appShortcut.Save()

$desktop = $shell.CreateShortcut($desktopShortcut)
$desktop.TargetPath = $appExe
$desktop.WorkingDirectory = $installDir
$desktop.IconLocation = $iconFile
$desktop.Description = "Yandex Music Controller"
$desktop.Save()

Start-Process -FilePath $appExe
'@

$installScriptPath = Join-Path $payloadDir "install_app.ps1"
Set-Content -LiteralPath $installScriptPath -Value $installScript -Encoding UTF8

$installCmd = @'
@echo off
powershell -ExecutionPolicy Bypass -File "%~dp0install_app.ps1"
exit /b %errorlevel%
'@

$installCmdPath = Join-Path $payloadDir "install.cmd"
Set-Content -LiteralPath $installCmdPath -Value $installCmd -Encoding ASCII

$sedPath = Join-Path $installerBuildDir "installer.sed"
$appName = "Yandex Music Controller Setup"

$sedContent = @"
[Version]
Class=IEXPRESS
SEDVersion=3

[Options]
PackagePurpose=InstallApp
ShowInstallProgramWindow=0
HideExtractAnimation=1
UseLongFileName=1
InsideCompressed=0
CAB_FixedSize=0
CAB_ResvCodeSigning=0
RebootMode=N
InstallPrompt=
DisplayLicense=
FinishMessage=
TargetName=$setupTempExe
FriendlyName=$appName
AppLaunched=install.cmd
PostInstallCmd=<None>
AdminQuietInstCmd=install.cmd
UserQuietInstCmd=install.cmd
SourceFiles=SourceFiles

[SourceFiles]
SourceFiles0=$payloadDir

[SourceFiles0]
%FILE0%=
%FILE1%=
%FILE2%=

[Strings]
FILE0="app.zip"
FILE1="install_app.ps1"
FILE2="install.cmd"
"@

Set-Content -LiteralPath $sedPath -Value $sedContent -Encoding ASCII

$null = Start-Process -FilePath $iexpressExe -ArgumentList '/N', $sedPath -Wait -PassThru -WindowStyle Hidden

if (-not (Test-Path -LiteralPath $setupTempExe)) {
    throw "Installer was not created: $setupTempExe"
}

$copied = $false
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    try {
        Copy-Item -LiteralPath $setupTempExe -Destination $setupExe -Force
        $copied = $true
        break
    } catch {
        Start-Sleep -Milliseconds 300
    }
}

if (-not $copied) {
    throw "Installer could not be copied to release folder: $setupExe"
}

if (Test-Path -LiteralPath $installerBuildDir) {
    try {
        Remove-Item -LiteralPath $installerBuildDir -Recurse -Force -ErrorAction SilentlyContinue
    } catch {
    }
}

Write-Host ""
Write-Host "Installer is ready:" -ForegroundColor Green
Write-Host $setupExe
exit 0
