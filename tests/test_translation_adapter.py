from j_moshi_rag.audio_translation import MockTranslationProvider


def test_mock_translation_returns_expected_english():
    result = MockTranslationProvider().translate("最近、不安で眠れません", "ja", "en")
    assert result.translated_text == "I have been feeling anxious lately and cannot sleep."
    assert result.provider == "mock"


def test_mock_translation_rejects_empty_text():
    try:
        MockTranslationProvider().translate("", "ja", "en")
    except ValueError as exc:
        assert "must not be empty" in str(exc)
    else:
        raise AssertionError("empty translation input should fail")
