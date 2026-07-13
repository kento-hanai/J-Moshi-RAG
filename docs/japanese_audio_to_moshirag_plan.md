# Japanese Audio to MoshiRAG Plan

## Scope

The first milestone is file based:

```text
Japanese PCM WAV -> Japanese ASR -> Japanese-to-English translation
-> English TTS -> 24 kHz mono PCM WAV
```

No model is loaded in mock mode. The generated WAV is the hand-off boundary to
MoshiRAG.

## Confirmed From MoshiRAG Code

- The PyTorch front end is `moshi/moshi/server.py`. With the repository's
  `moshi` directory on `PYTHONPATH`, the remote runner starts it as
  `python -m moshi.server`.
- Interactive audio uses an aiohttp WebSocket at `/api/chat`, not WebRTC.
- Client audio messages are binary: byte `0x01` followed by Opus bytes.
  `Channel` decodes them with `sphn.OpusStreamReader` at Mimi's sample rate.
- Model audio uses the same `0x01` + Opus framing in the opposite direction.
  Model text uses message kind `0x07`; reference display text uses `0x09`.
- The bundled Mimi configuration is mono, 24,000 Hz. The live server buffers
  decoded PCM into Mimi-sized frames.
- `moshi/moshi/run_inference.py` is the supported non-browser path for a folder
  of WAV files. `InferenceJob` reads each file through `sphn.read`, requests the
  Mimi sample rate, converts to mono float PCM, and writes a response WAV plus a
  JSON trace.
- The offline command is:

  ```bash
  python -m moshi.run_inference \
    --input-dir INPUT_DIR \
    --output-dir OUTPUT_DIR \
    --max-consecutive-silence-frames 40
  ```

- Startup order is retrieval LLM, reference encoder, then MoshiRAG front end.
  Typical ports are `8002`, `8001`, and `8998` respectively.
- The main environment variables are `REFERENCE_ENCODER_URL`, `LLM_BASE_URL`,
  `LLM_API_KEY`, and `LLM_MODEL_NAME`. Gradium STT additionally uses `STT_URL`
  and `STT_API_KEY`; local STT does not.

## Inference and Remaining Risk

- The offline inference command is the most reproducible automated WAV-input
  path because it is provided by MoshiRAG itself.
- The repository's confirmed WebSocket protocol is sufficient for an
  experimental Python sender, and this project exposes one. Timing still
  matters: audio must be streamed approximately in real time, followed by
  silence so the model can complete its response.
- A virtual microphone is not required for either the offline command or the
  Python WebSocket sender. It is needed only when testing through the browser UI
  while insisting on external audio playback as the browser's microphone.
- Browser audio capture details may change independently of the server protocol.
  The current client is therefore experimental and should be rechecked after
  upstream MoshiRAG updates.

## Minimum Experiment

1. Run the mock file conversion CLI and verify the generated WAV.
2. Start the reference encoder and retrieval LLM.
3. Run MoshiRAG's official folder inference against a directory containing the
   generated English WAV.
4. Only after that succeeds, compare the live `/api/chat` WebSocket sender.
