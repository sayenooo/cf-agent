@echo off
setlocal
set "CF_AGENT_SETUP_SELF=%~f0"
powershell.exe -NoLogo -NoProfile -Command "$s=[IO.File]::ReadAllText($env:CF_AGENT_SETUP_SELF); $p=[regex]::Split($s,'(?m)^# --- POWERSHELL ---\r?$',2); if($p.Count -ne 2){throw 'Invalid setup file'}; & ([scriptblock]::Create($p[1]))"
if errorlevel 1 echo Setup did not complete. See the message above.
pause
exit /b
# --- POWERSHELL ---
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
function Run-Checked([string]$Exe, [string[]]$ArgsList) {
    & $Exe @ArgsList
    if ($LASTEXITCODE -ne 0) { throw "$Exe failed (exit $LASTEXITCODE)." }
}
function Find-Python {
    $paths = @()
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        $p = & $launcher.Source -3 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $p) { $paths += [string]($p | Select-Object -Last 1) }
    }
    $paths += (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe')
    $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notlike '*\WindowsApps\*') { $paths += $cmd.Source }
    foreach ($p in $paths) {
        if (Test-Path -LiteralPath $p -PathType Leaf) {
            & $p -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" 2>$null
            if ($LASTEXITCODE -eq 0) { return $p }
        }
    }
    return $null
}

$homeDir = Join-Path $env:LOCALAPPDATA 'CF-Agent'
$app = Join-Path $homeDir 'app'
$stage = Join-Path ([System.IO.Path]::GetTempPath()) ('cf-agent-' + [guid]::NewGuid().ToString('N'))
try {
    Write-Host 'CF-Agent | One-click Windows setup (no Docker)' -ForegroundColor Cyan
    $python = Find-Python
    if (-not $python) {
        $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
        if (-not $winget) { throw 'Python 3.10+ is required. Install Python from python.org and run this file again.' }
        Write-Host 'Installing Python 3.12 for the current user. Approve any official installer prompts.'
        Run-Checked $winget.Source @('install','--id','Python.Python.3.12','--exact','--scope','user')
        $python = Find-Python
        if (-not $python) { throw 'Python was installed but is not visible yet. Close this window and reopen the setup file.' }
    }
    Write-Host 'Checking Ubuntu WSL compiler tools...'
    $wsl = Get-Command wsl.exe -ErrorAction SilentlyContinue
    if ($wsl) {
        & $wsl.Source --exec sh -c 'command -v python3 >/dev/null && command -v g++ >/dev/null'
        if ($LASTEXITCODE -ne 0) {
            Write-Host 'Installing Python and C++ tools in the default Ubuntu WSL distribution. Enter your Ubuntu password if requested.'
            & $wsl.Source --exec sh -c 'if command -v apt-get >/dev/null && command -v sudo >/dev/null; then sudo apt-get update && sudo apt-get install -y python3 g++; else exit 1; fi'
            if ($LASTEXITCODE -ne 0) { Write-Warning 'WSL compiler setup incomplete. Dashboard will still work; use Check environment later.' }
        }
    } else {
        Write-Warning 'WSL was not found. Dashboard will still work without sample execution.'
    }
    New-Item -ItemType Directory -Path $stage,$app -Force | Out-Null
    $zip = Join-Path $stage 'source.zip'
    Write-Host 'Downloading CF-Agent from its GitHub repository...'
    Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/sayenooo/cf-agent/archive/refs/heads/main.zip' -OutFile $zip
    Expand-Archive -LiteralPath $zip -DestinationPath $stage -Force
    $src = Join-Path $stage 'cf-agent-main'
    if (-not (Test-Path (Join-Path $src 'cf_agent\dashboard.py'))) { throw 'Unexpected source archive.' }
    # Copy only the downloaded source; existing local .venv and runs are preserved.
    Get-ChildItem -LiteralPath $src -Force | Where-Object { $_.Name -notin @('.venv','runs','.git') } | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $app -Recurse -Force
    }
    Set-Location -LiteralPath $app
    $venv = Join-Path $app '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $venv)) { Run-Checked $python @('-m','venv','.venv') }
    Run-Checked $venv @('-m','pip','install','-r','requirements.txt')
    $launch = Join-Path $homeDir 'Launch CF-Agent.cmd'
    $launchText = "@echo off" + [Environment]::NewLine + 'cd /d "%~dp0app"' + [Environment]::NewLine + 'set "CF_AGENT_DEFAULT_BACKEND=wsl"' + [Environment]::NewLine + '".venv\Scripts\python.exe" -m cf_agent.dashboard --open-browser' + [Environment]::NewLine + 'pause'
    Set-Content -LiteralPath $launch -Value $launchText -Encoding ASCII
    try {
        $desktop = [Environment]::GetFolderPath('DesktopDirectory')
        $shell = New-Object -ComObject WScript.Shell
        $shortcut = $shell.CreateShortcut((Join-Path $desktop 'CF-Agent.lnk'))
        $shortcut.TargetPath = $launch
        $shortcut.WorkingDirectory = $homeDir
        $shortcut.Description = 'CF-Agent local practice studio (WSL trusted testing)'
        $shortcut.Save()
        Write-Host 'Desktop shortcut created: CF-Agent'
    } catch { Write-Warning "Could not create desktop shortcut. Start $launch instead." }
    Write-Host 'Opening CF-Agent at http://127.0.0.1:8765'
    $env:CF_AGENT_DEFAULT_BACKEND = 'wsl'
    Run-Checked $venv @('-m','cf_agent.dashboard','--open-browser')
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
} finally {
    if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue }
}
