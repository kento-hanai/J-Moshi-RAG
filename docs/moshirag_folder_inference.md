# MoshiRAG Folder Inference

## Confirmed Upstream Contract

The source is `third_party/moshi-rag/moshi/moshi/run_inference.py`. Its own
module comment uses the installed-package command:

```bash
python -m moshi.run_inference \
  --input-dir INPUT_DIR \
  --output-dir OUTPUT_DIR \
  --max-consecutive-silence-frames 40
```

The upstream README writes `moshi.moshi.run_inference` because that example is
run from a repository layout where the outer `moshi` directory is a namespace.
This adapter adds `third_party/moshi-rag/moshi` to `PYTHONPATH`, so the exact
module is `moshi.run_inference`.

`INPUT_DIR` contains WAV files directly, not recursively:

```text
INPUT_DIR/
  question.wav
  question.json  # optional sidecar
```

The optional JSON sidecar may contain `topic`, `gt_reference_text`, and
`answer`. The normal LLM-reference experiment does not require it. The output
uses the input stem:

```text
OUTPUT_DIR/
  question.wav
  question.json
```

The JSON trace includes model/user token traces, retrieval timing steps, and
`reference_text`. The WAV is the generated model audio.

## Adapter Safety

`MoshiRAGFolderInference` uses `subprocess` with `shell=False`, a timeout,
captured and truncated output, collision-resistant temporary file names, and an
explicit `execute_real` gate. Exit code zero without the expected WAV is an
error. Temporary input/output folders are removed unless `--keep-intermediate`
is selected.

Real inference needs the MoshiRAG Python environment, its model checkpoint,
`REFERENCE_ENCODER_URL`, and the OpenAI-compatible retrieval settings
`LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL_NAME`. The reference encoder must
already be running. Model loading and downloads are never performed by tests.

