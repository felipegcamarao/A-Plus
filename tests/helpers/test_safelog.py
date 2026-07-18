"""Testes do `helpers/safelog.py` (ADR-006 — Pipeline A+ Evolução v3.1.0)."""
from __future__ import annotations

import json
import threading
import warnings
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from safelog import (
    SAFELOG_FILENAME,
    aggregate_run,
    log_execution,
    read_safelog,
)
from schemas.safelog_schema import SafeLogEntry


# --------- Fixtures locais ---------

@pytest.fixture
def project_dir(tmp_path: Path) -> Path:
    p = tmp_path / "fake-project"
    p.mkdir()
    return p


# --------- log_execution ---------

def test_log_execution_appends_jsonl(project_dir: Path):
    entry = log_execution(
        run_id=uuid4(),
        agent_name="04-executor",
        phase="F04",
        step="3.3.smoke",
        status="success",
        tokens_in=100,
        tokens_out=50,
        latency_ms=2500,
        project_path=project_dir,
    )
    assert isinstance(entry, SafeLogEntry)
    target = project_dir / SAFELOG_FILENAME
    assert target.exists()
    text = target.read_text(encoding="utf-8")
    assert text.endswith("\n")
    assert text.count("\n") == 1
    parsed = json.loads(text.strip())
    assert parsed["agent_name"] == "04-executor"
    assert parsed["status"] == "success"


def test_log_execution_creates_file_if_missing(project_dir: Path):
    target = project_dir / SAFELOG_FILENAME
    assert not target.exists()
    log_execution(
        run_id=uuid4(),
        agent_name="00-brief",
        phase="Setup",
        step="bootstrap",
        status="start",
        project_path=project_dir,
    )
    assert target.exists()


def test_log_execution_rejects_prompt_content(project_dir: Path):
    """Defesa em profundidade contra leak — duas camadas:

    1. signature de `log_execution` (kwargs explícitos) → TypeError
    2. validador `SafeLogEntry._reject_forbidden_keys` → ValidationError
    """
    # Camada 1: signature explícita não aceita kwargs sensíveis
    with pytest.raises(TypeError):
        log_execution(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="F04",
            step="x",
            status="success",
            project_path=project_dir,
            prompt_content="vazamento proibido",  # type: ignore[call-arg]
        )
    # Camada 2: tentativa direta no schema é rejeitada via ValidationError
    from pydantic import ValidationError
    with pytest.raises(ValidationError) as exc_info:
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="F04",
            step="x",
            status="success",
            api_key="leaky",  # type: ignore[call-arg]
        )
    assert "Campo proibido" in str(exc_info.value)


def test_log_execution_invalid_phase_emits_warning(project_dir: Path):
    """Phase fora do regex emite RuntimeWarning e retorna None."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = log_execution(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="random-string",
            step="x",
            status="success",
            project_path=project_dir,
        )
    assert result is None
    assert any("safelog.log_execution" in str(w.message) for w in caught)


def test_log_execution_concurrent_writes_no_corruption(project_dir: Path):
    """Múltiplas threads gravando simultaneamente — todas as linhas válidas."""
    N = 20
    rid = uuid4()

    def worker(i: int):
        log_execution(
            run_id=rid,
            agent_name="03-plan",
            phase="F03",
            step=f"concurrent-{i}",
            status="success",
            project_path=project_dir,
        )

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(N)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    entries, errors = read_safelog(project_dir)
    assert errors == []
    assert len(entries) == N


def test_log_execution_uses_env_var_when_path_omitted(
    project_dir: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("PIPELINE_PROJECT_PATH", str(project_dir))
    log_execution(
        run_id=uuid4(),
        agent_name="12-retrospective",  # MB-05 (ADR-035): terminal renumerado #08 → #12
        phase="Closing",
        step="env-resolution",
        status="success",
    )
    assert (project_dir / SAFELOG_FILENAME).exists()


# --------- read_safelog ---------

def test_read_safelog_validates_each_line(project_dir: Path):
    rid = uuid4()
    for i in range(3):
        log_execution(
            run_id=rid,
            agent_name="04-executor",
            phase=f"F0{i}",
            step=f"step-{i}",
            status="success",
            project_path=project_dir,
        )
    entries, errors = read_safelog(project_dir)
    assert errors == []
    assert len(entries) == 3
    assert all(isinstance(e, SafeLogEntry) for e in entries)


def test_read_safelog_handles_corrupt_line(project_dir: Path):
    """Linha não-JSON ou JSON inválido vira entrada de errors, não trava o resto."""
    target = project_dir / SAFELOG_FILENAME
    rid = uuid4()
    log_execution(
        run_id=rid,
        agent_name="04-executor",
        phase="F04",
        step="ok-1",
        status="success",
        project_path=project_dir,
    )
    # Corrompe injetando uma linha inválida
    with open(target, "a", encoding="utf-8") as f:
        f.write("isto não é JSON\n")
        f.write("{}\n")  # JSON válido mas falha schema
    log_execution(
        run_id=rid,
        agent_name="04-executor",
        phase="F04",
        step="ok-2",
        status="success",
        project_path=project_dir,
    )
    entries, errors = read_safelog(project_dir)
    assert len(entries) == 2  # ok-1 e ok-2
    assert len(errors) == 2  # não-JSON e schema-fail


def test_read_safelog_empty_file(project_dir: Path):
    (project_dir / SAFELOG_FILENAME).write_text("", encoding="utf-8")
    entries, errors = read_safelog(project_dir)
    assert entries == []
    assert errors == []


def test_read_safelog_missing_file(project_dir: Path):
    entries, errors = read_safelog(project_dir)
    assert entries == []
    assert errors == []


# --------- aggregate_run ---------

def test_aggregate_run_computes_correct_metrics(project_dir: Path):
    rid = uuid4()
    inputs = [
        ("04-executor", "F04", "step-a", "success", 100, 200, 1500, None),
        ("04-executor", "F04", "step-b", "success", 200, 100, 3000, None),
        ("03-plan", "F03", "draft", "failure", 0, 0, 8000, "TIMEOUT"),
        ("03-plan", "F03", "loop-trap", "failure", 0, 0, 50, "LOOP_DETECTED"),
    ]
    for agent, phase, step, status, ti, to, lat, ec in inputs:
        log_execution(
            run_id=rid,
            agent_name=agent,
            phase=phase,
            step=step,
            status=status,  # type: ignore[arg-type]
            tokens_in=ti,
            tokens_out=to,
            latency_ms=lat,
            error_code=ec,
            project_path=project_dir,
        )
    entries, _ = read_safelog(project_dir)
    metrics = aggregate_run(entries)
    assert metrics["entries_count"] == 4
    assert metrics["tokens_in_total"] == 300
    assert metrics["tokens_out_total"] == 300
    assert metrics["latency_total_ms_by_agent"]["04-executor"] == 4500
    assert metrics["latency_total_ms_by_agent"]["03-plan"] == 8050
    assert metrics["failure_rate"] == 0.5
    assert metrics["loop_detected_count"] == 1
    assert metrics["statuses"]["success"] == 2
    assert metrics["statuses"]["failure"] == 2
    # Phases mais lentas: TIMEOUT (8000), step-b (3000), step-a (1500), loop-trap (50)
    slowest = metrics["slowest_phases_top5"]
    assert slowest[0][1] == 8000
    assert slowest[1][1] == 3000


def test_aggregate_run_empty_returns_zeros():
    metrics = aggregate_run([])
    assert metrics["entries_count"] == 0
    assert metrics["tokens_in_total"] == 0
    assert metrics["failure_rate"] == 0.0
    assert metrics["slowest_phases_top5"] == []


def test_smoke_log_read_aggregate_roundtrip(project_dir: Path):
    """Smoke: log → read → aggregate retorna métricas consistentes."""
    rid = uuid4()
    for i in range(5):
        log_execution(
            run_id=rid,
            agent_name="04-executor",
            phase="F04",
            step=f"smoke-{i}",
            status="success" if i < 4 else "failure",
            tokens_in=10 * i,
            tokens_out=5 * i,
            latency_ms=100 * (i + 1),
            project_path=project_dir,
        )
    entries, errors = read_safelog(project_dir)
    assert errors == []
    metrics = aggregate_run(entries)
    assert metrics["entries_count"] == 5
    assert metrics["failure_rate"] == 0.2


# --------- ADR-016 (Sentinel v1.2.0): cost_usd em SafeLogEntry ---------

def test_safelog_entry_accepts_cost_usd_positive(project_dir: Path):
    rid = uuid4()
    entry = log_execution(
        run_id=rid,
        agent_name="04-executor",
        phase="F04",
        step="cost-test",
        status="success",
        cost_usd=0.0123,
        project_path=project_dir,
    )
    assert entry is not None
    assert entry.cost_usd == 0.0123


def test_safelog_entry_accepts_cost_usd_none(project_dir: Path):
    """Default None — legados sem o campo continuam válidos."""
    rid = uuid4()
    entry = log_execution(
        run_id=rid,
        agent_name="04-executor",
        phase="F04",
        step="no-cost",
        status="success",
        project_path=project_dir,
    )
    assert entry is not None
    assert entry.cost_usd is None


def test_safelog_entry_rejects_negative_cost_usd(project_dir: Path):
    """ge=0.0 — Pydantic rejeita negativo (warning, retorna None)."""
    rid = uuid4()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = log_execution(
            run_id=rid,
            agent_name="04-executor",
            phase="F04",
            step="neg-cost",
            status="success",
            cost_usd=-1.0,
            project_path=project_dir,
        )
    assert result is None  # validação falhou, log_execution retorna None
    assert any("validação falhou" in str(w.message) for w in caught)


def test_log_execution_propagates_cost_usd(project_dir: Path):
    """O kwarg cost_usd chega ao SafeLogEntry final."""
    rid = uuid4()
    entry = log_execution(
        run_id=rid,
        agent_name="04-executor",
        phase="F04",
        step="propagate",
        status="success",
        cost_usd=0.05,
        project_path=project_dir,
    )
    assert entry is not None
    assert entry.cost_usd == 0.05
    # Conferir round-trip via read_safelog
    entries, _ = read_safelog(project_dir)
    assert any(e.cost_usd == 0.05 for e in entries)


def test_aggregate_run_sums_cost_usd_total(project_dir: Path):
    """Soma cost_usd; trata None como 0.0."""
    rid = uuid4()
    log_execution(run_id=rid, agent_name="04-executor", phase="F04", step="a",
                  status="success", cost_usd=0.05, project_path=project_dir)
    log_execution(run_id=rid, agent_name="04-executor", phase="F04", step="b",
                  status="success", cost_usd=None, project_path=project_dir)
    log_execution(run_id=rid, agent_name="04-executor", phase="F04", step="c",
                  status="success", cost_usd=0.10, project_path=project_dir)
    entries, _ = read_safelog(project_dir)
    metrics = aggregate_run(entries)
    assert metrics["cost_usd_total"] == pytest.approx(0.15)


def test_safelog_entry_rejects_forbidden_keys_unchanged():
    """Regressão: anti-leak intacto após adição de cost_usd."""
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="F04",
            step="leak",
            status="success",
            api_key="leak",  # forbidden
        )


# --------- ADR-017 (Sentinel v1.2.0): _rotate_safelog ---------

def test_rotate_safelog_noop_when_under_threshold(project_dir: Path):
    """Arquivo de 1 KB com threshold 10 MB → no-op."""
    from safelog import _rotate_safelog
    target = project_dir / SAFELOG_FILENAME
    target.write_bytes(b"x" * 1024)  # 1 KB
    out = _rotate_safelog(project_dir, max_size_mb=10)
    assert out is None
    assert target.exists()


def test_rotate_safelog_noop_when_file_missing(project_dir: Path):
    """Arquivo inexistente → no-op (None)."""
    from safelog import _rotate_safelog
    out = _rotate_safelog(project_dir, max_size_mb=10)
    assert out is None


def test_rotate_safelog_creates_gz_when_above_threshold(project_dir: Path):
    """Forçando max_size_mb=0 (qualquer tamanho rotaciona)."""
    from safelog import _rotate_safelog
    target = project_dir / SAFELOG_FILENAME
    target.write_text('{"run_id":"x"}\n', encoding="utf-8")
    out = _rotate_safelog(project_dir, max_size_mb=0)
    assert out is not None
    assert out.exists()
    assert out.suffix == ".gz"
    # Arquivo original truncado para 0 bytes
    assert target.exists()
    assert target.stat().st_size == 0


def test_rotate_safelog_appends_sequence_when_gz_already_exists(project_dir: Path):
    """Rotação dupla no mesmo mês → safelog.jsonl.<YYYY-MM>.<N>.gz."""
    from safelog import _rotate_safelog
    target = project_dir / SAFELOG_FILENAME
    target.write_text('{"a":1}\n', encoding="utf-8")
    out1 = _rotate_safelog(project_dir, max_size_mb=0)
    assert out1 is not None
    # Re-cria target e rotaciona de novo
    target.write_text('{"b":2}\n', encoding="utf-8")
    out2 = _rotate_safelog(project_dir, max_size_mb=0)
    assert out2 is not None
    assert out2 != out1
    assert ".1.gz" in out2.name


def test_rotate_safelog_does_not_raise_on_permission_error(project_dir: Path, monkeypatch):
    """Failure no rename → RuntimeWarning + retorna None (best-effort R-01)."""
    from safelog import _rotate_safelog
    target = project_dir / SAFELOG_FILENAME
    target.write_text('{"a":1}\n', encoding="utf-8")
    # Mock open para PermissionError no segundo open (gzip.open)
    import builtins
    orig_open = builtins.open
    call_count = [0]
    def fake_open(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 2:  # segunda chamada (gzip.open ou similar)
            raise PermissionError("simulated")
        return orig_open(*args, **kwargs)
    # Mock gzip.open para falhar
    import gzip
    def fake_gzip_open(*args, **kwargs):
        raise PermissionError("simulated gzip")
    monkeypatch.setattr(gzip, "open", fake_gzip_open)

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = _rotate_safelog(project_dir, max_size_mb=0)
    assert out is None
    assert any("falha ao rotacionar" in str(w.message) for w in caught)


# --------- SEG-MIG-04 (MB-10/10.4) — anti-leak preservado com error_code no fluxo ---------

def test_safelog_rejects_secret_fields_with_error_code():
    """SEG-MIG-04: introduzir error_code no fluxo NÃO enfraquece o anti-leak.

    Mesmo com error_code presente (taxonomia ERROR_CODES do SafeLog), um campo
    sensível continua rejeitado por extra=forbid + _reject_forbidden_keys (ADR-006).
    """
    from pydantic import ValidationError
    with pytest.raises(ValidationError) as exc_info:
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="Closing",
            step="auto_handoff_emit",
            status="failure",
            error_code="VALIDATION_FAIL",  # válido na ERROR_CODES do SafeLog
            api_key="leak",  # type: ignore[call-arg]  # forbidden
        )
    assert "Campo proibido" in str(exc_info.value)


def test_safelog_entry_with_error_code_has_no_secret_in_serialization():
    """Uma entrada SafeLog com error_code não serializa nenhum termo sensível
    (o código é rótulo fixo da ERROR_CODES, sem dado de runtime)."""
    entry = SafeLogEntry(
        run_id=uuid4(),
        agent_name="04-executor",
        phase="Closing",
        step="auto_handoff_emit",
        status="failure",
        error_code="VALIDATION_FAIL",
    )
    blob = entry.model_dump_json().lower()
    for term in ("api_key", "prompt_content", "output_text", "password", "tvly-", "ghp_", "sk-"):
        assert term not in blob


# --------- GAP-099 (F3 v5.3.0): SLI de custo + latência por agente ---------

def test_aggregate_run_cost_usd_by_agent(project_dir: Path):
    """cost_usd agregado POR AGENTE (SLI de custo — GAP-099). None tratado como 0."""
    rid = uuid4()
    log_execution(run_id=rid, agent_name="04-executor", phase="F04", step="a",
                  status="success", cost_usd=0.04, project_path=project_dir)
    log_execution(run_id=rid, agent_name="04-executor", phase="F04", step="b",
                  status="success", cost_usd=0.06, project_path=project_dir)
    log_execution(run_id=rid, agent_name="03-plan", phase="F03", step="c",
                  status="success", cost_usd=0.10, project_path=project_dir)
    log_execution(run_id=rid, agent_name="03-plan", phase="F03", step="d",
                  status="success", cost_usd=None, project_path=project_dir)
    entries, _ = read_safelog(project_dir)
    metrics = aggregate_run(entries)
    assert metrics["cost_usd_by_agent"]["04-executor"] == pytest.approx(0.10)
    assert metrics["cost_usd_by_agent"]["03-plan"] == pytest.approx(0.10)
    assert metrics["cost_usd_total"] == pytest.approx(0.20)


def test_aggregate_run_latency_percentiles(project_dir: Path):
    """P50/P95/P99 de latência (SLI — GAP-099). Nearest-rank determinístico."""
    rid = uuid4()
    for i in range(1, 101):  # latências 100, 200, ..., 10000 ms
        log_execution(run_id=rid, agent_name="04-executor", phase="F04",
                      step=f"s-{i}", status="success", latency_ms=100 * i,
                      cost_usd=0.001, project_path=project_dir)
    entries, _ = read_safelog(project_dir)
    metrics = aggregate_run(entries)
    # nearest-rank sobre [100..10000] (n=100): P50=idx49=5000, P95=idx94=9500, P99=idx98=9900
    assert metrics["latency_ms_p50"] == 5000
    assert metrics["latency_ms_p95"] == 9500
    assert metrics["latency_ms_p99"] == 9900


def test_aggregate_run_telemetry_completeness(project_dir: Path):
    """telemetry_completeness = fração de entradas com cost_usd E latency_ms>0
    (SLI de completude — GAP-099; SLO-alvo >= 0.95)."""
    rid = uuid4()
    # 3 completas (cost + latência > 0) + 1 incompleta (sem cost, latência 0)
    log_execution(run_id=rid, agent_name="04-executor", phase="F04", step="a",
                  status="success", latency_ms=120, cost_usd=0.01, project_path=project_dir)
    log_execution(run_id=rid, agent_name="04-executor", phase="F04", step="b",
                  status="success", latency_ms=200, cost_usd=0.02, project_path=project_dir)
    log_execution(run_id=rid, agent_name="04-executor", phase="F04", step="c",
                  status="success", latency_ms=300, cost_usd=0.03, project_path=project_dir)
    log_execution(run_id=rid, agent_name="04-executor", phase="F04", step="d",
                  status="success", latency_ms=0, cost_usd=None, project_path=project_dir)
    entries, _ = read_safelog(project_dir)
    metrics = aggregate_run(entries)
    assert metrics["telemetry_completeness"] == pytest.approx(0.75)


def test_aggregate_run_empty_has_new_sli_keys():
    """O caso vazio expõe as novas chaves de SLI zeradas (sem KeyError)."""
    metrics = aggregate_run([])
    assert metrics["latency_ms_p50"] == 0
    assert metrics["latency_ms_p95"] == 0
    assert metrics["latency_ms_p99"] == 0
    assert metrics["cost_usd_by_agent"] == {}
    assert metrics["telemetry_completeness"] == 0.0
