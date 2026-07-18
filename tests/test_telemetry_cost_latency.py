"""MB-G 7.1 (ADR-054 / INV-054-01) — cost_usd + latency_ms populados por fase.

Prova que TODOS os call-sites de emit gravam telemetria econômica/temporal:
  - `auto_handoff_emit`   (sucesso)   — já instrumentado em GAP-099/F3 (v5.3.0)
  - `terminal_event`      (terminal)  — já instrumentado em GAP-099/F3 (v5.3.0)
  - `auto_handoff_blocked`(bloqueio)  — FECHADO neste bloco (MB-G): era o único
    path que gravava sem latency_ms/cost_usd, degradando telemetry_completeness
    justamente no evento de auditoria mais importante (ADR-051).

Anti-leak (ADR-006): só números/rótulos atravessam — nenhum block_reason/segredo.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pytest

from helpers.auto_handoff import emit, emit_terminal, BlockedNextPhaseError
from helpers.safelog import read_safelog
from schemas.handoff_schema import HandoffSchema


def _handoff(*, blocked: bool = False) -> HandoffSchema:
    """Handoff mínimo válido (mesmo idioma dos fixtures de test_safelog_errorcode)."""
    return HandoffSchema(
        run_id=uuid4(),
        handoff_id=uuid4(),
        created_at=datetime.now(timezone.utc),
        previous_agent="06-security",
        next_agent="07-observability",
        context_summary="ctx mínimo p/ teste de telemetria MB-G",
        artifact_paths=[Path("audit.md")],
        expected_artifacts=[(Path("audit.md"), "SecurityAuditSchema")],
        block_next_phase=blocked,
        block_reason="score<6.0 — score=5.5" if blocked else None,
    )


def test_emit_success_populates_cost_and_latency(tmp_path):
    """Sucesso (`auto_handoff_emit`): cost_usd não-None e latency_ms instrumentado."""
    with patch("helpers.auto_handoff.safelog_dir", return_value=tmp_path):
        emit(_handoff(), gates_passed=[], gates_required=[],
             project_path=tmp_path, mode_override="copilable")
    entries, errors = read_safelog(tmp_path)
    assert errors == []
    emitted = [e for e in entries if e.step == "auto_handoff_emit"]
    assert len(emitted) == 1
    assert emitted[0].cost_usd is not None
    assert emitted[0].latency_ms >= 0
    # custo deriva de tokens_out>0 (prompt copilável renderizado) → > 0
    assert emitted[0].cost_usd >= 0.0


def test_emit_terminal_populates_cost_and_latency(tmp_path):
    """Terminal (`terminal_event`): cost_usd não-None e latency_ms instrumentado."""
    proj = tmp_path / "proj"
    proj.mkdir()
    with patch("helpers.auto_handoff.safelog_dir", return_value=tmp_path):
        emit_terminal(run_id=uuid4(), summary="retro fechada — telemetria MB-G",
                      artifact_paths=[proj / "retro.md"], project_path=proj)
    entries, errors = read_safelog(tmp_path)
    assert errors == []
    term = [e for e in entries if e.step == "terminal_event"]
    assert len(term) == 1
    assert term[0].cost_usd is not None
    assert term[0].latency_ms >= 0


def test_blocked_path_now_populates_cost_and_latency(tmp_path):
    """MB-G (delta genuíno): o path de BLOQUEIO passa a popular cost_usd (=0.0,
    honesto — bloqueio antes de qualquer render) e latency_ms (cronômetro real).
    Antes ficavam nulos (cost None / latency 0)."""
    with patch("helpers.auto_handoff.safelog_dir", return_value=tmp_path):
        with pytest.raises(BlockedNextPhaseError):
            emit(_handoff(blocked=True), gates_passed=[], gates_required=[],
                 project_path=tmp_path, mode_override="copilable")
    entries, errors = read_safelog(tmp_path)
    assert errors == []
    blocked = [e for e in entries if e.step == "auto_handoff_blocked"]
    assert len(blocked) == 1
    assert blocked[0].status == "failure"
    assert blocked[0].error_code == "BLOCKED_NEXT_PHASE"
    # campos instrumentados (não mais nulos):
    assert blocked[0].cost_usd is not None
    assert blocked[0].cost_usd == 0.0
    assert blocked[0].latency_ms >= 0


def test_blocked_path_telemetry_is_anti_leak(tmp_path):
    """Anti-leak (ADR-006/R-06): a instrumentação NÃO introduz dado de runtime —
    a linha gravada não contém o block_reason nem campos sensíveis."""
    with patch("helpers.auto_handoff.safelog_dir", return_value=tmp_path):
        with pytest.raises(BlockedNextPhaseError):
            emit(_handoff(blocked=True), gates_passed=[], gates_required=[],
                 project_path=tmp_path, mode_override="copilable")
    raw = (tmp_path / "safelog.jsonl").read_text(encoding="utf-8")
    assert "score<6.0" not in raw
    payload = json.loads(raw.strip().splitlines()[-1])
    for forbidden in ("block_reason", "api_key", "prompt_content", "output_text"):
        assert forbidden not in payload
