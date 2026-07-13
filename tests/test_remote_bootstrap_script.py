from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = ROOT / "scripts" / "remote" / "remote_bootstrap.sh"


def read_script():
    return BOOTSTRAP.read_text(encoding="utf-8")


def test_remote_bootstrap_script_exists():
    assert BOOTSTRAP.exists()


def test_remote_bootstrap_does_not_use_system_package_managers():
    script = read_script()

    forbidden = [
        "sudo",
        "apt install",
        "apt-get install",
        "yum install",
        "dnf install",
        "pacman",
        "brew",
        "choco",
        "winget",
    ]
    for token in forbidden:
        assert token not in script


def test_remote_bootstrap_supports_expected_modes():
    script = read_script()

    for mode in [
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
        "moshirag-plan",
        "moshirag-server",
        "jmoshi-moshirag-plan",
        "jmoshi-moshirag-server",
        "translated-moshirag-check",
        "translated-moshirag-server",
        "translated-moshirag-gateway",
        "translation-audio-check",
        "translation-audio-demo",
        "moshirag-audio-plan",
        "translation-real-check",
        "moshirag-folder-check",
        "moshirag-roundtrip-plan",
        "moshirag-roundtrip-demo",
        "install-audio-deps",
        "install-asr-deps",
        "install-dev-deps",
    ]:
        assert mode in script


def test_remote_bootstrap_keeps_venv_at_repo_root():
    script = read_script()

    assert 'VENV_PY=".venv/bin/python"' in script
    assert 'export PYTHONPATH="$REPO_DIR/src' in script
    assert ".venv/src" not in script
    assert ".venv/repo" not in script


def test_remote_bootstrap_treats_third_party_as_runtime_only():
    script = read_script()

    assert "mkdir -p third_party" in script
    assert "git clone https://github.com/nu-dialogue/j-moshi.git third_party/j-moshi" in script
    assert "git clone https://github.com/kyutai-labs/moshi-rag.git third_party/moshi-rag" in script


def test_remote_bootstrap_uses_separate_jmoshi_venv():
    script = read_script()

    assert 'JMOSHI_VENV="${HOME}/venvs/j-moshi"' in script
    assert "JMOSHI_VENV_ACTIVATE=\"$JMOSHI_VENV/bin/activate\"" in script
    assert 'source "$JMOSHI_VENV_ACTIVATE"' in script
    assert 'python -m moshi.server --hf-repo "$HF_REPO"' in script


def test_remote_bootstrap_reuses_existing_jmoshi_server_instead_of_double_starting():
    script = read_script()

    assert "check_existing_jmoshi_server" in script
    assert "J-Moshi port $JMOSHI_PORT is already in use" in script
    assert "/api/health" in script
    assert "checking web UI root" in script
    assert "existing J-Moshi web UI is reachable; reusing it" in script
    assert "existing J-Moshi server is healthy; reusing it" in script
    assert "refusing to start another J-Moshi server on occupied port" in script
    assert "to avoid CUDA OOM" in script


def test_remote_bootstrap_uses_separate_moshirag_venv():
    script = read_script()

    assert 'MOSHIRAG_VENV="${HOME}/venvs/moshi-rag"' in script
    assert "MOSHIRAG_VENV_ACTIVATE=\"$MOSHIRAG_VENV/bin/activate\"" in script
    assert 'source "$MOSHIRAG_VENV_ACTIVATE"' in script
    assert "mode=moshirag-env-check" in script
    assert "mode=moshirag-reference-encoder" in script
    assert "python -m moshi.server_conditioner" in script
    assert "python -m moshi.server \\" in script
    assert 'PYTHONPATH="$MOSHIRAG_DIR/moshi' in script
    assert "python -m moshi.moshi" not in script


def test_remote_bootstrap_guards_real_moshirag_execution():
    script = read_script()

    assert 'EXECUTE_REAL="0"' in script
    assert "--execute-real" in script
    assert 'if [ "$EXECUTE_REAL" != "1" ]; then' in script
    assert "Not executing real MoshiRAG because --execute-real was not provided." in script
    assert "Not executing reference encoder because --execute-real was not provided." in script


def test_remote_bootstrap_checks_huggingface_access_before_reference_encoder():
    script = read_script()

    assert "check_moshirag_hf_access" in script
    assert "meta-llama/Llama-3.2-3B-Instruct" in script
    assert "huggingface-cli login" in script
    assert "Or export HF_TOKEN" in script


def test_remote_bootstrap_can_run_reference_encoder_on_cpu():
    script = BOOTSTRAP.read_text(encoding="utf-8")

    assert '--reference-device)' in script
    assert 'REFERENCE_DEVICE="$2"' in script
    assert '--cuda-device "$REFERENCE_DEVICE"' in script
    assert "reference_encoder_is_healthy" in script
    assert "existing MoshiRAG reference encoder is healthy" in script
    assert "reference_port_is_listening" in script
    assert "refusing to load a duplicate encoder" in script


def test_remote_bootstrap_supports_openai_compatible_llm_env_file():
    script = read_script()

    assert 'REMOTE_ENV_FILE="${HOME}/.j-moshi-rag.env"' in script
    assert "source_optional_remote_env_file" in script
    assert "https://api.openai.com/v1" in script
    assert 'REMOTE_LLM_MODEL_NAME="gpt-4o-mini"' in script
    assert 'LLM_API_KEY_ENV="OPENAI_API_KEY"' in script
    assert 'export LLM_API_KEY="${!LLM_API_KEY_ENV:-}"' in script
    assert "is required for remote LLM API access" in script


def test_remote_bootstrap_has_explicit_hybrid_jmoshi_moshirag_mode():
    script = read_script()

    assert "mode=jmoshi-moshirag-server" in script
    assert "J-Moshi was not trained with MoshiRAG reference conditioning" in script
    assert '--hf-repo "$HF_REPO"' in script
    assert "create_jmoshi_moshirag_config" in script
    assert 'conditioners.pop("first_speaker", None)' in script
    assert 'MOSHIRAG_BASE_CONFIG_PATH="$MOSHIRAG_DIR/configs/moshirag.json"' in script
    assert 'MOSHIRAG_CONFIG_PATH="$WORKDIR/jmoshi-moshirag-config.json"' in script
    assert '--config "$MOSHIRAG_CONFIG_PATH"' in script
    assert '--batch-size "$MOSHIRAG_BATCH_SIZE"' in script
    assert 'run_checked_moshi_server' in script
    assert 'if value.device.type == "meta"' in script
    assert "cpu_mimi_deepcopy" in script
    assert 'server.deepcopy = cpu_mimi_deepcopy' in script
    assert 'local STT Mimi copy placed on CPU' in script
    assert 'NO_CUDA_GRAPH="${NO_CUDA_GRAPH:-1}"' in script
    assert "with torch.no_grad():" in script
    assert "--execute-real was not provided" in script


def test_moshirag_jmoshi_plan_doc_exists():
    doc = ROOT / "docs" / "moshirag_jmoshi_integration_plan.md"

    assert doc.exists()
    text = doc.read_text(encoding="utf-8")
    assert "MoshiRAG x J-Moshi Integration Plan" in text
    assert "nu-dialogue/j-moshi-ext" in text
    assert "reference_with_time" in text


def test_remote_bootstrap_supports_translated_moshirag_stack():
    script = read_script()

    assert "mode=translated-moshirag-check" in script
    assert "mode=translated-moshirag-server" in script
    assert "mode=translated-moshirag-gateway" in script
    assert "run_translated_moshirag_gateway.py" in script
    assert "faster_whisper" in script
    assert "facebook/mms-tts" not in script


def test_remote_bootstrap_supports_file_audio_translation_modes():
    script = read_script()

    assert "mode=translation-audio-check" in script
    assert "mode=translation-audio-demo" in script
    assert "mode=moshirag-audio-plan" in script
    assert "run_ja_to_en_audio_demo.py" in script
    assert "non-mock audio providers require --execute-real" in script
    assert "python -m moshi.run_inference" in script


def test_audio_translation_docs_exist():
    for name in [
        "japanese_audio_to_moshirag_plan.md",
        "translation_sandwich_architecture.md",
        "moshirag_audio_input_investigation.md",
        "translation_latency_evaluation.md",
        "offline_moshirag_roundtrip.md",
        "real_audio_provider_setup.md",
        "moshirag_folder_inference.md",
    ]:
        assert (ROOT / "docs" / name).exists()
