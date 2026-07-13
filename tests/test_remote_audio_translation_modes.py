from scripts import remote_run


def test_remote_audio_modes_are_parseable_and_mock_first():
    parser = remote_run.build_parser()
    for mode in ["translation-audio-check", "translation-audio-demo", "moshirag-audio-plan"]:
        args = parser.parse_args(["--host", "gpu", "--repo", "repo", "--mode", mode])
        assert args.mode == mode
        assert args.asr_provider == "mock"
        assert args.translation_provider == "mock"
        assert args.tts_provider == "mock"


def test_audio_arguments_are_forwarded_to_remote_bootstrap():
    args = remote_run.build_parser().parse_args(
        [
            "--host", "gpu", "--repo", "repo", "--mode", "translation-audio-demo",
            "--input-audio", "in.wav", "--output-audio", "out.wav",
            "--asr-provider", "whisper", "--translation-provider", "llm",
            "--tts-provider", "system", "--execute-real",
        ]
    )
    command = remote_run.build_ssh_command(args)
    for value in ["in.wav", "out.wav", "whisper", "llm", "system", "--execute-real"]:
        assert value in command
