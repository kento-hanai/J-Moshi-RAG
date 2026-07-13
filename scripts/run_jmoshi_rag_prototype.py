"""Run the practical J-Moshi + RAG reference prototype.

The script supports two modes:

- CLI mode: pass --query and print retrieved references plus the final answer.
- HTTP mode: pass --serve, open /voice, and talk in the browser.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from j_moshi_rag import JMoshiRAGPrototype


VOICE_HTML = """<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>J-Moshi RAG Voice Prototype</title>
  <style>
    body {
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      margin: 0;
      background: #f6f7f9;
      color: #20242a;
    }
    main {
      max-width: 860px;
      margin: 0 auto;
      padding: 28px 18px 40px;
    }
    h1 {
      font-size: 24px;
      margin: 0 0 8px;
    }
    p {
      line-height: 1.7;
    }
    .toolbar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin: 18px 0;
    }
    button {
      border: 1px solid #c8ced8;
      background: #ffffff;
      color: #20242a;
      border-radius: 6px;
      padding: 10px 14px;
      font-size: 15px;
      cursor: pointer;
    }
    button.primary {
      background: #155eef;
      border-color: #155eef;
      color: #ffffff;
    }
    button:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
    textarea {
      box-sizing: border-box;
      width: 100%;
      min-height: 86px;
      border: 1px solid #c8ced8;
      border-radius: 6px;
      padding: 12px;
      font-size: 16px;
      line-height: 1.6;
      resize: vertical;
      background: #ffffff;
    }
    .panel {
      background: #ffffff;
      border: 1px solid #d9dee7;
      border-radius: 6px;
      padding: 14px;
      margin-top: 14px;
    }
    .label {
      font-size: 13px;
      font-weight: 700;
      color: #4b5565;
      margin-bottom: 8px;
    }
    .status {
      color: #4b5565;
      min-height: 24px;
    }
    .answer {
      white-space: pre-wrap;
      line-height: 1.7;
      font-size: 17px;
    }
    .refs {
      white-space: pre-wrap;
      line-height: 1.6;
      font-size: 14px;
      color: #394150;
    }
  </style>
</head>
<body>
  <main>
    <h1>J-Moshi + 文献RAG 音声対話プロトタイプ</h1>
    <p>
      マイクで話すと、10本の文献データベースを検索し、参考文献に基づいた応答を読み上げます。
      Chrome または Edge の音声認識機能を使います。
    </p>

    <div class="toolbar">
      <button id="listenButton" class="primary">話す</button>
      <button id="sendButton">テキストで送信</button>
      <button id="stopButton">読み上げ停止</button>
    </div>
    <div id="status" class="status">待機中</div>

    <div class="panel">
      <div class="label">あなたの発話</div>
      <textarea id="userText" placeholder="ここに音声認識結果が入ります。直接入力もできます。"></textarea>
    </div>

    <div class="panel">
      <div class="label">応答</div>
      <div id="answer" class="answer">まだ応答はありません。</div>
    </div>

    <div class="panel">
      <div class="label">参照した文献情報</div>
      <div id="references" class="refs">まだ参照情報はありません。</div>
    </div>
  </main>

  <script>
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const listenButton = document.getElementById("listenButton");
    const sendButton = document.getElementById("sendButton");
    const stopButton = document.getElementById("stopButton");
    const userText = document.getElementById("userText");
    const answer = document.getElementById("answer");
    const references = document.getElementById("references");
    const status = document.getElementById("status");

    let recognition = null;
    if (SpeechRecognition) {
      recognition = new SpeechRecognition();
      recognition.lang = "ja-JP";
      recognition.interimResults = false;
      recognition.continuous = false;
      recognition.onstart = () => {
        status.textContent = "聞き取り中です。話してください。";
        listenButton.disabled = true;
      };
      recognition.onerror = (event) => {
        status.textContent = "音声認識エラー: " + event.error;
        listenButton.disabled = false;
      };
      recognition.onend = () => {
        listenButton.disabled = false;
      };
      recognition.onresult = async (event) => {
        const transcript = event.results[0][0].transcript;
        userText.value = transcript;
        await sendText(transcript);
      };
    } else {
      status.textContent = "このブラウザは音声認識に対応していません。テキスト入力を使ってください。";
      listenButton.disabled = true;
    }

    listenButton.addEventListener("click", () => {
      if (recognition) recognition.start();
    });

    sendButton.addEventListener("click", async () => {
      await sendText(userText.value);
    });

    stopButton.addEventListener("click", () => {
      window.speechSynthesis.cancel();
    });

    async function sendText(text) {
      const trimmed = text.trim();
      if (!trimmed) {
        status.textContent = "発話またはテキストを入力してください。";
        return;
      }
      status.textContent = "文献データベースを検索中です。";
      answer.textContent = "応答を生成しています。";
      references.textContent = "";
      try {
        const response = await fetch("/chat", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({user_text: trimmed, top_k: 2})
        });
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        const data = await response.json();
        answer.textContent = data.answer_text || "";
        references.textContent = formatReferences(data.references || []);
        status.textContent = "応答を読み上げます。";
        speak(data.answer_text || "");
      } catch (error) {
        status.textContent = "送信に失敗しました: " + error.message;
        answer.textContent = "エラーが発生しました。";
      }
    }

    function speak(text) {
      if (!text || !window.speechSynthesis) return;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = "ja-JP";
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      utterance.onend = () => {
        status.textContent = "待機中";
      };
      window.speechSynthesis.speak(utterance);
    }

    function formatReferences(items) {
      if (!items.length) return "参考情報なし";
      return items.map((item) => {
        return `[${item.index}] ${item.source} score=${Number(item.score).toFixed(3)}\\n${item.text}`;
      }).join("\\n\\n");
    }
  </script>
</body>
</html>
"""


def build_jmoshi_rag_html(jmoshi_url: str, *, embed_jmoshi: bool = True) -> str:
    escaped_url = html.escape(jmoshi_url, quote=True)
    if embed_jmoshi:
        jmoshi_pane = f"""
    <section class="jmoshi-frame-wrap">
      <iframe id="jmoshiFrame" src="{escaped_url}" title="J-Moshi UI" allow="microphone; autoplay"></iframe>
      <div id="jmoshiPauseOverlay" class="jmoshi-pause-overlay" hidden>
        <strong>RAG回答中</strong>
        <span>J-Moshiの発話を強制停止しています。RAG回答後に再接続します。</span>
      </div>
    </section>"""
        page_note = "左でJ-Moshiを起動し、右で文献RAGの回答を生成して読み上げます。"
    else:
        jmoshi_pane = f"""
    <section class="jmoshi-link-panel">
      <h2>J-Moshiは別タブで開く</h2>
      <p>J-Moshiをiframeに入れると、ブラウザのマイク処理が短時間で止まる場合があります。</p>
      <a href="{escaped_url}" target="_blank" rel="noopener noreferrer">J-Moshiを別タブで開く</a>
    </section>"""
        page_note = "J-Moshiは別タブで開き、この画面では文献RAGの回答を生成して読み上げます。"
    return f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>J-Moshi + 文献RAG 統合プロトタイプ</title>
  <style>
    body {{
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      margin: 0;
      background: #f6f7f9;
      color: #20242a;
    }}
    header {{
      padding: 14px 18px;
      border-bottom: 1px solid #d9dee7;
      background: #ffffff;
    }}
    h1 {{
      font-size: 20px;
      margin: 0 0 4px;
    }}
    p {{
      margin: 0;
      color: #4b5565;
      line-height: 1.6;
    }}
    .layout {{
      display: grid;
      grid-template-columns: minmax(420px, 1fr) minmax(360px, 480px);
      gap: 0;
      min-height: calc(100vh - 82px);
    }}
    iframe {{
      width: 100%;
      height: calc(100vh - 82px);
      border: 0;
      background: #ffffff;
    }}
    .jmoshi-frame-wrap {{
      position: relative;
      min-width: 0;
      background: #ffffff;
    }}
    .jmoshi-pause-overlay {{
      position: absolute;
      inset: 0;
      display: grid;
      place-content: center;
      gap: 8px;
      text-align: center;
      background: #f6f7f9;
      color: #20242a;
      border-right: 1px solid #d9dee7;
    }}
    .jmoshi-pause-overlay[hidden] {{
      display: none;
    }}
    .jmoshi-pause-overlay strong {{
      font-size: 20px;
    }}
    .jmoshi-pause-overlay span {{
      color: #4b5565;
    }}
    .jmoshi-link-panel {{
      padding: 22px;
      background: #ffffff;
      border-right: 1px solid #d9dee7;
    }}
    .jmoshi-link-panel h2 {{
      font-size: 18px;
      margin: 0 0 8px;
    }}
    .jmoshi-link-panel a {{
      display: inline-block;
      margin-top: 14px;
      color: #155eef;
      font-weight: 700;
    }}
    aside {{
      border-left: 1px solid #d9dee7;
      background: #ffffff;
      padding: 16px;
      overflow: auto;
    }}
    .toolbar {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 12px 0;
    }}
    button {{
      border: 1px solid #c8ced8;
      background: #ffffff;
      color: #20242a;
      border-radius: 6px;
      padding: 9px 12px;
      font-size: 14px;
      cursor: pointer;
    }}
    button.primary {{
      background: #155eef;
      border-color: #155eef;
      color: #ffffff;
    }}
    button:disabled {{
      opacity: 0.5;
      cursor: not-allowed;
    }}
    textarea {{
      box-sizing: border-box;
      width: 100%;
      min-height: 82px;
      border: 1px solid #c8ced8;
      border-radius: 6px;
      padding: 10px;
      font-size: 15px;
      line-height: 1.6;
      resize: vertical;
      background: #ffffff;
    }}
    .section {{
      border-top: 1px solid #e4e8f0;
      padding-top: 12px;
      margin-top: 12px;
    }}
    .label {{
      font-size: 13px;
      font-weight: 700;
      color: #4b5565;
      margin-bottom: 7px;
    }}
    .status {{
      color: #4b5565;
      min-height: 22px;
      font-size: 14px;
    }}
    .option-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 8px 0 4px;
      color: #4b5565;
      font-size: 14px;
    }}
    .option-row input {{
      width: 16px;
      height: 16px;
    }}
    .answer {{
      white-space: pre-wrap;
      line-height: 1.7;
      font-size: 16px;
    }}
    .refs {{
      white-space: pre-wrap;
      line-height: 1.6;
      font-size: 13px;
      color: #394150;
    }}
    @media (max-width: 900px) {{
      .layout {{
        display: block;
      }}
      iframe {{
        height: 46vh;
        border-bottom: 1px solid #d9dee7;
      }}
      aside {{
        border-left: 0;
      }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>J-Moshi + 文献RAG 統合プロトタイプ</h1>
    <p>{page_note}</p>
  </header>
  <div class="layout">
{jmoshi_pane}
    <aside>
      <div class="label">RAG音声入力</div>
      <div class="toolbar">
        <button id="listenButton" class="primary">RAG聞き取り開始</button>
        <button id="stopListenButton" disabled>RAG聞き取り停止</button>
        <button id="sendButton">テキストで送信</button>
        <button id="stopButton">読み上げ停止</button>
        <button id="handoffButton" disabled>J-Moshi深掘り用に読み上げ</button>
      </div>
      <label class="option-row">
        <input id="autoRagToggle" type="checkbox" checked>
        必要な時だけRAGを自動で使う
      </label>
      <label class="option-row">
        <input id="pauseJmoshiToggle" type="checkbox" checked>
        RAG回答中はJ-Moshiを強制停止する
      </label>
      <label class="option-row">
        <input id="speakAnswerToggle" type="checkbox" checked>
        RAG回答を読み上げる
      </label>
      <div id="status" class="status">待機中</div>

      <div class="section">
        <div class="label">あなたの発話</div>
        <textarea id="userText" placeholder="J-Moshiに話しかけながら、回答が必要な内容をここでも認識します。"></textarea>
      </div>

      <div class="section">
        <div class="label">RAGが生成した回答文</div>
        <div id="answer" class="answer">まだ応答はありません。</div>
      </div>

      <div class="section">
        <div class="label">J-Moshiに深掘りしてもらうための引き継ぎ文</div>
        <div id="handoff" class="answer">RAG回答後に表示されます。</div>
      </div>

      <div class="section">
        <div class="label">参照した文献情報</div>
        <div id="references" class="refs">まだ参照情報はありません。</div>
      </div>
    </aside>
  </div>

  <script>
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const listenButton = document.getElementById("listenButton");
    const stopListenButton = document.getElementById("stopListenButton");
    const sendButton = document.getElementById("sendButton");
    const stopButton = document.getElementById("stopButton");
    const handoffButton = document.getElementById("handoffButton");
    const autoRagToggle = document.getElementById("autoRagToggle");
    const pauseJmoshiToggle = document.getElementById("pauseJmoshiToggle");
    const speakAnswerToggle = document.getElementById("speakAnswerToggle");
    const jmoshiFrame = document.getElementById("jmoshiFrame");
    const jmoshiPauseOverlay = document.getElementById("jmoshiPauseOverlay");
    const userText = document.getElementById("userText");
    const answer = document.getElementById("answer");
    const handoff = document.getElementById("handoff");
    const references = document.getElementById("references");
    const status = document.getElementById("status");

    let recognition = null;
    let ragListening = false;
    let finalTranscript = "";
    let lastSentText = "";
    let lastHandoffText = "";
    let sendTimer = null;
    let listenStartedAt = 0;
    let pausedJmoshiSrc = "";
    const MAX_RAG_LISTEN_MS = 5 * 60 * 1000;

    if (SpeechRecognition) {{
      recognition = new SpeechRecognition();
      recognition.lang = "ja-JP";
      recognition.interimResults = true;
      recognition.continuous = true;
      recognition.onstart = () => {{
        status.textContent = "RAG側で聞き取り中です。";
        listenButton.disabled = true;
        stopListenButton.disabled = false;
      }};
      recognition.onerror = (event) => {{
        status.textContent = "音声認識エラー: " + event.error;
        if (event.error === "not-allowed" || event.error === "service-not-allowed") {{
          stopRagListening();
        }}
      }};
      recognition.onend = () => {{
        if (ragListening && Date.now() - listenStartedAt < MAX_RAG_LISTEN_MS) {{
          setTimeout(() => {{
            try {{
              recognition.start();
            }} catch (error) {{
              status.textContent = "RAG側の聞き取り再開待ちです。";
            }}
          }}, 250);
          return;
        }}
        stopRagListening(false);
      }};
      recognition.onresult = async (event) => {{
        let interimTranscript = "";
        let sawFinal = false;
        for (let i = event.resultIndex; i < event.results.length; i += 1) {{
          const transcript = event.results[i][0].transcript.trim();
          if (!transcript) continue;
          if (event.results[i].isFinal) {{
            finalTranscript = (finalTranscript + " " + transcript).trim();
            sawFinal = true;
          }} else {{
            interimTranscript = transcript;
          }}
        }}
        userText.value = [finalTranscript, interimTranscript].filter(Boolean).join("\\n");
        if (sawFinal && finalTranscript) {{
          scheduleSend(finalTranscript);
        }}
      }};
    }} else {{
      status.textContent = "このブラウザは音声認識に対応していません。テキスト入力を使ってください。";
      listenButton.disabled = true;
    }}

    listenButton.addEventListener("click", () => {{
      startRagListening();
    }});
    stopListenButton.addEventListener("click", () => {{
      stopRagListening();
    }});
    sendButton.addEventListener("click", async () => {{
        await sendText(userText.value);
    }});
    stopButton.addEventListener("click", () => {{
      window.speechSynthesis.cancel();
      resumeJmoshiAfterRag();
    }});
    handoffButton.addEventListener("click", () => {{
      if (lastHandoffText) {{
        speak(lastHandoffText);
      }}
    }});

    function startRagListening() {{
      if (!recognition || ragListening) return;
      finalTranscript = userText.value.trim();
      listenStartedAt = Date.now();
      ragListening = true;
      try {{
        recognition.start();
      }} catch (error) {{
        status.textContent = "RAG側の聞き取りを開始できませんでした: " + error.message;
        stopRagListening(false);
      }}
    }}

    function stopRagListening(sendRemaining = true) {{
      ragListening = false;
      listenButton.disabled = false;
      stopListenButton.disabled = true;
      if (recognition) {{
        try {{
          recognition.stop();
        }} catch (error) {{
          // Already stopped.
        }}
      }}
      if (sendTimer) {{
        clearTimeout(sendTimer);
        sendTimer = null;
      }}
      const text = userText.value.trim();
      if (sendRemaining && text && text !== lastSentText) {{
        sendText(text);
      }} else {{
        status.textContent = "RAG側の聞き取りを停止しました。";
      }}
    }}

    function scheduleSend(text) {{
      if (sendTimer) clearTimeout(sendTimer);
      sendTimer = setTimeout(async () => {{
        const current = text.trim();
        if (!current || current === lastSentText) return;
        lastSentText = current;
        await sendText(current);
      }}, 900);
    }}

    async function sendText(text) {{
      const trimmed = text.trim();
      if (!trimmed) {{
        status.textContent = "発話またはテキストを入力してください。";
        return;
      }}
      if (autoRagToggle.checked) {{
        const decision = await shouldUseRag(trimmed);
        if (!decision.use_rag) {{
          status.textContent = "RAG自動判定: " + decision.reason;
          answer.textContent = "この発話ではRAGを使わず、J-Moshi側の応答に任せます。";
          handoff.textContent = "RAGを使わなかったため、引き継ぎ文はありません。";
          handoffButton.disabled = true;
          references.textContent = "";
          return;
        }}
        status.textContent = "RAG自動判定: " + decision.reason;
      }}
      pauseJmoshiForRag();
      answer.textContent = "ちょっと調べてみますね。";
      handoff.textContent = "RAG回答を生成中です。";
      handoffButton.disabled = true;
      if (speakAnswerToggle.checked) {{
        speak("ちょっと調べてみますね。");
      }}
      status.textContent = "文献データベースを検索中です。";
      references.textContent = "";
      try {{
        const response = await fetch("/chat", {{
          method: "POST",
          headers: {{"Content-Type": "application/json"}},
          body: JSON.stringify({{user_text: trimmed, top_k: 2}})
        }});
        if (!response.ok) {{
          throw new Error("HTTP " + response.status);
        }}
        const data = await response.json();
        answer.textContent = data.answer_text || "";
        references.textContent = formatReferences(data.references || []);
        lastHandoffText = buildJmoshiHandoff(trimmed, data.answer_text || "", data.references || []);
        handoff.textContent = lastHandoffText;
        handoffButton.disabled = !lastHandoffText;
        if (speakAnswerToggle.checked) {{
          status.textContent = "RAG回答を読み上げます。";
          if (!speak(data.answer_text || "", resumeJmoshiAfterRag)) {{
            resumeJmoshiAfterRag();
          }}
        }} else {{
          status.textContent = "RAG回答を表示しました。J-Moshiの音声と重ならないよう読み上げはオフです。";
          resumeJmoshiAfterRag();
        }}
      }} catch (error) {{
        status.textContent = "送信に失敗しました: " + error.message;
        answer.textContent = "エラーが発生しました。";
        resumeJmoshiAfterRag();
      }}
    }}

    async function shouldUseRag(text) {{
      try {{
        const response = await fetch("/rag-decision", {{
          method: "POST",
          headers: {{"Content-Type": "application/json"}},
          body: JSON.stringify({{user_text: text}})
        }});
        if (!response.ok) {{
          throw new Error("HTTP " + response.status);
        }}
        return await response.json();
      }} catch (error) {{
        return {{
          use_rag: true,
          reason: "判定に失敗したため、安全側でRAGを使います。"
        }};
      }}
    }}

    function pauseJmoshiForRag() {{
      if (!pauseJmoshiToggle || !pauseJmoshiToggle.checked || !jmoshiFrame) return;
      if (pausedJmoshiSrc) return;
      pausedJmoshiSrc = jmoshiFrame.getAttribute("src") || "";
      jmoshiFrame.setAttribute("src", "about:blank");
      if (jmoshiPauseOverlay) jmoshiPauseOverlay.hidden = false;
    }}

    function resumeJmoshiAfterRag() {{
      if (!pausedJmoshiSrc || !jmoshiFrame) return;
      jmoshiFrame.setAttribute("src", pausedJmoshiSrc);
      pausedJmoshiSrc = "";
      if (jmoshiPauseOverlay) jmoshiPauseOverlay.hidden = true;
    }}

    function buildJmoshiHandoff(userUtterance, answerText, referenceItems) {{
      const firstSource = referenceItems.length ? referenceItems[0].source : "文献情報";
      const compactAnswer = (answerText || "").replace(/\\s+/g, " ").slice(0, 160);
      return [
        "今の文献参照では、" + firstSource + " を参考にして次のように整理しました。",
        compactAnswer,
        "この内容を踏まえて、利用者の状況をもう少し深掘りしてください。特に、どの場面で一番困っているかを一つ質問してください。"
      ].join(" ");
    }}

    function speak(text, onEnd) {{
      if (!text || !window.speechSynthesis) return false;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = "ja-JP";
      utterance.rate = 1.18;
      utterance.pitch = 1.0;
      utterance.onend = () => {{
        status.textContent = "待機中";
        if (onEnd) onEnd();
      }};
      window.speechSynthesis.speak(utterance);
      return true;
    }}

    function formatReferences(items) {{
      if (!items.length) return "参考情報なし";
      return items.map((item) => {{
        return `[${{item.index}}] ${{item.source}} score=${{Number(item.score).toFixed(3)}}\\n${{item.text}}`;
      }}).join("\\n\\n");
    }}
  </script>
</body>
</html>
"""


def create_handler(
    prototype: JMoshiRAGPrototype,
    *,
    jmoshi_url: str = "http://localhost:18998",
) -> type[BaseHTTPRequestHandler]:
    class JMoshiRAGPrototypeHandler(BaseHTTPRequestHandler):
        server_version = "JMoshiRAGPrototype/0.1"

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path in {"/", "/voice"}:
                self._send_html(200, VOICE_HTML)
                return
            if parsed.path == "/jmoshi-rag":
                query = parse_qs(parsed.query)
                selected_jmoshi_url = query.get("jmoshi_url", [jmoshi_url])[0]
                self._send_html(200, build_jmoshi_rag_html(selected_jmoshi_url))
                return
            if parsed.path == "/rag-controller":
                query = parse_qs(parsed.query)
                selected_jmoshi_url = query.get("jmoshi_url", [jmoshi_url])[0]
                self._send_html(200, build_jmoshi_rag_html(selected_jmoshi_url, embed_jmoshi=False))
                return
            if parsed.path == "/health":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "prototype": "j_moshi_rag",
                        "mode": "local_jsonl_rag",
                        "voice_ui": "/voice",
                        "jmoshi_rag_ui": "/jmoshi-rag",
                        "rag_controller_ui": "/rag-controller",
                        "jmoshi_url": jmoshi_url,
                    },
                )
                return
            self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            if self.path not in {"/chat", "/rag-decision"}:
                self._send_json(404, {"error": "not_found"})
                return
            payload = self._read_json()
            user_text = str(payload.get("user_text") or payload.get("query") or "")
            if not user_text.strip():
                self._send_json(400, {"error": "user_text is required"})
                return
            if self.path == "/rag-decision":
                decision = prototype.should_use_rag(user_text)
                self._send_json(200, decision.to_dict())
                return
            top_k = int(payload.get("top_k", prototype.top_k))
            response = prototype.respond(user_text, top_k=top_k)
            self._send_json(200, response.to_dict(include_prompt=bool(payload.get("include_prompt"))))

        def log_message(self, format: str, *args: Any) -> None:
            sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

        def _read_json(self) -> dict[str, object]:
            content_length = int(self.headers.get("Content-Length", "0") or "0")
            if content_length <= 0:
                return {}
            raw_body = self.rfile.read(content_length).decode("utf-8")
            try:
                data = json.loads(raw_body)
            except json.JSONDecodeError:
                return {}
            return data if isinstance(data, dict) else {}

        def _send_json(self, status_code: int, payload: dict[str, object]) -> None:
            body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, status_code: int, html: str) -> None:
            body = html.encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return JMoshiRAGPrototypeHandler


def run_server(*, prototype: JMoshiRAGPrototype, host: str, port: int, jmoshi_url: str) -> None:
    server = ThreadingHTTPServer((host, port), create_handler(prototype, jmoshi_url=jmoshi_url))
    print(f"J-Moshi RAG prototype server running at http://{host}:{port}", flush=True)
    print(f"Voice UI: http://{host}:{port}/voice", flush=True)
    print(f"J-Moshi + RAG UI: http://{host}:{port}/jmoshi-rag", flush=True)
    print(f"RAG controller UI: http://{host}:{port}/rag-controller", flush=True)
    print(f"Expected J-Moshi UI: {jmoshi_url}", flush=True)
    print("POST /chat with JSON: {\"user_text\":\"最近、不安で眠れません\"}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping J-Moshi RAG prototype server.", flush=True)
    finally:
        server.server_close()


def print_cli_response(prototype: JMoshiRAGPrototype, query: str, *, top_k: int) -> None:
    response = prototype.respond(query, top_k=top_k)
    print("=== User Text ===")
    print(response.user_text)
    print()
    print("=== Retrieved References ===")
    if response.references:
        for reference in response.references:
            print(f"[{reference.index}] source={reference.source_id} score={reference.score:.3f}")
            print(reference.text)
    else:
        print("(参考情報なし)")
    print()
    print("=== Answer Text ===")
    print(response.answer_text)


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", default="最近、不安で眠れません")
    parser.add_argument("--config", default="configs/j_moshi_rag.yaml")
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5010)
    parser.add_argument("--jmoshi-url", default="http://localhost:18998")
    args = parser.parse_args(argv)

    prototype = JMoshiRAGPrototype.from_config_path(args.config)
    if args.serve:
        run_server(prototype=prototype, host=args.host, port=args.port, jmoshi_url=args.jmoshi_url)
        return
    print_cli_response(prototype, args.query, top_k=args.top_k or prototype.top_k)


if __name__ == "__main__":
    main()
