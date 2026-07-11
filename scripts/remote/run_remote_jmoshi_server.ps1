param(
  [Parameter(Mandatory = $true)][string]$HostName,
  [Parameter(Mandatory = $true)][string]$RepoUrl,
  [string]$Branch = "main",
  [string]$Workdir = '$HOME/.cache/j-moshi-rag-runner',
  [string]$JMoshiVenv = '~/venvs/j-moshi',
  [string]$HfRepo = "nu-dialogue/j-moshi-ext",
  [int]$JMoshiPort = 8998,
  [string]$PythonLauncher = "py -3.9",
  [switch]$DryRun
)

$scriptPath = Join-Path $PSScriptRoot "..\remote_run.py"
$argsList = @(
  $scriptPath,
  "--host", $HostName,
  "--repo", $RepoUrl,
  "--branch", $Branch,
  "--mode", "jmoshi-server",
  "--workdir", $Workdir,
  "--jmoshi-venv", $JMoshiVenv,
  "--hf-repo", $HfRepo,
  "--jmoshi-port", $JMoshiPort
)
if ($DryRun) { $argsList += "--dry-run" }

$parts = $PythonLauncher.Split(" ", [System.StringSplitOptions]::RemoveEmptyEntries)
$exe = $parts[0]
$prefixArgs = @()
if ($parts.Length -gt 1) {
  $prefixArgs = $parts[1..($parts.Length - 1)]
}

& $exe @prefixArgs @argsList
