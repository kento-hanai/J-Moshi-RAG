import argparse
import subprocess

from scripts import remote_run


def make_args(**overrides):
    values = {
        "host": "gpu-host",
        "repo": "https://github.com/kento-hanai/J-Moshi-RAG.git",
        "branch": "main",
        "mode": "health",
        "workdir": remote_run.DEFAULT_WORKDIR,
        "provider": "mock",
        "port": 5001,
        "query": remote_run.DEFAULT_QUERY,
        "jmoshi_venv": remote_run.DEFAULT_JMOSHI_VENV,
        "moshirag_venv": remote_run.DEFAULT_MOSHIRAG_VENV,
        "hf_repo": remote_run.DEFAULT_HF_REPO,
        "jmoshi_port": remote_run.DEFAULT_JMOSHI_PORT,
        "moshirag_port": remote_run.DEFAULT_MOSHIRAG_PORT,
        "moshirag_batch_size": remote_run.DEFAULT_MOSHIRAG_BATCH_SIZE,
        "reference_port": remote_run.DEFAULT_REFERENCE_PORT,
        "reference_device": remote_run.DEFAULT_REFERENCE_DEVICE,
        "translation_gateway_port": remote_run.DEFAULT_TRANSLATION_GATEWAY_PORT,
        "translation_asr_model": remote_run.DEFAULT_TRANSLATION_ASR_MODEL,
        "asr_device": "cpu",
        "asr_compute_type": "int8",
        "input_audio": remote_run.DEFAULT_INPUT_AUDIO,
        "output_audio": remote_run.DEFAULT_OUTPUT_AUDIO,
        "asr_provider": "mock",
        "translation_provider": "mock",
        "tts_provider": "mock",
        "moshirag_root": "third_party/moshi-rag",
        "moshirag_python": remote_run.DEFAULT_MOSHIRAG_PYTHON,
        "moshirag_output_dir": "artifacts/roundtrip/moshirag",
        "moshirag_timeout": 600.0,
        "keep_intermediate": False,
        "llm_backend": remote_run.DEFAULT_LLM_BACKEND,
        "llm_base_url": remote_run.DEFAULT_LLM_BASE_URL,
        "llm_model_name": remote_run.DEFAULT_LLM_MODEL_NAME,
        "llm_api_key_env": remote_run.DEFAULT_LLM_API_KEY_ENV,
        "remote_env_file": remote_run.DEFAULT_REMOTE_ENV_FILE,
        "execute_real": False,
        "confirm_model_download": False,
        "dry_run": False,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


def test_parser_accepts_supported_modes():
    parser = remote_run.build_parser()

    for mode in remote_run.VALID_MODES:
        args = parser.parse_args(
            [
                "--host",
                "gpu-host",
                "--repo",
                "https://github.com/kento-hanai/J-Moshi-RAG.git",
                "--mode",
                mode,
            ]
        )
        assert args.mode == mode


def test_parser_rejects_unknown_mode():
    parser = remote_run.build_parser()

    try:
        parser.parse_args(
            [
                "--host",
                "gpu-host",
                "--repo",
                "https://github.com/kento-hanai/J-Moshi-RAG.git",
                "--mode",
                "unknown",
            ]
        )
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("unknown mode should fail argparse validation")


def test_build_ssh_command_contains_bootstrap_arguments():
    args = make_args(
        mode="mock-demo",
        query="最近、不安で眠れません",
        jmoshi_venv="~/venvs/j-moshi",
        hf_repo="nu-dialogue/j-moshi-ext",
        jmoshi_port=8998,
    )

    command = remote_run.build_ssh_command(args)

    assert command[:5] == ["ssh", "gpu-host", "bash", "-s", "--"]
    assert "--repo" in command
    assert "https://github.com/kento-hanai/J-Moshi-RAG.git" in command
    assert "--mode" in command
    assert "mock-demo" in command
    assert "--query" in command
    assert "最近、不安で眠れません" in command
    assert "--jmoshi-venv" in command
    assert "~/venvs/j-moshi" in command
    assert "--moshirag-venv" in command
    assert "~/venvs/moshi-rag" in command
    assert "--hf-repo" in command
    assert "nu-dialogue/j-moshi-ext" in command
    assert "--jmoshi-port" in command
    assert "8998" in command
    assert "--moshirag-port" in command
    assert "--moshirag-batch-size" in command
    assert "--reference-port" in command
    assert "--reference-device" in command
    assert remote_run.DEFAULT_REFERENCE_DEVICE in command
    assert "--translation-gateway-port" in command
    assert "--translation-asr-model" in command
    assert "--input-audio" in command
    assert remote_run.DEFAULT_INPUT_AUDIO in command
    assert "--output-audio" in command
    assert remote_run.DEFAULT_OUTPUT_AUDIO in command
    assert "--asr-provider" in command
    assert "--translation-provider" in command
    assert "--tts-provider" in command
    assert "--llm-backend" in command
    assert "--llm-base-url" in command
    assert "https://api.openai.com/v1" in command
    assert "--llm-model-name" in command
    assert "gpt-4o-mini" in command
    assert "--llm-api-key-env" in command
    assert "OPENAI_API_KEY" in command
    assert "--remote-env-file" in command
    assert "~/.j-moshi-rag.env" in command


def test_build_ssh_command_includes_execute_real_only_when_requested():
    normal = remote_run.build_ssh_command(make_args(mode="moshirag-server"))
    real = remote_run.build_ssh_command(make_args(mode="moshirag-server", execute_real=True))

    assert "--execute-real" not in normal
    assert "--execute-real" in real


def test_parser_accepts_jmoshi_options():
    parser = remote_run.build_parser()

    args = parser.parse_args(
        [
            "--host",
            "gpu-host",
            "--repo",
            "https://github.com/kento-hanai/J-Moshi-RAG.git",
            "--mode",
            "jmoshi-check",
            "--jmoshi-venv",
            "~/venvs/j-moshi",
            "--moshirag-venv",
            "~/venvs/moshi-rag",
            "--hf-repo",
            "nu-dialogue/j-moshi-ext",
            "--jmoshi-port",
            "8998",
        ]
    )

    assert args.mode == "jmoshi-check"
    assert args.jmoshi_venv == "~/venvs/j-moshi"
    assert args.moshirag_venv == "~/venvs/moshi-rag"
    assert args.hf_repo == "nu-dialogue/j-moshi-ext"
    assert args.jmoshi_port == 8998


def test_parser_accepts_moshirag_options():
    parser = remote_run.build_parser()

    args = parser.parse_args(
        [
            "--host",
            "gpu-host",
            "--repo",
            "https://github.com/kento-hanai/J-Moshi-RAG.git",
            "--mode",
            "moshirag-env-check",
            "--moshirag-venv",
            "~/venvs/moshi-rag",
            "--moshirag-port",
            "8998",
            "--moshirag-batch-size",
            "1",
            "--reference-port",
            "8001",
            "--reference-device",
            "cpu",
            "--translation-gateway-port",
            "5011",
            "--translation-asr-model",
            "small",
            "--llm-backend",
            "vllm",
            "--llm-base-url",
            "https://api.openai.com/v1",
            "--llm-model-name",
            "gpt-4o-mini",
            "--llm-api-key-env",
            "OPENAI_API_KEY",
            "--remote-env-file",
            "~/.j-moshi-rag.env",
            "--execute-real",
        ]
    )

    assert args.mode == "moshirag-env-check"
    assert args.moshirag_venv == "~/venvs/moshi-rag"
    assert args.moshirag_port == 8998
    assert args.moshirag_batch_size == 1
    assert args.reference_port == 8001
    assert args.reference_device == "cpu"
    assert args.translation_gateway_port == 5011
    assert args.translation_asr_model == "small"
    assert args.llm_backend == "vllm"
    assert args.llm_base_url == "https://api.openai.com/v1"
    assert args.llm_model_name == "gpt-4o-mini"
    assert args.llm_api_key_env == "OPENAI_API_KEY"
    assert args.remote_env_file == "~/.j-moshi-rag.env"
    assert args.execute_real is True


def test_dry_run_does_not_open_ssh(monkeypatch, capsys):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("subprocess.run should not be called in dry-run")

    monkeypatch.setattr(subprocess, "run", fail_if_called)
    args = make_args(dry_run=True)

    assert remote_run.run_remote(args, input_text="#!/usr/bin/env bash\n") == 0

    output = capsys.readouterr().out
    assert "SSH command:" in output
    assert "ssh gpu-host bash -s --" in output
    assert "Bootstrap script:" in output


def test_jmoshi_tunnel_help_does_not_open_ssh(monkeypatch, capsys):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("subprocess.run should not be called for tunnel help")

    monkeypatch.setattr(subprocess, "run", fail_if_called)
    args = make_args(mode="jmoshi-tunnel-help", host="hanai@endo-desktop")

    assert remote_run.run_remote(args, input_text="#!/usr/bin/env bash\n") == 0

    output = capsys.readouterr().out
    assert "ssh -N -L 18998:127.0.0.1:8998 hanai@endo-desktop" in output
    assert "http://localhost:18998" in output


def test_non_dry_run_passes_bootstrap_script_to_ssh(monkeypatch):
    calls = []

    def fake_run(command, input, check):
        calls.append(
            {
                "command": command,
                "input": input,
                "check": check,
            }
        )
        return argparse.Namespace(returncode=0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    args = make_args()

    assert remote_run.run_remote(args, input_text="echo remote\n") == 0

    assert calls == [
        {
            "command": remote_run.build_ssh_command(args),
            "input": b"echo remote\n",
            "check": False,
        }
    ]


def test_non_dry_run_normalizes_windows_newlines(monkeypatch):
    calls = []

    def fake_run(command, input, check):
        calls.append(input)
        return argparse.Namespace(returncode=0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    args = make_args()

    assert remote_run.run_remote(args, input_text="set -euo pipefail\r\necho ok\r\n") == 0

    assert calls == [b"set -euo pipefail\necho ok\n"]
