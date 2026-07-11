"""Serve the turn-based Japanese translation gateway for English MoshiRAG."""

from __future__ import annotations

import argparse
import base64
import math
import os
import sys
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from j_moshi_rag.translated_moshirag import (  # noqa: E402
    FasterWhisperJapaneseASR,
    MmsSpeechSynthesizer,
    MoshiRAGWebSocketClient,
    OpenAICompatibleTranslator,
    TranslatedMoshiRAGPipeline,
)


HTML = r"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>日本語 MoshiRAG 翻訳対話</title>
  <style>
    :root { font-family: system-ui, sans-serif; color: #171717; background: #f5f5f3; }
    body { margin: 0; }
    main { width: min(760px, calc(100% - 32px)); margin: 32px auto; }
    h1 { font-size: 24px; margin: 0 0 20px; }
    .status { padding: 10px 12px; border-left: 4px solid #287a52; background: white; }
    .controls { display: flex; gap: 10px; margin: 18px 0; }
    button { border: 1px solid #aaa; background: white; padding: 10px 16px; cursor: pointer; }
    button.primary { background: #1d6846; color: white; border-color: #1d6846; }
    button:disabled { opacity: .45; cursor: default; }
    dl { display: grid; grid-template-columns: 120px 1fr; gap: 10px; background: white; padding: 16px; }
    dt { font-weight: 650; }
    dd { margin: 0; min-height: 1.5em; white-space: pre-wrap; }
  </style>
</head>
<body><main>
  <h1>日本語 MoshiRAG 翻訳対話</h1>
  <div id="status" class="status">待機中</div>
  <div class="controls">
    <button id="start" class="primary">録音開始</button>
    <button id="stop" disabled>録音終了・送信</button>
  </div>
  <dl>
    <dt>認識結果</dt><dd id="jaIn"></dd>
    <dt>英訳</dt><dd id="enIn"></dd>
    <dt>MoshiRAG</dt><dd id="enOut"></dd>
    <dt>日本語応答</dt><dd id="jaOut"></dd>
  </dl>
  <audio id="answer" controls></audio>
</main>
<script>
let ctx, stream, source, processor, chunks = [], recording = false;
const statusEl = document.getElementById('status');
const start = document.getElementById('start');
const stop = document.getElementById('stop');

function wavBlob(samples, rate) {
  const size = samples.reduce((n, x) => n + x.length, 0);
  const merged = new Float32Array(size); let off = 0;
  for (const x of samples) { merged.set(x, off); off += x.length; }
  const buf = new ArrayBuffer(44 + merged.length * 2), view = new DataView(buf);
  const text = (p, s) => [...s].forEach((c, i) => view.setUint8(p + i, c.charCodeAt(0)));
  text(0,'RIFF'); view.setUint32(4,36+merged.length*2,true); text(8,'WAVE'); text(12,'fmt ');
  view.setUint32(16,16,true); view.setUint16(20,1,true); view.setUint16(22,1,true);
  view.setUint32(24,rate,true); view.setUint32(28,rate*2,true); view.setUint16(32,2,true);
  view.setUint16(34,16,true); text(36,'data'); view.setUint32(40,merged.length*2,true);
  let p=44; for (const x of merged) { const v=Math.max(-1,Math.min(1,x)); view.setInt16(p,v<0?v*32768:v*32767,true); p+=2; }
  return new Blob([buf], {type:'audio/wav'});
}

start.onclick = async () => {
  stream = await navigator.mediaDevices.getUserMedia({audio:true});
  ctx = new AudioContext(); source = ctx.createMediaStreamSource(stream);
  processor = ctx.createScriptProcessor(4096,1,1); chunks=[]; recording=true;
  processor.onaudioprocess = e => { if (recording) chunks.push(new Float32Array(e.inputBuffer.getChannelData(0))); };
  source.connect(processor); processor.connect(ctx.destination);
  start.disabled=true; stop.disabled=false; statusEl.textContent='録音中';
};

stop.onclick = async () => {
  recording=false; start.disabled=true; stop.disabled=true; statusEl.textContent='処理中';
  const blob=wavBlob(chunks,ctx.sampleRate); stream.getTracks().forEach(t=>t.stop());
  processor.disconnect(); source.disconnect(); await ctx.close();
  try {
    const res=await fetch('/turn',{method:'POST',headers:{'Content-Type':'audio/wav'},body:blob});
    const data=await res.json(); if(!res.ok) throw new Error(data.detail || 'request failed');
    document.getElementById('jaIn').textContent=data.japanese_transcript;
    document.getElementById('enIn').textContent=data.english_query;
    document.getElementById('enOut').textContent=data.english_response;
    document.getElementById('jaOut').textContent=data.japanese_response;
    const audio=document.getElementById('answer'); audio.src='data:audio/wav;base64,'+data.audio_wav_base64;
    await audio.play(); statusEl.textContent='完了';
  } catch(e) { statusEl.textContent='エラー: '+e.message; }
  finally { start.disabled=false; }
};
</script></body></html>"""


class MockASR:
    def transcribe(self, pcm, sample_rate):
        return "最近、不安で眠れません"


class MockTranslator:
    def translate(self, text, source_language, target_language):
        if target_language == "English":
            return "I have been anxious lately and cannot sleep."
        return "最近不安で眠れないのですね。落ち着いて状況を整理してみましょう。"


class MockTTS:
    def synthesize(self, text):
        rate = 16_000
        duration = 0.25
        x = np.arange(round(rate * duration), dtype=np.float32) / rate
        return (0.08 * np.sin(2 * math.pi * 440 * x)).astype(np.float32), rate


class MockMoshi:
    async def ask(self, pcm, sample_rate):
        return "It sounds like anxiety has been making it difficult for you to sleep."

    async def close(self):
        return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Japanese translation gateway for MoshiRAG")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5011)
    parser.add_argument("--provider", choices=["mock", "real"], default="mock")
    parser.add_argument("--moshirag-url", default="http://127.0.0.1:8999/api/chat")
    parser.add_argument("--llm-base-url", default="https://openrouter.ai/api/v1")
    parser.add_argument("--llm-model-name", default="openrouter/free")
    parser.add_argument("--llm-api-key-env", default="OPENROUTER_API_KEY")
    parser.add_argument("--asr-model", default="small")
    parser.add_argument("--english-tts-repo", default="facebook/mms-tts-eng")
    parser.add_argument("--japanese-tts-repo", default="facebook/mms-tts-jpn")
    return parser


def build_pipeline(args) -> TranslatedMoshiRAGPipeline:
    if args.provider == "mock":
        return TranslatedMoshiRAGPipeline(MockASR(), MockTranslator(), MockTTS(), MockTTS(), MockMoshi())
    api_key = os.environ.get(args.llm_api_key_env)
    if not api_key:
        raise RuntimeError(f"{args.llm_api_key_env} is required for provider=real")
    translator = OpenAICompatibleTranslator(
        args.llm_base_url,
        api_key,
        args.llm_model_name,
    )
    return TranslatedMoshiRAGPipeline(
        FasterWhisperJapaneseASR(args.asr_model, device="cpu", compute_type="int8"),
        translator,
        MmsSpeechSynthesizer(args.english_tts_repo, device="cpu"),
        MmsSpeechSynthesizer(args.japanese_tts_repo, device="cpu"),
        MoshiRAGWebSocketClient(args.moshirag_url),
    )


def create_app(pipeline: TranslatedMoshiRAGPipeline, provider: str):
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.responses import HTMLResponse

    app = FastAPI(title="Translated MoshiRAG Gateway")

    @app.get("/", response_class=HTMLResponse)
    async def index():
        return HTML

    @app.get("/health")
    async def health():
        return {"status": "ok", "provider": provider, "mode": "translated_moshirag"}

    @app.post("/turn")
    async def turn(request: Request):
        try:
            result = await pipeline.run_turn(await request.body())
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        return {
            **result.metadata(),
            "audio_wav_base64": base64.b64encode(result.japanese_audio_wav).decode("ascii"),
        }

    @app.on_event("shutdown")
    async def shutdown():
        await pipeline.close()

    return app


def main() -> None:
    args = build_parser().parse_args()
    pipeline = build_pipeline(args)
    app = create_app(pipeline, args.provider)
    import uvicorn

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
