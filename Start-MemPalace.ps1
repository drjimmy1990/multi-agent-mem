$ErrorActionPreference = 'Stop'

$env:MEMPALACE_EMBEDDING_MODEL = 'embeddinggemma'
$env:MEMPALACE_MCP_IDLE_HOURS = '0'
$env:HF_HOME = Join-Path $PSScriptRoot 'model-cache'
$env:HF_HUB_OFFLINE = '1'
$env:ANONYMIZED_TELEMETRY = 'False'

& (Join-Path $PSScriptRoot '.venv\Scripts\mempalace.exe') serve --host 127.0.0.1 --port 8765 --palace (Join-Path $PSScriptRoot 'palace')
exit $LASTEXITCODE
