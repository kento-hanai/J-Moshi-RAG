"""Check the practical J-Moshi + paper RAG integrated demo.

This script intentionally uses only the Python standard library. It verifies the
runtime boundary that the integrated demo needs:

- local RAG server health
- local RAG /chat response
- integrated UI HTML
- real J-Moshi UI health through the SSH tunnel
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str


def _get_text(url: str, *, timeout: float) -> tuple[int, str, str]:
    with urllib.request.urlopen(url, timeout=timeout) as response:
        body = response.read().decode("utf-8", errors="replace")
        content_type = response.headers.get("Content-Type", "")
        return response.status, content_type, body


def _post_json(url: str, payload: dict[str, Any], *, timeout: float) -> tuple[int, dict[str, Any]]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
        return response.status, data


def check_rag_health(rag_url: str, *, timeout: float) -> CheckResult:
    url = rag_url.rstrip("/") + "/health"
    try:
        status, _, body = _get_text(url, timeout=timeout)
        payload = json.loads(body)
    except Exception as exc:
        return CheckResult("RAG health", False, f"{url} failed: {exc}")
    if status == 200 and payload.get("status") == "ok":
        return CheckResult("RAG health", True, f"{url} status=ok")
    return CheckResult("RAG health", False, f"{url} unexpected response: {payload}")


def check_rag_chat(rag_url: str, *, query: str, timeout: float) -> CheckResult:
    url = rag_url.rstrip("/") + "/chat"
    try:
        status, payload = _post_json(url, {"user_text": query, "top_k": 2}, timeout=timeout)
    except Exception as exc:
        return CheckResult("RAG chat", False, f"{url} failed: {exc}")
    answer = str(payload.get("answer_text", ""))
    references = payload.get("references")
    if status == 200 and answer and isinstance(references, list) and references:
        source = references[0].get("source", "unknown")
        return CheckResult("RAG chat", True, f"answer_len={len(answer)} first_source={source}")
    return CheckResult("RAG chat", False, f"{url} missing answer_text or references: {payload}")


def check_integrated_ui(rag_url: str, *, timeout: float) -> CheckResult:
    url = rag_url.rstrip("/") + "/jmoshi-rag"
    try:
        status, content_type, body = _get_text(url, timeout=timeout)
    except Exception as exc:
        return CheckResult("Integrated UI", False, f"{url} failed: {exc}")
    required = ["J-Moshi + 文献RAG 統合プロトタイプ", "<iframe", 'fetch("/chat"', "speechSynthesis"]
    missing = [item for item in required if item not in body]
    if status == 200 and "text/html" in content_type and not missing:
        return CheckResult("Integrated UI", True, f"{url} served")
    return CheckResult("Integrated UI", False, f"{url} missing={missing} content_type={content_type}")


def check_jmoshi_health(jmoshi_url: str, *, timeout: float) -> CheckResult:
    base_url = jmoshi_url.rstrip("/")
    url = base_url + "/api/health"
    try:
        status, _, body = _get_text(url, timeout=timeout)
        payload = json.loads(body)
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            return CheckResult("J-Moshi health", False, f"{url} returned HTTP {exc.code}")
        root_url = base_url + "/"
        try:
            status, content_type, body = _get_text(root_url, timeout=timeout)
        except Exception as root_exc:
            return CheckResult(
                "J-Moshi health",
                False,
                f"{url} returned 404 and {root_url} failed: {root_exc}",
            )
        if status == 200 and ("text/html" in content_type or "<html" in body.lower()):
            return CheckResult("J-Moshi health", True, f"{root_url} served J-Moshi UI")
        return CheckResult(
            "J-Moshi health",
            False,
            f"{root_url} did not look like a web UI: status={status} content_type={content_type}",
        )
    except urllib.error.URLError as exc:
        return CheckResult(
            "J-Moshi health",
            False,
            f"{url} not reachable. Start jmoshi-server and SSH tunnel first. error={exc}",
        )
    except Exception as exc:
        return CheckResult("J-Moshi health", False, f"{url} failed: {exc}")
    if status == 200 and payload.get("status") == "ok":
        return CheckResult("J-Moshi health", True, f"{url} status=ok")
    return CheckResult("J-Moshi health", False, f"{url} unexpected response: {payload}")


def run_checks(
    *,
    rag_url: str,
    jmoshi_url: str,
    query: str,
    timeout: float,
    skip_jmoshi: bool = False,
) -> list[CheckResult]:
    results = [
        check_rag_health(rag_url, timeout=timeout),
        check_rag_chat(rag_url, query=query, timeout=timeout),
        check_integrated_ui(rag_url, timeout=timeout),
    ]
    if not skip_jmoshi:
        results.append(check_jmoshi_health(jmoshi_url, timeout=timeout))
    return results


def print_results(results: list[CheckResult]) -> None:
    for result in results:
        mark = "OK" if result.ok else "NG"
        print(f"[{mark}] {result.name}: {result.detail}")


def wait_for_checks(
    *,
    rag_url: str,
    jmoshi_url: str,
    query: str,
    timeout: float,
    wait_seconds: float,
    interval_seconds: float,
    skip_jmoshi: bool = False,
) -> list[CheckResult]:
    deadline = time.monotonic() + wait_seconds
    last_results: list[CheckResult] = []
    attempt = 1
    while True:
        last_results = run_checks(
            rag_url=rag_url,
            jmoshi_url=jmoshi_url,
            query=query,
            timeout=timeout,
            skip_jmoshi=skip_jmoshi,
        )
        if all(result.ok for result in last_results):
            if attempt > 1:
                print(f"All checks passed on attempt {attempt}.")
            return last_results
        if time.monotonic() >= deadline:
            return last_results
        print(f"Waiting for integration readiness... attempt {attempt}")
        print_results(last_results)
        time.sleep(interval_seconds)
        attempt += 1


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rag-url", default="http://127.0.0.1:5010")
    parser.add_argument("--jmoshi-url", default="http://localhost:18998")
    parser.add_argument("--query", default="最近、不安で眠れません")
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument(
        "--wait",
        type=float,
        default=0.0,
        help="Keep retrying for this many seconds before failing.",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=5.0,
        help="Retry interval in seconds when --wait is set.",
    )
    parser.add_argument(
        "--skip-jmoshi",
        action="store_true",
        help="Only check the local RAG/UI side. Use this before starting the J-Moshi tunnel.",
    )
    args = parser.parse_args(argv)

    if args.wait > 0:
        results = wait_for_checks(
            rag_url=args.rag_url,
            jmoshi_url=args.jmoshi_url,
            query=args.query,
            timeout=args.timeout,
            wait_seconds=args.wait,
            interval_seconds=args.interval,
            skip_jmoshi=args.skip_jmoshi,
        )
    else:
        results = run_checks(
            rag_url=args.rag_url,
            jmoshi_url=args.jmoshi_url,
            query=args.query,
            timeout=args.timeout,
            skip_jmoshi=args.skip_jmoshi,
        )
    print_results(results)
    return 0 if all(result.ok for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
