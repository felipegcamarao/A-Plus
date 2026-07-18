"""Testes da flag require_user_confirmation no auto_handoff.emit() (ADR-024).

Pipeline A+ v4.2.1 — Handoff Confirmation Gate.

Cobertura:
  - Flag True força mode='copilable' mesmo com caps.supports_spawn=True.
  - Conflito com mode_override='auto' emite RuntimeWarning explicando ADR-024.
  - Default False preserva backwards-compat v4.2.0 (auto em claude-code).
  - SafeLog é gravado normalmente com a flag.
  - mode_override='copilable' + flag=True é redundante mas válido.
"""
from __future__ import annotations

import warnings
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from helpers.auto_handoff import HarnessCapabilities, emit
from schemas.handoff_schema import DecisionEntry, HandoffSchema


from tests.factories import make_decision_entry, make_handoff


def _make_handoff(**overrides) -> HandoffSchema:
    """Builder canônico de HandoffSchema válido para os testes da ADR-024."""
    defaults = dict(
        previous_agent="00-brief",
        next_agent="01-brainstorm",
        artifact_paths=[Path("/tmp/context.md")],
        context_summary="x" * 250,
        decision_log=[
            make_decision_entry(agent_name="00-brief", decision="d", reasoning="r" * 30)
        ],
        expected_artifacts=[(Path("/tmp/e.md"), "EscopoSchema")],
    )
    defaults.update(overrides)
    return make_handoff(**defaults)


def test_require_user_confirmation_forces_copilable(tmp_path):
    """Flag True força mode=copilable mesmo com caps.supports_spawn=True."""
    caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=MagicMock(return_value="ok"),
    )
    handoff = _make_handoff()

    result = emit(
        handoff,
        project_path=tmp_path,
        harness_caps=caps,
        require_user_confirmation=True,
    )

    assert result.mode == "copilable", (
        f"Esperado mode='copilable' (ADR-024), obtido {result.mode!r}"
    )
    assert result.invoked is False
    assert result.prompt is not None
    caps.invoke_subagent.assert_not_called()


def test_require_user_confirmation_warns_on_override_auto(tmp_path):
    """mode_override='auto' + require_user_confirmation=True → warning ADR-024."""
    handoff = _make_handoff()

    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        result = emit(
            handoff,
            project_path=tmp_path,
            mode_override="auto",
            require_user_confirmation=True,
        )

    assert result.mode == "copilable"
    assert any("ADR-024" in str(w.message) for w in recorded), (
        f"Esperado warning citando ADR-024, recebido: "
        f"{[str(w.message) for w in recorded]}"
    )


def test_default_false_preserves_backwards_compat(tmp_path):
    """Sem require_user_confirmation, comportamento idêntico ao v4.2.0."""
    caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=MagicMock(return_value="ok"),
    )
    handoff = _make_handoff()

    result = emit(handoff, project_path=tmp_path, harness_caps=caps)

    assert result.mode == "auto"
    caps.invoke_subagent.assert_called_once()


def test_safelog_records_emit_with_flag(tmp_path, crossproject_safelog_dir):
    """SafeLog é gravado mesmo com require_user_confirmation=True.

    MB-03 (ADR-041 — gap #3): o safelog é CROSS-PROJETO → `safelog_dir()`
    (redirecionado por `crossproject_safelog_dir`), NÃO a pasta do projeto.
    """
    handoff = _make_handoff()

    emit(handoff, project_path=tmp_path, require_user_confirmation=True)

    # gap #3: nada na pasta do projeto; entrada no safelog cross-projeto.
    assert not (tmp_path / "safelog.jsonl").exists(), (
        "gap #3: emit NÃO deve gerar safelog na pasta do projeto"
    )
    safelog = crossproject_safelog_dir / "safelog.jsonl"
    assert safelog.exists(), "safelog.jsonl deve ser criado em safelog_dir() (cross-projeto)"
    assert "auto_handoff_emit" in safelog.read_text(encoding="utf-8")


def test_explicit_copilable_with_flag_redundant_but_ok(tmp_path):
    """mode_override='copilable' + require_user_confirmation=True é redundante mas válido."""
    handoff = _make_handoff()

    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        result = emit(
            handoff,
            project_path=tmp_path,
            mode_override="copilable",
            require_user_confirmation=True,
        )

    assert result.mode == "copilable"
    # NÃO emite warning ADR-024 porque mode_override não é 'auto'
    adr024_warnings = [w for w in recorded if "ADR-024" in str(w.message)]
    assert not adr024_warnings, (
        f"Esperado zero warnings ADR-024 quando mode_override='copilable', "
        f"recebido: {[str(w.message) for w in adr024_warnings]}"
    )
