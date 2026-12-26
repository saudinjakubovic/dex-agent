param(
  [switch]$Purge,
  [switch]$DeleteRepo
)

$ErrorActionPreference = "SilentlyContinue"
$Repo = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "`n=== Dex Agent uninstaller ===`n" -ForegroundColor Cyan

$desktop = [Environment]::GetFolderPath("Desktop")
$startMenu = Join-Path ([Environment]::GetFolderPath("StartMenu")) "Programs\Dex Agent"

Get-ChildItem $desktop -Filter "*Dex Agent*.lnk" | Remove-Item -Force
if (Test-Path $startMenu) { Remove-Item $startMenu -Recurse -Force }

$runKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
Remove-ItemProperty -Path $runKey -Name "DexAgent" -ErrorAction SilentlyContinue

Write-Host "[OK] Shortcuts removed" -ForegroundColor Green

if ($Purge) {
  $dexHome = Join-Path $env:USERPROFILE ".dex"
  if (Test-Path $dexHome) {
    Remove-Item $dexHome -Recurse -Force
    Write-Host "[OK] $dexHome purged" -ForegroundColor Green
  }
}

if ($DeleteRepo) {
  Set-Location (Split-Path -Parent $Repo)
  Remove-Item $Repo -Recurse -Force
  Write-Host "[OK] Repo deleted" -ForegroundColor Green
}

Write-Host "`nDONE.`n" -ForegroundColor Cyan
