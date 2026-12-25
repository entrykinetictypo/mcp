param([ValidateSet("basic","full")][string]$Mode="basic")
$ErrorActionPreference="Stop"
Set-Location -LiteralPath $PSScriptRoot
function Install-EntryDependency([string]$PackageId) {
    if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) { throw "Install $PackageId manually and restart INSTALL.bat" }
    & winget.exe install --exact --id $PackageId --source winget
    if ($LASTEXITCODE -ne 0) { throw "Installation failed for $PackageId" }
    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine")+";"+[Environment]::GetEnvironmentVariable("Path","User")+";"+$env:Path
}
function Find-EntryPython {
    foreach ($cmd in @("py.exe","python.exe")) {
        if (Get-Command $cmd -ErrorAction SilentlyContinue) {
            $candidate = & $cmd -c "import sys;print(sys.executable if sys.version_info >= (3,10) else '')"
            if ($LASTEXITCODE -eq 0 -and $candidate) { return $candidate }
        }
    }
}
$python = Find-EntryPython
if (!$python) {
    Install-EntryDependency "Python.Python.3.12"
    $python = Find-EntryPython
    if (!$python) { throw "Reopen INSTALL.bat after Python installation" }
}
& $python -m venv .venv
if ($LASTEXITCODE -ne 0) { throw "venv failed" }
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $py -m pip install -r requirements-basic.txt
if ($LASTEXITCODE -ne 0) { throw "Basic dependencies failed" }
& $py -c "import harness, reference, imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
if ($LASTEXITCODE -ne 0) { throw "Dependency check failed" }
Write-Host "Basic setup complete. Use OPEN.bat."
if ($Mode -eq "full") {
    if (!(Get-Command npm.cmd -ErrorAction SilentlyContinue)) { Install-EntryDependency "OpenJS.NodeJS.LTS" }
    if (!(Get-Command codex.cmd -ErrorAction SilentlyContinue) -and !(Get-Command codex.exe -ErrorAction SilentlyContinue)) {
        & npm.cmd install -g @openai/codex
        if ($LASTEXITCODE -ne 0) { throw "Codex installation failed" }
    }
    & $py -m pip install -r requirements.txt -r requirements-vocal.txt
    if ($LASTEXITCODE -ne 0) { throw "Full dependencies failed" }
    & npm.cmd install --ignore-scripts
    if ($LASTEXITCODE -ne 0) { throw "EntryJS installation failed" }
    & $py -m playwright install chromium
    if ($LASTEXITCODE -ne 0) { throw "Chromium installation failed" }
    & $py register.py
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Review existing entry_typography. To replace it after review run: .venv\Scripts\python.exe register.py --replace"
        exit 1
    }
    & codex mcp list
    if ($LASTEXITCODE -ne 0) { throw "Check Codex CLI PATH" }
    Write-Host "Run codex login if needed. Restart Codex."
}
