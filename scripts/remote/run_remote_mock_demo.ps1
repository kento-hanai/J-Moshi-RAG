param(
  [Parameter(Mandatory = $true)][string]$HostName,
  [Parameter(Mandatory = $true)][string]$RepoUrl,
  [string]$Branch = "main",
  [string]$Workdir = '$HOME/.cache/j-moshi-rag-runner',
  [string]$Query = "最近、不安で眠れません",
  [switch]$DryRun
)

$scriptPath = Join-Path $PSScriptRoot "..\remote_run.py"
$argsList = @(
  $scriptPath,
  "--host", $HostName,
  "--repo", $RepoUrl,
  "--branch", $Branch,
  "--mode", "mock-demo",
  "--workdir", $Workdir,
  "--query", $Query
)
if ($DryRun) { $argsList += "--dry-run" }
python @argsList
