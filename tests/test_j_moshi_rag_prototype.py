import json
import urllib.error
import urllib.request
from threading import Thread

from scripts.run_jmoshi_rag_prototype import VOICE_HTML, build_jmoshi_rag_html, create_handler
from j_moshi_rag import JMoshiRAGPrototype, LocalJSONLRetriever


FIXTURE = "tests/fixtures/knowledge_ja.jsonl"
PAPER_KNOWLEDGE = "data/knowledge_papers_ja.jsonl"


def test_prototype_returns_references_and_answer_text():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=2)

    response = prototype.respond("最近、不安で眠れません")

    assert response.user_text == "最近、不安で眠れません"
    assert "不安で眠れない" in response.reference_text
    assert "寝る前に悩みを書き出し" in response.reference_text
    assert "眠れないくらい不安" in response.answer_text
    assert "呼吸をゆっくり" in response.answer_text
    assert response.references[0].source_id == "sleep-anxiety-001"


def test_prototype_decides_to_use_rag_for_content_question():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    decision = prototype.should_use_rag("最近、不安で眠れません")

    assert decision.use_rag is True
    assert "内容回答" in decision.reason


def test_prototype_skips_rag_for_light_backchannel():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    decision = prototype.should_use_rag("うん")

    assert decision.use_rag is False
    assert "相槌" in decision.reason


def test_prototype_skips_rag_for_polite_greeting():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(PAPER_KNOWLEDGE), top_k=1)

    decision = prototype.should_use_rag("よろしくお願いします")

    assert decision.use_rag is False
    assert "相槌" in decision.reason


def test_prototype_skips_rag_for_casual_small_talk_even_with_retrieval_score():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(PAPER_KNOWLEDGE), top_k=1)

    decision = prototype.should_use_rag("今日はいい天気ですね")

    assert decision.use_rag is False
    assert "明確な相談" in decision.reason


def test_prototype_skips_rag_for_long_backchannel():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(PAPER_KNOWLEDGE), top_k=1)

    decision = prototype.should_use_rag("なるほど、そうなんですね")

    assert decision.use_rag is False
    assert "明確な相談" in decision.reason


def test_response_to_dict_hides_prompt_by_default():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    payload = prototype.respond("自己効力感について").to_dict()

    assert "prompt" not in payload
    assert payload["references"][0]["source"] == "motivation-001"


def test_response_to_dict_can_include_prompt():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    payload = prototype.respond("自己効力感について").to_dict(include_prompt=True)

    assert "prompt" in payload
    assert "質問:\n自己効力感について" in payload["prompt"]


def test_http_handler_returns_chat_response():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    from http.server import ThreadingHTTPServer

    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(prototype))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/chat",
            data=json.dumps({"user_text": "最近、不安で眠れません"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert payload["user_text"] == "最近、不安で眠れません"
    assert "answer_text" in payload
    assert payload["references"][0]["source"] == "sleep-anxiety-001"


def test_http_handler_returns_rag_decision():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    from http.server import ThreadingHTTPServer

    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(prototype))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/rag-decision",
            data=json.dumps({"user_text": "うん"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert payload["use_rag"] is False
    assert "相槌" in payload["reason"]


def test_http_handler_serves_voice_ui():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    from http.server import ThreadingHTTPServer

    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(prototype))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/voice", timeout=5) as response:
            body = response.read().decode("utf-8")
            content_type = response.headers.get("Content-Type", "")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert "text/html" in content_type
    assert "J-Moshi + 文献RAG 音声対話プロトタイプ" in body
    assert "SpeechRecognition" in body
    assert "speechSynthesis" in body


def test_http_handler_serves_jmoshi_rag_ui_with_iframe():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    from http.server import ThreadingHTTPServer

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        create_handler(prototype, jmoshi_url="http://localhost:18998"),
    )
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/jmoshi-rag", timeout=5) as response:
            body = response.read().decode("utf-8")
            content_type = response.headers.get("Content-Type", "")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert "text/html" in content_type
    assert "J-Moshi + 文献RAG 統合プロトタイプ" in body
    assert '<iframe id="jmoshiFrame" src="http://localhost:18998"' in body
    assert 'allow="microphone; autoplay"' in body
    assert "RAG回答中" in body
    assert "RAG聞き取り開始" in body
    assert "RAG聞き取り停止" in body
    assert "J-Moshi深掘り用に読み上げ" in body
    assert 'id="autoRagToggle" type="checkbox" checked' in body
    assert "必要な時だけRAGを自動で使う" in body
    assert 'id="pauseJmoshiToggle" type="checkbox" checked' in body
    assert "RAG回答中はJ-Moshiを強制停止する" in body
    assert 'id="speakAnswerToggle" type="checkbox" checked' in body
    assert "RAG回答を読み上げる" in body
    assert 'fetch("/rag-decision"' in body
    assert 'jmoshiFrame.setAttribute("src", "about:blank")' in body
    assert "buildJmoshiHandoff" in body
    assert "J-Moshiに深掘りしてもらうための引き継ぎ文" in body
    assert "ちょっと調べてみますね" in body
    assert "speakAnswerToggle.checked" in body
    assert "utterance.rate = 1.18" in body
    assert "MAX_RAG_LISTEN_MS = 5 * 60 * 1000" in body
    assert "recognition.continuous = true" in body
    assert "scheduleSend(finalTranscript)" in body
    assert 'fetch("/chat"' in body
    assert "speechSynthesis" in body


def test_jmoshi_rag_ui_escapes_jmoshi_url():
    body = build_jmoshi_rag_html('http://localhost:18998/?x="<bad>"')

    assert '&quot;&lt;bad&gt;&quot;' in body
    assert '"<bad>"' not in body


def test_rag_controller_ui_links_jmoshi_without_iframe():
    body = build_jmoshi_rag_html("http://localhost:18998", embed_jmoshi=False)

    assert 'href="http://localhost:18998"' in body
    assert "J-Moshiを別タブで開く" in body
    assert "<iframe" not in body
    assert "RAG聞き取り開始" in body
    assert "MAX_RAG_LISTEN_MS = 5 * 60 * 1000" in body


def test_http_handler_serves_rag_controller_ui():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    from http.server import ThreadingHTTPServer

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        create_handler(prototype, jmoshi_url="http://localhost:18998"),
    )
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/rag-controller", timeout=5) as response:
            body = response.read().decode("utf-8")
            content_type = response.headers.get("Content-Type", "")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert "text/html" in content_type
    assert "J-Moshiを別タブで開く" in body
    assert "<iframe" not in body


def test_voice_ui_uses_browser_speech_and_chat_endpoint():
    assert "SpeechRecognition" in VOICE_HTML
    assert "speechSynthesis" in VOICE_HTML
    assert 'recognition.lang = "ja-JP"' in VOICE_HTML
    assert 'utterance.lang = "ja-JP"' in VOICE_HTML
    assert 'fetch("/chat"' in VOICE_HTML


def test_http_handler_rejects_empty_user_text():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)

    from http.server import ThreadingHTTPServer

    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(prototype))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/chat",
            data=json.dumps({}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(request, timeout=5)
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
        else:
            raise AssertionError("empty user_text should be rejected")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_paper_knowledge_base_retrieves_real_paper_summary():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(PAPER_KNOWLEDGE), top_k=1)

    response = prototype.respond("完璧にできないと不安で始められません")

    assert response.references
    assert response.references[0].source_id == "burns-spangler-perfectionism"
    assert "Burns and Spangler" in response.reference_text
    assert "超スモールステップ" in response.reference_text
    assert "一番小さい一歩" in response.answer_text
