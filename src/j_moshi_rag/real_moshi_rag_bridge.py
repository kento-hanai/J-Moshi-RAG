"""Non-loading bridge helpers for the real MoshiRAG third_party tree."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .moshi_rag_protocol import MoshiRAGProtocol, build_mock_reference_llm_env


@dataclass(frozen=True)
class MoshiRAGBridgePaths:
    """Candidate files used by real MoshiRAG retrieval/reference injection."""

    root: Path
    rust_rag_retrieval: Optional[Path]
    rust_rag_manager: Optional[Path]
    rust_stream_both: Optional[Path]
    python_reference_generator: Optional[Path]
    python_rag_manager: Optional[Path]
    python_reference_encoder_server: Optional[Path]
    python_inference_utils: Optional[Path]
    config_json: Optional[Path]

    @property
    def exists(self) -> bool:
        return self.root.exists()

    def existing_paths(self) -> dict[str, str]:
        return {
            name: str(path)
            for name, path in {
                "rust_rag_retrieval": self.rust_rag_retrieval,
                "rust_rag_manager": self.rust_rag_manager,
                "rust_stream_both": self.rust_stream_both,
                "python_reference_generator": self.python_reference_generator,
                "python_rag_manager": self.python_rag_manager,
                "python_reference_encoder_server": self.python_reference_encoder_server,
                "python_inference_utils": self.python_inference_utils,
                "config_json": self.config_json,
            }.items()
            if path is not None and path.exists()
        }


@dataclass(frozen=True)
class MoshiRAGBridgePlan:
    """Pure-data plan for connecting LLMSearchBackend to real MoshiRAG."""

    paths: MoshiRAGBridgePaths
    protocol: MoshiRAGProtocol
    mock_reference_llm_env: dict[str, str]
    can_wire_reference_llm: bool
    can_wire_reference_encoder: bool


def detect_moshi_rag_paths(root: str | Path = "third_party/moshi-rag") -> MoshiRAGBridgePaths:
    """Detect real MoshiRAG candidate paths without importing heavy modules."""

    root_path = Path(root)

    def existing(relative: str) -> Optional[Path]:
        path = root_path / relative
        return path if path.exists() else None

    return MoshiRAGBridgePaths(
        root=root_path,
        rust_rag_retrieval=existing("rust/moshi-backend/src/rag_retrieval.rs"),
        rust_rag_manager=existing("rust/moshi-backend/src/rag_manager.rs"),
        rust_stream_both=existing("rust/moshi-backend/src/stream_both.rs"),
        python_reference_generator=existing("moshi/moshi/reference/llm_reference_generator.py"),
        python_rag_manager=existing("moshi/moshi/inference_utils/rag_manager.py"),
        python_reference_encoder_server=existing("moshi/moshi/server_conditioner.py"),
        python_inference_utils=existing("moshi/moshi/inference_utils/utils.py"),
        config_json=existing("rust/moshi-backend/config.json"),
    )


def build_moshi_rag_bridge_plan(
    root: str | Path = "third_party/moshi-rag",
    *,
    adapter_base_url: str = "http://127.0.0.1:5001/v1",
) -> MoshiRAGBridgePlan:
    """Build an inspectable plan without starting MoshiRAG or loading models."""

    paths = detect_moshi_rag_paths(root)
    protocol = MoshiRAGProtocol()
    existing = paths.existing_paths()
    return MoshiRAGBridgePlan(
        paths=paths,
        protocol=protocol,
        mock_reference_llm_env=build_mock_reference_llm_env(base_url=adapter_base_url),
        can_wire_reference_llm=bool(
            existing.get("rust_rag_manager") or existing.get("python_reference_generator")
        ),
        can_wire_reference_encoder=bool(
            existing.get("python_reference_encoder_server") or existing.get("python_inference_utils")
        ),
    )
