"""MB-G 7.4 (ADR-054 / INV-054-06) — SLOs de observabilidade formalizados.

Os limiares de SLO (failure_rate <= 2%, telemetry_completeness >= 95%) deixam de
viver só em prosa (antipadrão F9) e viram SSOT executável: constantes +
`evaluate_slos` em `helpers.safelog`. Verifica-se `telemetry_completeness >= 0.95`
num run REPRESENTATIVO que reproduz os call-sites já instrumentados (7.1),
incluindo o evento de bloqueio (cost_usd=0.0 + latency_ms>0).
"""
from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest

from helpers.safelog import (
    log_execution,
    read_safelog,
    aggregate_run,
    evaluate_slos,
    SLO_MAX_FAILURE_RATE,
    SLO_MIN_TELEMETRY_COMPLETENESS,
)


@pytest.fixture
def project_dir(tmp_path: Path) -> Path:
    return tmp_path


def _log(project_dir, *, status="success", latency_ms=120, cost_usd=0.001, n=1,
         agent="04-executor", phase="F04"):
    rid = uuid4()
    for i in range(n):
        log_execution(run_id=rid, agent_name=agent, phase=phase, step=f"s-{i}",
                      status=status, latency_ms=latency_ms, cost_usd=cost_usd,
                      tokens_in=10, tokens_out=20, project_path=project_dir)


def test_slo_constants_are_formalized():
    """Os limiares-SSOT são exatamente os do bloco (≤2% / ≥95%)."""
    assert SLO_MAX_FAILURE_RATE == 0.02
    assert SLO_MIN_TELEMETRY_COMPLETENESS == 0.95


def test_evaluate_slos_passing_run(project_dir):
    """Run saudável (cost+latência em todas, 0 falhas) → all_ok=True."""
    _log(project_dir, n=20, status="success", latency_ms=150, cost_usd=0.002)
    entries, errors = read_safelog(project_dir)
    assert errors == []
    slos = evaluate_slos(aggregate_run(entries))
    assert slos["telemetry_completeness"] == pytest.approx(1.0)
    assert slos["failure_rate"] == pytest.approx(0.0)
    assert slos["all_ok"] is True


def test_completeness_slo_boundary_95pct(project_dir):
    """Fronteira: 19/20 completas (95%) PASSA; 18/20 (90%) FALHA o SLO."""
    _log(project_dir, n=19, status="success", latency_ms=150, cost_usd=0.002)
    _log(project_dir, n=1, status="success", latency_ms=0, cost_usd=None)  # incompleta
    slos = evaluate_slos(aggregate_run(read_safelog(project_dir)[0]))
    assert slos["telemetry_completeness"] == pytest.approx(0.95)
    assert slos["telemetry_completeness_ok"] is True

    _log(project_dir, n=1, status="success", latency_ms=0, cost_usd=None)  # 18/21 ≈ 0.857
    slos2 = evaluate_slos(aggregate_run(read_safelog(project_dir)[0]))
    assert slos2["telemetry_completeness"] < SLO_MIN_TELEMETRY_COMPLETENESS
    assert slos2["telemetry_completeness_ok"] is False
    assert slos2["all_ok"] is False


def test_failure_rate_slo(project_dir):
    """failure_rate > 2% reprova o SLO mesmo com telemetria completa."""
    _log(project_dir, n=49, status="success", latency_ms=120, cost_usd=0.001)
    _log(project_dir, n=3, status="failure", latency_ms=120, cost_usd=0.001)  # ~5.8%
    slos = evaluate_slos(aggregate_run(read_safelog(project_dir)[0]))
    assert slos["failure_rate"] > SLO_MAX_FAILURE_RATE
    assert slos["failure_rate_ok"] is False
    assert slos["all_ok"] is False


def test_empty_run_does_not_pass_by_vacuum():
    """Run vazio NÃO passa por vácuo: completeness=0.0 (< 0.95) → all_ok=False."""
    slos = evaluate_slos(aggregate_run([]))
    assert slos["telemetry_completeness"] == 0.0
    assert slos["all_ok"] is False


def test_partial_metrics_assume_worst_case():
    """Dict parcial (sem chaves) assume pior caso seguro (não passa por vácuo)."""
    slos = evaluate_slos({})
    assert slos["failure_rate"] == 1.0
    assert slos["telemetry_completeness"] == 0.0
    assert slos["all_ok"] is False


def test_instrumented_run_meets_completeness_slo(project_dir):
    """INV-054-06: um run representativo que reproduz os call-sites instrumentados
    (7.1) — incluindo o evento de BLOQUEIO (cost_usd=0.0 + latency_ms>0) — atinge
    telemetry_completeness >= 0.95. Antes do 7.1 o bloqueio entrava incompleto."""
    # 9 fases normais (emit/terminal): cost+latência populados (GAP-099).
    _log(project_dir, n=9, status="success", latency_ms=200, cost_usd=0.003)
    # 1 evento de bloqueio AGORA instrumentado: cost=0.0 (honesto) + latency>0.
    log_execution(run_id=uuid4(), agent_name="06-security", phase="Closing",
                  step="auto_handoff_blocked", status="failure",
                  error_code="BLOCKED_NEXT_PHASE", latency_ms=5, cost_usd=0.0,
                  project_path=project_dir)
    entries, errors = read_safelog(project_dir)
    assert errors == []
    slos = evaluate_slos(aggregate_run(entries))
    assert slos["telemetry_completeness"] >= SLO_MIN_TELEMETRY_COMPLETENESS
