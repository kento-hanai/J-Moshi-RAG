# J-Moshi + RAG Reference Prototype

This is the practical first target for the project.

## Goal

Run J-Moshi as the speech-facing dialogue system, and run this repository as an
outer RAG reference component:

```text
user speech
-> recognized Japanese text
-> local JSONL RAG search
-> answer text grounded in references
-> spoken or displayed by the surrounding J-Moshi application
```

This does not require modifying J-Moshi internals and does not require
MoshiRAG's model-level reference injection to work first.

## One-Command Demo

```powershell
python scripts/run_jmoshi_rag_prototype.py --query "最近、不安で眠れません"
```

Expected flow:

1. Receive Japanese user text.
2. Search `tests/fixtures/knowledge_ja.jsonl`.
3. Format retrieved references.
4. Generate an answer text with the mock J-Moshi adapter.
5. Print the references and answer.

## Local HTTP Server

Start the prototype server:

```powershell
python scripts/run_jmoshi_rag_prototype.py --serve --host 127.0.0.1 --port 5010
```

Check health:

```powershell
curl http://localhost:5010/health
```

Send recognized user text:

```powershell
curl -X POST http://localhost:5010/chat `
  -H "Content-Type: application/json" `
  -d "{\"user_text\":\"最近、不安で眠れません\",\"top_k\":2}"
```

The response includes:

- `answer_text`: text that can be spoken or shown to the user.
- `reference_text`: retrieved reference text used for grounding.
- `references`: source ids and scores.

## Browser Voice Prototype

Start the same server and open the voice UI:

```powershell
py -3.9 scripts\run_jmoshi_rag_prototype.py --serve --host 127.0.0.1 --port 5010
```

Then open:

```text
http://localhost:5010/voice
```

Flow:

1. The browser recognizes Japanese speech from the microphone.
2. The recognized text is sent to `POST /chat`.
3. The server searches `data/knowledge_papers_ja.jsonl`.
4. The mock J-Moshi adapter generates a reference-grounded Japanese answer.
5. The browser reads the answer aloud with speech synthesis.

Chrome or Edge is recommended. Allow microphone access when the browser asks.
This path completes the local prototype as:

```text
RAG server + speech recognition + speech synthesis
```

No real J-Moshi model, external API, or large model download is required for
this browser voice prototype.

## J-Moshi + RAG Integrated UI

This mode is the practical integration target:

```text
J-Moshi: listening, backchannels, turn-taking feel
RAG server: paper search and answer content
Browser: Japanese speech recognition and speech synthesis for the RAG answer
```

Start real J-Moshi on the GPU machine:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-server
```

In another PowerShell, open the tunnel:

```powershell
ssh -N -L 18998:127.0.0.1:8998 hanai@endo-desktop
```

Then start the local RAG server:

```powershell
py -3.9 scripts\run_jmoshi_rag_prototype.py `
  --serve `
  --host 127.0.0.1 `
  --port 5010 `
  --jmoshi-url http://localhost:18998
```

Open:

```text
http://localhost:5010/jmoshi-rag
```

The page shows J-Moshi on the left and the paper RAG answer panel on the right.
Talk to J-Moshi for the speech-facing interaction. When a contentful answer is
needed, press the RAG panel's speech button as well. The RAG server searches the
10 paper summaries and reads the answer aloud.

Current limitation: this does not modify the internals of the running J-Moshi
model. It is an operational integration where J-Moshi provides the interactive
voice presence and the RAG side provides grounded answer content. Directly
injecting the RAG answer into J-Moshi's internal generation path remains a later
MoshiRAG-style model integration task.

## Role Of Real J-Moshi

The current prototype keeps real J-Moshi optional:

- J-Moshi can provide the speech interface and natural turn-taking.
- This RAG prototype provides grounded answer text.
- If deeper MoshiRAG-style integration succeeds later, this prototype remains a
  fallback and comparison baseline.

## Fallback Design

If direct J-Moshi + MoshiRAG integration is too difficult, use:

```text
J-Moshi: backchannels, listening behavior, speech-facing timing
RAG + LLM: contentful answer generation
```

This still supports a "full-duplex-like" Japanese voice dialogue prototype for
graduation research.
