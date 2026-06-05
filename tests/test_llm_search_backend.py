from j_moshi_rag import LLMSearchBackend, LLMSearchRequest, MockLLMSearchProvider


def test_llm_search_backend_returns_reference_text_with_mock_provider():
    backend = LLMSearchBackend(
        provider=MockLLMSearchProvider(),
        max_reference_chars=80,
        retrieve_after_turn=1,
    )
    request = LLMSearchRequest(
        session_id="test-user",
        turn_index=3,
        conversation=[
            {"role": "user", "content": "最近、不安で眠れないです"},
            {"role": "assistant", "content": "眠れないほど不安なんですね。"},
            {"role": "user", "content": "明日の発表のことを考えると止まらなくなります"},
        ],
    )

    result = backend.search(request)

    assert result.should_retrieve is True
    assert result.query == "発表前 不安 反すう思考 対処"
    assert "発表前の不安" in result.reference_text
    assert len(result.reference_text) <= 80
    assert result.references[0].source == "llm_search"


def test_llm_search_backend_can_skip_before_retrieve_turn():
    backend = LLMSearchBackend(
        provider=MockLLMSearchProvider(),
        retrieve_after_turn=3,
    )

    result = backend.search(
        LLMSearchRequest.from_user_text("最近、不安で眠れないです", turn_index=1)
    )

    assert result.should_retrieve is False
    assert result.reference_text == ""
