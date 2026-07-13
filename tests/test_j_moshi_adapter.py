from j_moshi_rag import MockJMoshiAdapter, build_reference_system_prompt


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


def test_reference_system_prompt_contains_user_and_reference_text():
    prompt = build_reference_system_prompt(
        user_text="最近、不安で眠れません",
        reference_text="寝る前に考えを書き出す方法がある。",
    )

    assert "ユーザー発話" in prompt
    assert "最近、不安で眠れません" in prompt
    assert "参照情報" in prompt
    assert "寝る前に考えを書き出す" in prompt
    assert prompt.endswith("応答:")
