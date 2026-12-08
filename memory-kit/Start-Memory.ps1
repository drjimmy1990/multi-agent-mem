[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$InstallRoot,
    [ValidateRange(1024, 65535)][int]$Port = 8765
)

$ErrorActionPreference = 'Stop'
$env:MEMPALACE_EMBEDDING_MODEL = 'embeddinggemma'
$env:MEMPALACE_MCP_IDLE_HOURS = '0'
$env:HF_HOME = Join-Path $InstallRoot 'model-cache'
$env:HF_HUB_OFFLINE = '1'
$env:ANONYMIZED_TELEMETRY = 'False'

& (Join-Path $InstallRoot '.venv\Scripts\mempalace.exe') serve --host 127.0.0.1 --port $Port --palace (Join-Path $InstallRoot 'palace')
exit $LASTEXITCODE
