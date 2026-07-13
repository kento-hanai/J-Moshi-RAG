#!/usr/bin/env bash
set -euo pipefail

WORKDIR="${HOME}/.cache/j-moshi-rag-runner"
BRANCH="main"
MODE=""
PROVIDER="mock"
PORT="5001"
QUERY="最近、不安で眠れません"
JMOSHI_VENV="${HOME}/venvs/j-moshi"
MOSHIRAG_VENV="${HOME}/venvs/moshi-rag"
HF_REPO="nu-dialogue/j-moshi-ext"
JMOSHI_PORT="8998"
MOSHIRAG_PORT="8998"
MOSHIRAG_BATCH_SIZE="1"
REFERENCE_PORT="8001"
REFERENCE_DEVICE="0"
TRANSLATION_GATEWAY_PORT="5011"
TRANSLATION_ASR_MODEL="small"
ASR_DEVICE="cpu"
ASR_COMPUTE_TYPE="int8"
INPUT_AUDIO="tests/fixtures/japanese_question.wav"
OUTPUT_AUDIO="artifacts/moshirag_input_en.wav"
ASR_PROVIDER="mock"
TRANSLATION_PROVIDER="mock"
TTS_PROVIDER="mock"
MOSHIRAG_ROOT="third_party/moshi-rag"
MOSHIRAG_PYTHON="${HOME}/venvs/moshi-rag/bin/python"
MOSHIRAG_OUTPUT_DIR="artifacts/roundtrip/moshirag"
MOSHIRAG_TIMEOUT="600"
KEEP_INTERMEDIATE="0"
LLM_BACKEND="openai-compatible"
REMOTE_LLM_BASE_URL="https://api.openai.com/v1"
REMOTE_LLM_MODEL_NAME="gpt-4o-mini"
LLM_API_KEY_ENV="OPENAI_API_KEY"
REMOTE_ENV_FILE="${HOME}/.j-moshi-rag.env"
EXECUTE_REAL="0"
CONFIRM_MODEL_DOWNLOAD="0"
REPO_URL=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --repo)
      REPO_URL="$2"
      shift 2
      ;;
    --branch)
      BRANCH="$2"
      shift 2
      ;;
    --mode)
      MODE="$2"
      shift 2
      ;;
    --workdir)
      WORKDIR="$2"
      shift 2
      ;;
    --provider)
      PROVIDER="$2"
      shift 2
      ;;
    --port)
      PORT="$2"
      shift 2
      ;;
    --query)
      QUERY="$2"
      shift 2
      ;;
    --jmoshi-venv)
      JMOSHI_VENV="$2"
      shift 2
      ;;
    --moshirag-venv)
      MOSHIRAG_VENV="$2"
      shift 2
      ;;
    --hf-repo)
      HF_REPO="$2"
      shift 2
      ;;
    --jmoshi-port)
      JMOSHI_PORT="$2"
      shift 2
      ;;
    --moshirag-port)
      MOSHIRAG_PORT="$2"
      shift 2
      ;;
    --moshirag-batch-size)
      MOSHIRAG_BATCH_SIZE="$2"
      shift 2
      ;;
    --reference-port)
      REFERENCE_PORT="$2"
      shift 2
      ;;
    --reference-device)
      REFERENCE_DEVICE="$2"
      shift 2
      ;;
    --translation-gateway-port)
      TRANSLATION_GATEWAY_PORT="$2"
      shift 2
      ;;
    --translation-asr-model)
      TRANSLATION_ASR_MODEL="$2"
      shift 2
      ;;
    --asr-device)
      ASR_DEVICE="$2"
      shift 2
      ;;
    --asr-compute-type)
      ASR_COMPUTE_TYPE="$2"
      shift 2
      ;;
    --input-audio)
      INPUT_AUDIO="$2"
      shift 2
      ;;
    --output-audio)
      OUTPUT_AUDIO="$2"
      shift 2
      ;;
    --asr-provider)
      ASR_PROVIDER="$2"
      shift 2
      ;;
    --translation-provider)
      TRANSLATION_PROVIDER="$2"
      shift 2
      ;;
    --tts-provider)
      TTS_PROVIDER="$2"
      shift 2
      ;;
    --moshirag-root)
      MOSHIRAG_ROOT="$2"
      shift 2
      ;;
    --moshirag-python)
      MOSHIRAG_PYTHON="$2"
      shift 2
      ;;
    --moshirag-output-dir)
      MOSHIRAG_OUTPUT_DIR="$2"
      shift 2
      ;;
    --moshirag-timeout)
      MOSHIRAG_TIMEOUT="$2"
      shift 2
      ;;
    --keep-intermediate)
      KEEP_INTERMEDIATE="1"
      shift
      ;;
    --llm-backend)
      LLM_BACKEND="$2"
      shift 2
      ;;
    --llm-base-url)
      REMOTE_LLM_BASE_URL="$2"
      shift 2
      ;;
    --llm-model-name)
      REMOTE_LLM_MODEL_NAME="$2"
      shift 2
      ;;
    --llm-api-key-env)
      LLM_API_KEY_ENV="$2"
      shift 2
      ;;
    --remote-env-file)
      REMOTE_ENV_FILE="$2"
      shift 2
      ;;
    --execute-real)
      EXECUTE_REAL="1"
      shift
      ;;
    --confirm-model-download)
      CONFIRM_MODEL_DOWNLOAD="1"
      shift
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [ -z "$REPO_URL" ]; then
  echo "--repo is required" >&2
  exit 2
fi

if [ -z "$MODE" ]; then
  echo "--mode is required" >&2
  exit 2
fi

case "$MODE" in
  health|mock-demo|adapter-server|real-jmoshi-plan|clone-third-party|jmoshi-check|jmoshi-server|jmoshi-tunnel-help|moshirag-check|moshirag-env-check|moshirag-reference-encoder|moshirag-server|moshirag-plan|jmoshi-moshirag-plan|jmoshi-moshirag-server|translated-moshirag-check|translated-moshirag-server|translated-moshirag-gateway|translation-audio-check|translation-audio-demo|moshirag-audio-plan|translation-real-check|moshirag-folder-check|moshirag-roundtrip-plan|moshirag-roundtrip-demo|install-audio-deps|install-asr-deps|install-dev-deps)
    ;;
  *)
    echo "Unsupported mode: $MODE" >&2
    exit 2
    ;;
esac

echo "[remote] workdir=$WORKDIR"
mkdir -p "$WORKDIR"
REPO_DIR="$WORKDIR/repo"

if [ ! -d "$REPO_DIR/.git" ]; then
  echo "[remote] cloning $REPO_URL"
  git clone --branch "$BRANCH" "$REPO_URL" "$REPO_DIR"
else
  echo "[remote] updating existing clone"
  git -C "$REPO_DIR" fetch origin "$BRANCH"
  git -C "$REPO_DIR" checkout "$BRANCH"
  git -C "$REPO_DIR" pull --ff-only origin "$BRANCH"
fi

cd "$REPO_DIR"

if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "No python3/python command found on remote host." >&2
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "[remote] creating .venv"
  "$PYTHON_BIN" -m venv .venv
fi

VENV_PY=".venv/bin/python"
if [ ! -x "$VENV_PY" ]; then
  echo "Virtual environment python not found at $VENV_PY" >&2
  exit 1
fi

echo "[remote] python=$($VENV_PY --version 2>&1)"

install_optional_deps() {
  if [ -f "requirements.txt" ]; then
    echo "[remote] installing requirements.txt"
    if ! "$VENV_PY" -m pip install -r requirements.txt; then
      echo "Dependency install failed from requirements.txt. Check Python version, wheel availability, and network access." >&2
      return 1
    fi
  elif [ -f "pyproject.toml" ]; then
    echo "[remote] installing project metadata from pyproject.toml"
    if ! "$VENV_PY" -m pip install -e .; then
      echo "Dependency install failed from pyproject.toml. Check Python version, build backend, and network access." >&2
      return 1
    fi
  else
    echo "[remote] no requirements.txt or pyproject.toml; skipping dependency install"
  fi
}

install_optional_deps || true

export PYTHONPATH="$REPO_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

run_import_check() {
  "$VENV_PY" - <<'PY'
from j_moshi_rag import LLMSearchBackend, MockLLMSearchProvider, MoshiRAGAdapter
backend = LLMSearchBackend(provider=MockLLMSearchProvider(), retrieve_after_turn=1)
adapter = MoshiRAGAdapter(backend)
print("[remote] import check:", adapter.health())
PY
}

expand_user_path() {
  case "$1" in
    "~")
      printf '%s\n' "$HOME"
      ;;
    "~/"*)
      printf '%s/%s\n' "$HOME" "${1#~/}"
      ;;
    *)
      printf '%s\n' "$1"
      ;;
  esac
}

JMOSHI_VENV="$(expand_user_path "$JMOSHI_VENV")"
JMOSHI_VENV_ACTIVATE="$JMOSHI_VENV/bin/activate"
MOSHIRAG_VENV="$(expand_user_path "$MOSHIRAG_VENV")"
MOSHIRAG_VENV_ACTIVATE="$MOSHIRAG_VENV/bin/activate"
REMOTE_ENV_FILE="$(expand_user_path "$REMOTE_ENV_FILE")"

source_optional_remote_env_file() {
  if [ -f "$REMOTE_ENV_FILE" ]; then
    echo "[remote] loading env file: $REMOTE_ENV_FILE"
    set -a
    # shellcheck disable=SC1090
    source "$REMOTE_ENV_FILE"
    set +a
  else
    echo "[remote] env file not found, continuing without it: $REMOTE_ENV_FILE"
  fi
}

source_optional_remote_env_file

check_jmoshi_port() {
  echo "[remote] checking J-Moshi port $JMOSHI_PORT"
  if command -v ss >/dev/null 2>&1; then
    ss -tlnp | grep ":${JMOSHI_PORT}" || true
  else
    echo "[remote] ss command not found; skipping port check"
  fi
}

jmoshi_port_is_listening() {
  if command -v ss >/dev/null 2>&1; then
    ss -tln | grep -q ":${JMOSHI_PORT}"
    return $?
  fi
  return 1
}

check_existing_jmoshi_server() {
  if ! jmoshi_port_is_listening; then
    return 1
  fi

  echo "[remote] J-Moshi port $JMOSHI_PORT is already in use; checking existing server health"
  if command -v curl >/dev/null 2>&1; then
    if curl -fsS --max-time 5 "http://127.0.0.1:${JMOSHI_PORT}/api/health"; then
      echo
      echo "[remote] existing J-Moshi server is healthy; reusing it instead of starting another copy"
      echo "[remote] open an SSH tunnel from local: ssh -N -L 18998:127.0.0.1:${JMOSHI_PORT} <user>@<remote-host>"
      return 0
    fi
    echo "[remote] /api/health did not return ok; checking web UI root"
    if curl -fsS --max-time 5 "http://127.0.0.1:${JMOSHI_PORT}/" >/dev/null; then
      echo "[remote] existing J-Moshi web UI is reachable; reusing it instead of starting another copy"
      echo "[remote] open an SSH tunnel from local: ssh -N -L 18998:127.0.0.1:${JMOSHI_PORT} <user>@<remote-host>"
      return 0
    fi
    echo "[remote] port is occupied, but neither /api/health nor / returned ok" >&2
  else
    echo "[remote] curl command not found; cannot verify existing server health" >&2
  fi

  echo "[remote] refusing to start another J-Moshi server on occupied port ${JMOSHI_PORT} to avoid CUDA OOM" >&2
  return 2
}

activate_jmoshi_venv() {
  if [ ! -f "$JMOSHI_VENV_ACTIVATE" ]; then
    echo "J-Moshi venv activate script not found: $JMOSHI_VENV_ACTIVATE" >&2
    exit 1
  fi
  # shellcheck disable=SC1090
  source "$JMOSHI_VENV_ACTIVATE"
}

activate_moshirag_venv() {
  if [ ! -f "$MOSHIRAG_VENV_ACTIVATE" ]; then
    echo "MoshiRAG venv activate script not found: $MOSHIRAG_VENV_ACTIVATE" >&2
    echo "Create it manually on the remote host, for example: python3 -m venv $MOSHIRAG_VENV" >&2
    exit 1
  fi
  # shellcheck disable=SC1090
  source "$MOSHIRAG_VENV_ACTIVATE"
}

check_moshirag_python_env() {
  echo "[remote] moshirag_venv=$MOSHIRAG_VENV"
  activate_moshirag_venv
  python -V
  which python
  python - <<'PY'
import importlib.util
mods = ["torch", "moshi", "fastapi", "uvicorn", "safetensors", "openai", "httpx"]
for name in mods:
    print(f"{name} importable:", importlib.util.find_spec(name) is not None)
if importlib.util.find_spec("torch") is not None:
    import torch
    print("torch", torch.__version__)
    print("cuda", torch.cuda.is_available())
    print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no cuda")
PY
}

check_moshirag_hf_access() {
  echo "[remote] checking Hugging Face access for MoshiRAG reference encoder tokenizer"
  python - <<'PY'
import sys
from huggingface_hub import hf_hub_download
from huggingface_hub.errors import GatedRepoError, RepositoryNotFoundError

repo = "meta-llama/Llama-3.2-3B-Instruct"
try:
    hf_hub_download(repo_id=repo, filename="config.json")
except (GatedRepoError, RepositoryNotFoundError) as exc:
    print(f"[remote] cannot access gated Hugging Face repo: {repo}", file=sys.stderr)
    print("[remote] Request access on Hugging Face, then login on the remote host:", file=sys.stderr)
    print("  source ~/venvs/moshi-rag/bin/activate", file=sys.stderr)
    print("  huggingface-cli login", file=sys.stderr)
    print("[remote] Or export HF_TOKEN before launching this mode.", file=sys.stderr)
    raise SystemExit(3) from exc
except Exception as exc:
    print(f"[remote] Hugging Face access check failed: {exc}", file=sys.stderr)
    raise SystemExit(3) from exc
else:
    print(f"[remote] Hugging Face gated repo access ok: {repo}")
PY
}

download_hf_file() {
  local repo_id="$1"
  local filename="$2"
  python - "$repo_id" "$filename" <<'PY'
import sys
from huggingface_hub import hf_hub_download

repo_id = sys.argv[1]
filename = sys.argv[2]
print(hf_hub_download(repo_id=repo_id, filename=filename))
PY
}

run_checked_moshi_server() {
  python - "$@" <<'PY'
import copy

import torch
from moshi import server
from moshi.models import MimiModel, loaders

original_get_moshi = loaders.CheckpointInfo.get_moshi

def checked_get_moshi(checkpoint, *args, **kwargs):
    model = original_get_moshi(checkpoint, *args, **kwargs)
    meta_tensors = [
        f"parameter {name} shape={tuple(value.shape)}"
        for name, value in model.named_parameters()
        if value.device.type == "meta"
    ]
    meta_tensors.extend(
        f"buffer {name} shape={tuple(value.shape)}"
        for name, value in model.named_buffers()
        if value.device.type == "meta"
    )
    if meta_tensors:
        details = "\n".join(meta_tensors[:100])
        raise RuntimeError(
            f"J-Moshi checkpoint left {len(meta_tensors)} meta tensors in the "
            f"MoshiRAG runtime.\n{details}"
        )
    print("[hybrid-check] all Moshi parameters and buffers are materialized")
    return model

loaders.CheckpointInfo.get_moshi = checked_get_moshi

def cpu_mimi_deepcopy(value, memo=None):
    if not isinstance(value, MimiModel):
        return copy.deepcopy(value, memo)
    try:
        source_device = next(value.parameters()).device
    except StopIteration:
        return copy.deepcopy(value, memo)
    if source_device.type != "cuda":
        return copy.deepcopy(value, memo)

    # ServerState keeps this copy exclusively for per-session local STT. Build
    # it on CPU without temporarily holding two complete Mimi models on CUDA.
    value.to("cpu")
    torch.cuda.empty_cache()
    try:
        result = copy.deepcopy(value, memo)
    finally:
        value.to(source_device)
    print("[hybrid-check] local STT Mimi copy placed on CPU")
    return result

server.deepcopy = cpu_mimi_deepcopy
with torch.no_grad():
    server.main()
PY
}

create_jmoshi_moshirag_config() {
  local source_config="$1"
  local output_config="$2"
  python - "$source_config" "$output_config" <<'PY'
import json
import sys
from pathlib import Path

source = Path(sys.argv[1])
output = Path(sys.argv[2])
config = json.loads(source.read_text(encoding="utf-8"))

# J-Moshi has no trained first_speaker conditioner. Reference conditioning is
# provided by the separate encoder service and remains enabled.
conditioners = config.get("conditioners", {})
conditioners.pop("first_speaker", None)
fuser = config.get("fuser", {})
for mode in ("sum", "streaming_sum", "prepend", "cross"):
    values = fuser.get(mode)
    if isinstance(values, list):
        fuser[mode] = [value for value in values if value != "first_speaker"]

output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(output)
PY
}

if [[ "$MOSHIRAG_ROOT" = /* ]]; then
  MOSHIRAG_DIR="$MOSHIRAG_ROOT"
else
  MOSHIRAG_DIR="$REPO_DIR/$MOSHIRAG_ROOT"
fi

check_port() {
  local port="$1"
  echo "[remote] checking port $port"
  if command -v ss >/dev/null 2>&1; then
    ss -tlnp | grep ":${port}" || true
  else
    echo "[remote] ss command not found; skipping port check"
  fi
}

reference_encoder_is_healthy() {
  command -v curl >/dev/null 2>&1 && \
    curl -fsS --max-time 5 "http://127.0.0.1:${REFERENCE_PORT}/health" >/dev/null
}

reference_port_is_listening() {
  command -v ss >/dev/null 2>&1 && ss -tln | grep -q ":${REFERENCE_PORT}"
}

print_moshirag_candidates() {
  echo "[remote] MoshiRAG directory: $MOSHIRAG_DIR"
  test -d "$MOSHIRAG_DIR" && echo "[remote] third_party/moshi-rag exists" || echo "[remote] third_party/moshi-rag missing"
  test -f "$MOSHIRAG_DIR/README.md" && echo "[remote] found README.md"
  test -f "$MOSHIRAG_DIR/moshi/moshi/server.py" && echo "[remote] found Python front-end server: moshi/moshi/server.py"
  test -f "$MOSHIRAG_DIR/moshi/moshi/server_conditioner.py" && echo "[remote] found reference encoder: moshi/moshi/server_conditioner.py"
  test -f "$MOSHIRAG_DIR/moshi/moshi/reference/llm_reference_generator.py" && echo "[remote] found LLM reference generator"
  test -f "$MOSHIRAG_DIR/rust/moshi-backend/src/rag_manager.rs" && echo "[remote] found Rust RAG manager"
  test -f "$MOSHIRAG_DIR/rust/moshi-backend/src/rag_retrieval.rs" && echo "[remote] found Rust retrieval backend config"
  test -f "$MOSHIRAG_DIR/rust/moshi-backend/config.json" && echo "[remote] found Rust backend config"
  test -f "$MOSHIRAG_DIR/configs/moshirag.json" && echo "[remote] found PyTorch RAG config"
}

print_moshirag_env() {
  echo "[remote] Required MoshiRAG env candidates:"
  echo "REFERENCE_ENCODER_URL=http://127.0.0.1:${REFERENCE_PORT}"
  echo "LLM_BASE_URL=${REMOTE_LLM_BASE_URL}"
  echo "LLM_API_KEY=\${${LLM_API_KEY_ENV}}"
  echo "LLM_MODEL_NAME=${REMOTE_LLM_MODEL_NAME}"
  echo "MOSHI_RETRIEVAL_LLMS_JSON=<optional multi-backend JSON>"
  echo "STT_URL=wss://eu.api.gradium.ai/api/speech/asr"
  echo "STT_API_KEY=<required only with --gradium-stt>"
}

print_moshirag_commands() {
  echo "[remote] Candidate reference encoder command:"
  echo "python -m moshi.server_conditioner \\"
  echo "  --config hf://kyutai/moshika-rag-pytorch-bf16/config.json \\"
  echo "  --moshi-weight hf://kyutai/moshika-rag-pytorch-bf16/model.safetensors \\"
  echo "  --cuda-device 0 \\"
  echo "  --conditioner reference_with_time \\"
  echo "  --port ${REFERENCE_PORT}"
  echo
  echo "[remote] Candidate MoshiRAG front-end command:"
  echo "REFERENCE_ENCODER_URL=http://127.0.0.1:${REFERENCE_PORT} \\"
  echo "LLM_BASE_URL=${REMOTE_LLM_BASE_URL} \\"
  echo "LLM_API_KEY=\${${LLM_API_KEY_ENV}} \\"
  echo "LLM_MODEL_NAME=${REMOTE_LLM_MODEL_NAME} \\"
  echo "python -m moshi.server \\"
  echo "  --host 0.0.0.0 \\"
  echo "  --port ${MOSHIRAG_PORT} \\"
  echo "  --hf-repo kyutai/moshika-rag-pytorch-bf16 \\"
  echo "  --init-active-speaker model"
  echo
  echo "[remote] Candidate Rust backend command:"
  echo "cd third_party/moshi-rag/rust"
  echo "LLM_BASE_URL=${REMOTE_LLM_BASE_URL} LLM_API_KEY=\${${LLM_API_KEY_ENV}} LLM_MODEL_NAME=${REMOTE_LLM_MODEL_NAME} \\"
  echo "cargo run --features cuda --bin moshi-backend -r -- --config moshi-backend/config.json standalone"
}

print_jmoshi_moshirag_plan() {
  echo "[remote] J-Moshi x MoshiRAG integration plan"
  echo "[remote] MoshiRAG front-end loader candidates:"
  echo "  - Python: moshi/moshi/server.py --hf-repo defaults to kyutai/moshika-rag-pytorch-bf16"
  echo "  - Python model loading: moshi/moshi/inference_utils/utils.py load_models()"
  echo "  - HF resolution: moshi/moshi/models/loaders.py CheckpointInfo.from_hf_repo()"
  echo "  - Reference encoder: moshi/moshi/server_conditioner.py conditioner reference_with_time"
  echo "  - RAG trigger path: Channel sees lm_model.rag_token_id and starts RAGManager.trigger()"
  echo "[remote] J-Moshi standalone command already known:"
  echo "  python -m moshi.server --hf-repo ${HF_REPO}"
  echo "[remote] First unsafe experiment candidate, only after MoshiRAG default works:"
  echo "  python -m moshi.server --hf-repo ${HF_REPO} --port ${MOSHIRAG_PORT}"
  echo "[remote] Main risks:"
  echo "  - J-Moshi config may not define rag_token_id=4 or reference_with_time conditioner"
  echo "  - reference_with_time ARC encoder outputs must match LM dim, fuser, tokenizer, and training distribution"
  echo "  - no additional training may fail even if model files load"
}

case "$MODE" in
  health)
    echo "[remote] mode=health"
    uname -a || true
    "$VENV_PY" --version
    git --version
    pwd
    git branch --show-current
    test -d src/j_moshi_rag && echo "[remote] found src/j_moshi_rag"
    test -f scripts/run_moshi_rag_adapter_server.py && echo "[remote] found adapter server script"
    run_import_check
    if "$VENV_PY" -m pytest --version >/dev/null 2>&1; then
      "$VENV_PY" -m pytest tests/test_llm_search_backend.py tests/test_moshi_rag_adapter.py
    else
      echo "[remote] pytest not installed; import check completed"
    fi
    ;;
  mock-demo)
    echo "[remote] mode=mock-demo"
    "$VENV_PY" scripts/run_moshi_rag_llm_search_demo.py --query "$QUERY" --provider mock
    ;;
  adapter-server)
    echo "[remote] mode=adapter-server host=0.0.0.0 port=$PORT provider=$PROVIDER"
    "$VENV_PY" scripts/run_moshi_rag_adapter_server.py --host 0.0.0.0 --port "$PORT" --provider "$PROVIDER"
    ;;
  real-jmoshi-plan)
    echo "[remote] mode=real-jmoshi-plan"
    uname -a || true
    "$VENV_PY" --version
    git --version
    if command -v nvidia-smi >/dev/null 2>&1; then
      nvidia-smi || true
    else
      echo "[remote] nvidia-smi not found"
    fi
    "$VENV_PY" - <<'PY'
import importlib.util
print("[remote] torch importable:", importlib.util.find_spec("torch") is not None)
if importlib.util.find_spec("torch") is not None:
    import torch
    print("[remote] torch.cuda.is_available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("[remote] gpu:", torch.cuda.get_device_name(0))
PY
    test -d third_party/j-moshi && echo "[remote] third_party/j-moshi exists" || echo "[remote] third_party/j-moshi missing"
    test -d third_party/moshi-rag && echo "[remote] third_party/moshi-rag exists" || echo "[remote] third_party/moshi-rag missing"
    echo "[remote] candidate J-Moshi command:"
    echo "python -m moshi.server --hf-repo nu-dialogue/j-moshi-ext"
    echo "[remote] candidate MoshiRAG reference LLM env:"
    echo "LLM_BASE_URL=${REMOTE_LLM_BASE_URL}"
    echo "LLM_MODEL_NAME=${REMOTE_LLM_MODEL_NAME}"
    echo "LLM_API_KEY=\${${LLM_API_KEY_ENV}}"
    echo "[remote] candidate reference encoder command is documented in docs/moshi_rag_backend_interface.md"
    ;;
  clone-third-party)
    echo "[remote] mode=clone-third-party"
    mkdir -p third_party
    if [ ! -d third_party/j-moshi/.git ]; then
      git clone https://github.com/nu-dialogue/j-moshi.git third_party/j-moshi
    else
      git -C third_party/j-moshi pull --ff-only
    fi
    if [ ! -d third_party/moshi-rag/.git ]; then
      git clone https://github.com/kyutai-labs/moshi-rag.git third_party/moshi-rag
    else
      git -C third_party/moshi-rag pull --ff-only
    fi
    echo "[remote] third_party clone/update complete"
    ;;
  jmoshi-check)
    echo "[remote] mode=jmoshi-check"
    echo "[remote] jmoshi_venv=$JMOSHI_VENV"
    echo "[remote] hf_repo=$HF_REPO"
    echo "[remote] jmoshi_port=$JMOSHI_PORT"
    activate_jmoshi_venv
    python -V
    which python
    python - <<'PY'
import torch
print("torch", torch.__version__)
print("cuda", torch.cuda.is_available())
print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no cuda")
PY
    python - <<'PY'
import moshi
print("moshi import ok")
PY
    check_jmoshi_port
    ;;
  jmoshi-server)
    echo "[remote] mode=jmoshi-server"
    echo "[remote] jmoshi_venv=$JMOSHI_VENV"
    echo "[remote] hf_repo=$HF_REPO"
    echo "[remote] jmoshi_port=$JMOSHI_PORT"
    if command -v nvidia-smi >/dev/null 2>&1; then
      nvidia-smi || true
    else
      echo "[remote] nvidia-smi not found"
    fi
    check_jmoshi_port
    if check_existing_jmoshi_server; then
      exit 0
    else
      existing_status=$?
      if [ "$existing_status" = "2" ]; then
        exit 1
      fi
    fi
    activate_jmoshi_venv
    python -V
    which python
    echo "[remote] starting J-Moshi server in foreground"
    echo "[remote] this may download model files depending on the Hugging Face cache state"
    python -m moshi.server --hf-repo "$HF_REPO"
    ;;
  jmoshi-tunnel-help)
    echo "[remote] mode=jmoshi-tunnel-help"
    echo "Run this in another local PowerShell after jmoshi-server is running:"
    echo
    echo "ssh -N -L 18998:127.0.0.1:${JMOSHI_PORT} <user>@<remote-host>"
    echo
    echo "Then open:"
    echo
    echo "http://localhost:18998"
    ;;
  moshirag-check)
    echo "[remote] mode=moshirag-check"
    uname -a || true
    "$VENV_PY" --version
    if command -v nvidia-smi >/dev/null 2>&1; then
      nvidia-smi || true
    else
      echo "[remote] nvidia-smi not found"
    fi
    "$VENV_PY" - <<'PY'
import importlib.util
print("[remote] torch importable in J-Moshi-RAG .venv:", importlib.util.find_spec("torch") is not None)
if importlib.util.find_spec("torch") is not None:
    import torch
    print("[remote] torch", torch.__version__)
    print("[remote] cuda", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("[remote] gpu", torch.cuda.get_device_name(0))
PY
    print_moshirag_candidates
    print_moshirag_env
    print_moshirag_commands
    check_port "$MOSHIRAG_PORT"
    check_port "$REFERENCE_PORT"
    ;;
  moshirag-plan)
    echo "[remote] mode=moshirag-plan"
    echo "[remote] Goal: run MoshiRAG default first, then test J-Moshi front-end substitution."
    print_moshirag_candidates
    print_moshirag_env
    print_moshirag_commands
    echo
    echo "[remote] Ports:"
    echo "  - MoshiRAG/J-Moshi UI: ${MOSHIRAG_PORT}"
    echo "  - reference encoder: ${REFERENCE_PORT}"
    echo "  - local mock adapter/reference LLM demo: 5001"
    echo "  - candidate local vLLM reference backend: 8002"
    echo
    echo "[remote] SSH tunnel candidates:"
    echo "ssh -N -L 18998:127.0.0.1:${MOSHIRAG_PORT} <user>@<remote-host>"
    echo "ssh -N -L ${REFERENCE_PORT}:127.0.0.1:${REFERENCE_PORT} <user>@<remote-host>"
    echo
    echo "[remote] Startup order:"
    echo "  1. Start OpenAI-compatible LLM reference backend (${LLM_BACKEND})."
    echo "  2. Start reference encoder on ${REFERENCE_PORT}."
    echo "  3. Start MoshiRAG front-end on ${MOSHIRAG_PORT}."
    echo "  4. Open SSH tunnel to ${MOSHIRAG_PORT} and use http://localhost:18998."
    ;;
  moshirag-env-check)
    echo "[remote] mode=moshirag-env-check"
    print_moshirag_candidates
    check_moshirag_python_env
    check_port "$MOSHIRAG_PORT"
    check_port "$REFERENCE_PORT"
    ;;
  moshirag-reference-encoder)
    echo "[remote] mode=moshirag-reference-encoder"
    echo "[remote] This mode can load reference encoder weights and may download large files."
    print_moshirag_candidates
    check_port "$REFERENCE_PORT"
    if reference_encoder_is_healthy; then
      echo "[remote] existing MoshiRAG reference encoder is healthy on port ${REFERENCE_PORT}; reusing it"
      exit 0
    fi
    if reference_port_is_listening; then
      echo "[remote] port ${REFERENCE_PORT} is occupied but its /health endpoint is not responding" >&2
      echo "[remote] inspect the existing process before restarting it; refusing to load a duplicate encoder" >&2
      exit 2
    fi
    if [ "$EXECUTE_REAL" != "1" ]; then
      echo "[remote] Not executing reference encoder because --execute-real was not provided."
      echo "[remote] Candidate command:"
      echo "python -m moshi.server_conditioner --config hf://kyutai/moshika-rag-pytorch-bf16/config.json --moshi-weight hf://kyutai/moshika-rag-pytorch-bf16/model.safetensors --cuda-device ${REFERENCE_DEVICE} --conditioner reference_with_time --port ${REFERENCE_PORT}"
      exit 0
    fi
    if [ ! -d "$MOSHIRAG_DIR" ]; then
      echo "third_party/moshi-rag is missing. Run clone-third-party first." >&2
      exit 1
    fi
    activate_moshirag_venv
    check_moshirag_hf_access
    export PYTHONPATH="$MOSHIRAG_DIR/moshi${PYTHONPATH:+:$PYTHONPATH}"
    echo "[remote] starting MoshiRAG reference encoder in foreground on ${REFERENCE_DEVICE}"
    python -m moshi.server_conditioner \
      --config hf://kyutai/moshika-rag-pytorch-bf16/config.json \
      --moshi-weight hf://kyutai/moshika-rag-pytorch-bf16/model.safetensors \
      --cuda-device "$REFERENCE_DEVICE" \
      --conditioner reference_with_time \
      --port "$REFERENCE_PORT"
    ;;
  moshirag-server)
    echo "[remote] mode=moshirag-server"
    echo "[remote] This mode can load real MoshiRAG models and may download large files."
    print_moshirag_candidates
    print_moshirag_commands
    if [ "$EXECUTE_REAL" != "1" ]; then
      echo "[remote] Not executing real MoshiRAG because --execute-real was not provided."
      echo "[remote] Re-run with --execute-real only after dependency, GPU, HF cache, reference encoder, and LLM backend are ready."
      exit 0
    fi
    if [ ! -d "$MOSHIRAG_DIR" ]; then
      echo "third_party/moshi-rag is missing. Run clone-third-party first." >&2
      exit 1
    fi
    echo "[remote] executing experimental MoshiRAG Python front-end"
    echo "[remote] Ensure the reference encoder is already running at http://127.0.0.1:${REFERENCE_PORT}"
    activate_moshirag_venv
    export PYTHONPATH="$MOSHIRAG_DIR/moshi${PYTHONPATH:+:$PYTHONPATH}"
    export REFERENCE_ENCODER_URL="${REFERENCE_ENCODER_URL:-http://127.0.0.1:${REFERENCE_PORT}}"
    export LLM_BASE_URL="${LLM_BASE_URL:-$REMOTE_LLM_BASE_URL}"
    export LLM_MODEL_NAME="${LLM_MODEL_NAME:-$REMOTE_LLM_MODEL_NAME}"
    if [ -z "${LLM_API_KEY:-}" ]; then
      export LLM_API_KEY="${!LLM_API_KEY_ENV:-}"
    fi
    if [ -z "${LLM_API_KEY:-}" ]; then
      case "$LLM_BASE_URL" in
        http://127.0.0.1:*|http://localhost:*)
          export LLM_API_KEY="dummy"
          ;;
        *)
          echo "${LLM_API_KEY_ENV} is required for remote LLM API access." >&2
          echo "Create $REMOTE_ENV_FILE with: export ${LLM_API_KEY_ENV}=<your-api-key>" >&2
          exit 1
          ;;
      esac
    fi
    if [ -z "$LLM_MODEL_NAME" ]; then
      echo "LLM_MODEL_NAME is required for real MoshiRAG reference generation." >&2
      exit 1
    fi
    echo "[remote] LLM_BASE_URL=$LLM_BASE_URL"
    echo "[remote] LLM_MODEL_NAME=$LLM_MODEL_NAME"
    echo "[remote] LLM_API_KEY loaded from ${LLM_API_KEY_ENV}: yes"
    python -m moshi.server \
      --host 0.0.0.0 \
      --port "$MOSHIRAG_PORT" \
      --hf-repo kyutai/moshika-rag-pytorch-bf16 \
      --batch-size "$MOSHIRAG_BATCH_SIZE" \
      --init-active-speaker model
    ;;
  jmoshi-moshirag-plan)
    echo "[remote] mode=jmoshi-moshirag-plan"
    print_moshirag_candidates
    print_jmoshi_moshirag_plan
    ;;
  jmoshi-moshirag-server)
    echo "[remote] mode=jmoshi-moshirag-server"
    echo "[remote] EXPERIMENTAL: MoshiRAG runtime with J-Moshi weights and tokenizer."
    echo "[remote] J-Moshi was not trained with MoshiRAG reference conditioning; output quality is not guaranteed."
    print_moshirag_candidates
    echo "[remote] Hybrid candidate command:"
    echo "python -m moshi.server --hf-repo ${HF_REPO} --config configs/moshirag.json --port ${MOSHIRAG_PORT}"
    if [ "$EXECUTE_REAL" != "1" ]; then
      echo "[remote] Not executing the hybrid server because --execute-real was not provided."
      exit 0
    fi
    if [ ! -d "$MOSHIRAG_DIR" ]; then
      echo "third_party/moshi-rag is missing. Run clone-third-party first." >&2
      exit 1
    fi
    activate_moshirag_venv
    export PYTHONPATH="$MOSHIRAG_DIR/moshi${PYTHONPATH:+:$PYTHONPATH}"
    export NO_CUDA_GRAPH="${NO_CUDA_GRAPH:-1}"
    export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"
    export REFERENCE_ENCODER_URL="${REFERENCE_ENCODER_URL:-http://127.0.0.1:${REFERENCE_PORT}}"
    export LLM_BASE_URL="${LLM_BASE_URL:-$REMOTE_LLM_BASE_URL}"
    export LLM_MODEL_NAME="${LLM_MODEL_NAME:-$REMOTE_LLM_MODEL_NAME}"
    if [ -z "${LLM_API_KEY:-}" ]; then
      export LLM_API_KEY="${!LLM_API_KEY_ENV:-}"
    fi
    if [ -z "${LLM_API_KEY:-}" ]; then
      case "$LLM_BASE_URL" in
        http://127.0.0.1:*|http://localhost:*) export LLM_API_KEY="dummy" ;;
        *)
          echo "${LLM_API_KEY_ENV} is required for remote LLM API access." >&2
          exit 1
          ;;
      esac
    fi
    echo "[remote] starting hybrid J-Moshi x MoshiRAG server in foreground"
    echo "[remote] J-Moshi repo=$HF_REPO"
    echo "[remote] MoshiRAG batch size=$MOSHIRAG_BATCH_SIZE"
    echo "[remote] CUDA graphs disabled for 32 GB single-GPU compatibility: $NO_CUDA_GRAPH"
    MOSHIRAG_BASE_CONFIG_PATH="$MOSHIRAG_DIR/configs/moshirag.json"
    if [ ! -f "$MOSHIRAG_BASE_CONFIG_PATH" ]; then
      echo "MoshiRAG runtime config not found: $MOSHIRAG_BASE_CONFIG_PATH" >&2
      exit 1
    fi
    MOSHIRAG_CONFIG_PATH="$WORKDIR/jmoshi-moshirag-config.json"
    create_jmoshi_moshirag_config "$MOSHIRAG_BASE_CONFIG_PATH" "$MOSHIRAG_CONFIG_PATH" >/dev/null
    echo "[remote] resolved MoshiRAG config=$MOSHIRAG_CONFIG_PATH"
    echo "[remote] disabled unsupported conditioner: first_speaker"
    run_checked_moshi_server \
      --host 0.0.0.0 \
      --port "$MOSHIRAG_PORT" \
      --hf-repo "$HF_REPO" \
      --config "$MOSHIRAG_CONFIG_PATH" \
      --batch-size "$MOSHIRAG_BATCH_SIZE" \
      --init-active-speaker model
    ;;
  translated-moshirag-check)
    echo "[remote] mode=translated-moshirag-check"
    activate_moshirag_venv
    export PYTHONPATH="$REPO_DIR/src:$MOSHIRAG_DIR/moshi${PYTHONPATH:+:$PYTHONPATH}"
    python - <<'PY'
import importlib.util

for name in ["aiohttp", "fastapi", "uvicorn", "sphn", "faster_whisper", "transformers"]:
    print(f"[remote] {name} importable: {importlib.util.find_spec(name) is not None}")
PY
    echo "[remote] MoshiRAG health:"
    curl -fsS --max-time 5 "http://127.0.0.1:${MOSHIRAG_PORT}/api/health" || true
    echo
    echo "[remote] reference encoder health:"
    curl -fsS --max-time 5 "http://127.0.0.1:${REFERENCE_PORT}/health" || true
    echo
    echo "[remote] gateway port=${TRANSLATION_GATEWAY_PORT}, ASR model=${TRANSLATION_ASR_MODEL}"
    ;;
  translated-moshirag-server)
    echo "[remote] mode=translated-moshirag-server"
    echo "[remote] Runs the trained English MoshiRAG front-end; model downloads require --execute-real."
    if [ "$EXECUTE_REAL" != "1" ]; then
      echo "[remote] Not loading the real MoshiRAG model without --execute-real."
      exit 0
    fi
    if ! reference_encoder_is_healthy; then
      echo "[remote] reference encoder is not healthy on port ${REFERENCE_PORT}" >&2
      exit 2
    fi
    activate_moshirag_venv
    export PYTHONPATH="$MOSHIRAG_DIR/moshi${PYTHONPATH:+:$PYTHONPATH}"
    export NO_CUDA_GRAPH="${NO_CUDA_GRAPH:-1}"
    export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"
    export REFERENCE_ENCODER_URL="http://127.0.0.1:${REFERENCE_PORT}"
    export LLM_BASE_URL="${LLM_BASE_URL:-$REMOTE_LLM_BASE_URL}"
    export LLM_MODEL_NAME="${LLM_MODEL_NAME:-$REMOTE_LLM_MODEL_NAME}"
    if [ -z "${LLM_API_KEY:-}" ]; then
      export LLM_API_KEY="${!LLM_API_KEY_ENV:-}"
    fi
    if [ -z "${LLM_API_KEY:-}" ]; then
      echo "${LLM_API_KEY_ENV} is required for translated MoshiRAG." >&2
      exit 1
    fi
    echo "[remote] starting trained English MoshiRAG on port ${MOSHIRAG_PORT}"
    run_checked_moshi_server \
      --host 0.0.0.0 \
      --port "$MOSHIRAG_PORT" \
      --hf-repo kyutai/moshika-rag-pytorch-bf16 \
      --batch-size "$MOSHIRAG_BATCH_SIZE" \
      --init-active-speaker model
    ;;
  translated-moshirag-gateway)
    echo "[remote] mode=translated-moshirag-gateway provider=${PROVIDER}"
    if [ ! -f "$REPO_DIR/scripts/run_translated_moshirag_gateway.py" ]; then
      echo "translation gateway script is missing from the remote checkout; push local changes first" >&2
      exit 1
    fi
    if [ "$PROVIDER" = "real" ] && [ "$EXECUTE_REAL" != "1" ]; then
      echo "[remote] provider=real may download CPU ASR/TTS models; add --execute-real explicitly." >&2
      exit 2
    fi
    activate_moshirag_venv
    export PYTHONPATH="$REPO_DIR/src:$MOSHIRAG_DIR/moshi${PYTHONPATH:+:$PYTHONPATH}"
    echo "[remote] starting translation gateway on port ${TRANSLATION_GATEWAY_PORT}"
    python "$REPO_DIR/scripts/run_translated_moshirag_gateway.py" \
      --host 0.0.0.0 \
      --port "$TRANSLATION_GATEWAY_PORT" \
      --provider "$PROVIDER" \
      --moshirag-url "http://127.0.0.1:${MOSHIRAG_PORT}/api/chat" \
      --llm-base-url "$REMOTE_LLM_BASE_URL" \
      --llm-model-name "$REMOTE_LLM_MODEL_NAME" \
      --llm-api-key-env "$LLM_API_KEY_ENV" \
      --asr-model "$TRANSLATION_ASR_MODEL"
    ;;
  translation-audio-check)
    echo "[remote] mode=translation-audio-check"
    echo "[remote] python=$($VENV_PY --version 2>&1)"
    "$VENV_PY" - <<'PY'
import importlib.util
from pathlib import Path

from j_moshi_rag.audio_translation import validate_wav

for name in ["wave", "faster_whisper", "pyttsx3"]:
    print(f"[remote] {name} importable: {importlib.util.find_spec(name) is not None}")
fixture = Path("tests/fixtures/japanese_question.wav")
if fixture.exists():
    info = validate_wav(fixture)
    print(f"[remote] sample WAV valid: rate={info.sample_rate} channels={info.channels} duration={info.duration_seconds:.3f}s")
else:
    print(f"[remote] sample WAV missing: {fixture}")
PY
    if command -v ffmpeg >/dev/null 2>&1; then
      echo "[remote] ffmpeg available: yes"
    else
      echo "[remote] ffmpeg available: no (not required for mock mode)"
    fi
    if command -v nvidia-smi >/dev/null 2>&1; then
      nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader
    else
      echo "[remote] nvidia-smi unavailable"
    fi
    ;;
  translation-audio-demo)
    echo "[remote] mode=translation-audio-demo"
    if { [ "$ASR_PROVIDER" != "mock" ] || [ "$TRANSLATION_PROVIDER" != "mock" ] || [ "$TTS_PROVIDER" != "mock" ]; } && [ "$EXECUTE_REAL" != "1" ]; then
      echo "[remote] non-mock audio providers require --execute-real because models or APIs may be used" >&2
      exit 2
    fi
    AUDIO_PY="$VENV_PY"
    if [ "$ASR_PROVIDER" != "mock" ] || [ "$TTS_PROVIDER" != "mock" ]; then
      activate_moshirag_venv
      AUDIO_PY="python"
      export PYTHONPATH="$REPO_DIR/src${PYTHONPATH:+:$PYTHONPATH}"
    fi
    args=(
      --input "$INPUT_AUDIO"
      --output "$OUTPUT_AUDIO"
      --asr-provider "$ASR_PROVIDER"
      --translation-provider "$TRANSLATION_PROVIDER"
      --tts-provider "$TTS_PROVIDER"
      --asr-model "$TRANSLATION_ASR_MODEL"
    )
    if [ "$TRANSLATION_PROVIDER" = "llm" ]; then
      args+=(
        --translation-base-url "$REMOTE_LLM_BASE_URL"
        --translation-model "$REMOTE_LLM_MODEL_NAME"
        --translation-api-key-env "$LLM_API_KEY_ENV"
      )
    fi
    "$AUDIO_PY" "$REPO_DIR/scripts/run_ja_to_en_audio_demo.py" "${args[@]}"
    ;;
  moshirag-audio-plan)
    echo "[remote] mode=moshirag-audio-plan"
    echo "[remote] No model is loaded in this planning mode."
    echo "[remote] 1. Start retrieval LLM, reference encoder (${REFERENCE_PORT}), then MoshiRAG (${MOSHIRAG_PORT})."
    echo "[remote] 2. Generate English input WAV:"
    echo "python scripts/run_ja_to_en_audio_demo.py --input ${INPUT_AUDIO} --output ${OUTPUT_AUDIO} --asr-provider mock --translation-provider mock --tts-provider mock"
    echo "[remote] 3. Preferred reproducible input: place the WAV in an input folder and run:"
    echo "python -m moshi.run_inference --input-dir <input-dir> --output-dir <output-dir> --max-consecutive-silence-frames 40"
    echo "[remote] 4. Experimental live input is available through binary Opus WebSocket /api/chat."
    echo "[remote] Browser UI tunnel: ssh -N -L 18998:127.0.0.1:${MOSHIRAG_PORT} <user>@<host>"
    echo "[remote] Ports: MoshiRAG=${MOSHIRAG_PORT}, reference encoder=${REFERENCE_PORT}, reference LLM commonly=8002"
    ;;
  translation-real-check)
    echo "[remote] mode=translation-real-check"
    activate_moshirag_venv
    export PYTHONPATH="$REPO_DIR/src${PYTHONPATH:+:$PYTHONPATH}"
    python - <<'PY'
import importlib.util
import os
from pathlib import Path

from j_moshi_rag.audio_translation import convert_wav

def present(*names):
    return all(bool(os.getenv(name)) for name in names)

print(f"ASR provider available: {importlib.util.find_spec('faster_whisper') is not None}")
print(f"CTranslate2 available: {importlib.util.find_spec('ctranslate2') is not None}")
try:
    import torch
    print(f"CUDA available: {torch.cuda.is_available()}")
except ImportError:
    print("CUDA available: false (torch is not installed)")
print(f"Translation config present: {present('TRANSLATION_BASE_URL', 'TRANSLATION_API_KEY', 'TRANSLATION_MODEL')}")
print(f"TTS config present: {present('TTS_BASE_URL', 'TTS_API_KEY', 'TTS_MODEL')}")
fixture = Path("tests/fixtures/japanese_question.wav")
target = Path("artifacts/check/converted.wav")
if fixture.is_file():
    info = convert_wav(fixture, target, target_sample_rate=24000)
    print(f"WAV conversion available: {info.sample_rate == 24000 and info.channels == 1}")
else:
    print("WAV conversion available: false (fixture missing)")
PY
    if command -v ffmpeg >/dev/null 2>&1; then
      echo "ffmpeg available: true"
    else
      echo "ffmpeg available: false"
    fi
    ;;
  moshirag-folder-check)
    echo "[remote] mode=moshirag-folder-check"
    activate_moshirag_venv
    export PYTHONPATH="$MOSHIRAG_DIR/moshi${PYTHONPATH:+:$PYTHONPATH}"
    echo "[remote] MoshiRAG root=$MOSHIRAG_DIR"
    test -f "$MOSHIRAG_DIR/moshi/moshi/run_inference.py"
    if python -m moshi.run_inference --help >/dev/null 2>&1; then
      echo "[remote] module available: moshi.run_inference"
    else
      echo "[remote] module available: false (run_inference import or dependencies failed)"
    fi
    echo "[remote] input structure: INPUT_DIR/*.wav with optional same-stem .json sidecar"
    echo "[remote] output structure: OUTPUT_DIR/<input-stem>.wav and <input-stem>.json"
    if [ -d "${HF_HOME:-$HOME/.cache/huggingface}/hub/models--kyutai--moshika-rag-pytorch-bf16" ]; then
      echo "[remote] MoshiRAG checkpoint cache present: true"
    else
      echo "[remote] MoshiRAG checkpoint cache present: false"
    fi
    echo "[remote] no model was loaded and no inference was run"
    ;;
  moshirag-roundtrip-plan)
    echo "[remote] mode=moshirag-roundtrip-plan"
    MOSHIRAG_PY="${MOSHIRAG_PYTHON:-$MOSHIRAG_VENV/bin/python}"
    echo "[remote] Japanese input WAV: $INPUT_AUDIO"
    echo "[remote] English input WAV: artifacts/roundtrip/user_input_en.wav"
    echo "[remote] MoshiRAG input folder: temporary folder under $MOSHIRAG_OUTPUT_DIR"
    echo "[remote] MoshiRAG command: $MOSHIRAG_PY -m moshi.run_inference --input-dir <input-dir> --output-dir <output-dir> --max-consecutive-silence-frames 40"
    echo "[remote] MoshiRAG output: $MOSHIRAG_OUTPUT_DIR/moshirag_response_en.wav and optional JSON"
    echo "[remote] Final Japanese WAV: $OUTPUT_AUDIO"
    echo "[remote] Providers: ASR=$ASR_PROVIDER translation=$TRANSLATION_PROVIDER TTS=$TTS_PROVIDER MoshiRAG=$PROVIDER"
    echo "[remote] Required env: REFERENCE_ENCODER_URL, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL_NAME, TRANSLATION_*, TTS_*"
    echo "[remote] Models may be downloaded only after --execute-real --confirm-model-download"
    ;;
  moshirag-roundtrip-demo)
    echo "[remote] mode=moshirag-roundtrip-demo provider=$PROVIDER"
    if [ "$PROVIDER" = "real" ]; then
      if [ "$EXECUTE_REAL" != "1" ] || [ "$CONFIRM_MODEL_DOWNLOAD" != "1" ]; then
        echo "[remote] real roundtrip requires --execute-real and --confirm-model-download" >&2
        exit 2
      fi
      activate_moshirag_venv
      ROUNDTRIP_PY="python"
      if [ "$ASR_PROVIDER" = "mock" ]; then ASR_PROVIDER="faster-whisper"; fi
      if [ "$TRANSLATION_PROVIDER" = "mock" ]; then TRANSLATION_PROVIDER="llm"; fi
      if [ "$TTS_PROVIDER" = "mock" ]; then TTS_PROVIDER="openai-compatible"; fi
      MOSHIRAG_PROVIDER="real"
    else
      ROUNDTRIP_PY="$VENV_PY"
      MOSHIRAG_PROVIDER="mock"
    fi
    export PYTHONPATH="$REPO_DIR/src${PYTHONPATH:+:$PYTHONPATH}"
    args=(
      --input "$INPUT_AUDIO"
      --output "$OUTPUT_AUDIO"
      --artifacts-dir "artifacts/roundtrip"
      --asr-provider "$ASR_PROVIDER"
      --asr-model "$TRANSLATION_ASR_MODEL"
      --asr-device "$ASR_DEVICE"
      --asr-compute-type "$ASR_COMPUTE_TYPE"
      --translation-provider "$TRANSLATION_PROVIDER"
      --tts-provider "$TTS_PROVIDER"
      --moshirag-provider "$MOSHIRAG_PROVIDER"
      --moshirag-root "$MOSHIRAG_DIR"
      --moshirag-python "${MOSHIRAG_PYTHON:-$MOSHIRAG_VENV/bin/python}"
      --moshirag-output-dir "$MOSHIRAG_OUTPUT_DIR"
      --moshirag-timeout "$MOSHIRAG_TIMEOUT"
    )
    if [ "$PROVIDER" = "real" ]; then
      args+=(--execute-real --confirm-model-download)
    fi
    if [ "$KEEP_INTERMEDIATE" = "1" ]; then
      args+=(--keep-intermediate)
    fi
    "$ROUNDTRIP_PY" "$REPO_DIR/scripts/run_moshirag_roundtrip.py" "${args[@]}"
    ;;
  install-audio-deps|install-asr-deps|install-dev-deps)
    echo "[remote] mode=$MODE"
    if [ "$EXECUTE_REAL" != "1" ]; then
      echo "[remote] dependency installation requires --execute-real" >&2
      exit 2
    fi
    case "$MODE" in
      install-audio-deps) GROUP="audio" ;;
      install-asr-deps) GROUP="asr" ;;
      install-dev-deps) GROUP="dev" ;;
    esac
    if [ "$MODE" = "install-asr-deps" ] || [ "$MODE" = "install-audio-deps" ]; then
      activate_moshirag_venv
      python -m pip install -e "${REPO_DIR}[${GROUP}]"
    else
      "$VENV_PY" -m pip install -e "${REPO_DIR}[${GROUP}]"
    fi
    ;;
esac
