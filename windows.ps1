param([ValidateSet("basic","full")][string]$Mode="basic")
$ErrorActionPreference="Stop"
Set-Location -LiteralPath $PSScriptRoot
function Install-EntryDependency([string]$PackageId) {
    if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) { throw "Install $PackageId manually and restart INSTALL.bat" }
    $options = @('install','--exact','--id',$PackageId,'--source','winget')
    if ($PackageId -eq 'Python.Python.3.12') { $options += @('--architecture','x64') }
    & winget.exe @options
    if ($LASTEXITCODE -ne 0) { throw "Installation failed for $PackageId" }
    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine")+";"+[Environment]::GetEnvironmentVariable("Path","User")+";"+$env:Path
}
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$probe = "import sys,struct;sys.exit(0 if sys.implementation.name=='cpython' and sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 else 1)"

function Test-EntryPython([string]$Exe) {
    if (!$Exe -or !(Test-Path -LiteralPath $Exe -PathType Leaf)) { return $false }
    try {
        & $Exe -I -c $probe 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
}

function Find-EntryPython {
    $candidates = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
        "$env:ProgramFiles\Python312\python.exe"
        "$env:ProgramW6432\Python312\python.exe"
    )
    foreach ($root in @('HKCU:', 'HKLM:')) {
        $key = Join-Path $root 'Software\Python\PythonCore\3.12\InstallPath'
        if (Test-Path -LiteralPath $key) {
            $dir = (Get-Item -LiteralPath $key).GetValue('')
            if ($dir) { $candidates += Join-Path $dir 'python.exe' }
        }
    }
    foreach ($exe in $candidates) {
        if (Test-EntryPython $exe) { return $exe }
    }
    if (Get-Command py.exe -ErrorAction SilentlyContinue) {
        try {
            $exe = & py.exe -3.12 -I -c "import sys;print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and (Test-EntryPython $exe)) { return $exe }
        } catch { Write-Verbose "Python launcher could not find 3.12" }
    }
    foreach ($cmd in (Get-Command python.exe -All -ErrorAction SilentlyContinue)) {
        if ($cmd.Source -notlike '*\Microsoft\WindowsApps\python.exe' -and (Test-EntryPython $cmd.Source)) {
            return $cmd.Source
        }
    }
}

Write-Host "Checking for 64-bit Python 3.12..."
if (!(Test-EntryPython $py)) {
    $python = Find-EntryPython
    if (!$python) {
        Write-Host "Installing Python 3.12 using WinGet. If unavailable, install 64-bit Python 3.12 from python.org and retry."
        Install-EntryDependency "Python.Python.3.12"
        $python = Find-EntryPython
        if (!$python) { throw "64-bit Python 3.12 not detected. Reopen INSTALL.bat after installation." }
    }
    Write-Host "Using $python"
    $backup = $null
    if (Test-Path -LiteralPath '.venv') {
        $item = Get-Item -LiteralPath '.venv' -Force
        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or !(Test-Path -LiteralPath '.venv\pyvenv.cfg')) {
            throw "Unexpected .venv path. Move it aside manually and retry."
        }
        $backup = '.venv-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
        Rename-Item -LiteralPath '.venv' -NewName $backup -ErrorAction Stop
        Write-Host "Previous environment saved as $backup"
    }
    try {
        & $python -I -m venv .venv
        if ($LASTEXITCODE -ne 0 -or !(Test-EntryPython $py)) { throw "Python 3.12 venv creation failed" }
    } catch {
        if ($backup) {
            if (Test-Path -LiteralPath '.venv') {
                Rename-Item -LiteralPath '.venv' -NewName ($backup + '-incomplete')
            }
            Rename-Item -LiteralPath $backup -NewName '.venv'
        }
        throw
    }
}
& $py -I -c "import sys;print('Using Python',sys.version.split()[0],sys.executable)"
& $py -m pip install -r requirements-basic.txt
if ($LASTEXITCODE -ne 0) { throw "Basic dependencies failed" }
& $py -c "import harness, reference, imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
if ($LASTEXITCODE -ne 0) { throw "Dependency check failed" }
Write-Host "Basic setup complete. Use OPEN.bat."
if ($Mode -eq "full") {
    if (!(Get-Command npm.cmd -ErrorAction SilentlyContinue)) { Install-EntryDependency "OpenJS.NodeJS.LTS" }
    if (!(Get-Command codex.cmd -ErrorAction SilentlyContinue) -and !(Get-Command codex.exe -ErrorAction SilentlyContinue)) {
        & npm.cmd install -g '@openai/codex'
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
