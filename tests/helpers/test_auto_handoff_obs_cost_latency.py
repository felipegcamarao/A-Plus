"""Testes de regressão GAP-099 / RS-LOG-001 — observabilidade econômica do
auto-handoff (cost_usd + latency_ms POPULADOS nos call-sites de log_execution).

Pipeline A+ v5.3.0 — MB-07 (#04-Executor).

Contexto (GAP-099): os campos cost_usd/latency_ms JÁ existiam, whitelisted, em
SafeLogEntry (ADR-016/ADR-006), mas os call-sites de emit()/emit_terminal() NÃO
os passavam → ficavam 100% nulos (latency_ms default 0, cost_usd default None).
Aqui provamos que após o fix:
  - emit() e emit_terminal() escrevem entradas com latency_ms >= 0 (cronômetro
    real) e cost_usd não-nulo (estimativa determinística a partir dos tokens);
  - RS-LOG-001 / ADR-006 PRESERVADO: nenhum prompt_content/api_key/output_text
    atravessa; SafeLogEntry(extra=forbid) MORDE qualquer campo sensível;
  - a entrada escrita continua sendo um SafeLogEntry válido (append-only).

A fixture autouse `crossproject_safelog_dir` (tests/conftest.py) redireciona o
destino cross-projeto do safelog para um tmp por-teste — lemos de lá.
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

_HELPERS_DIR = Path(__file__).resolve().parent.parent
_AGENTS_MEMORY_DIR = _HELPERS_DIR.parent
for _p in (str(_AGENTS_MEMORY_DIR), str(_HELPERS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pydantic  # noqa: E402

from helpers.auto_handoff import (  # noqa: E402
    _estimate_cost_usd,
    emit,
    emit_terminal,
)
from helpers.safelog import SAFELOG_FILENAME, read_safelog  # noqa: E402
from schemas.handoff_schema import DecisionEntry, HandoffSchema  # noqa: E402
from schemas.safelog_schema import SafeLogEntry  # noqa: E402


from tests.factories import make_decision_entry, make_handoff  # noqa: E402


def _make_handoff(**overrides) -> HandoffSchema:
    artifact = Path("/tmp/escopo.md")
    defaults = dict(
        artifact_paths=[artifact],
        context_summary="entrega ok — escopo unificado validado com acentuação çãé",
        decision_log=[
            make_decision_entry(
                decision="adotar gate de satisfação extrema", reasoning="r" * 30
            )
        ],
        expected_artifacts=[(artifact, "ThreatModelSchema")],
    )
    defaults.update(overrides)
    return make_handoff(**defaults)


def _read_xproject(xdir: Path):
    entries, errors = read_safelog(xdir)
    return entries, errors


# ─────────────────────────────────────────────────────────────────────
# GAP-099 — cost_usd / latency_ms deixam de ser nulos
# ─────────────────────────────────────────────────────────────────────

def test_emit_populates_latency_and_cost(crossproject_safelog_dir, tmp_path):
    """emit() escreve uma entrada com latency_ms >= 0 e cost_usd não-nulo."""
    handoff = _make_handoff()
    emit(handoff, project_path=tmp_path, mode_override="copilable")
    entries, errors = _read_xproject(crossproject_safelog_dir)
    assert errors == []
    emit_entries = [e for e in entries if e.step == "auto_handoff_emit"]
    assert emit_entries, "nenhuma entrada auto_handoff_emit gravada"
    e = emit_entries[-1]
    assert e.latency_ms >= 0
    assert e.cost_usd is not None
    assert e.cost_usd >= 0.0
    # tokens_out > 0 (prompt copilável renderizado) ⇒ custo estritamente > 0.
    assert e.tokens_out > 0
    assert e.cost_usd > 0.0


def test_emit_terminal_populates_latency_and_cost(crossproject_safelog_dir, tmp_path):
    """emit_terminal() também popula latency_ms/cost_usd (não mais nulos)."""
    emit_terminal(
        run_id=uuid4(),
        summary="retrospectiva final do passe — pipeline fechado " + ("x" * 80),
        artifact_paths=[tmp_path / "retrospective.md"],
        project_path=tmp_path,
    )
    entries, errors = _read_xproject(crossproject_safelog_dir)
    assert errors == []
    term = [e for e in entries if e.step == "terminal_event"]
    assert term, "nenhuma entrada terminal_event gravada"
    e = term[-1]
    assert e.latency_ms >= 0
    assert e.cost_usd is not None and e.cost_usd > 0.0


def test_run_telemetry_not_all_null(crossproject_safelog_dir, tmp_path):
    """Após uma série de emits, a telemetria do run NÃO é 100% nula (GAP-099)."""
    for _ in range(3):
        emit(_make_handoff(), project_path=tmp_path, mode_override="copilable")
    entries, _ = _read_xproject(crossproject_safelog_dir)
    populated = [e for e in entries if e.cost_usd is not None and e.cost_usd > 0]
    assert populated, "cost_usd seguiu 100% nulo — GAP-099 não resolvido"


# ─────────────────────────────────────────────────────────────────────
# _estimate_cost_usd — determinístico, >= 0, env-overridável
# ─────────────────────────────────────────────────────────────────────

def test_estimate_cost_usd_deterministic_nonnegative():
    c1 = _estimate_cost_usd(1000, 500)
    c2 = _estimate_cost_usd(1000, 500)
    assert c1 == c2
    assert c1 > 0.0
    assert _estimate_cost_usd(0, 0) == 0.0
    # entradas negativas/inválidas são clampadas (best-effort, nunca negativo).
    assert _estimate_cost_usd(-5, -5) == 0.0


def test_estimate_cost_usd_env_override(monkeypatch):
    """Tarifas overridáveis por env (USD/Mtok) sem editar código."""
    monkeypatch.setenv("PIPELINE_COST_USD_PER_MTOK_IN", "1000000")  # US$1/token
    monkeypatch.setenv("PIPELINE_COST_USD_PER_MTOK_OUT", "0")
    assert _estimate_cost_usd(2, 999) == pytest.approx(2.0)
    # env inválido → cai na tarifa default (best-effort, nunca levanta).
    monkeypatch.setenv("PIPELINE_COST_USD_PER_MTOK_IN", "abc")
    assert _estimate_cost_usd(1000, 0) > 0.0


# ─────────────────────────────────────────────────────────────────────
# RS-LOG-001 / ADR-006 — anti-leak PRESERVADO após popular os campos
# ─────────────────────────────────────────────────────────────────────

def test_emit_entry_has_no_sensitive_terms(crossproject_safelog_dir, tmp_path):
    """A entrada SafeLog do emit() não serializa nenhum termo sensível."""
    emit(_make_handoff(), project_path=tmp_path, mode_override="copilable")
    target = crossproject_safelog_dir / SAFELOG_FILENAME
    blob = target.read_text(encoding="utf-8").lower()
    for term in ("api_key", "prompt_content", "output_text", "password",
                 "secret", "credential", "tvly-", "ghp_", "sk-ant"):
        assert term not in blob, f"termo sensível vazou no safelog: {term}"


def test_safelog_entry_still_forbids_sensitive_field_with_cost():
    """RS-LOG-001: SafeLogEntry(extra=forbid) MORDE campo sensível mesmo passando
    cost_usd/latency_ms válidos (anti-leak por type-checking intacto)."""
    with pytest.raises((pydantic.ValidationError, ValueError)):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="Closing",
            step="auto_handoff_emit",
            status="success",
            latency_ms=120,
            cost_usd=0.01,
            prompt_content="ISTO NÃO PODE PASSAR",  # type: ignore[call-arg]
        )
