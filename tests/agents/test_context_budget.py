"""test_context_budget.py — suite canônica do helper opt-in
`_context_budget.py` + schemas `context_budget_schema.py` (Pipeline A+
v4.3.0 — Bloco 01 / passo 1.5 do sub-plano 01-foundation-context-budget.md).

Cobre 9 cenários canônicos + 3 cenários EmitResult enriquecido:
  (1) ContextBudget construção válida/inválida
  (2) estimate_read heurística len(text)//4
  (3) can_read dentro/fora budget
  (4) record_read incremental
  (5) snapshot Pydantic-válido + extra=forbid LITERAL (RS-PA-008)
  (6) emit_warning_if_over threshold + idempotência
  (7) degradação graciosa I/O (FNF / Permission)
  (8) JSON caps load + FNF graceful
  (9) opt-in env (RS-PA-004 crítico — unset=no-op / set=ativa)
  (10) EmitResult.context_health default None + populado quando flags on

Cláusulas globais validadas:
  - R-01 (aditividade) — testes não alteram comportamento v4.2.0.
  - R-06 (anti-leak) — campo `prompt_content` rejeitado por extra=forbid.
  - R-08 (extra=forbid) — schemas LITERAIS validados via Pydantic.
  - RS-PA-001 (crítico) — preserva validate_artifact pre-write em emit().
  - RS-PA-004 (crítico) — env unset bit-a-bit v4.2.0.
"""
from __future__ import annotations

import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import pytest

# engine/ no path para imports absolutos de schemas/helpers (redundante com
# tests/conftest raiz; v5.0.0).
_AGENTS_MEMORY = Path(__file__).resolve().parents[2] / "engine"
if str(_AGENTS_MEMORY) not in sys.path:
    sys.path.insert(0, str(_AGENTS_MEMORY))

from helpers._context_budget import (  # noqa: E402
    DEFAULT_MAX_TOKENS,
    ContextBudget,
    load_caps_from_json,
)
from schemas.context_budget_schema import (  # noqa: E402
    ContextBudgetSnapshot,
    ContextHealthSummary,
)
from schemas.handoff_schema import EmitResult  # noqa: E402


# ─────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────


@pytest.fixture
def tmp_text_file(tmp_path: Path) -> Path:
    """Cria arquivo .md com 400 chars conhecidos → estimativa esperada 100 tokens."""
    p = tmp_path / "fixture_400chars.md"
    p.write_text("a" * 400, encoding="utf-8")
    return p


@pytest.fixture
def tmp_small_file(tmp_path: Path) -> Path:
    """Cria arquivo .md com 100 chars → estimativa esperada 25 tokens."""
    p = tmp_path / "fixture_100chars.md"
    p.write_text("b" * 100, encoding="utf-8")
    return p


@pytest.fixture
def env_budget_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """Liga PIPELINE_CONTEXT_BUDGET=1 só durante o teste."""
    monkeypatch.setenv("PIPELINE_CONTEXT_BUDGET", "1")


@pytest.fixture
def env_budget_off(monkeypatch: pytest.MonkeyPatch) -> None:
    """Garante PIPELINE_CONTEXT_BUDGET unset (default v4.2.0)."""
    monkeypatch.delenv("PIPELINE_CONTEXT_BUDGET", raising=False)


@pytest.fixture
def env_all_telemetry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Liga AMBAS PIPELINE_CONTEXT_BUDGET=1 e PIPELINE_RUNTIME_TELEMETRY=1."""
    monkeypatch.setenv("PIPELINE_CONTEXT_BUDGET", "1")
    monkeypatch.setenv("PIPELINE_RUNTIME_TELEMETRY", "1")


# ─────────────────────────────────────────────────────────────────────
# Cenário 1: Construção
# ─────────────────────────────────────────────────────────────────────


def test_context_budget_init_valid() -> None:
    b = ContextBudget("test-agent", max_tokens=1000)
    assert b.agent_name == "test-agent"
    assert b.max_tokens == 1000
    assert b.tokens_used == 0
    assert b.warnings_count == 0
    assert b.files_read == []
    assert b.threshold_pct_warned == 0.0


def test_context_budget_init_invalid_agent_name() -> None:
    with pytest.raises(ValueError, match="agent_name"):
        ContextBudget("", max_tokens=1000)


def test_context_budget_init_invalid_max_tokens() -> None:
    with pytest.raises(ValueError, match="max_tokens"):
        ContextBudget("test", max_tokens=500)


def test_default_max_tokens_constant() -> None:
    assert DEFAULT_MAX_TOKENS == 100_000


# ─────────────────────────────────────────────────────────────────────
# Cenário 2: estimate_read heurística
# ─────────────────────────────────────────────────────────────────────


def test_estimate_read_correct_heuristic(tmp_text_file: Path) -> None:
    b = ContextBudget("test", max_tokens=10_000)
    assert b.estimate_read(tmp_text_file) == 100  # 400 // 4


# ─────────────────────────────────────────────────────────────────────
# Cenário 3: can_read budget guard
# ─────────────────────────────────────────────────────────────────────


def test_can_read_within_budget(
    tmp_small_file: Path, env_budget_on: None
) -> None:
    b = ContextBudget("test", max_tokens=1000)
    b.record_read(tmp_small_file)  # +25 tokens
    assert b.can_read(tmp_small_file) is True  # 25+25=50 ≤ 1000


def test_can_read_over_budget(
    tmp_text_file: Path, env_budget_on: None
) -> None:
    b = ContextBudget("test", max_tokens=1000)
    # Adiciona artificialmente quase no limite
    b.tokens_used = 950
    assert b.can_read(tmp_text_file) is False  # 950+100=1050 > 1000


# ─────────────────────────────────────────────────────────────────────
# Cenário 4: record_read acumula
# ─────────────────────────────────────────────────────────────────────


def test_record_read_accumulates(
    tmp_small_file: Path, env_budget_on: None
) -> None:
    b = ContextBudget("test", max_tokens=10_000)
    b.record_read(tmp_small_file)
    b.record_read(tmp_small_file)
    b.record_read(tmp_small_file)
    assert b.tokens_used == 75  # 3 × 25
    assert len(b.files_read) == 3
    # Cada entry tem chaves canônicas
    for entry in b.files_read:
        assert set(entry.keys()) == {"path", "tokens", "recorded_at"}
        assert entry["tokens"] == 25


# ─────────────────────────────────────────────────────────────────────
# Cenário 5: snapshot Pydantic + adversarial extra=forbid LITERAL
# ─────────────────────────────────────────────────────────────────────


def test_snapshot_returns_valid_pydantic(
    tmp_small_file: Path, env_budget_on: None
) -> None:
    b = ContextBudget("test", max_tokens=1000)
    b.record_read(tmp_small_file)
    snap = b.snapshot()
    assert isinstance(snap, ContextBudgetSnapshot)
    assert snap.agent_name == "test"
    assert snap.max_tokens == 1000
    assert snap.tokens_used == 25
    assert len(snap.files_read) == 1


def test_snapshot_schema_extra_forbid_LITERAL_rejects_prompt_content() -> None:
    """RS-PA-008 / R-06 / R-08: adversarial — extra=forbid LITERAL bloqueia."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="prompt_content|Extra inputs"):
        ContextBudgetSnapshot(  # type: ignore[call-arg]
            agent_name="x",
            max_tokens=1000,
            tokens_used=0,
            files_read=[],
            warnings_count=0,
            threshold_pct_warned=0.0,
            snapshot_at=datetime.now(timezone.utc),
            prompt_content="leak",  # campo ad-hoc proibido
        )


def test_context_health_summary_extra_forbid_LITERAL() -> None:
    """RS-PA-008 simétrico em ContextHealthSummary."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="api_key|Extra inputs"):
        ContextHealthSummary(  # type: ignore[call-arg]
            tokens_used_pct=0.5,
            tokens_remaining_estimate=500,
            warnings_count=0,
            <REDACTED-CONFIG_KEY_GENERIC>,  # campo ad-hoc proibido
        )


def test_snapshot_files_read_validator_rejects_missing_keys() -> None:
    """field_validator rejeita dict sem chaves obrigatórias."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="files_read"):
        ContextBudgetSnapshot(
            agent_name="x",
            max_tokens=1000,
            tokens_used=10,
            files_read=[{"path": "a.md"}],  # falta tokens + recorded_at
            warnings_count=0,
            threshold_pct_warned=0.0,
            snapshot_at=datetime.now(timezone.utc),
        )


# ─────────────────────────────────────────────────────────────────────
# Cenário 6: emit_warning_if_over + idempotência
# ─────────────────────────────────────────────────────────────────────


def test_emit_warning_over_threshold(env_budget_on: None) -> None:
    b = ContextBudget("test", max_tokens=1000)
    b.tokens_used = 850  # 85% > 80%
    with pytest.warns(UserWarning, match="tokens usados"):
        b.emit_warning_if_over(threshold_pct=0.80)
    assert b.warnings_count == 1
    # Idempotente: 2ª chamada mesmo threshold NÃO emite de novo
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        b.emit_warning_if_over(threshold_pct=0.80)
    assert b.warnings_count == 1, "idempotente — não dobra com mesmo threshold"


def test_emit_warning_threshold_invalid_range() -> None:
    b = ContextBudget("test", max_tokens=1000)
    with pytest.raises(ValueError, match="threshold_pct"):
        b.emit_warning_if_over(threshold_pct=1.5)
    with pytest.raises(ValueError, match="threshold_pct"):
        b.emit_warning_if_over(threshold_pct=0.0)


# ─────────────────────────────────────────────────────────────────────
# Cenário 7: degradação graciosa I/O
# ─────────────────────────────────────────────────────────────────────


def test_graceful_io_degradation_fnf(tmp_path: Path) -> None:
    b = ContextBudget("test", max_tokens=1000)
    inexistente = tmp_path / "does-not-exist.md"
    with pytest.warns(UserWarning, match="erro lendo"):
        result = b.estimate_read(inexistente)
    assert result == 0, "FNF deve retornar 0 sem traceback"


def test_can_read_resilient_on_io_error(tmp_path: Path) -> None:
    """can_read não bloqueia em erro de I/O — degradação graciosa."""
    b = ContextBudget("test", max_tokens=1000)
    b.enabled = True
    inexistente = tmp_path / "does-not-exist.md"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert b.can_read(inexistente) is True  # FNF estimate=0 → cabe sempre


# ─────────────────────────────────────────────────────────────────────
# Cenário 8: JSON caps
# ─────────────────────────────────────────────────────────────────────


def test_caps_json_load_13_entries() -> None:
    # v5.6.0 (REL-03.2/ADR-067): chaves derivam da SSOT PHASE_LABELS (1 cap por
    # fase), nunca contagem hardcoded; os VALORES canônicos seguem asseridos.
    # v6.2.0 (ADR-075): a SSOT vive na config única de layout — consumo direto.
    from config import PHASE_LABELS

    caps = load_caps_from_json()
    expected_keys = {k.split("-", 1)[0] for k in PHASE_LABELS}
    assert set(caps) == expected_keys, (
        f"caps deve ter 1 entry por fase da SSOT; delta: "
        f"{sorted(set(caps) ^ expected_keys)}"
    )
    assert caps["04"] == 200_000, "cap canônico #04-Executor"
    assert caps["03"] == 120_000
    assert caps["00"] == 20_000
    assert caps["11"] == 60_000
    assert caps["12"] == 60_000


def test_caps_json_fnf_graceful(tmp_path: Path) -> None:
    inexistente = tmp_path / "nope.json"
    with pytest.warns(UserWarning, match="retornando"):
        caps = load_caps_from_json(path=inexistente)
    assert caps == {}, "FNF deve retornar {} sem raise"


def test_caps_json_invalid_json_graceful(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{not valid json", encoding="utf-8")
    with pytest.warns(UserWarning, match="JSON inválido"):
        caps = load_caps_from_json(path=bad)
    assert caps == {}


# ─────────────────────────────────────────────────────────────────────
# Cenário 9: opt-in env (RS-PA-004 crítico)
# ─────────────────────────────────────────────────────────────────────


def test_optin_unset_is_noop(
    tmp_small_file: Path, env_budget_off: None
) -> None:
    """RS-PA-004 CRÍTICO: env unset → record_read NÃO acumula (bit-a-bit v4.2.0)."""
    b = ContextBudget("test", max_tokens=1000)
    assert b.enabled is False
    b.record_read(tmp_small_file)
    assert b.tokens_used == 0, "RS-PA-004: record_read no-op quando unset"
    # emit_warning_if_over também é silencioso
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        b.emit_warning_if_over(0.80)
    assert b.warnings_count == 0


def test_optin_set_activates(
    tmp_small_file: Path, env_budget_on: None
) -> None:
    """RS-PA-004 simétrico: env set='1' → record_read acumula."""
    b = ContextBudget("test", max_tokens=1000)
    assert b.enabled is True
    b.record_read(tmp_small_file)
    assert b.tokens_used == 25


# ─────────────────────────────────────────────────────────────────────
# Cenário 10: EmitResult.context_health (GR-43-05)
# ─────────────────────────────────────────────────────────────────────


def test_emit_result_context_health_default_none() -> None:
    """GR-43-05 — backward-compat absoluta: campo default None."""
    r = EmitResult(mode="copilable", invoked=False)
    assert r.context_health is None


def test_emit_result_context_health_populated_when_flags_on(
    env_all_telemetry: None,
) -> None:
    """Ambas flags on → _compute_context_health retorna ContextHealthSummary."""
    from helpers.auto_handoff import _compute_context_health

    ch = _compute_context_health("04")
    assert ch is not None
    assert isinstance(ch, ContextHealthSummary)
    assert 0.0 <= ch.tokens_used_pct <= 1.0
    assert ch.tokens_remaining_estimate >= 0


def test_compute_context_health_returns_none_when_one_flag_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Apenas 1 flag setada não basta — precisa AMBAS (R-01)."""
    from helpers.auto_handoff import _compute_context_health

    monkeypatch.setenv("PIPELINE_CONTEXT_BUDGET", "1")
    monkeypatch.delenv("PIPELINE_RUNTIME_TELEMETRY", raising=False)
    assert _compute_context_health("04") is None

    monkeypatch.setenv("PIPELINE_RUNTIME_TELEMETRY", "1")
    monkeypatch.delenv("PIPELINE_CONTEXT_BUDGET", raising=False)
    assert _compute_context_health("04") is None
