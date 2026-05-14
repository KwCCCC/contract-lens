import inspect

import httpx
import pytest

from app.config import get_settings
from app.upstage import client
from app.upstage.client import (
    SEMAPHORE_TABLE,
    RetryConfig,
    UpstageClient,
    _upstage_call,
)


@pytest.mark.asyncio
async def test_client_default_timeout_30s() -> None:
    c = UpstageClient(api_key="test")
    assert c._client.timeout.read == 30.0
    await c.aclose()


@pytest.mark.asyncio
async def test_retry_one_attempt_on_5xx() -> None:
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(500, text="err")

    transport = httpx.MockTransport(handler)
    c = UpstageClient(
        api_key="test",
        transport=transport,
        retry=RetryConfig(max_attempts=2, wait_seconds=0.01, jitter=0.0),
    )
    with pytest.raises(httpx.HTTPStatusError):
        await c.request("POST", "/v1/document-digitization", json={})
    assert call_count == 2
    await c.aclose()


@pytest.mark.asyncio
async def test_semaphore_caps_concurrent_parse_to_1() -> None:
    assert SEMAPHORE_TABLE["parse"]._value == 1
    assert SEMAPHORE_TABLE["extract"]._value == 2
    assert SEMAPHORE_TABLE["chat"]._value == 8
    assert SEMAPHORE_TABLE["embed"]._value == 1


def test_build_semaphore_table_reflects_config_caps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SEMAPHORE_TABLE 은 하드코딩이 아니라 config 의 upstage_*_cap 을 따른다."""
    monkeypatch.setenv("UPSTAGE_CHAT_CAP", "2")
    monkeypatch.setenv("UPSTAGE_PARSE_CAP", "3")
    get_settings.cache_clear()
    try:
        table = client._build_semaphore_table()
        assert table["chat"]._value == 2
        assert table["parse"]._value == 3
    finally:
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_upstage_call_wrapper_signature() -> None:
    sig = inspect.signature(_upstage_call)
    params = sig.parameters
    assert "api" in params
    assert "stage" in params and params["stage"].kind == inspect.Parameter.KEYWORD_ONLY
    assert "mode" in params and params["mode"].kind == inspect.Parameter.KEYWORD_ONLY
    assert "job_id" in params and params["job_id"].kind == inspect.Parameter.KEYWORD_ONLY


@pytest.mark.asyncio
async def test_request_happy_path_2xx() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)
    c = UpstageClient(api_key="test", transport=transport)
    r = await c.request("POST", "/v1/foo", json={})
    assert r.status_code == 200
    assert r.json() == {"ok": True}
    await c.aclose()


@pytest.mark.asyncio
async def test_request_4xx_no_retry_returned_as_response() -> None:
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(400, text="bad")

    transport = httpx.MockTransport(handler)
    c = UpstageClient(
        api_key="test",
        transport=transport,
        retry=RetryConfig(max_attempts=2, wait_seconds=0.01, jitter=0.0),
    )
    r = await c.request("POST", "/v1/foo", json={})
    assert r.status_code == 400
    assert call_count == 1
    await c.aclose()


@pytest.mark.asyncio
async def test_request_timeout_retries_once() -> None:
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        raise httpx.TimeoutException("slow")

    transport = httpx.MockTransport(handler)
    c = UpstageClient(
        api_key="test",
        transport=transport,
        retry=RetryConfig(max_attempts=2, wait_seconds=0.01, jitter=0.0),
    )
    with pytest.raises(httpx.TimeoutException):
        await c.request("POST", "/v1/foo", json={})
    assert call_count == 2
    await c.aclose()


@pytest.mark.asyncio
async def test_authorization_header_set() -> None:
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["auth"] = request.headers.get("authorization", "")
        return httpx.Response(200, json={})

    transport = httpx.MockTransport(handler)
    c = UpstageClient(api_key="up_secret", transport=transport)
    await c.request("GET", "/v1/foo")
    assert captured["auth"] == "Bearer up_secret"
    await c.aclose()
