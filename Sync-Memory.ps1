[CmdletBinding()]
param(
    [string[]]$Projects,
    [switch]$AllMapped,
    [switch]$Fast,
    # 'auto' / 'agy' / 'gemini-api' send redacted excerpts to a cloud model; 'none' (or -Fast) keeps Sync local-only.
    [ValidateSet('auto', 'agy', 'gemini-api', 'none')][string]$Summarizer = 'auto',
    [string]$AgyModel = 'gemini-4-hydrogen-medium',
    [string]$GeminiModel = 'gemini-flash-lite-latest',
    [int]$MaxSummarize = 10,
    [int]$PerProject = 3,
    [switch]$RetryFailed,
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

$effSummarizer = if ($Fast) { 'none' } else { $Summarizer }
$scanStores = -not $Fast

Write-Host ''
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host '  Multi-Agent Memory Sync (SQLite + MemPalace + Temporal KG)' -ForegroundColor Cyan
if ($Fast) {
    Write-Host '  Mode       : Fast (Publish + Temporal KG + Offline Graph only)' -ForegroundColor DarkCyan
} elseif ($effSummarizer -ne 'none') {
    Write-Host "  Summarizer : $effSummarizer (cloud; Priority 1: agy $AgyModel -> Fallback: Gemini API $GeminiModel)" -ForegroundColor DarkCyan
} else {
    Write-Host '  Summarizer : off (local only)' -ForegroundColor DarkCyan
}
Write-Host '============================================================' -ForegroundColor Cyan

$argsList = @(
    $Cli, 'sync',
    '--mcp-url', "http://127.0.0.1:$McpPort/mcp",
    '--summarizer', $effSummarizer,
    '--agy-model', $AgyModel,
    '--gemini-model', $GeminiModel,
    '--max-summarize', "$MaxSummarize"
)
if ($scanStores) { $argsList += '--scan-stores' }
if ($AllMapped) { $argsList += '--all-mapped' }
if ($RetryFailed) { $argsList += '--retry-failed' }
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
