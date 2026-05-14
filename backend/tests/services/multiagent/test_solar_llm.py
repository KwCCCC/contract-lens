from __future__ import annotations

import json


def test_strip_surrogates_removes_unpaired_surrogate() -> None:
    from app.services.multiagent.solar_llm import _strip_surrogates

    assert _strip_surrogates("broken\ud95ctext") == "brokentext"
    assert _strip_surrogates("x\ud800y\udfffz") == "xyz"


def test_strip_surrogates_keeps_valid_text() -> None:
    from app.services.multiagent.solar_llm import _strip_surrogates

    assert _strip_surrogates("정상 한국어 텍스트") == "정상 한국어 텍스트"
    assert _strip_surrogates("plain ascii") == "plain ascii"
    assert _strip_surrogates(None) is None


def test_strip_surrogates_output_is_utf8_encodable() -> None:
    from app.services.multiagent.solar_llm import _strip_surrogates

    cleaned = _strip_surrogates("근태\ud95c 불량")
    assert isinstance(cleaned, str)
    cleaned.encode("utf-8")


def test_parse_response_sanitizes_content() -> None:
    from app.services.multiagent.solar_llm import _parse_chat_payload

    payload = {
        "choices": [
            {
                "finish_reason": "stop",
                "message": {"content": "본 계약서의 \ud95c근태 불량", "tool_calls": []},
            }
        ]
    }
    result = _parse_chat_payload(payload)
    assert result["content"] == "본 계약서의 근태 불량"
    result["content"].encode("utf-8")


def test_parse_response_sanitizes_tool_args_before_json_parse() -> None:
    from app.services.multiagent.solar_llm import _parse_chat_payload

    payload = {
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call_0",
                            "function": {
                                "name": "submit",
                                "arguments": json.dumps(
                                    {"summary": "근태 불량"}, ensure_ascii=False
                                ),
                            },
                        }
                    ],
                },
            }
        ]
    }
    result = _parse_chat_payload(payload)
    tc = result["tool_calls"][0]
    assert tc["name"] == "submit"
    assert tc["args"] == {"summary": "근태 불량"}


def test_request_body_sets_temperature_zero() -> None:
    """multiagent Solar 호출은 temperature=0 — run-to-run variance 제거."""
    from app.services.multiagent.solar_llm import _build_request_body

    body = _build_request_body([{"role": "user", "content": "x"}], [], None)
    assert body["temperature"] == 0


def test_request_body_includes_tools_and_choice() -> None:
    from app.services.multiagent.solar_llm import _build_request_body

    schemas = [{"type": "function", "function": {"name": "t"}}]
    auto = _build_request_body([], schemas, None)
    assert auto["tools"] == schemas
    assert auto["tool_choice"] == "auto"
    forced = _build_request_body([], schemas, "t")
    assert forced["tool_choice"] == {"type": "function", "function": {"name": "t"}}


def test_parse_response_broken_json_args_fallback_is_clean() -> None:
    from app.services.multiagent.solar_llm import _parse_chat_payload

    payload = {
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call_0",
                            "function": {
                                "name": "submit",
                                "arguments": '{"summary": "근태\ud95c 불량" broken',
                            },
                        }
                    ],
                },
            }
        ]
    }
    result = _parse_chat_payload(payload)
    tc = result["tool_calls"][0]
    assert tc["args"] == {}
    json.dumps(result, ensure_ascii=False).encode("utf-8")
