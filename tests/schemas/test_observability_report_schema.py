"""
Testes focados do schema `ObservabilityReportSchema` (Bloco 06 — F44-04 / ADR-028).

Cobre — DoD-6-D2-01 do sub-plano 06-agente-observability.md:
- Instanciação válida (mínimos obrigatórios + completa).
- `extra="forbid"` LITERAL (R-08): campos não-canônicos rejeitados.
- Validators: `_validate_project_slug` (regex `^[a-z0-9-]+$`),
  `_no_secret_leak` (recommendations), `_no_leak_in_inventory`
  (instrumentation_inventory), `_generated_at_utc` (timezone aware).
- Adversariais RS-PA-008 CRÍTICO: 5 patterns leak (`prompt_content`,
  `api_key`, `secret_value`, `database_token`, `openai_token`) → todos
  rejeitados via `extra="forbid"` OU validator.

Suite complementar a `test_observability_agent.py` (integração) e
`test_observability_skeleton.py` (helper). Mínimo ≥6 testes conforme passo
6.1 do sub-plano canônico.

Pipeline A+ v4.4.0 — Bloco 06 / F44-04.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

_HERE = Path(__file__).resolve().parent
from _paths import engine_dir  # noqa: E402 — engine/helpers em sys.path via tests/conftest raiz
_AGENTS_MEMORY = engine_dir()  # A+ AGENTS/engine (origem de schemas/) — v5.0.0

from schemas.observability_report_schema import (  # noqa: E402
    ObservabilityReportSchema,
)


# ============================================================================
# INSTANCIAÇÃO VÁLIDA
# ============================================================================


# v5.6.0 (REL-03.1): `instancia_minima` podado (eco de defaults — TS-01);
# o tz-aware de generated_at tem testes REGRA próprios (naive→UTC / aware
# preservado) e a construção completa abaixo cobre a aceitação.
def test_schema_instancia_completa_todos_7_campos():
    """Instanciação com todos os 7 campos canônicos populados."""
    now = datetime.now(timezone.utc)
    r = ObservabilityReportSchema(
        project_slug="meu-app",
        instrumentation_inventory=[
            {"stack": "python", "framework": "fastapi", "existing_otel": False},
            {"stack": "python", "framework": "structlog", "existing_logs": True},
        ],
        otel_config="receivers:\n  otlp: {}\n",
        prometheus_skeleton="global:\n  scrape_interval: 15s\n",
        grafana_dashboard='{"uid":"x","title":"y"}',
        recommendations=[
            "Adicionar OpenTelemetry SDK em app.py para cobertura de traces.",
            "Customizar grafana-dashboard.json para PromQL específico.",
        ],
        generated_at=now,
    )
    assert r.project_slug == "meu-app"
    assert len(r.instrumentation_inventory) == 2
    assert len(r.recommendations) == 2
    assert r.generated_at == now


# ============================================================================
# extra="forbid" LITERAL (R-08) — campos não-canônicos rejeitados
# ============================================================================


def test_extra_forbid_rejeita_campo_desconhecido():
    """R-08: `extra="forbid"` LITERAL bloqueia qualquer campo extra."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="produto-x",
            campo_invalido="qualquer-coisa",
        )
    err = str(exc_info.value).lower()
    assert "campo_invalido" in err or "extra" in err or "forbid" in err


@pytest.mark.parametrize(
    "leak_field",
    [
        "prompt_content",
        "api_key",
        "secret_value",
        "database_token",
        "openai_token",
        "openai_api_key",
        "anthropic_token",
        "bearer_token",
        "session_token",
        "private_key",
    ],
)
def test_adversarial_rs_pa_008_5_patterns_leak_rejeitados(leak_field):
    """RS-PA-008 CRÍTICO: 10 patterns leak rejeitados por `extra="forbid"`.

    Mesmo se o caller tentar disfarçar valores como string normal, o schema
    bloqueia via R-08 (extra="forbid" LITERAL — defesa primária).
    """
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="produto-x",
            **{leak_field: "sk-disfarcado-fake-value"},
        )


# ============================================================================
# VALIDATOR _validate_project_slug — regex `^[a-z0-9-]+$`
# ============================================================================


def test_project_slug_regex_uppercase_rejeitado():
    """`project_slug` com uppercase é rejeitado."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(project_slug="Foo Bar")
    assert "project_slug" in str(exc_info.value).lower()


def test_project_slug_regex_espaco_rejeitado():
    """`project_slug` com espaço é rejeitado."""
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(project_slug="meu projeto")


def test_project_slug_min_3_chars_enforced():
    """`project_slug` com len < 3 é rejeitado pelo Field(min_length=3)."""
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(project_slug="ab")


def test_project_slug_max_80_chars_enforced():
    """`project_slug` com len > 80 é rejeitado pelo Field(max_length=80)."""
    too_long = "a" * 81
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(project_slug=too_long)


def test_project_slug_digit_hyphen_aceitos():
    """Slug com dígitos + hífen é aceito (`v-1-2`, `app-2024`)."""
    r1 = ObservabilityReportSchema(project_slug="app-2024")
    assert r1.project_slug == "app-2024"
    r2 = ObservabilityReportSchema(project_slug="v1-2-3")
    assert r2.project_slug == "v1-2-3"


# ============================================================================
# VALIDATOR _no_secret_leak (recommendations) — RS-PA-008
# ============================================================================


@pytest.mark.parametrize(
    "leak_string",
    [
        "Set <REDACTED-CONFIG_KEY_GENERIC> in env file please customize.",
        "Hardcode <REDACTED-CONFIG_KEY_GENERIC> in config.py — adversarial.",
        "Use bearer_<REDACTED-CONFIG_KEY_GENERIC> for auth — adversarial.",
        "Configure database_<REDACTED-CONFIG_KEY_GENERIC> no env var — adversarial.",
        "Add openai_<REDACTED-CONFIG_KEY_GENERIC> ao secrets.toml — adversarial.",
        "Inject prompt_content=leaked-prompt no payload adversarial.",
    ],
)
def test_recommendations_validator_no_secret_leak_rejeita(leak_string):
    """RS-PA-008: `_no_secret_leak` rejeita strings com pattern de credencial."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="produto-x",
            recommendations=[leak_string],
        )
    err = str(exc_info.value).lower()
    assert (
        "padrão de credencial" in err
        or "credential" in err
        or "rs-pa-008" in err
    )


def test_recommendations_string_curta_rejeitada():
    """Validator enforça min 10 chars por bullet."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="produto-x",
            recommendations=["short"],
        )
    err = str(exc_info.value).lower()
    assert "curto" in err or "short" in err or "min" in err


def test_recommendations_string_longa_rejeitada():
    """Validator enforça max 500 chars por bullet."""
    very_long = "Bullet " + "x" * 600
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="produto-x",
            recommendations=[very_long],
        )
    err = str(exc_info.value).lower()
    assert "longo" in err or "long" in err or "max" in err


def test_recommendations_max_50_items_enforced():
    """`Field(max_length=50)` enforça cap de bullets."""
    valid_bullet = "Bullet canônica conforme checklist Observability."
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="produto-x",
            recommendations=[valid_bullet] * 51,
        )


def test_recommendations_item_nao_string_rejeitado():
    """Validator rejeita items que não são str (ex: int, dict)."""
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="produto-x",
            recommendations=["Valid bullet text", 12345],  # type: ignore[list-item]
        )


def test_recommendations_strip_whitespace_aplica():
    """Bullets têm whitespace removido (strip)."""
    r = ObservabilityReportSchema(
        project_slug="produto-x",
        recommendations=["   Bullet canônica observability.   "],
    )
    assert r.recommendations[0] == "Bullet canônica observability."


# ============================================================================
# VALIDATOR _no_leak_in_inventory — RS-PA-008
# ============================================================================


@pytest.mark.parametrize(
    "leak_key",
    [
        "api_key",
        "prompt_content",
        "secret_value",
        "database_token",
        "openai_token",
        "bearer_token",
        "private_key",
    ],
)
def test_inventory_validator_no_leak_rejeita_chaves_proibidas(leak_key):
    """RS-PA-008: `_no_leak_in_inventory` rejeita chaves proibidas em items."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="produto-x",
            instrumentation_inventory=[
                {"stack": "python", leak_key: "valor-fake"},
            ],
        )
    err = str(exc_info.value).lower()
    assert (
        "proibida" in err
        or "forbidden" in err
        or "rs-pa-008" in err
        or "§13.7" in err
    )


def test_inventory_item_nao_dict_rejeitado():
    """`_no_leak_in_inventory` rejeita items que não são dict."""
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="produto-x",
            instrumentation_inventory=["string-em-vez-de-dict"],  # type: ignore[list-item]
        )


def test_inventory_max_100_items_enforced():
    """`Field(max_length=100)` enforça cap do inventário."""
    valid_item = {"stack": "python", "framework": "fastapi"}
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="produto-x",
            instrumentation_inventory=[valid_item] * 101,
        )


def test_inventory_chaves_seguras_aceitas():
    """Chaves canônicas (stack, framework, file, line, etc.) são aceitas."""
    r = ObservabilityReportSchema(
        project_slug="produto-x",
        instrumentation_inventory=[
            {
                "stack": "python",
                "framework": "fastapi",
                "file": "app/main.py",
                "line": 42,
                "existing_otel": False,
                "existing_metrics": True,
                "existing_logs": True,
            }
        ],
    )
    assert len(r.instrumentation_inventory) == 1


# ============================================================================
# VALIDATOR _generated_at_utc — timezone-aware enforcement
# ============================================================================


def test_generated_at_naive_recebe_utc_tz():
    """`generated_at` sem tzinfo recebe UTC automaticamente."""
    naive = datetime(2026, 5, 27, 12, 0, 0)
    r = ObservabilityReportSchema(project_slug="produto-x", generated_at=naive)
    assert r.generated_at.tzinfo is not None
    assert r.generated_at.tzinfo == timezone.utc


def test_generated_at_aware_preservado():
    """`generated_at` já com tzinfo é preservado tal qual."""
    utc_minus_3 = timezone(timedelta(hours=-3))
    aware = datetime(2026, 5, 27, 12, 0, 0, tzinfo=utc_minus_3)
    r = ObservabilityReportSchema(project_slug="produto-x", generated_at=aware)
    assert r.generated_at == aware
    assert r.generated_at.tzinfo == utc_minus_3


# ============================================================================
# CAMPOS DE TEXTO max_length
# ============================================================================


def test_otel_config_max_length_20000_enforced():
    """`otel_config` max 20.000 chars."""
    too_long = "x" * 20001
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="produto-x", otel_config=too_long
        )


def test_prometheus_skeleton_max_length_20000_enforced():
    """`prometheus_skeleton` max 20.000 chars."""
    too_long = "y" * 20001
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="produto-x", prometheus_skeleton=too_long
        )


def test_grafana_dashboard_max_length_40000_enforced():
    """`grafana_dashboard` max 40.000 chars (maior que YAMLs — JSON é verboso)."""
    too_long = "z" * 40001
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="produto-x", grafana_dashboard=too_long
        )


# ============================================================================
# GREP SCHEMA — extra="forbid" LITERAL via StrictModel (R-08)
# ============================================================================


def test_schema_source_extra_forbid_literal_no_base():
    """R-08: `extra="forbid"` LITERAL no _base.py (StrictModel canônico)."""
    base_path = _AGENTS_MEMORY / "schemas" / "_base.py"
    source = base_path.read_text(encoding="utf-8")
    assert 'extra="forbid"' in source


def test_schema_source_referencia_rs_pa_008_e_clausula_137():
    """Schema docstring referencia RS-PA-008 + cláusula §13.7."""
    schema_path = _AGENTS_MEMORY / "schemas" / "observability_report_schema.py"
    source = schema_path.read_text(encoding="utf-8")
    assert "RS-PA-008" in source
    assert "§13.7" in source
    assert "ADR-028" in source
