# MoshiRAG Retrieval Backend Interface

## Investigation Result

`third_party/moshi-rag/` is now available. The concrete retrieval path is not a project-specific `POST /retrieve` endpoint. MoshiRAG treats retrieval as a reference LLM and calls an OpenAI-compatible Chat Completions API.

Relevant files:

- `third_party/moshi-rag/rust/moshi-backend/src/rag_retrieval.rs`
- `third_party/moshi-rag/rust/moshi-backend/src/rag_manager.rs`
- `third_party/moshi-rag/rust/moshi-backend/src/stream_both.rs`
- `third_party/moshi-rag/moshi/moshi/reference/llm_reference_generator.py`
- `third_party/moshi-rag/moshi/moshi/llm/client.py`
- `third_party/moshi-rag/moshi/moshi/inference_utils/rag_manager.py`
- `third_party/moshi-rag/moshi/moshi/inference_utils/inference_job.py`

## Backend Type

The real MoshiRAG retrieval backend is an OpenAI-compatible HTTP endpoint:

- Rust path posts to `{base_url}/chat/completions`.
- Python path uses `openai.OpenAI(base_url=..., api_key=...)` and calls `client.chat.completions.create(...)`.
- Credentials come from `rag_llm_profiles` or environment variables such as `LLM_BASE_URL`, `LLM_MODEL_NAME`, and `LLM_API_KEY`.

The existing provisional `POST /retrieve` API is not what MoshiRAG calls directly. It remains useful for local mock/demo code.

## Server And Startup Entry Points

Observed server-related files:

- `rust/moshi-backend/src/main.rs`
  - Rust binary entry point.
  - Loads config and can download model artifacts when the configured paths require it.
  - This project must not invoke it automatically.
- `rust/moshi-backend/src/stream_both.rs`
  - Main streaming server logic.
  - Loads `MOSHI_RETRIEVAL_LLMS_JSON`.
  - Creates `RagRetrievalEndpoints` and `RagManager`.
- `moshi/moshi/server.py`
  - Python server path.
  - Loads retrieval profiles and requires `REFERENCE_ENCODER_URL`.
- `moshi/moshi/server_conditioner.py`
  - FastAPI reference encoder service.
  - Exposes `GET /health`, `GET /spec`, and `POST /embed`.
  - Loads conditioner weights and can resolve `hf://...` paths, so it must remain opt-in.

## Retrieval Backend Input And Output

MoshiRAG does not pass a JSON document list to retrieval. It sends chat-completion input to a reference LLM:

```json
{
  "model": "configured-reference-model",
  "messages": [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "<reference prompt template><processed conversation>Reference:"}
  ],
  "max_tokens": 256,
  "temperature": 1.0,
  "stop": ["\n"]
}
```

The backend must return an OpenAI-compatible response:

```json
{
  "object": "chat.completion",
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": "短い reference_text"
      }
    }
  ]
}
```

Our `MoshiRAGChatCompletionsAdapter` serves exactly this boundary and maps the user message into `LLMSearchRequest`.

## Input From MoshiRAG

MoshiRAG builds a prompt from conversation context and sends it as a chat completion request.

Rust path:

- `RagManager::fetch_reference_http(...)` builds:
  - system message: `You are a helpful assistant.`
  - user message: bundled reference prompt template + processed conversation context
  - model: configured reference LLM model
  - max tokens, temperature, stop sequence

Python path:

- `LLMReferenceGenerator.process_reference_text(...)` converts context lines:
  - `user:` -> `Human:`
  - `moshi:` -> `moshi:`
  - appends `Reference:`
- `LLMClient.generate(...)` sends OpenAI chat completions.

The processed context shape is approximately:

```text
Human: 最近不安で眠れないです
moshi: 眠れないほど不安なんですね。
Human: 明日の発表のことを考えると止まらなくなります
Reference:
```

## Expected Output

The reference LLM should return a single short reference string as the assistant message content.

Rust then wraps it internally as:

```text
{model_name}\t{content}
```

before sending it through the streaming pipeline. The content itself should be only the reference text.

## Injection Flow

1. Moshi emits `rag_token_id`.
2. `RagManager` waits for `stt_wait_time` / wait steps.
3. The turn manager provides text context.
4. The reference LLM is called through OpenAI-compatible Chat Completions.
5. The returned reference text is sent to the client as `ReferenceText`.
6. The reference is encoded into the model condition named `reference_with_time`.
7. `stream_both.rs` calls `set_streaming_sum_condition("reference_with_time", &ref_text)`.
8. The model continues generation with the reference conditioning active.

Python inference follows the same idea: `RAGManager` obtains `reference_text`, `_async_update_reference(...)` calls the reference encoder endpoint, and the resulting tensor updates streaming sum conditioning.

## Reference Encoder Path

The reference encoder is separate from the reference LLM:

- `REFERENCE_ENCODER_URL` points to the encoder service.
- Python `get_conditioning_remote_async(...)` sends `POST {REFERENCE_ENCODER_URL}/embed` with `{"text": reference_text}`.
- The response is safetensors bytes containing key `tensor`.
- `inference_job.py` updates streaming sum tensors for `reference_with_time`.
- Rust streaming path calls `set_streaming_sum_condition("reference_with_time", &ref_text)` directly in its Candle path.

This project currently bridges only the reference LLM boundary. Starting the real reference encoder remains experimental because it loads model/conditioner weights.

## Adapter Design For This Project

This project now keeps two adapters:

1. `MoshiRAGAdapter`
   - Mock/demo shape.
   - Provides `GET /health` and `POST /retrieve`.
   - Returns `{reference_text, references}` for simple integration scripts.

2. `MoshiRAGChatCompletionsAdapter`
   - Real MoshiRAG-facing shape.
   - Provides an OpenAI-compatible response for `/v1/chat/completions` or `/chat/completions`.
   - Converts MoshiRAG's chat messages into `LLMSearchRequest`.
   - Uses `LLMSearchBackend` with `provider=mock` in tests.
   - Returns reference text in `choices[0].message.content`.

To wire real MoshiRAG to this project, run this project as an OpenAI-compatible reference endpoint and configure MoshiRAG with:

```env
LLM_BASE_URL=http://localhost:<port>/v1
LLM_MODEL_NAME=j-moshi-rag-llm-search
LLM_API_KEY=dummy
```

No model weights need to be downloaded for this adapter boundary.

## Real Bridge Helpers

`src/j_moshi_rag/real_moshi_rag_bridge.py` provides non-loading detection helpers:

- `detect_moshi_rag_paths(...)`
- `build_moshi_rag_bridge_plan(...)`

These functions only inspect files and return environment variable suggestions. They do not import MoshiRAG, start servers, call external APIs, or download weights.
