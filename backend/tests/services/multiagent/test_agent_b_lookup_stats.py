from __future__ import annotations

import pytest

from app.services.multiagent.agent_b import _build_tool_registry


@pytest.mark.asyncio
async def test_lookup_statistics_includes_guide_header() -> None:
    context = {
        "stats": [{"document_text": "probation | 수습기간 중앙값=60일 | narrative_type=distribution | IT (2024)"}],
        "precedents": [],
        "dimension_keys_focus": ["probation"],
    }
    registry = _build_tool_registry(context, chroma=None)
    out = await registry["lookup_statistics"]("수습기간", 3)
    assert "[GUIDE]" in out
    assert "narrative_type" in out
    assert "distribution" in out
    assert "수습기간 중앙값" in out
