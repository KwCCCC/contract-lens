from typing import Any

import httpx
import pytest

MOCK_RESPONSES: dict[tuple[str, str], dict[str, Any]] = {
    ("POST", "/v1/document-digitization"): {
        "elements": [{"category": "paragraph", "content": {"text": "stub"}}],
        "model": "document-parse-stub",
    },
    ("POST", "/v1/information-extraction"): {
        "choices": [{"message": {"content": "{}"}}],
        "model": "extract-stub",
    },
    ("POST", "/v1/document-classification"): {
        "choices": [{"message": {"content": "labor_regular"}}],
        "model": "document-classify-stub",
    },
    ("POST", "/v1/chat/completions"): {
        "choices": [{"message": {"role": "assistant", "content": "stub"}}],
        "model": "solar-pro-stub",
    },
    ("POST", "/v1/embeddings"): {
        "data": [{"embedding": [0.0] * 8, "index": 0}],
        "model": "embed-stub",
    },
}


def _handler(request: httpx.Request) -> httpx.Response:
    key = (request.method, request.url.path)
    body = MOCK_RESPONSES.get(key)
    if body is None:
        return httpx.Response(404, json={"error": "no_stub", "key": list(key)})
    return httpx.Response(200, json=body)


@pytest.fixture
def upstage_stub() -> httpx.MockTransport:
    return httpx.MockTransport(_handler)
