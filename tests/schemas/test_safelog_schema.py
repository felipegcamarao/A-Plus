"""Testes do `SafeLogEntry` (ADR-006 — Pipeline A+ Evolução v3.1.0)."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from schemas.safelog_schema import SafeLogEntry

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "safelog-samples"


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


# --------- VALID SAMPLES (smoke positivo) ---------

def test_valid_success_sample_loads():
    """Fixture canônica de sucesso parseia sem erros."""
    data = _load_fixture("valid-success.json")
    entry = SafeLogEntry(**data)
    assert entry.status == "success"
    assert entry.agent_name == "04-executor"
    assert entry.tokens_in == 12450
    assert entry.error_code is None


def test_valid_failure_timeout_sample_loads():
    """Fixture canônica de falha com error_code parseia."""
    data = _load_fixture("valid-failure-timeout.json")
    entry = SafeLogEntry(**data)
    assert entry.status == "failure"
    assert entry.error_code == "TIMEOUT"
    assert entry.latency_ms == 120_000


# --------- VALIDADORES NEGATIVOS ---------

def test_rejects_prompt_content_leak():
    """Smuggle de prompt_content é bloqueado mesmo via dict input."""
    data = _load_fixture("invalid-prompt-content-leak.json")
    with pytest.raises(ValidationError) as exc_info:
        SafeLogEntry(**data)
    assert "Campo proibido em SafeLog" in str(exc_info.value)
    assert "prompt_content" in str(exc_info.value)


def test_rejects_future_timestamp():
    """Timestamp ≥ +60s no futuro é rejeitado."""
    data = _load_fixture("invalid-future-timestamp.json")
    with pytest.raises(ValidationError) as exc_info:
        SafeLogEntry(**data)
    assert "futuro" in str(exc_info.value).lower()


def test_rejects_invalid_phase_format():
    """phase fora do regex F\\d{2}|Setup|Closing é rejeitado."""
    with pytest.raises(ValidationError) as exc_info:
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="invalid-phase-name",
            step="x",
            status="start",
        )
    assert "phase" in str(exc_info.value).lower()


def test_step_rejects_newline():
    """step com \\n é rejeitado (anti-injection em logs)."""
    with pytest.raises(ValidationError) as exc_info:
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="F04",
            step="line1\nline2",
            status="start",
        )
    assert "quebra de linha" in str(exc_info.value)


def test_rejects_negative_tokens():
    """tokens_in/out devem ser ge=0."""
    with pytest.raises(ValidationError):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="F04",
            step="x",
            status="start",
            tokens_in=-1,
        )


def test_rejects_unknown_agent_name():
    """agent_name fora do enum é rejeitado."""
    with pytest.raises(ValidationError):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="11-imaginary-agent",  # type: ignore[arg-type]
            phase="F11",
            step="x",
            status="start",
        )


def test_rejects_extra_field():
    """StrictModel/extra=forbid impede campos não declarados."""
    with pytest.raises(ValidationError):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="04-executor",
            phase="F04",
            step="x",
            status="start",
            unknown_field="value",  # type: ignore[call-arg]
        )


# --------- DEFAULTS / EDGE CASES ---------

def test_default_timestamp_is_utc_now():
    """timestamp default é gerado em UTC e dentro da janela aceitável."""
    entry = SafeLogEntry(
        run_id=uuid4(),
        agent_name="04-executor",
        phase="F04",
        step="x",
        status="start",
    )
    now = datetime.now(timezone.utc)
    assert abs((now - entry.timestamp).total_seconds()) < 5
    assert entry.timestamp.tzinfo is not None


def test_phase_subform_F0X_dot_Y_accepted():
    """phase no formato F03.2 (subfase) é aceita."""
    entry = SafeLogEntry(
        run_id=uuid4(),
        agent_name="03-plan",
        phase="F03.2",
        step="adrs",
        status="success",
    )
    assert entry.phase == "F03.2"


def test_phase_setup_and_closing_accepted():
    """Os marcadores Setup e Closing são aceitos."""
    for phase in ("Setup", "Closing"):
        entry = SafeLogEntry(
            run_id=uuid4(),
            agent_name="00-brief",
            phase=phase,
            step="bootstrap",
            status="success",
        )
        assert entry.phase == phase


def test_serialization_roundtrip():
    """model_dump_json + parse retorna entrada equivalente."""
    original = SafeLogEntry(
        run_id=UUID("4a1f6e84-ed64-40f0-ab62-76a0c4269719"),
        agent_name="10-sentinel",  # MB-05 (ADR-035): Sentinel renumerado #09 → #10
        phase="F09",
        step="audit-d27",
        status="success",
        tokens_in=8000,
        tokens_out=2500,
        latency_ms=42000,
        artifact_paths=[Path("<workspace>/")],
        error_code=None,
    )
    serialized = original.model_dump_json()
    parsed = SafeLogEntry.model_validate_json(serialized)
    assert parsed.run_id == original.run_id
    assert parsed.agent_name == original.agent_name
    assert parsed.tokens_in == original.tokens_in
