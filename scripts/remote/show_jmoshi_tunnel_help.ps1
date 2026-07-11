param(
  [string]$HostName = "hanai@endo-desktop",
  [string]$RepoUrl = "https://github.com/kento-hanai/J-Moshi-RAG.git",
  [string]$Branch = "main",
  [int]$JMoshiPort = 8998
)

$scriptPath = Join-Path $PSScriptRoot "..\remote_run.py"
python $scriptPath `
  --host $HostName `
  --repo $RepoUrl `
  --branch $Branch `
  --mode jmoshi-tunnel-help `
  --jmoshi-port $JMoshiPort
