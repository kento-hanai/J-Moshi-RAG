param(
  [Parameter(Mandatory = $true)][string]$HostName,
  [Parameter(Mandatory = $true)][string]$RepoUrl,
  [string]$Branch = "main",
  [string]$Workdir = '$HOME/.cache/j-moshi-rag-runner',
  [int]$Port = 5001,
  [string]$Provider = "mock",
  [switch]$DryRun
)

$scriptPath = Join-Path $PSScriptRoot "..\remote_run.py"
$argsList = @(
  $scriptPath,
  "--host", $HostName,
  "--repo", $RepoUrl,
  "--branch", $Branch,
  "--mode", "adapter-server",
  "--workdir", $Workdir,
  "--port", $Port,
  "--provider", $Provider
)
if ($DryRun) { $argsList += "--dry-run" }
python @argsList
