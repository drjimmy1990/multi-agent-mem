[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)][int]$Port = 8766,
    [ValidateRange(1024, 65535)][int]$McpPort = 8765,
    [switch]$IncludePilot,
    [switch]$NoOpen,
    [switch]$ReadOnly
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
Write-Host '  Memory & Session Graph Explorer (On-Demand Launcher)' -ForegroundColor Cyan
Write-Host '============================================================' -ForegroundColor Cyan

# Quick check whether always-on MemPalace MCP is listening
$mcpUp = $false
try {
    $tcp = New-Object System.Net.Sockets.TcpClient
    $ar = $tcp.BeginConnect('127.0.0.1', $McpPort, $null, $null)
    if ($ar.AsyncWaitHandle.WaitOne(350, $false)) {
        $tcp.EndConnect($ar)
        $mcpUp = $true
    }
    $tcp.Close()
} catch {
    $mcpUp = $false
}

if ($mcpUp) {
    Write-Host "  MemPalace MCP (127.0.0.1:$McpPort): ONLINE" -ForegroundColor Green
} else {
    Write-Host "  MemPalace MCP (127.0.0.1:$McpPort): OFFLINE (Explorer will run in SQLite-only mode)" -ForegroundColor Yellow
}
Write-Host "  Graph Explorer URL : http://127.0.0.1:$Port/" -ForegroundColor White
Write-Host "  Visual Docs (EN/AR): http://127.0.0.1:$Port/docs" -ForegroundColor White
Write-Host '  Close this window (or press Ctrl+C) anytime to stop & free RAM.' -ForegroundColor DarkGray
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host ''

$argsList = @($Cli, 'serve-graph', '--host', '127.0.0.1', '--port', "$Port", '--mcp-url', "http://127.0.0.1:$McpPort/mcp")
if ($IncludePilot) { $argsList += '--include-pilot' }
if (-not $NoOpen) { $argsList += '--open' } else { $argsList += '--no-open' }
if ($ReadOnly) { $argsList += '--no-allow-sync' } else { $argsList += '--allow-sync' }

& $Py @argsList
exit $LASTEXITCODE
