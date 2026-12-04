# Build script for AI Agent Beacon standalone executables and Inno Setup installer
$ErrorActionPreference = "Stop"

$RootDir = (Resolve-Path "$PSScriptRoot\..\..").Path
Set-Location $RootDir

Write-Host "[1/3] Building AntigravityBeaconHelper.exe..."
python -m PyInstaller --noconfirm --clean `
    --workpath "$RootDir\build\plugin-helper" `
    --distpath "$RootDir\dist" `
    "$RootDir\installer\scripts\AntigravityBeaconHelper.spec"

Write-Host "[2/3] Building AI-Agent-Beacon (one-folder)..."
python -m PyInstaller --noconfirm --clean `
    --workpath "$RootDir\build\desktop" `
    --distpath "$RootDir\dist" `
    "$RootDir\installer\scripts\AI-Agent-Beacon.spec"

$IsccPaths = @(
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
)
$IsccExe = $IsccPaths | Where-Object { Test-Path $_ } | Select-Object -First 1

if ($IsccExe) {
    Write-Host "[3/3] Building Inno Setup installer..."
    & $IsccExe "$RootDir\installer\AI-Agent-Beacon.iss"
} else {
    Write-Warning "[3/3] Inno Setup 6 (ISCC.exe) not found. Skipping installer compilation."
}
