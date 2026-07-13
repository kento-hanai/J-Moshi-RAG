# J-Moshi-RAG

Prototype for connecting J-Moshi with local RAG reference retrieval.

Research wording:

```text
本研究では、MoshiRAGの非同期LLM参照アーキテクチャを日本語full-duplex音声対話モデルJ-Moshiへ適用し、日本語音声対話における外部知識参照応答の実現可能性を検証する。
```

## Current Status

Current main goal:

- Complete a working J-Moshi + RAG reference prototype first.
- Keep J-Moshi as the speech-facing system and connect RAG outside the model.
- Treat deeper MoshiRAG-style model-internal reference injection as a later
  experimental direction.

The custom `LLMSearchBackend` and local JSONL retrieval are now practical
prototype components, fallback infrastructure, and comparison baselines.

The mock RAG pipeline still provides:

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

- `scripts/run_jmoshi_rag_prototype.py` runs the practical J-Moshi + RAG
  reference prototype.
- Mock adapter server works on `localhost:5001`.
- `LLMSearchBackend` can serve both local `/retrieve` demos and an OpenAI-compatible reference LLM boundary.
- Remote GPU execution works on `endo-desktop`.
- J-Moshi standalone remote startup has succeeded with `jmoshi-server`.
- The J-Moshi UI can be opened locally through an SSH tunnel.
- Real MoshiRAG/J-Moshi-MoshiRAG integration remains experimental and opt-in.

## Practical J-Moshi + RAG Prototype

This is the current first target for graduation research.

```powershell
python scripts/run_jmoshi_rag_prototype.py --query "最近、不安で眠れません"
```

Expected flow:

1. Receive Japanese user text.
2. Search the local JSONL knowledge base based on the 10 paper PDFs used in
   `firsttype-RAG/RAG-app-paper.py`.
3. Build a reference-grounded answer.
4. Return answer text that can be spoken or displayed by the surrounding J-Moshi app.

The default knowledge file is:

```text
data/knowledge_papers_ja.jsonl
```

It contains the 10 paper-derived entries from the previous LINE/RAG prototype:

- Gollwitzer: If-Then planning
- Nolen-Hoeksema: rumination
- Teasdale: mindfulness / decentering
- Downey and Feldman: rejection sensitivity
- Festinger: social comparison
- Burns and Spangler: perfectionism / small-step action
- Iyengar and Lepper: choice overload
- Dhar: choice deferral
- Michie: COM-B behavior change model
- Bargh: priming

Run it as a local HTTP component:

```powershell
python scripts/run_jmoshi_rag_prototype.py --serve --host 127.0.0.1 --port 5010
```

Open the browser voice UI:

```text
http://localhost:5010/voice
```

On this Windows PC, if `python` points to a broken or different interpreter,
use:

```powershell
py -3.9 scripts\run_jmoshi_rag_prototype.py --serve --host 127.0.0.1 --port 5010
```

The voice UI completes the local path:

```text
microphone speech -> browser Japanese speech recognition -> /chat RAG server
-> paper-grounded answer text -> browser Japanese speech synthesis
```

Chrome or Edge is recommended. The first run requires microphone permission.

### J-Moshi + RAG Integrated Voice Demo

This is the practical combined demo:

```text
J-Moshi: 相槌、聞き取り、発話タイミング
RAG server: 文献検索、回答内容の生成
Browser: RAG回答の音声認識と読み上げ
```

最短手順:

```powershell
.\scripts\start_jmoshi_rag_full_demo.ps1
```

このランチャーは3つのPowerShellを開きます。

- GPU PC上のJ-Moshiサーバ
- `localhost:18998` へのSSHトンネル
- ローカルの文献RAGサーバ

SSHパスワードを聞かれたら、開いたPowerShell内で入力してください。
GPU PCの `8998` 番ポートに既存のJ-Moshiサーバがいて `/api/health`
がOKなら、新しく起動せず既存サーバを再利用します。これにより、
J-Moshiを二重起動してCUDAメモリ不足になることを避けます。
J-Moshi単体サーバでは `/api/health` が404になることがあります。その場合も
Web UIの `/` が表示できれば既存J-Moshiとして扱います。
準備できたら次で確認します。

```powershell
py -3.9 scripts\check_jmoshi_rag_integration.py --wait 300 --interval 10
```

全部OKになったら、同じタブで使える統合画面だけを開きます。

```text
http://localhost:5010/jmoshi-rag
```

この画面では、左側にJ-Moshi、右側に文献RAGの操作パネルが表示されます。
通常はこの1つのタブだけで確認します。

マイクを使う場合は、VS Codeやエディタ内のWebサイトプレビューではなく、
ChromeまたはEdgeの通常ウィンドウで開いてください。プレビュー画面では
ブラウザがマイク権限をiframe内のJ-Moshi UIへ渡せず、
`Please enable your microphone before proceeding` と表示されることがあります。
統合UI側のJ-Moshi iframeには `microphone` と `autoplay` の許可を付けています。

手動で1つずつ起動する場合は、以下の順番です。

1つ目のPowerShellで、GPU PC上のJ-Moshiを起動します。

```powershell
.\scripts\remote\run_remote_jmoshi_server.ps1 `
  -HostName hanai@endo-desktop `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git
```

2つ目のPowerShellで、J-Moshi UIへのトンネルを開きます。

```powershell
ssh -N -L 18998:127.0.0.1:8998 hanai@endo-desktop
```

3つ目のPowerShellで、ローカルの文献RAGサーバを起動します。

```powershell
py -3.9 scripts\run_jmoshi_rag_prototype.py `
  --serve `
  --host 127.0.0.1 `
  --port 5010 `
  --jmoshi-url http://localhost:18998
```

またはヘルパーを使います。

```powershell
.\scripts\run_jmoshi_rag_integrated_demo.ps1
```

ブラウザで同じタブ用の統合画面を開きます。

```text
http://localhost:5010/jmoshi-rag
```

起動確認:

```powershell
py -3.9 scripts\check_jmoshi_rag_integration.py --wait 300 --interval 10
```

期待する状態:

```text
[OK] RAG health
[OK] RAG chat
[OK] Integrated UI
[OK] J-Moshi health
```

J-Moshiをまだ起動していない段階では、RAG側だけを確認できます。

```powershell
py -3.9 scripts\check_jmoshi_rag_integration.py --skip-jmoshi
```

左側にJ-Moshi、右側に文献RAGの回答パネルが表示されます。内容のある回答が
必要な場面で `RAG聞き取り開始` を押すと、10本の文献データベースを検索した
回答が表示されます。

右側パネルでは `必要な時だけRAGを自動で使う` が既定でオンです。
発話が「不安で眠れない」「根拠を知りたい」「どうしたらよいか」のように
内容回答や文献参照を必要とする場合だけRAGを使い、短い相槌や挨拶では
RAGを呼ばずにJ-Moshi側の応答に任せます。

J-MoshiとRAGが同時に喋るのを避けるため、`RAG回答中はJ-Moshiを強制停止する`
が既定でオンです。RAGが必要だと判断した時は、画面上で
「ちょっと調べてみますね。」と引き継いでから、J-Moshiの画面を一時的に
空画面へ退避し、RAG回答だけを読み上げます。RAG回答が終わるとJ-Moshi画面を
再読み込みします。

この方法はJ-Moshiの発話を止める効果が強い一方で、J-Moshi側の接続は一度
切り替わります。RAG回答後にJ-Moshi画面で再度 `Connect` が必要になる場合が
あります。

RAG回答後には、右側パネルに `J-Moshiに深掘りしてもらうための引き継ぎ文`
が表示されます。`J-Moshi深掘り用に読み上げ` を押すと、RAG回答の要点を
J-Moshiに聞かせるための短い文を読み上げます。これにより、RAGが出した
文献ベースの回答を踏まえて、J-Moshi側に追加質問や深掘りを続けさせる
運用を試せます。

RAG回答の読み上げは既定でオンです。読み上げたくない場合は、右側パネルの
`RAG回答を読み上げる` のチェックを外してください。読み上げ速度は通常より
少し速めにしています。

RAG側に音声入力を渡すには、右側の `RAG聞き取り開始` を押してください。
J-Moshiのマイク入力が自動的にRAGへ転送されるわけではありません。
ブラウザの音声認識は10秒台で一度止まることがありますが、RAG側は
5分以内なら自動で再開し、確定した発話を `/chat` へ送ります。

J-Moshiが短時間で止まる場合は、J-Moshi iframeとRAG側音声認識が同じ
マイクを取り合っている可能性があります。その場合は次のどちらかで確認します。

- まずJ-Moshiだけ接続し、J-Moshiが安定して動くことを確認する
- 内容回答が必要な時だけ、右側の `RAG聞き取り開始` を押す

どうしても同じタブの中でJ-Moshiが不安定な場合の切り分け用としてのみ、
iframeを使わないRAG controllerを残しています。通常の実験では
`http://localhost:5010/jmoshi-rag` を使ってください。

```text
http://localhost:5010/rag-controller
```

13秒程度で `disconnect` になる場合は、出力テキスト長の制限ではなく、
J-Moshi/MoshiのWebSocket音声ストリームが「有効な音声入力を受け取れていない」
と判断して切断している可能性が高いです。5分制限は会話の最大長であり、
無音・マイク権限・ブラウザ制約・WebSocketの入力停止がある場合はそれより早く
切れます。切り分けは次の順で行います。

1. Chromeで `http://localhost:18998` を直接開く
2. RAG controllerやWebサイトプレビューを閉じ、J-Moshiだけで接続する
3. アドレスバー左の権限アイコンでマイクが許可されているか確認する
4. スピーカーではなくイヤホンを使い、エコーを避ける
5. J-Moshi単体が安定してから `http://localhost:5010/jmoshi-rag` を開く

この段階では、RAG回答をJ-Moshiモデル内部へ直接注入しているわけでは
ありません。J-Moshiは音声対話の存在感とタイミングを担当し、文献に
基づく回答内容はRAGサーバが担当します。

Check health:

```powershell
curl http://localhost:5010/health
```

Send text from speech recognition or a UI:

```powershell
curl -X POST http://localhost:5010/chat `
  -H "Content-Type: application/json" `
  -d "{\"user_text\":\"最近、不安で眠れません\",\"top_k\":2}"
```

If direct J-Moshi + MoshiRAG integration is too difficult, use this fallback:

```text
J-Moshi: backchannels, listening behavior, speech-facing timing
RAG + LLM: contentful answer generation
```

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

## Remote GPU Execution

Local Windows is the editing and git machine. A remote GPU host should only
clone or pull this repository and run commands. The default remote workdir is
`$HOME/.cache/j-moshi-rag-runner`, and the remote `.venv` is created at the
remote repo root:

```text
$HOME/.cache/j-moshi-rag-runner/repo/.venv
```

Dry-run first; this prints the SSH command without connecting:

```powershell
python scripts/remote_run.py `
  --host your-tailscale-host `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode health `
  --dry-run
```

Health check over Tailscale SSH:

```powershell
.\scripts\remote\run_remote_health.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git `
  -Branch main
```

Run the mock demo on the remote host:

```powershell
.\scripts\remote\run_remote_mock_demo.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git `
  -Query "最近、不安で眠れません"
```

Start the mock adapter server on the remote host:

```powershell
.\scripts\remote\run_remote_adapter_server.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git `
  -Port 5001 `
  -Provider mock
```

Clone or update `third_party` on the remote host only:

```powershell
.\scripts\remote\run_remote_clone_third_party.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git
```

Inspect real J-Moshi/MoshiRAG readiness without starting heavy models:

```powershell
.\scripts\remote\run_remote_real_jmoshi_plan.ps1 `
  -HostName your-tailscale-host `
  -RepoUrl https://github.com/kento-hanai/J-Moshi-RAG.git
```

See `docs/remote_gpu_execution.md` for the full flow. The remote bootstrap does
not run system package managers, does not use administrator commands, and tests
do not open real SSH connections.

### MoshiRAG First, Then J-Moshi

The next research step is MoshiRAG standalone execution, then J-Moshi front-end
substitution. The custom `LLMSearchBackend` remains available only for mock,
fallback, and comparison.

Check MoshiRAG files and environment without loading models:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-check
```

Print the MoshiRAG startup plan:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-plan
```

Print the J-Moshi substitution plan based on MoshiRAG code:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-moshirag-plan
```

Check the dedicated MoshiRAG runtime venv:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-env-check `
  --moshirag-venv "~/venvs/moshi-rag"
```

Start the reference encoder first:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-reference-encoder `
  --moshirag-venv "~/venvs/moshi-rag" `
  --reference-port 8001 `
  --execute-real
```

Then start MoshiRAG front-end in another session:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-server `
  --moshirag-venv "~/venvs/moshi-rag" `
  --moshirag-port 8998 `
  --reference-port 8001 `
  --execute-real
```

`moshirag-server` is guarded. Without `--execute-real`, it only prints candidate
commands because real model loading or large Hugging Face downloads may occur:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-server
```

Real execution must be explicit:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-server `
  --execute-real
```

### Remote J-Moshi Server

Use two separate virtual environments:

- `J-Moshi-RAG/.venv` is for the J-Moshi-RAG mock demos, adapter server, and
  remote runner.
- `~/venvs/j-moshi` is for the real J-Moshi runtime with `moshi`, `torch`, CUDA,
  and GPU dependencies.

If `real-jmoshi-plan` prints `torch importable: False` inside `J-Moshi-RAG/.venv`,
that is okay as long as `~/venvs/j-moshi` can import torch.

Recommended order:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode health
```

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode mock-demo `
  --query "最近、不安で眠れません"
```

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-check
```

Start real J-Moshi in the foreground:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-server
```

`jmoshi-server` uses `~/venvs/j-moshi` by default and runs:

```bash
python -m moshi.server --hf-repo nu-dialogue/j-moshi-ext
```

This may download model files if they are not already cached. J-Moshi server is
a long-running foreground process, so keep that PowerShell/SSH session open.

In another local PowerShell, start the tunnel:

```powershell
ssh -N -L 18998:127.0.0.1:8998 hanai@endo-desktop
```

Then open:

```text
http://localhost:18998
```

The `ssh -N -L ...` command only forwards the port; it does not start J-Moshi.
Start J-Moshi on `endo-desktop` first, then open the tunnel.

### MoshiRAG with OpenAI API

MoshiRAG's retrieval LLM backend uses an OpenAI-compatible chat API. You can use
your OpenAI API key for this part. This is different from a ChatGPT web
subscription; create an API key on the OpenAI platform and keep it out of git.

The project's own `OpenAILLMSearchProvider` is now functional as well. It sends
the conversation history to `/v1/chat/completions`, asks for a short Japanese
reference paragraph, and returns that paragraph in the same `reference_text`
boundary used by the mock provider. A local smoke run is:

```powershell
$env:OPENAI_API_KEY="sk-..."
$env:OPENAI_MODEL="gpt-4o-mini"
python scripts/run_moshi_rag_llm_search_demo.py `
  --query "最近、不安で眠れません" `
  --provider openai `
  --show-fallback-prompt
```

`--show-fallback-prompt` also prints a text instruction containing the user
utterance and generated reference. This is the fallback boundary for a future
text-conditioned model; the standalone J-Moshi server currently has no public
HTTP endpoint for injecting that text into an active audio conversation.

On the remote GPU PC:

```bash
ssh hanai@endo-desktop
cat > ~/.j-moshi-rag.env
export OPENAI_API_KEY=sk-your-key-here
```

Press `Ctrl+D` after the `export` line, then protect the file:

```bash
chmod 600 ~/.j-moshi-rag.env
```

Reference encoder first:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-reference-encoder `
  --moshirag-venv "~/venvs/moshi-rag" `
  --reference-port 8001 `
  --execute-real
```

On a single 32 GB GPU, the reference encoder and J-Moshi may not fit at the
same time. In that case, keep the GPU available for J-Moshi and run the
reference encoder on CPU by adding `--reference-device cpu`:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-reference-encoder `
  --moshirag-venv "~/venvs/moshi-rag" `
  --reference-port 8001 `
  --reference-device cpu `
  --execute-real
```

CPU reference encoding is slower, but avoids competing with J-Moshi for GPU
memory.

Keep that PowerShell open. In another PowerShell, start MoshiRAG with OpenAI as
the reference LLM:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode moshirag-server `
  --moshirag-venv "~/venvs/moshi-rag" `
  --moshirag-port 8998 `
  --reference-port 8001 `
  --llm-base-url "https://api.openai.com/v1" `
  --llm-model-name "gpt-4o-mini" `
  --llm-api-key-env OPENAI_API_KEY `
  --execute-real
```

Then open the UI through an SSH tunnel:

```powershell
ssh -N -L 18998:127.0.0.1:8998 hanai@endo-desktop
```

Open:

```text
http://localhost:18998
```

If you use another OpenAI-compatible provider, change `--llm-base-url`,
`--llm-model-name`, and `--llm-api-key-env`. Do not pass the API key itself as a
command-line argument.

### Experimental J-Moshi x MoshiRAG server

After the default MoshiRAG server and reference encoder work, the closest direct
integration experiment is to run the MoshiRAG runtime with the J-Moshi model
files and the MoshiRAG model configuration. The reference encoder must already
be running on port `8001`. Stop any standalone J-Moshi process using the chosen
front-end port, or use a different port such as `8999`.

Dry run first:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-moshirag-server `
  --moshirag-venv "~/venvs/moshi-rag" `
  --hf-repo nu-dialogue/j-moshi-ext `
  --moshirag-port 8999 `
  --moshirag-batch-size 1 `
  --reference-port 8001
```

Run the real experiment only after checking the printed command:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode jmoshi-moshirag-server `
  --moshirag-venv "~/venvs/moshi-rag" `
  --hf-repo nu-dialogue/j-moshi-ext `
  --moshirag-port 8999 `
  --moshirag-batch-size 1 `
  --reference-port 8001 `
  --llm-base-url "https://api.openai.com/v1" `
  --llm-model-name "gpt-4o-mini" `
  --llm-api-key-env OPENAI_API_KEY `
  --execute-real
```

This mode is intentionally marked experimental. J-Moshi was trained from the
ordinary Moshi model, not the MoshiRAG checkpoint, so it may fail to emit the
retrieval token or may react poorly to `reference_with_time`. A successful
startup proves file/architecture compatibility; useful reference-aware speech
still needs an audio evaluation and may require additional training.

The hybrid mode uses MoshiRAG's repository-local `configs/moshirag.json` with
the J-Moshi weights. The released MoshiRAG checkpoint configuration contains
training-specific model components whose weights are not present in J-Moshi,
so it is not used as the J-Moshi runtime configuration.

At launch, the runner also creates a derived configuration without the
MoshiRAG-only `first_speaker` conditioner because J-Moshi has no trained weights
for it. The `reference_with_time` path is retained for the external reference
encoder service.

For a single 32 GB GPU, hybrid mode disables CUDA Graphs and keeps the
per-session local speech-recognition Mimi copy on CPU. J-Moshi and the primary
audio generation path remain on GPU. This saves enough GPU memory to accept a
WebSocket client, at the cost of slower local speech recognition.

### Japanese translation gateway on one RTX 5090 PC

The turn-based translation prototype uses the trained English MoshiRAG model
instead of J-Moshi:

```text
Japanese WAV -> CPU faster-whisper -> OpenRouter Japanese-to-English
-> CPU English MMS-TTS -> English MoshiRAG on RTX 5090
-> OpenRouter English-to-Japanese -> CPU Japanese MMS-TTS -> Japanese WAV
```

The GPU is reserved for MoshiRAG. Japanese ASR and both TTS models run on CPU.
The gateway keeps one MoshiRAG WebSocket open across turns and exposes a browser
recorder at port `5011`. This is a turn-based prototype, not full duplex.

First stop any J-Moshi or hybrid server using port `8999`. Keep the CPU
reference encoder on port `8001` running. Check the remaining dependencies
without loading models:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode translated-moshirag-check `
  --moshirag-venv "~/venvs/moshi-rag" `
  --moshirag-port 8999 `
  --reference-port 8001
```

If `faster_whisper` or `transformers` is missing, install them inside the
existing MoshiRAG virtual environment on the remote PC. This does not load a
model yet:

```bash
source ~/venvs/moshi-rag/bin/activate
python -m pip install faster-whisper "transformers>=4.33" accelerate
```

Start the trained English MoshiRAG model in the first PowerShell:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode translated-moshirag-server `
  --moshirag-venv "~/venvs/moshi-rag" `
  --moshirag-port 8999 `
  --moshirag-batch-size 1 `
  --reference-port 8001 `
  --llm-base-url "https://openrouter.ai/api/v1" `
  --llm-model-name "openrouter/free" `
  --llm-api-key-env OPENROUTER_API_KEY `
  --execute-real
```

Start the translation gateway in a second PowerShell. The first real request
may download the selected CPU ASR and TTS checkpoints:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode translated-moshirag-gateway `
  --provider real `
  --moshirag-venv "~/venvs/moshi-rag" `
  --moshirag-port 8999 `
  --translation-gateway-port 5011 `
  --translation-asr-model small `
  --llm-base-url "https://openrouter.ai/api/v1" `
  --llm-model-name "openrouter/free" `
  --llm-api-key-env OPENROUTER_API_KEY `
  --execute-real
```

Open a tunnel in a third PowerShell:

```powershell
ssh -N -L 15011:127.0.0.1:5011 hanai@endo-desktop
```

Then open `http://localhost:15011`. The page records one Japanese utterance,
shows each intermediate translation, and plays the final Japanese WAV.

For a download-free smoke test, start only the gateway with `--provider mock`
and omit `--execute-real`. Mock mode does not call MoshiRAG or external APIs.

## Japanese-to-English audio bridge for MoshiRAG

This file-based MVP converts a Japanese WAV into an English WAV that MoshiRAG
can accept. It is deliberately turn based, not real time:

```text
Japanese WAV -> Japanese ASR -> Japanese-to-English translation
-> English TTS -> 24 kHz mono PCM WAV
```

The download-free mock demo is:

```powershell
python scripts/run_ja_to_en_audio_demo.py `
  --input tests/fixtures/japanese_question.wav `
  --output artifacts/moshirag_input_en.wav `
  --asr-provider mock `
  --translation-provider mock `
  --tts-provider mock
```

An optional real-provider example is:

```powershell
$env:TRANSLATION_BASE_URL="https://openrouter.ai/api/v1"
$env:TRANSLATION_MODEL="openrouter/free"
$env:TRANSLATION_API_KEY="your-key"
python scripts/run_ja_to_en_audio_demo.py `
  --input samples/question_ja.wav `
  --output artifacts/moshirag_input_en.wav `
  --asr-provider whisper `
  --translation-provider llm `
  --tts-provider system
```

Real ASR needs `faster-whisper`. System TTS needs `pyttsx3` and an available OS
voice. Install these explicitly; importing the package and running pytest never
loads a model or downloads weights. API keys are read from environment variables
and must not be placed in the repository.

Remote mock execution on the GPU PC:

```powershell
python scripts/remote_run.py `
  --host hanai@endo-desktop `
  --repo https://github.com/kento-hanai/J-Moshi-RAG.git `
  --branch main `
  --mode translation-audio-demo `
  --input-audio tests/fixtures/japanese_question.wav `
  --output-audio artifacts/moshirag_input_en.wav `
  --asr-provider mock `
  --translation-provider mock `
  --tts-provider mock
```

Use `--mode translation-audio-check` to inspect optional modules, ffmpeg, the
fixture, and GPU status without loading a model. Use `--mode moshirag-audio-plan`
to print the MoshiRAG startup and input sequence.

For the first real MoshiRAG evaluation, place the generated WAV in a dedicated
input directory and use upstream's official offline command:

```bash
python -m moshi.run_inference \
  --input-dir INPUT_DIR \
  --output-dir OUTPUT_DIR \
  --max-consecutive-silence-frames 40
```

The server also accepts `0x01` + Opus messages on the `/api/chat` WebSocket. The
experimental `scripts/send_audio_to_moshirag.py` follows that confirmed protocol,
but upstream folder inference is preferred because it saves both response WAVs
and JSON traces. A virtual microphone is only needed for manual browser playback.

Audio recordings, `artifacts/`, and caches are ignored by git. Only the synthetic
test fixture is tracked. The CLI prints stage timings for ASR, translation, TTS,
and total latency; see `docs/translation_latency_evaluation.md` for evaluation
guidance. Known limits are loss of full-duplex interaction, translation error
propagation, emotional nuance loss, and cold-start/API latency.

Further details:

- `docs/japanese_audio_to_moshirag_plan.md`
- `docs/translation_sandwich_architecture.md`
- `docs/moshirag_audio_input_investigation.md`
- `docs/translation_latency_evaluation.md`

## Offline Japanese MoshiRAG round trip

Completed:

```text
Japanese WAV -> ASR -> translation -> English WAV
-> official MoshiRAG folder inference -> English response WAV
-> ASR -> translation -> Japanese response WAV
```

The complete download-free smoke test is:

```powershell
python scripts/run_moshirag_roundtrip.py `
  --input tests/fixtures/japanese_question.wav `
  --output artifacts/mock_answer_ja.wav `
  --asr-provider mock `
  --translation-provider mock `
  --tts-provider mock `
  --moshirag-provider mock
```

Real-provider planning does not load models or call APIs:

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

Remote checks are available as `translation-real-check`,
`moshirag-folder-check`, `moshirag-roundtrip-plan`, and
`moshirag-roundtrip-demo`. Real remote execution requires both `--execute-real`
and `--confirm-model-download`. Mock remains the default.

Optional dependencies are separated in `pyproject.toml`; for example,
`python -m pip install -e ".[asr]"`. The remote runner never installs an
optional group unless an explicit `install-*-deps` mode is used with
`--execute-real`.

Detailed instructions:

- `docs/offline_moshirag_roundtrip.md`
- `docs/real_audio_provider_setup.md`
- `docs/moshirag_folder_inference.md`

This stage is an offline one-turn experiment. Real-time WebSocket translation
and full-duplex behavior are not yet evaluated.

## Optional Real Providers

`mock` remains the only provider used by default in tests. Optional providers are explicit:

- `--provider gemini` reads `GOOGLE_API_KEY`
- `--provider openai` reads `OPENAI_API_KEY` and performs a real API call

Gemini remains a placeholder. OpenAI is covered in pytest through an injected
fake transport, so tests never call an external API. Do not hardcode API keys.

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

Real J-Moshi loading is optional and experimental. The remote `jmoshi-server`
mode can start the standalone J-Moshi server on `endo-desktop` using the
dedicated `~/venvs/j-moshi` environment.

The documented J-Moshi launch path is:

```powershell
python -m moshi.server --hf-repo nu-dialogue/j-moshi-ext
```

This requires the external `moshi` package and a suitable GPU runtime. Do not run it as part of pytest or mock demos.

For MoshiRAG integration, the important question is not only whether J-Moshi can
start. The J-Moshi checkpoint must also be compatible with MoshiRAG's
`rag_token_id`, `reference_with_time` conditioner, tokenizer, audio tokenizer,
and streaming reference injection path.

## Docs

- `docs/integration_plan.md`
- `docs/moshi_rag_backend_interface.md`
- `docs/j_moshi_adapter_plan.md`
- `docs/remote_gpu_execution.md`
- `docs/moshirag_jmoshi_integration_plan.md`

## Next Steps

- Run MoshiRAG standalone default configuration on `endo-desktop`.
- Start MoshiRAG's `server_conditioner.py` reference encoder explicitly when model weights and GPU are available.
- Verify MoshiRAG's `[RET]` trigger, LLM reference generation, `/embed`, and streaming reference injection.
- Try replacing the MoshiRAG front-end repo with `nu-dialogue/j-moshi-ext` only after default MoshiRAG works.
- Evaluate the experimental `jmoshi-moshirag-server` mode on a separate port.
- Add a subprocess-based `RealJMoshiAdapter` around `python -m moshi.server --hf-repo ...` only after the server API contract is understood.
- Add a small end-to-end smoke test that can run only when real credentials and model paths are explicitly provided.
