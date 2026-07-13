from scripts import remote_run


def test_remote_roundtrip_modes_are_parseable():
    parser = remote_run.build_parser()
    for mode in [
        "translation-real-check",
        "moshirag-folder-check",
        "moshirag-roundtrip-plan",
        "moshirag-roundtrip-demo",
    ]:
        args = parser.parse_args(["--host", "gpu", "--repo", "https://example.invalid/repo.git", "--mode", mode])
        assert args.mode == mode


def test_confirm_model_download_is_forwarded():
    parser = remote_run.build_parser()
    args = parser.parse_args(
        [
            "--host", "gpu",
            "--repo", "https://example.invalid/repo.git",
            "--mode", "moshirag-roundtrip-demo",
            "--confirm-model-download",
        ]
    )
    assert "--confirm-model-download" in remote_run.build_ssh_command(args)

