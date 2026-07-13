# MoshiRAG x J-Moshi Integration Plan

## Research Goal

The main goal is now to apply MoshiRAG's asynchronous LLM reference architecture
to the Japanese full-duplex speech dialogue model J-Moshi.

Research wording:

```text
本研究では、MoshiRAGの非同期LLM参照アーキテクチャを日本語full-duplex音声対話モデルJ-Moshiへ適用し、日本語音声対話における外部知識参照応答の実現可能性を検証する。
```

The in-repo `LLMSearchBackend` remains useful as mock, fallback, and comparison
infrastructure, but it is no longer the main target.

## MoshiRAG Structure From Code

MoshiRAG has three cooperating parts.

Front-end model:

- PyTorch server: `third_party/moshi-rag/moshi/moshi/server.py`
- Rust server: `third_party/moshi-rag/rust/moshi-backend/src/main.rs`
- Python default RAG repo: `kyutai/moshika-rag-pytorch-bf16`
- Rust default RAG repo: `kyutai/moshika-rag-candle-bf16`
- WebSocket endpoint: Python server exposes `/api/chat`; health is `/api/health`.
- Web UI port: `8998` by default.

Reference encoder:

- Python service: `third_party/moshi-rag/moshi/moshi/server_conditioner.py`
- Default port: `8001`
- API:
  - `GET /health`
  - `GET /spec`
  - `POST /embed` with JSON `{"text": "..."}`
- Output: safetensors bytes containing a `tensor` entry.
- Main server reads `REFERENCE_ENCODER_URL`, then calls `/embed`.

LLM reference backend:

- Python generator: `third_party/moshi-rag/moshi/moshi/reference/llm_reference_generator.py`
- OpenAI-compatible client: `third_party/moshi-rag/moshi/moshi/llm/client.py`
- Required env in single-backend mode:
  - `LLM_BASE_URL`
  - `LLM_API_KEY`
  - `LLM_MODEL_NAME`
- Optional multi-backend env:
  - `MOSHI_RETRIEVAL_LLMS_JSON`
- The LLM backend is text-in/text-out and can be vLLM, a remote OpenAI-compatible
  API, or this project's mock adapter for comparison.

## Retrieval Trigger And Reference Injection

The key Python path is:

1. `server.py` creates `ServerState`.
2. `ServerState` creates `LLMReferenceGenerator`.
3. Each websocket `Channel` owns a `RAGManager`.
4. `Channel._output_loop()` checks generated text tokens.
5. If `text_token == lm_model.rag_token_id`, the model emitted the retrieval
   trigger. The UI displays `[RET]`.
6. `RAGManager.trigger()` starts background reference generation.
7. `LLMReferenceGenerator.generate_reference_text()` sends conversation context
   to the OpenAI-compatible LLM reference backend.
8. `Channel._handle_reference_text()` sends the reference text to the UI.
9. `Channel._async_update_reference()` calls `REFERENCE_ENCODER_URL/embed`.
10. The encoded tensor is passed to
    `lm_gen.update_streaming_sum_tensors(...)`.

The important point is that MoshiRAG does not simply append reference text to a
prompt. It encodes reference text into the `reference_with_time` conditioning
stream and injects it into the running full-duplex model.

## Model And Config Points

Important files:

- `third_party/moshi-rag/moshi/moshi/models/loaders.py`
  - `DEFAULT_RAG_REPO = "kyutai/moshika-rag-pytorch-bf16"`
  - `CheckpointInfo.from_hf_repo(...)`
  - `get_moshi(...)`
- `third_party/moshi-rag/configs/moshirag.json`
  - `rag_token_id: 4`
  - `conditioners.reference_with_time`
  - `fuser.streaming_sum: ["reference_with_time"]`
  - `reference_with_time.multi_arc_encoder.hf_repo: kyutai/ARC4_Encoder_Llama`
- `third_party/moshi-rag/moshi/moshi/inference_utils/utils.py`
  - skips local `reference_with_time` conditioner when `REFERENCE_ENCODER_URL`
    is set
  - fetches reference embeddings remotely from `/embed`

The main Python server accepts:

```bash
python -m moshi.server --hf-repo <repo>
```

So `nu-dialogue/j-moshi-ext` is syntactically a candidate, but compatibility is
not guaranteed.

## J-Moshi Replacement Hypothesis

Known standalone J-Moshi command:

```bash
python -m moshi.server --hf-repo nu-dialogue/j-moshi-ext
```

MoshiRAG-like candidate after default MoshiRAG works:

```bash
REFERENCE_ENCODER_URL=http://127.0.0.1:8001 \
LLM_BASE_URL=http://127.0.0.1:8002/v1 \
LLM_API_KEY=dummy \
LLM_MODEL_NAME=<reference-llm> \
python -m moshi.server \
  --host 0.0.0.0 \
  --port 8998 \
  --hf-repo nu-dialogue/j-moshi-ext \
  --init-active-speaker model
```

This is only a first experiment. It may fail during config loading, checkpoint
loading, tokenizer loading, conditioner construction, or runtime generation.

## Compatibility Risks

High-risk requirements:

- J-Moshi config must expose a compatible `rag_token_id`, or the model will not
  trigger retrieval.
- J-Moshi config must define a compatible `reference_with_time` conditioner, or
  the reference encoder injection path will not match.
- `reference_with_time` outputs must match the LM hidden dimension and fuser
  expectations.
- J-Moshi tokenizer and MoshiRAG text tokenizer may differ.
- J-Moshi audio tokenizer / Mimi configuration may differ.
- Even if tensors load, J-Moshi may not have been trained to use the MoshiRAG
  reference stream.

Additional training is likely needed if:

- `nu-dialogue/j-moshi-ext` lacks the RAG trigger token behavior.
- The model lacks the `reference_with_time` conditioner weights.
- The model ignores or destabilizes under streaming reference embeddings.
- Japanese reference usage requires Japanese-specific instruction tuning or RAG
  fine-tuning.

Additional training may not be needed for the first smoke test if:

- J-Moshi is structurally derived from a Moshi config that accepts the same
  `rag_token_id` and conditioning stream.
- The reference encoder output dimension and fuser path match.
- The model can tolerate empty or weak reference conditioning.

## Minimal Remote Commands

1. Confirm remote runner health:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode health
```

2. Confirm mock remains working:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode mock-demo `
  --query "最近、不安で眠れません"
```

3. Check MoshiRAG files and environment without loading models:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-check
```

4. Print the MoshiRAG startup plan:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-plan
```

5. Print the J-Moshi substitution plan:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-moshirag-plan
```

6. Only after dependencies, HF cache, reference encoder, and LLM backend are
   ready, allow real MoshiRAG startup explicitly:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-server `
  --execute-real
```

Without `--execute-real`, `moshirag-server` only prints candidate commands.

## Next Experiments

1. Run `moshirag-check` on `endo-desktop`.
2. Install/prepare MoshiRAG dependencies in an explicit remote environment.
3. Start a low-latency OpenAI-compatible reference LLM backend.
4. Start `server_conditioner.py` for `reference_with_time`.
5. Start the default MoshiRAG front-end with `kyutai/moshika-rag-pytorch-bf16`.
6. Verify `[RET]`, LLM reference text generation, `/embed`, and UI reference
   display.
7. Only then try `--hf-repo nu-dialogue/j-moshi-ext`.

## Implemented Hybrid Boundary

The project now has two explicit reference paths:

1. `OpenAILLMSearchProvider` sends conversation history to an
   OpenAI-compatible `/v1/chat/completions` endpoint and returns a concise
   Japanese `reference_text`. This path is fully testable without loading a
   speech model.
2. Remote mode `jmoshi-moshirag-server` launches the MoshiRAG Python runtime
   with `nu-dialogue/j-moshi-ext` model files and the
   `kyutai/moshika-rag-pytorch-bf16` RAG configuration. It is guarded by
   `--execute-real` and does not modify `third_party`.

The second path is an architecture experiment, not a trained model. A successful
startup shows that the J-Moshi checkpoint can be loaded by the MoshiRAG runtime.
It does not prove that J-Moshi will emit `rag_token_id=4` or use the injected
`reference_with_time` tensor correctly. If either behavior is absent, the next
step is fine-tuning with retrieval-token and reference-conditioning examples.

For a non-model fallback, `build_reference_system_prompt()` combines the user
utterance and `reference_text` into a Japanese instruction. The current
standalone J-Moshi HTTP/WebSocket server has no confirmed text-prompt injection
endpoint, so this prompt is intended for a text-conditioned generator or a
future server extension rather than the unchanged J-Moshi server.
