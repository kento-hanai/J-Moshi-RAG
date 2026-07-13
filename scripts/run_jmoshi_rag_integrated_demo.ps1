param(
    [string]$HostAddress = "127.0.0.1",
    [int]$Port = 5010,
    [string]$JMoshiUrl = "http://localhost:18998",
    [string]$PythonLauncher = "py -3.9"
)

$ErrorActionPreference = "Stop"

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptRoot
Set-Location $repoRoot

Write-Host "Starting local paper RAG server for J-Moshi integration..."
Write-Host "J-Moshi UI URL: $JMoshiUrl"
Write-Host "Integrated UI: http://$HostAddress`:$Port/jmoshi-rag"
Write-Host ""
Write-Host "Before using this page, start real J-Moshi and the SSH tunnel:"
Write-Host "  .\scripts\remote\run_remote_jmoshi_server.ps1 -HostName hanai@endo-desktop -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git"
Write-Host "  ssh -N -L 18998:127.0.0.1:8998 hanai@endo-desktop"
Write-Host ""

$parts = $PythonLauncher.Split(" ", [System.StringSplitOptions]::RemoveEmptyEntries)
$exe = $parts[0]
$prefixArgs = @()
if ($parts.Length -gt 1) {
    $prefixArgs = $parts[1..($parts.Length - 1)]
}

& $exe @prefixArgs scripts\run_jmoshi_rag_prototype.py `
    --serve `
    --host $HostAddress `
    --port $Port `
    --jmoshi-url $JMoshiUrl
