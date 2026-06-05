"""Protocol notes and helpers for real MoshiRAG integration."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MoshiRAGProtocol:
    """Real MoshiRAG connection points discovered from third_party code."""

    reference_llm_base_url_env: str = "LLM_BASE_URL"
    reference_llm_model_env: str = "LLM_MODEL_NAME"
    reference_llm_api_key_env: str = "LLM_API_KEY"
    retrieval_profiles_env: str = "MOSHI_RETRIEVAL_LLMS_JSON"
    reference_encoder_url_env: str = "REFERENCE_ENCODER_URL"
    reference_condition_name: str = "reference_with_time"
    chat_completions_path: str = "/chat/completions"
    openai_chat_completions_path: str = "/v1/chat/completions"


def build_mock_reference_llm_env(
    *,
    base_url: str = "http://127.0.0.1:5001/v1",
    model_name: str = "j-moshi-rag-llm-search",
    api_key: str = "dummy",
) -> dict[str, str]:
    """Return env vars that point MoshiRAG at this project's mock adapter."""

    protocol = MoshiRAGProtocol()
    return {
        protocol.reference_llm_base_url_env: base_url,
        protocol.reference_llm_model_env: model_name,
        protocol.reference_llm_api_key_env: api_key,
    }
