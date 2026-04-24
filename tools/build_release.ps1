param(
    [string]$PythonExe = "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$buildDir = Join-Path $projectRoot "build"
$releaseDir = Join-Path $projectRoot "release"
$appName = "Yandex Music Controller"
$appDir = Join-Path $releaseDir $appName
$iconPath = Join-Path $projectRoot "x3581823-786340619.ico"
$faviconPath = Join-Path $projectRoot "favicon.png"
$webPath = Join-Path $projectRoot "web"
$mainPath = Join-Path $projectRoot "main.py"

if (-not (Test-Path -LiteralPath $PythonExe)) {
    throw "Python was not found: $PythonExe"
}

foreach ($path in @($buildDir, $appDir)) {
    if (Test-Path -LiteralPath $path) {
        Remove-Item -LiteralPath $path -Recurse -Force
    }
}

$pyinstallerArgs = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--windowed",
    "--onedir",
    "--name", $appName,
    "--icon", $iconPath,
    "--distpath", $releaseDir,
    "--workpath", $buildDir,
    "--specpath", $buildDir,
    "--collect-submodules", "eel",
    "--hidden-import", "bottle_websocket",
    "--hidden-import", "gevent",
    "--hidden-import", "geventwebsocket",
    "--hidden-import", "win32com.client",
    "--hidden-import", "pythoncom",
    "--hidden-import", "pywintypes",
    "--hidden-import", "win32gui",
    "--hidden-import", "win32con",
    "--hidden-import", "win32api",
    "--add-data", "$webPath;web",
    "--add-data", "$faviconPath;.",
    "--add-data", "$iconPath;.",
    $mainPath
)

& $PythonExe @pyinstallerArgs

foreach ($configFile in @("binds.json", "settings.json")) {
    $source = Join-Path $projectRoot $configFile
    if (Test-Path -LiteralPath $source) {
        Copy-Item -LiteralPath $source -Destination (Join-Path $appDir $configFile) -Force
    }
}

foreach ($asset in @($faviconPath, $iconPath)) {
    if (Test-Path -LiteralPath $asset) {
        Copy-Item -LiteralPath $asset -Destination (Join-Path $appDir ([System.IO.Path]::GetFileName($asset))) -Force
    }
}

Get-ChildItem -LiteralPath $releaseDir -Filter "*.spec" -Recurse -ErrorAction SilentlyContinue |
    Remove-Item -Force -ErrorAction SilentlyContinue

if (Test-Path -LiteralPath $buildDir) {
    Remove-Item -LiteralPath $buildDir -Recurse -Force
}

Write-Host ""
Write-Host "Release is ready:" -ForegroundColor Green
Write-Host $appDir
