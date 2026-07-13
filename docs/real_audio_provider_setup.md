# Real Audio Provider Setup

## Optional Dependencies

The base installation is intentionally light. Install only the required group:

```powershell
python -m pip install -e ".[asr]"
python -m pip install -e ".[tts]"
python -m pip install -e ".[dev]"
```

`faster-whisper` loads its model only on the first transcription call. Select
the model, device, and numeric format with `--asr-model`, `--asr-device`, and
`--asr-compute-type`. A conservative CPU setup is `small`, `cpu`, `int8`; the
RTX 5090 candidate is `small`, `cuda`, `float16`, subject to the installed
CTranslate2 CUDA support.

## Translation API

```powershell
$env:TRANSLATION_BASE_URL="https://example-provider.invalid/v1"
$env:TRANSLATION_API_KEY="..."
$env:TRANSLATION_MODEL="provider/model"
```

The provider uses the OpenAI-compatible `/chat/completions` endpoint, validates
empty/unexpected responses, applies bounded retries to 429 and server errors,
and never logs the Authorization header.

## TTS API

```powershell
$env:TTS_BASE_URL="https://example-provider.invalid/v1"
$env:TTS_API_KEY="..."
$env:TTS_MODEL="tts-model"
$env:TTS_ENGLISH_VOICE="alloy"
$env:TTS_JAPANESE_VOICE="alloy"
```

The endpoint must support `/audio/speech` and `response_format=wav`. Output is
converted to mono 24 kHz PCM16 and validated. `pyttsx3` remains an optional
system provider, but Linux may not have suitable English and Japanese voices,
so it is not the only real implementation.

Use `.env` or a private remote environment file and never commit keys. The
check mode prints only whether configuration is present, never its value.

