param(
  [switch]$AutoStart,
  [switch]$TutorialOnly
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Repo

Write-Host "`n=== Dex Agent v0.9.2 installer ===`n" -ForegroundColor Cyan

try {
  $py = & python --version 2>&1
  Write-Host "[OK] $py" -ForegroundColor Green
} catch {
  Write-Host "[FAIL] Python 3.11+ not found. Install from https://www.python.org/downloads/" -ForegroundColor Red
  exit 1
}

try {
  $git = & git --version 2>&1
  Write-Host "[OK] $git" -ForegroundColor Green
} catch {
  Write-Host "[WARN] Git not found (ok if repo already cloned)" -ForegroundColor Yellow
}

if (Test-Path "daemon\requirements.txt") {
  Write-Host "[..] pip install -r daemon\requirements.txt"
  & python -m pip install -r daemon\requirements.txt --quiet
  Write-Host "[OK] requirements installed" -ForegroundColor Green
}

$dexHome = Join-Path $env:USERPROFILE ".dex"
New-Item -ItemType Directory -Path $dexHome -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $dexHome "downloads\quarantine") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $dexHome "screenshots") -Force | Out-Null
Write-Host "[OK] $dexHome ready" -ForegroundColor Green

$browsers = @()
$candidates = @(
  @{ Name="Chrome"; Path="C:\Program Files\Google\Chrome\Application\chrome.exe" },
  @{ Name="Chrome"; Path="C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" },
  @{ Name="Edge";   Path="C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" },
  @{ Name="Edge";   Path="C:\Program Files\Microsoft\Edge\Application\msedge.exe" },
  @{ Name="Brave";  Path="C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe" },
  @{ Name="Brave";  Path=(Join-Path $env:LOCALAPPDATA "BraveSoftware\Brave-Browser\Application\brave.exe") }
)
foreach ($c in $candidates) {
  if (Test-Path $c.Path) { $browsers += $c; break }
}

$extPath = Join-Path $Repo "extension"

function New-Shortcut($lnkPath, $target, $args, $workDir) {
  $sh = New-Object -ComObject WScript.Shell
  $s = $sh.CreateShortcut($lnkPath)
  $s.TargetPath = $target
  if ($args) { $s.Arguments = $args }
  if ($workDir) { $s.WorkingDirectory = $workDir }
  $s.Save()
}

if (-not $TutorialOnly) {
  $desktop = [Environment]::GetFolderPath("Desktop")
  $bat = Join-Path $Repo "dexagent.bat"
  if (Test-Path $bat) {
    New-Shortcut (Join-Path $desktop "Dex Agent.lnk") $bat "" $Repo
    Write-Host "[OK] Desktop shortcut: Dex Agent.lnk" -ForegroundColor Green
  }

  $startMenu = Join-Path ([Environment]::GetFolderPath("StartMenu")) "Programs\Dex Agent"
  New-Item -ItemType Directory -Path $startMenu -Force | Out-Null
  if (Test-Path $bat) {
    New-Shortcut (Join-Path $startMenu "Dex Agent (daemon).lnk") $bat "" $Repo
  }

  if ($browsers.Count -gt 0 -and (Test-Path $extPath)) {
    $b = $browsers[0]
    Write-Host "[OK] $($b.Name) found: $($b.Path)" -ForegroundColor Green
    $hosts = @(
      @{ Name="DeepSeek"; Url="https://chat.deepseek.com/" },
      @{ Name="ChatGPT"; Url="https://chatgpt.com/" },
      @{ Name="Claude"; Url="https://claude.ai/" },
      @{ Name="Gemini"; Url="https://gemini.google.com/" },
      @{ Name="Grok"; Url="https://grok.com/" },
      @{ Name="Perplexity"; Url="https://www.perplexity.ai/" },
      @{ Name="Copilot"; Url="https://copilot.microsoft.com/" }
    )
    foreach ($h in $hosts) {
      $args = "--load-extension=`"$extPath`" `"$($h.Url)`""
      New-Shortcut (Join-Path $desktop "$($h.Name) (Dex Agent).lnk") $b.Path $args $Repo
      New-Shortcut (Join-Path $startMenu "$($h.Name) (Dex Agent).lnk") $b.Path $args $Repo
    }
    Write-Host "[OK] Created 7 browser launchers with extension auto-loaded" -ForegroundColor Green
    Write-Host "     Double-click 'DeepSeek (Dex Agent)' on Desktop — deck loads automatically." -ForegroundColor Cyan
  } else {
    Write-Host "[WARN] No Chrome/Edge/Brave found or extension folder missing." -ForegroundColor Yellow
    Write-Host "       Manual extension load:" -ForegroundColor Yellow
    Write-Host "       1. Open chrome://extensions" -ForegroundColor Yellow
    Write-Host "       2. Enable Developer mode" -ForegroundColor Yellow
    Write-Host "       3. Load unpacked -> $extPath" -ForegroundColor Yellow
  }

  if ($AutoStart) {
    $runKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
    Set-ItemProperty -Path $runKey -Name "DexAgent" -Value "`"$bat`""
    Write-Host "[OK] AutoStart registered (HKCU Run)" -ForegroundColor Green
  }
}

Write-Host "`n=== DONE ===`n" -ForegroundColor Cyan
Write-Host "NEXT:" -ForegroundColor Yellow
Write-Host "  1. Double-click 'Dex Agent' on Desktop (CMD opens, token auto-copies)"
Write-Host "  2. Double-click 'DeepSeek (Dex Agent)' (or other host) — browser opens with deck"
Write-Host "  3. Paste token (Ctrl+V) into deck -> click Start"
Write-Host ""
