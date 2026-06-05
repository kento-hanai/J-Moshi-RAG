# J-Moshi + Moshi-RAG Integration Plan

## Current Repository Observation

- `third_party/j-moshi` and `third_party/moshi-rag` are not present in this workspace yet.
- Existing RAG scripts and local Chroma DB files remain untouched.
- This prototype therefore defines a mock-first integration boundary that can be wired to the real third-party code after those directories are added.

## Goal

Build the smallest testable path where a Japanese query is sent to retrieval, retrieved reference text is formatted, and the formatted prompt is handed to a J-Moshi-style generator.

## Proposed Boundary

1. `Retriever`
   - Represents the Moshi-RAG side.
   - Input: Japanese query and `top_k`.
   - Output: `RetrievalResult` objects containing text, source id, score, and metadata.

2. `ReferenceContext`
   - Converts retrieval results into the reference block that will be injected into generation.
   - Keeps source provenance separate from prompt text so tests can verify both.

3. `Generator`
   - Represents the J-Moshi model wrapper.
   - Input: one prompt containing the Japanese query and reference block.
   - Output: generated answer text.

4. `JMoshiRAGPipeline`
   - Orchestrates query -> retrieval -> reference injection -> generation.
   - Does not import third-party modules directly, which keeps the initial prototype free of model downloads.

## Mock-First Implementation

- `InMemoryRetriever` provides deterministic retrieval for tests and smoke runs.
- `MockJMoshiGenerator` echoes the injected prompt with a mock marker.
- Pytest verifies that Japanese query text and retrieved reference text flow into the generator prompt.

## Future Real Wiring

After `third_party/j-moshi` and `third_party/moshi-rag` are available:

1. Add a `JMoshiGenerator` adapter that wraps J-Moshi model loading and exposes `generate(prompt: str) -> str`.
2. Add a `MoshiRAGRetriever` adapter that wraps Moshi-RAG retrieval and returns `RetrievalResult`.
3. Keep model paths and device settings outside the pipeline, for example in a config object or CLI entry point.
4. Add integration tests that use tiny fixtures or monkeypatched adapters before any large model smoke test.

## Non-Goals For This Prototype

- Downloading or loading J-Moshi model weights.
- Modifying files under `third_party`.
- Rebuilding existing Chroma indexes.
- Changing the current Streamlit or database creation scripts.
