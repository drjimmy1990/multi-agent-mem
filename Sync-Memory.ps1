[CmdletBinding()]
param(
    [string[]]$Projects,
    [switch]$AllMapped,
    [switch]$ScanStores,
    [int]$PerProject = 0,
    [switch]$SkipExport,
    [ValidateRange(1024, 65535)][int]$McpPort = 8765
)

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Py = Join-Path $Root '.venv\Scripts\python.exe'
$Cli = Join-Path $Root 'archive\session_archive.py'

if (-not (Test-Path $Py)) {
    Write-Error "Virtual environment Python not found at: $Py"
    exit 1
}

Write-Host ''
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host '  Multi-Agent Memory Sync (SQLite + MemPalace + Temporal KG)' -ForegroundColor Cyan
Write-Host '============================================================' -ForegroundColor Cyan

$argsList = @($Cli, 'sync', '--mcp-url', "http://127.0.0.1:$McpPort/mcp")
if ($ScanStores) { $argsList += '--scan-stores' }
if ($AllMapped) { $argsList += '--all-mapped' }
if ($Projects -and $Projects.Count -gt 0) {
    $argsList += '--project'
    $argsList += $Projects
}
if ($PerProject -gt 0) {
    $argsList += '--per-project'
    $argsList += "$PerProject"
}
if (-not $SkipExport) {
    $argsList += '--export-graph'
}

& $Py @argsList
exit $LASTEXITCODE
