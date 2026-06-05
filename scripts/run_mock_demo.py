"""Run the J-Moshi RAG flow with local JSONL retrieval and a mock model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from j_moshi_rag import LocalJSONLRetriever, MockJMoshiGenerator, ReferenceContext, load_config


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("positional_query", nargs="?")
    parser.add_argument("--query", default=None)
    parser.add_argument("--config", default="configs/j_moshi_rag.yaml")
    args = parser.parse_args()

    query = args.query or args.positional_query or "不安で眠れない"
    config = load_config(Path(args.config))
    if config.j_moshi.load_real_model:
        raise RuntimeError(
            "This demo intentionally uses MockJMoshiGenerator. "
            "Set j_moshi.load_real_model=false for mock runs."
        )

    retriever = LocalJSONLRetriever(config.retrieval.knowledge_path)
    retrieved = retriever.retrieve(query, top_k=config.retrieval.top_k)
    reference_context = ReferenceContext.from_results(retrieved)
    prompt = reference_context.as_generator_input(query)
    answer = MockJMoshiGenerator().generate(prompt)

    print("=== User Input ===")
    print(query)
    print()
    print("=== Retrieved References ===")
    print(reference_context.text if reference_context.text else "(参考情報なし)")
    print()
    print("=== Final Answer ===")
    print(answer)


if __name__ == "__main__":
    main()
