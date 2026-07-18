"""test_runtime_telemetry.py — suite canônica do hook PostToolUse
(_runtime_telemetry_hook.py) — Pipeline A+ v4.3.0 / Bloco 02 passo 2.3.

Cobre 7 cenários de aceitação:
  (a) Sumário cap ≤200c
  (b) Sanitize sobre 5 patterns adversariais (RS-PA-009 CRÍTICO)
  (c) Agregação multi-entries (≥3 entries)
  (d) Fallback SafeLog ausente
  (e) Opt-in env unset/zero/one (RS-PA-004 CRÍTICO)
  (f) Last error_code resolução (iteração reversa)
  (g) Latency média via statistics.mean

Cláusulas validadas:
  - RS-PA-009 (CRÍTICO) — zero leak nos 5 patterns canônicos.
  - RS-PA-004 (CRÍTICO) — env unset/0 = no-op bit-a-bit v4.2.0.
  - §13.7 — SafeLogEntry schema intocado; sanitize_for_output atua sobre OUTPUT.
  - R-01 — hook nunca bloqueia tool call (exit 0 sempre via wrapper try/except).
"""
from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import pytest

# engine/ em sys.path para imports absolutos (redundante com tests/conftest raiz; v5.0.0).
_AGENTS_MEMORY = Path(__file__).resolve().parents[2] / "engine"
if str(_AGENTS_MEMORY) not in sys.path:
    sys.path.insert(0, str(_AGENTS_MEMORY))

from helpers._runtime_telemetry_hook import (  # noqa: E402
    _format_summary,
    _resolve_last_error,
    main,
    summarize_recent_run,
)
from helpers.safelog import log_execution  # noqa: E402


# ─────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────


_TEST_RUN_ID = UUID("12345678-1234-1234-1234-1234567890ab")


def _make_entry(
    project_path: Path,
    *,
    agent_name: str = "04-executor",
    phase: str = "step-1",
    step: str = "test",
    status: str = "success",
    tokens_in: int = 100,
    tokens_out: int = 50,
    latency_ms: int = 10,
    error_code: str | None = None,
) -> None:
    """Helper canônico — usa log_execution para garantir SafeLogEntry válido."""
    log_execution(
        run_id=_TEST_RUN_ID,
        agent_name=agent_name,
        phase=phase,
        step=step,
        status=status,  # type: ignore[arg-type]
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        latency_ms=latency_ms,
        error_code=error_code,
        project_path=project_path,
    )


@pytest.fixture
def tmp_safelog_3entries(tmp_path: Path) -> Path:
    """Cria safelog.jsonl com 3 entries via log_execution canônico.

    `phase` segue regex SafeLogEntry: ^F\\d{2}(\\.\\d+)?$|^Setup$|^Closing$.
    """
    _make_entry(tmp_path, phase="F01", tokens_in=100, tokens_out=50, latency_ms=10)
    _make_entry(tmp_path, phase="F02", tokens_in=200, tokens_out=75, latency_ms=20)
    _make_entry(tmp_path, phase="F03", tokens_in=300, tokens_out=125, latency_ms=30)
    return tmp_path


@pytest.fixture
def tmp_safelog_with_errors(tmp_path: Path) -> Path:
    """Safelog com 4 entries: 2 success + 1 TIMEOUT + 1 success final."""
    _make_entry(tmp_path, phase="F01", status="success")
    _make_entry(tmp_path, phase="F02", status="success")
    _make_entry(
        tmp_path, phase="F03", status="failure", error_code="TIMEOUT"
    )
    _make_entry(tmp_path, phase="F04", status="success")
    return tmp_path


@pytest.fixture
def env_telemetry_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PIPELINE_RUNTIME_TELEMETRY", "1")


@pytest.fixture
def env_telemetry_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PIPELINE_RUNTIME_TELEMETRY", raising=False)


_ADVERSARIAL_FIXTURE = (
    Path(__file__).resolve().parent / "fixtures" / "adversarial_runtime_telemetry.jsonl"
)


# ─────────────────────────────────────────────────────────────────────
# Cenário (a): Sumário cap ≤200c
# ─────────────────────────────────────────────────────────────────────


def test_summary_cap_under_200_chars(tmp_safelog_3entries: Path) -> None:
    out = summarize_recent_run(tmp_safelog_3entries)
    assert len(out) <= 200, f"sumário ultrapassou cap 200c: {len(out)}"


def test_truncate_defensive_oversize_input(tmp_path: Path) -> None:
    """Mesmo com muitas entries com agent_name único, cap defensivo ≤200c.

    Usa 50 entries com phase F01 + step longo (max 100c por schema), todas
    mesmo agent_name canônico "04-executor" (n_unique_agents=1) — cap defensivo
    do truncate é exercitado pela string base com agente único.
    """
    long_step = "x" * 90  # step max 100c por schema
    for i in range(50):
        _make_entry(tmp_path, phase=f"F{i % 10:02d}", step=f"{long_step}-{i:02d}"[:99])
    out = summarize_recent_run(tmp_path)
    assert len(out) <= 200


# ─────────────────────────────────────────────────────────────────────
# Cenário (b): Sanitize sobre 5 patterns (RS-PA-009 CRÍTICO)
# ─────────────────────────────────────────────────────────────────────


def test_sanitize_5_patterns_adversarial(tmp_path: Path) -> None:
    """RS-PA-009 CRÍTICO — zero leak dos 5 patterns canônicos."""
    safelog = tmp_path / "safelog.jsonl"
    shutil.copy(_ADVERSARIAL_FIXTURE, safelog)
    out = summarize_recent_run(tmp_path)

    forbidden = [
        "tvly-FAKE12345",
        "sk-FAKEFAKEFAKEFAKEFAKEFAKE",
        "ghp_FAKEFAKEFAKEFAKEFAKE",
        "AKIAFAKEFAKEFAKEFAKE",
        "AKIAIOSFODNN7EXAMPLE",
    ]
    leaked = [p for p in forbidden if p in out]
    assert not leaked, f"LEAK detectado: {leaked} em {out!r}"


# ─────────────────────────────────────────────────────────────────────
# Cenário (c): Agregação multi-entries
# ─────────────────────────────────────────────────────────────────────


def test_aggregation_multi_entries_3(tmp_safelog_3entries: Path) -> None:
    out = summarize_recent_run(tmp_safelog_3entries)
    # tokens_in_total = 100+200+300 = 600
    assert "tok_in=600" in out, f"agregação tokens_in incorreta: {out!r}"
    # tokens_out_total = 50+75+125 = 250
    assert "tok_out=250" in out, f"agregação tokens_out incorreta: {out!r}"


# ─────────────────────────────────────────────────────────────────────
# Cenário (d): Fallback safelog ausente
# ─────────────────────────────────────────────────────────────────────


def test_fallback_safelog_absent(tmp_path: Path) -> None:
    out = summarize_recent_run(tmp_path)
    assert out == "telemetry: no entries yet"
    assert len(out) <= 200


# ─────────────────────────────────────────────────────────────────────
# Cenário (e): Opt-in env (RS-PA-004 CRÍTICO)
# ─────────────────────────────────────────────────────────────────────


def test_opt_in_env_unset_no_op(
    tmp_safelog_3entries: Path,
    env_telemetry_off: None,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """RS-PA-004 — env unset → main retorna 0 sem print."""
    exit_code = main(["--safelog-path", str(tmp_safelog_3entries)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == ""


def test_opt_in_env_zero_no_op(
    tmp_safelog_3entries: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """RS-PA-004 — env="0" espelha unset (no-op silencioso)."""
    monkeypatch.setenv("PIPELINE_RUNTIME_TELEMETRY", "0")
    exit_code = main(["--safelog-path", str(tmp_safelog_3entries)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == ""


def test_opt_in_env_one_emits(
    tmp_safelog_3entries: Path,
    env_telemetry_on: None,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Opt-in='1' → emit sumário ≤200c."""
    exit_code = main(["--safelog-path", str(tmp_safelog_3entries)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() != ""
    assert len(captured.out.strip()) <= 200


# ─────────────────────────────────────────────────────────────────────
# Cenário (f): Last error_code resolução
# ─────────────────────────────────────────────────────────────────────


def test_last_error_resolution_via_helper() -> None:
    """_resolve_last_error itera reverso e pega 1º com error_code != None."""

    class _Entry:
        def __init__(self, error_code: str | None) -> None:
            self.error_code = error_code

    entries = [_Entry(None), _Entry("TIMEOUT"), _Entry("VALIDATION_FAIL"), _Entry(None)]
    # Iteração reversa → último com error_code é VALIDATION_FAIL (índice 2)
    assert _resolve_last_error(entries) == "VALIDATION_FAIL"


def test_last_error_none_when_all_success() -> None:
    class _Entry:
        def __init__(self, error_code: str | None) -> None:
            self.error_code = error_code

    entries = [_Entry(None), _Entry(None)]
    assert _resolve_last_error(entries) is None


def test_last_err_in_summary(tmp_safelog_with_errors: Path) -> None:
    """4 entries: 2 ok + TIMEOUT + ok final. last_err deve ser TIMEOUT."""
    out = summarize_recent_run(tmp_safelog_with_errors)
    assert "last_err=TIMEOUT" in out, f"esperado TIMEOUT em {out!r}"


# ─────────────────────────────────────────────────────────────────────
# Cenário (g): Latency média via statistics.mean
# ─────────────────────────────────────────────────────────────────────


def test_latency_mean_3_entries(tmp_safelog_3entries: Path) -> None:
    """Latências 10, 20, 30 → média 20ms."""
    out = summarize_recent_run(tmp_safelog_3entries)
    assert "lat_avg=20ms" in out, f"esperado lat_avg=20ms em {out!r}"


# ─────────────────────────────────────────────────────────────────────
# Degradação graciosa (R-01)
# ─────────────────────────────────────────────────────────────────────


def test_graceful_degradation_corrupt_jsonl(
    tmp_path: Path, env_telemetry_on: None
) -> None:
    """Linha JSON inválida em safelog.jsonl não bloqueia o hook."""
    safelog = tmp_path / "safelog.jsonl"
    safelog.write_text("{not valid json line\n", encoding="utf-8")
    # main NÃO deve raise — wrapper try/except + read_safelog graceful
    exit_code = main(["--safelog-path", str(tmp_path)])
    assert exit_code == 0


def test_main_never_blocks_on_exception(
    monkeypatch: pytest.MonkeyPatch, env_telemetry_on: None
) -> None:
    """Mesmo se summarize_recent_run lançasse, main retorna 0."""
    import helpers._runtime_telemetry_hook as mod

    def _boom(*args, **kwargs):
        raise RuntimeError("simulated catastrophic failure")

    monkeypatch.setattr(mod, "summarize_recent_run", _boom)
    # Capturar warning emitido pelo wrapper
    with pytest.warns(RuntimeWarning):
        exit_code = main([])
    assert exit_code == 0


# ─────────────────────────────────────────────────────────────────────
# Format summary (estrutura canônica)
# ─────────────────────────────────────────────────────────────────────


def test_format_summary_canonical_structure() -> None:
    agg = {"tokens_in_total": 600, "tokens_out_total": 250}
    out = _format_summary(agg, last_error="TIMEOUT", n_unique_agents=1, lat_avg_ms=20)
    assert "agent=1" in out
    assert "tok_in=600" in out
    assert "tok_out=250" in out
    assert "lat_avg=20ms" in out
    assert "last_err=TIMEOUT" in out


def test_format_summary_no_error() -> None:
    agg = {"tokens_in_total": 0, "tokens_out_total": 0}
    out = _format_summary(agg, last_error=None, n_unique_agents=0, lat_avg_ms=0)
    assert "last_err=none" in out
