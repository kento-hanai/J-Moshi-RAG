# Offline MoshiRAG Round Trip

## Scope

This experiment performs one file-based turn. It is not real-time and does not
evaluate full-duplex behavior.

```text
Japanese WAV -> Japanese ASR -> English translation -> English TTS
-> MoshiRAG folder inference -> English response WAV -> English ASR
-> Japanese translation -> Japanese TTS -> Japanese response WAV
```

The output of every TTS boundary is normalized and validated as mono, 16-bit
PCM, 24 kHz WAV.

## Mock Run

```powershell
python scripts/run_moshirag_roundtrip.py `
  --input tests/fixtures/japanese_question.wav `
  --output artifacts/mock_answer_ja.wav `
  --asr-provider mock `
  --translation-provider mock `
  --tts-provider mock `
  --moshirag-provider mock
```

Transcript text is hidden by default. Add `--show-transcripts` only when the
audio content is safe to display in the terminal.

## Real Dry Run

```powershell
python scripts/run_moshirag_roundtrip.py `
  --input samples/question_ja.wav `
  --output artifacts/answer_ja.wav `
  --asr-provider faster-whisper `
  --translation-provider llm `
  --tts-provider openai-compatible `
  --moshirag-provider real `
  --moshirag-root third_party/moshi-rag `
  --dry-run
```

This prints paths and the planned upstream command without loading a model or
calling an API. Real execution additionally requires `--execute-real` and
`--confirm-model-download`.

Generated files are kept under `artifacts/roundtrip` and ignored by git. Do not
add participant recordings or transcripts to the repository. Sending audio or
text to an external ASR, translation, retrieval, or TTS API discloses that data
to the service provider. Research using real participants requires prior ethics
review, informed consent, a retention policy, and appropriate anonymization.

## Remote Order

1. Run `translation-real-check`.
2. Run `moshirag-folder-check`.
3. Run `moshirag-roundtrip-plan`.
4. Run `moshirag-roundtrip-demo` with mock providers.
5. Only after reviewing the plan, add both real-execution confirmation flags.

