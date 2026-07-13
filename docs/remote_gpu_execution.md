# Remote GPU Execution

This project keeps editing and git operations on the local Windows machine, then
runs the pushed code on a remote GPU host over Tailscale SSH.

## Boundary

- Local PC: edit files, run tests, commit, and push.
- Remote GPU host: clone or pull the repository, create `.venv` at the repo root,
  run demos, start the mock adapter server, and inspect real J-Moshi/MoshiRAG
  readiness.
- `third_party/`: ignored by git. Clone it on the remote host only when needed.
- Tests never open SSH connections.

The default remote work directory is:

```text
$HOME/.cache/j-moshi-rag-runner
```

The remote repository clone is placed at:

```text
$HOME/.cache/j-moshi-rag-runner/repo
```

The virtual environment is placed at:

```text
$HOME/.cache/j-moshi-rag-runner/repo/.venv
```

## Prerequisites

On the remote GPU host, prepare these manually:

- Tailscale SSH access from the local PC
- `git`
- `python3` or `python`
- GPU/CUDA/PyTorch dependencies only when trying real J-Moshi or MoshiRAG

The bootstrap script does not run system package managers and does not use
administrator commands.

## Dry Run

Check the SSH command without contacting the remote host:

```powershell
python scripts/remote_run.py `
  --host your-tailscale-host `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode health `
  --dry-run
```

## Health Check

```powershell
.\scripts\remote\run_remote_health.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git `
  -Branch main
```

This clones or updates the remote worktree, creates `.venv` at the repo root,
checks imports, and runs a light pytest subset if pytest is installed.

## Mock Demo

```powershell
.\scripts\remote\run_remote_mock_demo.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git `
  -Query "最近、不安で眠れません"
```

This runs the same mock-first flow as the local demo. It does not load real
J-Moshi weights.

## Adapter Server

```powershell
.\scripts\remote\run_remote_adapter_server.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git `
  -Port 5001 `
  -Provider mock
```

The server binds to `0.0.0.0` on the remote host so that it can be reached over
the Tailscale address. With `provider=mock`, it does not call external APIs.

## Clone third_party On Remote

```powershell
.\scripts\remote\run_remote_clone_third_party.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git
```

This clones or updates:

- `third_party/j-moshi`
- `third_party/moshi-rag`

Those directories stay runtime-only and are not pushed from the local machine.

## Real J-Moshi Planning

```powershell
.\scripts\remote\run_remote_real_jmoshi_plan.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git
```

This prints environment checks such as GPU visibility, PyTorch importability,
and candidate commands. It does not download model weights and does not start
real J-Moshi.

## J-Moshi Runtime Venv

Keep two environments separate:

- `J-Moshi-RAG/.venv`: mock demos, adapter server, remote runner checks.
- `~/venvs/j-moshi`: real J-Moshi runtime with `moshi`, `torch`, CUDA, and GPU
  dependencies.

It is fine if `real-jmoshi-plan` prints `torch importable: False` for the
J-Moshi-RAG `.venv`. Real J-Moshi only needs torch inside the dedicated
`~/venvs/j-moshi` environment.

Default real J-Moshi settings:

```text
--jmoshi-venv ~/venvs/j-moshi
--hf-repo nu-dialogue/j-moshi-ext
--jmoshi-port 8998
```

Check the existing J-Moshi environment without starting the server:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-check
```

Or use the wrapper:

```powershell
.\scripts\remote\run_remote_jmoshi_check.ps1 `
  -HostName hanai@endo-desktop `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git `
  -Branch main
```

Start the real J-Moshi server in the foreground:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-server
```

Or use the wrapper:

```powershell
.\scripts\remote\run_remote_jmoshi_server.ps1 `
  -HostName hanai@endo-desktop `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git `
  -Branch main
```

`jmoshi-server` runs:

```bash
source ~/venvs/j-moshi/bin/activate
python -m moshi.server --hf-repo nu-dialogue/j-moshi-ext
```

This may download model files if they are not already present in the Hugging
Face cache. The process stays in the foreground; keep that PowerShell/SSH
session open.

## J-Moshi Tunnel

After `jmoshi-server` is running on `endo-desktop`, open another local
PowerShell and run:

```powershell
ssh -N -L 18998:127.0.0.1:8998 hanai@endo-desktop
```

Then open:

```text
http://localhost:18998
```

`ssh -N -L ...` only forwards the port. It does not start J-Moshi. Start the
server on `endo-desktop` first, then start the tunnel.

To print this reminder without opening an SSH connection:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-tunnel-help
```

Or:

```powershell
.\scripts\remote\show_jmoshi_tunnel_help.ps1 -HostName hanai@endo-desktop
```

## Recommended Real J-Moshi Order

1. Remote health:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode health
```

2. Mock demo:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode mock-demo `
  --query "最近、不安で眠れません"
```

3. J-Moshi check:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-check
```

4. Start J-Moshi server:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-server
```

5. In another PowerShell, start the SSH tunnel:

```powershell
ssh -N -L 18998:127.0.0.1:8998 hanai@endo-desktop
```

6. Open:

```text
http://localhost:18998
```

## Modes

`scripts/remote_run.py` supports these modes:

- `health`
- `mock-demo`
- `adapter-server`
- `real-jmoshi-plan`
- `clone-third-party`
- `jmoshi-check`
- `jmoshi-server`
- `jmoshi-tunnel-help`

Use `--dry-run` first whenever changing host, repository, branch, or workdir.

## MoshiRAG Research Direction

The current main goal is to reuse MoshiRAG's LLM reference backend and
asynchronous reference injection with a J-Moshi front-end. The in-repo
`LLMSearchBackend` is now mock, fallback, and comparison infrastructure.

Safe MoshiRAG checks:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-check
```

Check a dedicated MoshiRAG runtime venv:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-env-check `
  --moshirag-venv "~/venvs/moshi-rag"
```

If `~/venvs/moshi-rag` does not exist yet, create and prepare it manually on the
remote host. Do not install torch into `J-Moshi-RAG/.venv`.

Print the MoshiRAG startup plan:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-plan
```

Print the J-Moshi substitution plan:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-moshirag-plan
```

`moshirag-server` is guarded. It prints candidate commands unless
`--execute-real` is provided:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-server
```

Real execution can load models and download large Hugging Face files:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-server `
  --execute-real
```

Start the reference encoder first, in its own PowerShell/SSH session:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-reference-encoder `
  --moshirag-venv "~/venvs/moshi-rag" `
  --reference-port 8001 `
  --execute-real
```

Then start MoshiRAG front-end in another session:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-server `
  --moshirag-venv "~/venvs/moshi-rag" `
  --moshirag-port 8998 `
  --reference-port 8001 `
  --execute-real
```
