from __future__ import annotations

import json

from app.services.multiagent.agent_b import _format_cell_prompt


def test_prompt_includes_dim_guide_for_known_dim() -> None:
    cell = {"clause_text": "수습기간 90일", "dimension_keys": ["probation"]}
    context = {"stats": [{"document_text": "probation | 수습기간 중앙값=60일 | narrative_type=distribution | IT (2024)"}], "precedents": []}
    out = _format_cell_prompt(cell, context)
    payload = json.loads(out)
    assert "dim_guides" in payload
    assert "probation" in payload["dim_guides"]
    g = payload["dim_guides"]["probation"]
    assert g["primary_key"] == "median_days"
    assert g["narrative_type"] == "distribution"
    assert g["label"] == "수습기간 중앙값"


def test_prompt_omits_dim_guide_for_unknown_dim() -> None:
    cell = {"clause_text": "x", "dimension_keys": ["unknown_dim"]}
    context: dict[str, list[dict[str, str]]] = {"stats": [], "precedents": []}
    out = _format_cell_prompt(cell, context)
    payload = json.loads(out)
    assert payload.get("dim_guides", {}) == {}


def test_prompt_keeps_existing_fields() -> None:
    cell = {"clause_text": "수습 6개월", "dimension_keys": ["probation"]}
    context = {
        "stats": [{"document_text": "stat-doc-1"}],
        "precedents": [{"document_text": "case-doc-1"}],
    }
    out = _format_cell_prompt(cell, context)
    payload = json.loads(out)
    assert payload["cell"]["clause_text"] == "수습 6개월"
    assert payload["stats_seed"] == ["stat-doc-1"]
    assert payload["precedents_seed"] == ["case-doc-1"]
