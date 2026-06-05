# J-Moshi Adapter Plan

## Current Observation

`third_party/j-moshi/` is now present. It is not a Python model implementation package. It contains:

- `README.md` / `README-en.md`
- a static demo site (`index.html`, `static/`)
- media samples

The README identifies the executable path for real J-Moshi as the official Kyutai Moshi Python package:

```bash
pip install moshi<=0.2.2
python -m moshi.server --hf-repo nu-dialogue/j-moshi-ext
```

## Model Repositories

The documented Hugging Face repos are:

- `nu-dialogue/j-moshi`
- `nu-dialogue/j-moshi-ext`

Each repo contains:

- `model.safetensors`
- `tokenizer_spm_32k_3.model`
- `tokenizer-e351c8d8-checkpoint125.safetensors`

The model is based on Kyutai Moshi/Mimi assets such as `kyutai/moshiko-pytorch-bf16`.

## Startup And Runtime Requirements

The documented runtime requires:

- Python 3.10+
- `moshi<=0.2.2`
- Linux GPU machine
- at least 24GB VRAM

This is likely to be fragile on Windows and should remain optional.

## Current Adapter Boundary

`MockJMoshiAdapter` accepts:

- `user_text`: Japanese user utterance.
- `reference_text`: MoshiRAG/LLM search reference text.

It returns a Japanese response that behaves as if J-Moshi used RAG context. Tests use only this mock adapter.

## Real Adapter Options

### Preferred First Real Boundary: Separate Process

Run real J-Moshi as a separate `moshi.server` process:

```bash
python -m moshi.server --hf-repo nu-dialogue/j-moshi-ext
```

This is safer than importing internals because:

- `third_party/j-moshi` does not expose a Python class.
- `moshi.server` is the documented entry point.
- model loading is heavy and should not happen at import time.
- subprocess launch can be guarded by explicit user action.

### Direct Python Class Boundary

Direct class integration is not currently recommended. The actual Python code lives in the `moshi` package, not this J-Moshi repo, and would need a separate inspection of the installed package or Kyutai source tree.

## Real Adapter Plan

1. Keep `RealJMoshiAdapter` disabled by default.
2. Read Hugging Face repo id from `configs/j_moshi_rag.yaml`.
3. Read HF token from environment only.
4. Add an explicit subprocess wrapper only when the user opts in.
5. Do not download weights during import, pytest, or mock demos.
6. Treat RAG integration as a server-to-server boundary first:
   - J-Moshi/Moshi server produces or consumes conversation/audio.
   - MoshiRAG reference LLM bridge supplies `reference_text`.
   - Real-time audio wiring remains a later milestone.

## Experimental Notes

For a real combined J-Moshi + MoshiRAG experiment, the next likely path is:

1. Run this project's adapter server as an OpenAI-compatible reference LLM.
2. Configure MoshiRAG `LLM_BASE_URL`, `LLM_MODEL_NAME`, and `LLM_API_KEY`.
3. Start MoshiRAG with its reference encoder service and model weights explicitly.
4. Separately test J-Moshi through `moshi.server --hf-repo nu-dialogue/j-moshi-ext`.
5. Decide whether J-Moshi should replace MoshiRAG's base Moshi model, or whether it should be a separate downstream response server.
