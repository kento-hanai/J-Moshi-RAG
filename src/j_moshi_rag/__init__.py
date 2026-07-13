"""Minimal mock-first integration layer for J-Moshi and Moshi-RAG."""

from .config import JMoshiConfig, JMoshiRAGConfig, RAGConfig, RetrievalConfig, load_config
from .j_moshi_adapter import MockJMoshiAdapter, RealJMoshiAdapter, build_reference_system_prompt
from .llm_search_backend import (
    LLMReference,
    LLMSearchBackend,
    LLMSearchRequest,
    LLMSearchResult,
    MockLLMSearchProvider,
    OpenAILLMSearchProvider,
    MOSHIRAG_REFERENCE_SYSTEM_PROMPT,
)
from .moshi_rag_adapter import MoshiRAGAdapter, MoshiRAGChatCompletionsAdapter
from .moshi_rag_protocol import MoshiRAGProtocol, build_mock_reference_llm_env
from .pipeline import ConfigurableRAGPipeline, GenerationResult, JMoshiRAGPipeline, MockJMoshiGenerator
from .prototype import JMoshiRAGPrototype, JMoshiRAGResponse, RAGUseDecision
from .real_moshi_rag_bridge import (
    MoshiRAGBridgePaths,
    MoshiRAGBridgePlan,
    build_moshi_rag_bridge_plan,
    detect_moshi_rag_paths,
)
from .reference_context import ReferenceContext, SourceDocument
from .retriever import InMemoryRetriever, LocalJSONLRetriever, RetrievalResult

__all__ = [
    "ConfigurableRAGPipeline",
    "GenerationResult",
    "InMemoryRetriever",
    "JMoshiConfig",
    "JMoshiRAGPipeline",
    "JMoshiRAGConfig",
    "LLMReference",
    "LLMSearchBackend",
    "LLMSearchRequest",
    "LLMSearchResult",
    "LocalJSONLRetriever",
    "MockJMoshiAdapter",
    "MockJMoshiGenerator",
    "MockLLMSearchProvider",
    "OpenAILLMSearchProvider",
    "MOSHIRAG_REFERENCE_SYSTEM_PROMPT",
    "MoshiRAGAdapter",
    "MoshiRAGBridgePaths",
    "MoshiRAGBridgePlan",
    "MoshiRAGChatCompletionsAdapter",
    "MoshiRAGProtocol",
    "RAGConfig",
    "RealJMoshiAdapter",
    "ReferenceContext",
    "RAGUseDecision",
    "RetrievalResult",
    "RetrievalConfig",
    "JMoshiRAGPrototype",
    "JMoshiRAGResponse",
    "SourceDocument",
    "build_mock_reference_llm_env",
    "build_reference_system_prompt",
    "build_moshi_rag_bridge_plan",
    "detect_moshi_rag_paths",
    "load_config",
]
