"""Configuration loading for the mock-first J-Moshi RAG prototype."""

from __future__ import annotations

import os
from collections.abc import Mapping as MappingABC
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Optional, Union


DEFAULT_CONFIG_PATH = Path("configs/j_moshi_rag.yaml")


@dataclass(frozen=True)
class JMoshiConfig:
    """J-Moshi model settings.

    `load_real_model` must stay false in tests and CI to avoid downloading
    model weights. `hf_token` is read only from the environment.
    """

    hf_repo_id: str
    load_real_model: bool = False
    hf_token_env: str = "HF_TOKEN"
    hf_token: Optional[str] = None


@dataclass(frozen=True)
class RetrievalConfig:
    """Local retrieval settings."""

    knowledge_path: Path
    top_k: int = 3


@dataclass(frozen=True)
class RAGConfig:
    """RAG backend selection."""

    backend: str = "mock"
    llm_provider: str = "mock"
    max_reference_chars: int = 600
    retrieve_after_turn: int = 1


@dataclass(frozen=True)
class JMoshiRAGConfig:
    """Complete application config."""

    j_moshi: JMoshiConfig
    retrieval: RetrievalConfig
    rag: RAGConfig


def load_config(path: Union[str, Path] = DEFAULT_CONFIG_PATH) -> JMoshiRAGConfig:
    """Load config from a small YAML subset and environment variables."""

    config_path = Path(path)
    data = _parse_simple_yaml(config_path)
    j_moshi_data = _as_mapping(data.get("j_moshi", {}))
    retrieval_data = _as_mapping(data.get("retrieval", {}))
    rag_data = _as_mapping(data.get("rag", {}))

    hf_token_env = str(j_moshi_data.get("hf_token_env", "HF_TOKEN"))
    hf_token = os.environ.get(hf_token_env)
    knowledge_path = Path(str(retrieval_data.get("knowledge_path", "")))
    if not knowledge_path.is_absolute():
        knowledge_path = config_path.parent.parent / knowledge_path

    return JMoshiRAGConfig(
        j_moshi=JMoshiConfig(
            hf_repo_id=str(j_moshi_data.get("hf_repo_id", "")),
            load_real_model=_as_bool(j_moshi_data.get("load_real_model", False)),
            hf_token_env=hf_token_env,
            hf_token=hf_token,
        ),
        retrieval=RetrievalConfig(
            knowledge_path=knowledge_path,
            top_k=int(retrieval_data.get("top_k", 3)),
        ),
        rag=RAGConfig(
            backend=str(rag_data.get("backend", "mock")),
            llm_provider=str(rag_data.get("llm_provider", "mock")),
            max_reference_chars=int(rag_data.get("max_reference_chars", 600)),
            retrieve_after_turn=int(rag_data.get("retrieve_after_turn", 1)),
        ),
    )


def _parse_simple_yaml(path: Path) -> dict[str, Any]:
    """Parse the simple section/key/value YAML used by this project."""

    data: dict[str, Any] = {}
    current_section: Optional[str] = None
    with path.open(encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            if not line.startswith(" ") and line.endswith(":"):
                current_section = line[:-1].strip()
                data[current_section] = {}
                continue
            if current_section is None or ":" not in line:
                raise ValueError(f"Unsupported config line: {raw_line.rstrip()}")
            key, value = line.strip().split(":", 1)
            data[current_section][key.strip()] = _parse_scalar(value.strip())
    return data


def _parse_scalar(value: str) -> Any:
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.isdigit():
        return int(value)
    return value.strip("\"'")


def _as_mapping(value: object) -> Mapping[str, Any]:
    if isinstance(value, MappingABC):
        return value
    return {}


def _as_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() == "true"
    return bool(value)
