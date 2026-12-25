param([switch]$Register,[switch]$Replace,[switch]$SkipVocal)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
function Check-Native($message) { if ($LASTEXITCODE -ne 0) { throw $message } }
foreach ($cmd in @("python","npm.cmd")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "Missing prerequisite: $cmd" }
}
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { Write-Warning "Install FFmpeg and put it on PATH before building clipped-audio projects." }
if ($Register -and -not (Get-Command codex -ErrorAction SilentlyContinue)) { throw "Install Codex CLI: npm install -g @openai/codex" }
python -m venv .venv
Check-Native "Python venv creation failed"
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$server = Join-Path $PSScriptRoot "mcp_server.py"
& $py -m pip install -r requirements.txt
Check-Native "Python dependency installation failed"
if (-not $SkipVocal) {
    & $py -m pip install -r requirements-vocal.txt
    Check-Native "Vocal dependency installation failed"
}
npm.cmd install --ignore-scripts
Check-Native "Node dependency installation failed"
& $py -m playwright install chromium
Check-Native "Chromium installation failed"
$quotedPy = $py.Replace("\","\\")
$quotedServer = $server.Replace("\","\\")
$quotedWorkspace = $PSScriptRoot.Replace("\","\\")
@"
[mcp_servers.entry_typography]
command = "$quotedPy"
args = ["$quotedServer"]
tool_timeout_sec = 900

[mcp_servers.entry_typography.env]
ENTRY_WORKSPACE = "$quotedWorkspace"
"@ | Set-Content -Encoding utf8 "codex-config.generated.toml"
if ($Register) {
    if ($Replace) { & $py (Join-Path $PSScriptRoot "register.py") --replace }
    else { & $py (Join-Path $PSScriptRoot "register.py") }
    Check-Native "MCP registration failed (existing entries are not silently overwritten)"
    & codex mcp list
    Check-Native "Codex could not read MCP configuration"
}
Write-Host "Setup completed. Restart Codex, open this folder, and place assets inside it."
