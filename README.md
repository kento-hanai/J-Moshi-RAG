# J-Moshi-RAG

Mock-first prototype for connecting J-Moshi, MoshiRAG-style retrieval, and LLM Search RAG.

## Current Status

Task C completed the base mock RAG pipeline:

- Local JSONL Japanese retrieval backend
- `ReferenceContext` formatting
- Mock J-Moshi generator
- Config loading for J-Moshi Hugging Face repo id
- No real model loading in pytest or demos

This iteration adds:

- `LLMSearchBackend` for conversation-aware reference generation
- `MoshiRAGAdapter` with mock/demo `/retrieve` and `/health` shapes
- `MoshiRAGChatCompletionsAdapter` for the real MoshiRAG OpenAI-compatible reference LLM interface
- `MockJMoshiAdapter` that consumes `user_text` and `reference_text`
- One-command integration demo from Japanese input to final mock response
- non-loading real bridge helpers that inspect `third_party/moshi-rag` without starting heavy services

Current arrival point:

- Mock adapter server works on `localhost:5001`.
- `LLMSearchBackend` can serve both local `/retrieve` demos and an OpenAI-compatible reference LLM boundary.
- Real MoshiRAG/J-Moshi startup is documented but remains experimental and opt-in.

## Run Tests

```powershell
pytest
```

If `pytest` is not installed:

```powershell
py -m venv .test-venv
.\.test-venv\Scripts\python.exe -m pip install pytest
.\.test-venv\Scripts\python.exe -m pytest
```

## Mock JSONL Demo

```powershell
python scripts/run_mock_demo.py --query "最近不安で眠れません"
```

This checks Japanese input, local JSONL retrieval, reference formatting, mock generation, and final output.

## J-Moshi x MoshiRAG x LLM Search Demo

```powershell
python scripts/run_moshi_rag_llm_search_demo.py --query "最近、不安で眠れません" --provider mock
```

Expected flow:

1. Receive Japanese user input.
2. Store it as conversation history.
3. Generate `reference_text` with `LLMSearchBackend`.
4. Convert it to MoshiRAG adapter-compatible response data.
5. Pass it to `MockJMoshiAdapter`.
6. Print the final mock J-Moshi response.

## MoshiRAG Adapter Shapes

There are three related pieces on purpose:

- `MoshiRAGAdapter`
  - Local mock/demo API.
  - Exposes `POST /retrieve` and `GET /health`.
  - Returns `{reference_text, references}`.
  - Used by `scripts/run_moshi_rag_llm_search_demo.py`.

- `MoshiRAGChatCompletionsAdapter`
  - Real MoshiRAG-facing adapter based on `third_party/moshi-rag`.
  - MoshiRAG calls an OpenAI-compatible reference LLM endpoint, not `POST /retrieve`.
  - Exposes `/v1/chat/completions` or `/chat/completions` through `create_app(...)`.
  - Returns `choices[0].message.content` as the reference text that MoshiRAG injects into `reference_with_time`.

- `real_moshi_rag_bridge`
  - Does not start MoshiRAG.
  - Detects candidate files such as `rag_manager.rs`, `stream_both.rs`, `server_conditioner.py`, and `llm_reference_generator.py`.
  - Provides env var suggestions for pointing real MoshiRAG at this project's mock reference LLM endpoint.

For real MoshiRAG wiring, configure its reference LLM endpoint like:

```env
LLM_BASE_URL=http://localhost:<port>/v1
LLM_MODEL_NAME=j-moshi-rag-llm-search
LLM_API_KEY=dummy
```

The mock provider can serve that boundary without downloading model weights.

## MoshiRAG Adapter Server

1つ目のPowerShell:

```powershell
cd "C:\Users\kento\OneDrive - 学校法人立命館\ドキュメント\4回春\卒業研究2\sotuken\J-Moshi-RAG"
.\.venv\Scripts\Activate.ps1
python scripts/run_moshi_rag_adapter_server.py --host 127.0.0.1 --port 5001 --provider mock
```

2つ目のPowerShell:

```powershell
curl http://localhost:5001/health
```

Expected response:

```json
{
  "status": "ok",
  "backend": "llm_search",
  "provider": "mock"
}
```

POST確認:

```powershell
curl -X POST http://localhost:5001/retrieve `
  -H "Content-Type: application/json" `
  -d "{\"session_id\":\"test-user\",\"conversation\":[{\"role\":\"user\",\"content\":\"最近、不安で眠れません\"}]}"
```

With `--provider mock`, the server does not call external APIs, read `.env`, load J-Moshi, or download model weights. The default host is `127.0.0.1`; the default port is `5001`.

## third_party Setup

Place external code under:

```text
third_party/j-moshi/
third_party/moshi-rag/
```

These directories are read-only from this project's perspective. The mock tests do not import heavy MoshiRAG/J-Moshi modules and do not download model weights.

## Real Bridge Exploration

Recommended order:

1. Run tests with `pytest`.
2. Start the mock adapter server and check `/health`.
3. Run the mock integration demo.
4. Inspect `docs/moshi_rag_backend_interface.md` and `docs/j_moshi_adapter_plan.md`.
5. Use `build_moshi_rag_bridge_plan(...)` to verify local candidate paths.
6. Only then attempt real MoshiRAG/J-Moshi startup.

Windows note: real MoshiRAG/J-Moshi can be difficult on Windows because the documented runtime expects Linux GPU environments, CUDA/PyTorch-compatible dependencies, a reference encoder service, and large model weights. Keep all real startup explicit and experimental.

## Optional Real Providers

`mock` is the only provider used in tests and demos by default. Optional provider names are reserved:

- `--provider gemini` reads `GOOGLE_API_KEY`
- `--provider openai` reads `OPENAI_API_KEY`

The optional providers are experimental placeholders and do not run in pytest. Do not hardcode API keys.

## Environment Example

Copy `.env.example` if you want local environment variables:

```env
RAG_BACKEND=llm_search
LLM_PROVIDER=mock
GOOGLE_API_KEY=
OPENAI_API_KEY=
JMOSHI_HF_REPO=
HF_TOKEN=
```

HF tokens are read from the environment variable named by `j_moshi.hf_token_env` in `configs/j_moshi_rag.yaml`.

## Real J-Moshi Status

Real J-Moshi loading is optional and experimental. `third_party/j-moshi/` currently appears to contain a static demo site and media assets rather than a Python model-loading API, so `RealJMoshiAdapter` remains a disabled boundary until the actual loading entry point is available.

The documented J-Moshi launch path is:

```powershell
python -m moshi.server --hf-repo nu-dialogue/j-moshi-ext
```

This requires the external `moshi` package and a suitable GPU runtime. Do not run it as part of pytest or mock demos.

## Docs

- `docs/integration_plan.md`
- `docs/moshi_rag_backend_interface.md`
- `docs/j_moshi_adapter_plan.md`

## Next Steps

- Point real MoshiRAG's `LLM_BASE_URL` to this project's adapter server and test only the reference LLM boundary first.
- Start MoshiRAG's `server_conditioner.py` reference encoder explicitly when model weights and GPU are available.
- Implement real Gemini/OpenAI provider calls behind explicit opt-in flags.
- Add a subprocess-based `RealJMoshiAdapter` around `python -m moshi.server --hf-repo ...` only after the server API contract is understood.
- Add a small end-to-end smoke test that can run only when real credentials and model paths are explicitly provided.
