[CmdletBinding()]
param(
    [string]$InstallRoot = (Join-Path $env:LOCALAPPDATA 'SharedAgentMemory'),
    [ValidateRange(1024, 65535)][int]$Port = 8765,
    [switch]$InstallGlobalRules
)

$ErrorActionPreference = 'Stop'
$InstallRoot = [IO.Path]::GetFullPath($InstallRoot)
$palace = Join-Path $InstallRoot 'palace'
$endpoint = "http://127.0.0.1:$Port/mcp"
$listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listener) {
    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
    $commandLine = [string]$process.CommandLine
    if ($listener.LocalAddress -ne '127.0.0.1' -or
        $commandLine -notmatch '(?i)mempalace\.mcp_server|mempalace\.exe"?\s+serve\b' -or
        $commandLine.IndexOf($palace, [StringComparison]::OrdinalIgnoreCase) -lt 0) {
        throw "Port $Port is already in use. Choose another port or use the existing server's setup."
    }
}

$uv = (Get-Command uv -ErrorAction Stop).Source
New-Item -ItemType Directory -Path $InstallRoot -Force | Out-Null
$venv = Join-Path $InstallRoot '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    & $uv venv --python 3.12 $venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the MemPalace Python environment.' }
}
if (-not $listener) {
    & $uv pip install --python $python 'mempalace==3.12.0'
    if ($LASTEXITCODE -ne 0) { throw 'MemPalace installation failed.' }

    $env:HF_HOME = Join-Path $InstallRoot 'model-cache'
    $env:HF_HUB_OFFLINE = '0'
    $env:HF_HUB_DISABLE_XET = '1'
    @'
from huggingface_hub import hf_hub_download
from huggingface_hub.errors import LocalEntryNotFoundError

repo = 'onnx-community/embeddinggemma-300m-ONNX'
for filename in ('onnx/model_quantized.onnx', 'onnx/model_quantized.onnx_data', 'tokenizer.json'):
    try:
        hf_hub_download(repo, filename, local_files_only=True)
    except LocalEntryNotFoundError:
        hf_hub_download(repo, filename)
'@ | & $python -
    if ($LASTEXITCODE -ne 0) { throw 'EmbeddingGemma download failed. Run setup again to retry.' }

    $launcher = Join-Path $InstallRoot 'Start-Memory.ps1'
    if ($launcher -ne (Join-Path $PSScriptRoot 'Start-Memory.ps1')) {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Start-Memory.ps1') -Destination $launcher
    }
    $arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$launcher`" -InstallRoot `"$InstallRoot`" -Port $Port"
    Start-Process -FilePath powershell.exe -ArgumentList $arguments -WindowStyle Hidden `
        -WorkingDirectory $InstallRoot -RedirectStandardOutput (Join-Path $InstallRoot 'server.stdout.log') `
        -RedirectStandardError (Join-Path $InstallRoot 'server.stderr.log')
}

$headers = @{ Accept = 'application/json, text/event-stream' }
$initialize = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"memory-setup","version":"1"}}}'
$ready = $false
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    try {
        $result = Invoke-RestMethod -Uri $endpoint -Method Post -Headers $headers -ContentType 'application/json' -Body $initialize -TimeoutSec 2
        if ($result.result.serverInfo.name -eq 'mempalace') { $ready = $true; break }
    } catch {
        Start-Sleep -Seconds 1
    }
}
if (-not $ready) { throw "MemPalace did not answer at $endpoint. Inspect server.stderr.log under $InstallRoot." }

if ($InstallGlobalRules) {
    $codexRoot = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
    $codexRules = Join-Path $codexRoot 'AGENTS.md'
    if (Test-Path -LiteralPath (Join-Path $codexRoot 'AGENTS.override.md')) {
        $codexRules = Join-Path $codexRoot 'AGENTS.override.md'
    }
    $rulePaths = @(
        $codexRules
        (Join-Path $HOME '.claude\CLAUDE.md')
        (Join-Path $HOME '.gemini\config\GEMINI.md')
    )
    & $python (Join-Path $PSScriptRoot 'install_rules.py') @rulePaths
    if ($LASTEXITCODE -ne 0) { throw 'Could not install global memory rules.' }
}

Write-Host "MemPalace is ready at $endpoint"
Write-Host "Register this Streamable HTTP URL as mempalace in each client. See README.md."
