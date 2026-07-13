from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_full_demo_launcher_opens_expected_processes_without_inline_model_loading():
    script = (ROOT / "scripts" / "start_jmoshi_rag_full_demo.ps1").read_text(encoding="utf-8")

    assert "run_remote_jmoshi_server.ps1" in script
    assert "ssh -N -L" in script
    assert "run_jmoshi_rag_integrated_demo.ps1" in script
    assert "check_jmoshi_rag_integration.py" in script
    assert "py -3.9" in script
    assert "python -m moshi.server" not in script


def test_remote_jmoshi_server_wrapper_uses_configurable_python_launcher():
    script = (ROOT / "scripts" / "remote" / "run_remote_jmoshi_server.ps1").read_text(encoding="utf-8")

    assert '$PythonLauncher = "py -3.9"' in script
    assert "& $exe @prefixArgs @argsList" in script
    assert "python @argsList" not in script
