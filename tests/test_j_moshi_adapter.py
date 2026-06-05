from j_moshi_rag import MockJMoshiAdapter


def test_mock_j_moshi_adapter_uses_reference_text():
    response = MockJMoshiAdapter().generate(
        user_text="最近、不安で眠れません",
        reference_text="ユーザーは不安で眠れない状態。まず共感する。",
    )

    assert "眠れないくらい不安" in response
    assert "どんな場面" in response


def test_mock_j_moshi_adapter_handles_missing_reference_text():
    response = MockJMoshiAdapter().generate(
        user_text="困っています",
        reference_text="",
    )

    assert "いちばんつらくなる場面" in response
