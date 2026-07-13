"""Demo: user text -> LLM search -> MoshiRAG adapter shape -> mock J-Moshi."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from j_moshi_rag import (
    LLMSearchBackend,
    MockJMoshiAdapter,
    MoshiRAGAdapter,
    build_reference_system_prompt,
    load_config,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", required=True)
    parser.add_argument("--provider", default="mock")
    parser.add_argument("--session-id", default="demo-user")
    parser.add_argument("--config", default="configs/j_moshi_rag.yaml")
    parser.add_argument(
        "--show-fallback-prompt",
        action="store_true",
        help="Print the prompt fallback for a text-conditioned generator.",
    )
    args = parser.parse_args()

    config = load_config(Path(args.config))
    conversation = [{"role": "user", "content": args.query}]
    backend = LLMSearchBackend.from_provider_name(
        args.provider,
        max_reference_chars=config.rag.max_reference_chars,
        retrieve_after_turn=1,
    )
    adapter = MoshiRAGAdapter(backend)
    moshi_rag_response = adapter.retrieve(
        {
            "session_id": args.session_id,
            "turn_index": 1,
            "conversation": conversation,
        }
    )
    reference_text = str(moshi_rag_response["reference_text"])
    j_moshi_response = MockJMoshiAdapter().generate(
        user_text=args.query,
        reference_text=reference_text,
    )

    print("[User]")
    print(args.query)
    print()
    print("[LLM Search Reference]")
    print(reference_text)
    print()
    print("[Mock J-Moshi Response]")
    print(j_moshi_response)
    if args.show_fallback_prompt:
        print()
        print("[System Prompt Fallback]")
        print(
            build_reference_system_prompt(
                user_text=args.query,
                reference_text=reference_text,
            )
        )


if __name__ == "__main__":
    main()
