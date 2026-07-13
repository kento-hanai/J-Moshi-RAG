param(
    [string]$HostName = "hanai@endo-desktop",
    [string]$RepoUrl = "https://github.com/kento-hanai/J-Moshi-RAG.git",
    [string]$Branch = "main",
    [int]$RemoteJMoshiPort = 8998,
    [int]$LocalJMoshiPort = 18998,
    [int]$RagPort = 5010,
    [string]$PythonLauncher = "py -3.9"
)

$ErrorActionPreference = "Stop"

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptRoot
Set-Location $repoRoot

$jmoshiUrl = "http://localhost:$LocalJMoshiPort"
$integratedUrl = "http://localhost:$RagPort/jmoshi-rag"

Write-Host "J-Moshi + paper RAG full demo launcher"
Write-Host ""
Write-Host "This opens three PowerShell windows:"
Write-Host "  1. Remote J-Moshi server on $HostName"
Write-Host "  2. SSH tunnel localhost:$LocalJMoshiPort -> remote:$RemoteJMoshiPort"
Write-Host "  3. Local paper RAG server at localhost:$RagPort"
Write-Host ""
Write-Host "Enter the SSH password in the first two windows if asked."
Write-Host "After the servers are ready, open:"
Write-Host "  $integratedUrl"
Write-Host ""

$escapedRepoRoot = $repoRoot.Replace("'", "''")
$escapedHostName = $HostName.Replace("'", "''")
$escapedRepoUrl = $RepoUrl.Replace("'", "''")
$escapedBranch = $Branch.Replace("'", "''")
$escapedPythonLauncher = $PythonLauncher.Replace("'", "''")

$jmoshiCommand = @"
Set-Location '$escapedRepoRoot'
.\scripts\remote\run_remote_jmoshi_server.ps1 -HostName '$escapedHostName' -RepoUrl '$escapedRepoUrl' -Branch '$escapedBranch' -JMoshiPort $RemoteJMoshiPort -PythonLauncher '$escapedPythonLauncher'
Read-Host 'J-Moshi server stopped. Press Enter to close'
"@

$tunnelCommand = @"
Set-Location '$escapedRepoRoot'
ssh -N -L $LocalJMoshiPort`:127.0.0.1`:$RemoteJMoshiPort $escapedHostName
Read-Host 'SSH tunnel stopped. Press Enter to close'
"@

$ragCommand = @"
Set-Location '$escapedRepoRoot'
.\scripts\run_jmoshi_rag_integrated_demo.ps1 -Port $RagPort -JMoshiUrl '$jmoshiUrl' -PythonLauncher '$escapedPythonLauncher'
Read-Host 'RAG server stopped. Press Enter to close'
"@

Start-Process pwsh -ArgumentList @("-NoExit", "-Command", $jmoshiCommand)
Start-Sleep -Seconds 2
Start-Process pwsh -ArgumentList @("-NoExit", "-Command", $tunnelCommand)
Start-Sleep -Seconds 2
Start-Process pwsh -ArgumentList @("-NoExit", "-Command", $ragCommand)

Write-Host ""
Write-Host "When all three windows are running, check:"
Write-Host "  $PythonLauncher scripts\check_jmoshi_rag_integration.py --rag-url http://127.0.0.1:$RagPort --jmoshi-url $jmoshiUrl --wait 300 --interval 10"
Write-Host ""
Write-Host "Open:"
Write-Host "  $integratedUrl"
