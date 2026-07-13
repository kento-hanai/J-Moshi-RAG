"""Run J-Moshi-RAG commands on a remote GPU machine over SSH.

This local runner only uses the Python standard library. It sends
`scripts/remote/remote_bootstrap.sh` to the remote host through `ssh bash -s`.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Optional, Sequence


DEFAULT_WORKDIR = "$HOME/.cache/j-moshi-rag-runner"
DEFAULT_QUERY = "最近、不安で眠れません"
DEFAULT_JMOSHI_VENV = "~/venvs/j-moshi"
DEFAULT_MOSHIRAG_VENV = "~/venvs/moshi-rag"
DEFAULT_HF_REPO = "nu-dialogue/j-moshi-ext"
DEFAULT_JMOSHI_PORT = 8998
DEFAULT_MOSHIRAG_PORT = 8998
DEFAULT_MOSHIRAG_BATCH_SIZE = 1
DEFAULT_REFERENCE_PORT = 8001
DEFAULT_REFERENCE_DEVICE = "0"
DEFAULT_TRANSLATION_GATEWAY_PORT = 5011
DEFAULT_TRANSLATION_ASR_MODEL = "small"
DEFAULT_INPUT_AUDIO = "tests/fixtures/japanese_question.wav"
DEFAULT_OUTPUT_AUDIO = "artifacts/moshirag_input_en.wav"
DEFAULT_LLM_BACKEND = "openai-compatible"
DEFAULT_LLM_BASE_URL = "https://api.openai.com/v1"
DEFAULT_LLM_MODEL_NAME = "gpt-4o-mini"
DEFAULT_LLM_API_KEY_ENV = "OPENAI_API_KEY"
DEFAULT_REMOTE_ENV_FILE = "~/.j-moshi-rag.env"
VALID_MODES = {
    "health",
    "mock-demo",
    "adapter-server",
    "real-jmoshi-plan",
    "clone-third-party",
    "jmoshi-check",
    "jmoshi-server",
    "jmoshi-tunnel-help",
    "moshirag-check",
    "moshirag-env-check",
    "moshirag-reference-encoder",
    "moshirag-server",
    "moshirag-plan",
    "jmoshi-moshirag-plan",
    "jmoshi-moshirag-server",
    "translated-moshirag-check",
    "translated-moshirag-server",
    "translated-moshirag-gateway",
    "translation-audio-check",
    "translation-audio-demo",
    "moshirag-audio-plan",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run J-Moshi-RAG on a remote GPU host.")
    parser.add_argument("--host", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--branch", default="main")
    parser.add_argument("--mode", required=True, choices=sorted(VALID_MODES))
    parser.add_argument("--workdir", default=DEFAULT_WORKDIR)
    parser.add_argument("--provider", default="mock")
    parser.add_argument("--port", type=int, default=5001)
    parser.add_argument("--query", default=DEFAULT_QUERY)
    parser.add_argument("--jmoshi-venv", default=DEFAULT_JMOSHI_VENV)
    parser.add_argument("--moshirag-venv", default=DEFAULT_MOSHIRAG_VENV)
    parser.add_argument("--hf-repo", default=DEFAULT_HF_REPO)
    parser.add_argument("--jmoshi-port", type=int, default=DEFAULT_JMOSHI_PORT)
    parser.add_argument("--moshirag-port", type=int, default=DEFAULT_MOSHIRAG_PORT)
    parser.add_argument(
        "--moshirag-batch-size",
        type=int,
        default=DEFAULT_MOSHIRAG_BATCH_SIZE,
        help="Maximum concurrent MoshiRAG conversations. Use 1 for a single-user GPU experiment.",
    )
    parser.add_argument("--reference-port", type=int, default=DEFAULT_REFERENCE_PORT)
    parser.add_argument(
        "--reference-device",
        default=DEFAULT_REFERENCE_DEVICE,
        help="Device for the MoshiRAG reference encoder: a CUDA index such as 0, or cpu.",
    )
    parser.add_argument(
        "--translation-gateway-port", type=int, default=DEFAULT_TRANSLATION_GATEWAY_PORT
    )
    parser.add_argument("--translation-asr-model", default=DEFAULT_TRANSLATION_ASR_MODEL)
    parser.add_argument("--input-audio", default=DEFAULT_INPUT_AUDIO)
    parser.add_argument("--output-audio", default=DEFAULT_OUTPUT_AUDIO)
    parser.add_argument("--asr-provider", choices=["mock", "whisper"], default="mock")
    parser.add_argument("--translation-provider", choices=["mock", "llm"], default="mock")
    parser.add_argument("--tts-provider", choices=["mock", "system"], default="mock")
    parser.add_argument("--llm-backend", default=DEFAULT_LLM_BACKEND)
    parser.add_argument("--llm-base-url", default=DEFAULT_LLM_BASE_URL)
    parser.add_argument("--llm-model-name", default=DEFAULT_LLM_MODEL_NAME)
    parser.add_argument(
        "--llm-api-key-env",
        default=DEFAULT_LLM_API_KEY_ENV,
        help="Remote environment variable name that contains the retrieval LLM API key.",
    )
    parser.add_argument(
        "--remote-env-file",
        default=DEFAULT_REMOTE_ENV_FILE,
        help="Optional env file sourced on the remote host before starting MoshiRAG.",
    )
    parser.add_argument(
        "--execute-real",
        action="store_true",
        help="Allow remote modes that can load real models or download large weights.",
    )
    parser.add_argument("--dry-run", action="store_true")
    return parser


def bootstrap_script_path() -> Path:
    return Path(__file__).resolve().parent / "remote" / "remote_bootstrap.sh"


def build_ssh_command(args: argparse.Namespace) -> list[str]:
    command = [
        "ssh",
        args.host,
        "bash",
        "-s",
        "--",
        "--repo",
        args.repo,
        "--branch",
        args.branch,
        "--mode",
        args.mode,
        "--workdir",
        args.workdir,
        "--provider",
        args.provider,
        "--port",
        str(args.port),
        "--query",
        args.query,
        "--jmoshi-venv",
        args.jmoshi_venv,
        "--moshirag-venv",
        args.moshirag_venv,
        "--hf-repo",
        args.hf_repo,
        "--jmoshi-port",
        str(args.jmoshi_port),
        "--moshirag-port",
        str(args.moshirag_port),
        "--moshirag-batch-size",
        str(args.moshirag_batch_size),
        "--reference-port",
        str(args.reference_port),
        "--reference-device",
        args.reference_device,
        "--translation-gateway-port",
        str(args.translation_gateway_port),
        "--translation-asr-model",
        args.translation_asr_model,
        "--input-audio",
        args.input_audio,
        "--output-audio",
        args.output_audio,
        "--asr-provider",
        args.asr_provider,
        "--translation-provider",
        args.translation_provider,
        "--tts-provider",
        args.tts_provider,
        "--llm-backend",
        args.llm_backend,
        "--llm-base-url",
        args.llm_base_url,
        "--llm-model-name",
        args.llm_model_name,
        "--llm-api-key-env",
        args.llm_api_key_env,
        "--remote-env-file",
        args.remote_env_file,
    ]
    if args.execute_real:
        command.append("--execute-real")
    return command


def print_tunnel_help(args: argparse.Namespace) -> None:
    print("Run this in another local PowerShell after jmoshi-server is running:")
    print()
    print(f"ssh -N -L 18998:127.0.0.1:{args.jmoshi_port} {args.host}")
    print()
    print("Then open:")
    print()
    print("http://localhost:18998")


def run_remote(args: argparse.Namespace, *, input_text: Optional[str] = None) -> int:
    if args.mode == "jmoshi-tunnel-help":
        print_tunnel_help(args)
        return 0
    script_path = bootstrap_script_path()
    if input_text is None:
        input_text = script_path.read_text(encoding="utf-8")
    input_text = input_text.replace("\r\n", "\n").replace("\r", "\n")
    command = build_ssh_command(args)
    if args.dry_run:
        print("SSH command:")
        print(" ".join(command))
        print()
        print(f"Bootstrap script: {script_path}")
        return 0
    completed = subprocess.run(command, input=input_text.encode("utf-8"), check=False)
    return completed.returncode


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run_remote(args)


if __name__ == "__main__":
    raise SystemExit(main())
