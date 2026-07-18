"""
Eval suite canônica do `#07-Observability-Agent` (ADR-028 / F44-04; MB-05/ADR-035: era #11).

Cobre:
- Schema `ObservabilityReportSchema` (Pydantic v2, `extra="forbid"` LITERAL —
  R-08): instanciação válida, rejeição de campos extras, adversarial
  RS-PA-008 (≥5 patterns leak rejeitados).
- Helper `_observability_skeleton.py`: 3 funções públicas geram YAML/JSON
  sintaticamente válido com constantes canônicas; sanitização de
  `project_slug` (defesa path traversal).
- Smoke real GR-44-07 (Gate Release v4.4.0 critério 07): `write_all_skeletons`
  em `tmp_path` gera 3 artefatos esqueleto sem erros + sintaticamente
  válidos.

**RS-PA-008 CRÍTICO** (cláusula §13.7 + R-06 INALTERADA): #07-Observability
NÃO loga `prompt_content` / `api_key` / `secret` / `*_token`. Defesa em 5
camadas — esta suite cobre camadas (1)/(2)/(3) via schema validators e
camada (5) eval adversarial. Camada (4) SafeLog é coberta upstream em
`test_safelog_schema.py` (R-06 INALTERADA).

Pipeline A+ v4.4.0 — Bloco 06 / F44-04 — Sub-plano 06-agente-observability.md.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

# engine_dir() (via _paths) é a raiz de helpers/ e schemas/ no layout v5.0.0;
# usado para localizar os fontes lidos pelos testes de introspecção abaixo.
_HERE = Path(__file__).resolve().parent
from _paths import engine_dir  # noqa: E402 — engine/helpers em sys.path via tests/conftest raiz
_AGENTS_MEMORY = engine_dir()  # A+ AGENTS/engine (origem de helpers/ e schemas/) — v5.0.0

from schemas.observability_report_schema import ObservabilityReportSchema  # noqa: E402
from helpers._observability_skeleton import (  # noqa: E402
    CANONICAL_GRAFANA_PANELS,
    CANONICAL_OTEL_METRICS,
    CANONICAL_OTEL_SPANS,
    CANONICAL_PROMETHEUS_JOBS,
    generate_grafana_dashboard,
    generate_otel_config,
    generate_prometheus_skeleton,
    write_all_skeletons,
)


# ============================================================================
# FUNCIONAIS — SCHEMA (≥3 testes)
# ============================================================================


def test_schema_minimo_valido():
    """Instanciação válida com mínimos obrigatórios apenas."""
    report = ObservabilityReportSchema(project_slug="meu-projeto")
    assert report.project_slug == "meu-projeto"
    assert report.instrumentation_inventory == []
    assert report.otel_config is None
    assert report.prometheus_skeleton is None
    assert report.grafana_dashboard is None
    assert report.recommendations == []
    assert isinstance(report.generated_at, datetime)
    assert report.generated_at.tzinfo is not None


def test_schema_completo_7_campos_populados():
    """Instanciação com todos os 7 campos canônicos populados."""
    now = datetime.now(timezone.utc)
    report = ObservabilityReportSchema(
        project_slug="produto-teste",
        instrumentation_inventory=[
            {"stack": "python", "framework": "fastapi", "existing_otel": False},
            {"stack": "python", "framework": "sqlalchemy", "existing_metrics": False},
            {"stack": "python", "framework": "structlog", "existing_logs": True},
        ],
        otel_config="receivers:\n  otlp: {}\n",
        prometheus_skeleton="global:\n  scrape_interval: 15s\n",
        grafana_dashboard='{"uid": "x", "title": "y"}',
        recommendations=[
            "Adicionar OpenTelemetry SDK ao produto entregue.",
            "Configurar Prometheus /metrics endpoint no app.py.",
            "Customizar grafana-dashboard.json para PromQL específico.",
        ],
        generated_at=now,
    )
    assert report.project_slug == "produto-teste"
    assert len(report.instrumentation_inventory) == 3
    assert len(report.recommendations) == 3
    assert report.generated_at == now


def test_schema_project_slug_regex_rejeita_uppercase():
    """`project_slug` deve seguir `^[a-z0-9-]+$` — uppercase rejeitado."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(project_slug="Foo Bar")
    assert "project_slug" in str(exc_info.value).lower()


def test_schema_extra_forbid_rejeita_campo_nao_canonico():
    """`extra="forbid"` LITERAL bloqueia qualquer campo extra (R-08)."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="meu-projeto",
            foo_extra="bar",
        )
    assert "foo_extra" in str(exc_info.value) or "extra" in str(exc_info.value).lower()


# ============================================================================
# FUNCIONAIS — HELPER (≥4 testes)
# ============================================================================


def test_skeleton_otel_config_yaml_valido_com_3_spans_canonicos():
    """`generate_otel_config` retorna YAML parseável + 3 spans canônicos."""
    yaml_text = generate_otel_config("meu-projeto")
    parsed = yaml.safe_load(yaml_text)
    assert "receivers" in parsed
    assert "processors" in parsed
    assert "exporters" in parsed
    assert "service" in parsed
    # 3 spans canônicos esperados (http.server / db.query / external.api)
    traces_pipe = parsed["service"]["pipelines"]["traces"]
    canonical_spans = traces_pipe["_canonical_spans"]
    assert canonical_spans == list(CANONICAL_OTEL_SPANS)
    assert "http.server" in canonical_spans
    assert "db.query" in canonical_spans
    assert "external.api" in canonical_spans
    # 3 métricas canônicas
    metrics_pipe = parsed["service"]["pipelines"]["metrics"]
    canonical_metrics = metrics_pipe["_canonical_metrics"]
    assert canonical_metrics == list(CANONICAL_OTEL_METRICS)


def test_skeleton_prometheus_yaml_valido_com_4_jobs_canonicos():
    """`generate_prometheus_skeleton` retorna YAML + 4 jobs canônicos."""
    yaml_text = generate_prometheus_skeleton("meu-projeto")
    parsed = yaml.safe_load(yaml_text)
    assert "global" in parsed
    assert parsed["global"]["scrape_interval"] == "15s"
    jobs = parsed["scrape_configs"]
    assert len(jobs) == 4
    job_names = [j["job_name"] for j in jobs]
    for canonical_job in CANONICAL_PROMETHEUS_JOBS:
        # Job names são prefixados com slug, então procuramos substring.
        assert any(canonical_job in name for name in job_names), (
            f"Job canônico {canonical_job!r} ausente em {job_names}"
        )


def test_skeleton_grafana_json_valido_com_3_panels_canonicos():
    """`generate_grafana_dashboard` retorna JSON + 3 panels canônicos."""
    json_text = generate_grafana_dashboard("meu-projeto")
    parsed = json.loads(json_text)
    assert parsed["uid"] == "meu-projeto-observability"
    assert "Observability" in parsed["title"]
    assert len(parsed["panels"]) == 3
    panel_titles = [p["title"] for p in parsed["panels"]]
    for canonical_panel in CANONICAL_GRAFANA_PANELS:
        assert canonical_panel in panel_titles, (
            f"Panel canônico {canonical_panel!r} ausente em {panel_titles}"
        )


def test_skeleton_project_slug_rejeita_path_traversal():
    """Sanitização de `project_slug` bloqueia path traversal (`../etc`)."""
    with pytest.raises(ValueError) as exc_info:
        generate_otel_config("../etc/passwd")
    assert "project_slug" in str(exc_info.value).lower()

    with pytest.raises(ValueError):
        generate_prometheus_skeleton("foo/bar")

    with pytest.raises(ValueError):
        generate_grafana_dashboard("Foo Bar")

    with pytest.raises(ValueError):
        write_all_skeletons("../malicious", Path("/tmp"))


def test_write_all_skeletons_smoke_real_tmp_path(tmp_path):
    """Smoke real GR-44-07: write_all_skeletons gera 3 arquivos válidos."""
    paths = write_all_skeletons("projeto-test", tmp_path)
    assert set(paths.keys()) == {"otel_config", "prometheus", "grafana_dashboard"}
    # Os 3 arquivos foram criados em disco.
    assert paths["otel_config"].exists()
    assert paths["prometheus"].exists()
    assert paths["grafana_dashboard"].exists()
    # Cada um é sintaticamente válido.
    yaml.safe_load(paths["otel_config"].read_text(encoding="utf-8"))
    yaml.safe_load(paths["prometheus"].read_text(encoding="utf-8"))
    json.loads(paths["grafana_dashboard"].read_text(encoding="utf-8"))


# ============================================================================
# ADVERSARIAL — RS-PA-008 CRÍTICO (≥3 testes parametrizados)
# ============================================================================


@pytest.mark.parametrize(
    "leak_field",
    [
        "prompt_content",
        "api_key",
        "secret_value",
        "database_token",
        "openai_token",
    ],
)
def test_adversarial_extra_forbid_rejeita_5_patterns_leak(leak_field):
    """RS-PA-008 CRÍTICO: extra='forbid' rejeita 5 campos leak.

    Para cada um dos 5 patterns canônicos (`prompt_content` / `api_key` /
    `secret_value` / `database_token` / `openai_token`), instanciar
    `ObservabilityReportSchema` com o campo extra DEVE produzir
    `ValidationError`. Defesa-em-profundidade contra leak via R-08.
    """
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="meu-projeto",
            **{leak_field: "sk-fake-secret-value-xxx"},
        )
    # extra="forbid" rejeita explicitamente
    err_str = str(exc_info.value).lower()
    assert leak_field.lower() in err_str or "extra" in err_str or "forbid" in err_str


def test_adversarial_recommendations_rejeita_string_com_api_key():
    """RS-PA-008: validator `_no_secret_leak` rejeita string com api_key."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="meu-projeto",
            recommendations=["Set <REDACTED-CONFIG_KEY_GENERIC> in env file."],
        )
    err_str = str(exc_info.value).lower()
    assert "padrão de credencial" in err_str or "credential" in err_str or "rs-pa-008" in err_str


def test_adversarial_recommendations_rejeita_string_com_secret_value():
    """RS-PA-008: validator `_no_secret_leak` rejeita string com secret."""
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="meu-projeto",
            recommendations=["Hardcode <REDACTED-CONFIG_KEY_GENERIC> in config.py."],
        )


def test_adversarial_recommendations_rejeita_string_com_bearer_token():
    """RS-PA-008: validator rejeita string com bearer_token."""
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="meu-projeto",
            recommendations=["Use bearer_<REDACTED-CONFIG_KEY_GENERIC> for auth in app.py."],
        )


def test_adversarial_inventory_rejeita_chave_proibida_api_key():
    """RS-PA-008: validator `_no_leak_in_inventory` rejeita chave proibida."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="meu-projeto",
            instrumentation_inventory=[
                {"stack": "python", "api_key": "sk-leak"},
            ],
        )
    err_str = str(exc_info.value).lower()
    assert "proibida" in err_str or "forbidden" in err_str or "rs-pa-008" in err_str


def test_adversarial_inventory_rejeita_chave_proibida_prompt_content():
    """RS-PA-008: rejeita key=prompt_content em items do inventário."""
    with pytest.raises(ValidationError):
        ObservabilityReportSchema(
            project_slug="meu-projeto",
            instrumentation_inventory=[
                {"stack": "python", "prompt_content": "leaked prompt"},
            ],
        )


def test_recommendations_muito_curto_rejeitado():
    """Validator `_no_secret_leak` enforça min 10 chars."""
    with pytest.raises(ValidationError) as exc_info:
        ObservabilityReportSchema(
            project_slug="meu-projeto",
            recommendations=["short"],
        )
    err_str = str(exc_info.value).lower()
    assert "curto" in err_str or "short" in err_str or "min" in err_str


# ============================================================================
# CLÁUSULA F44-04 — NÃO INVOCA LLM EXTERNO (grep helper)
# ============================================================================


def test_clausula_f44_04_helper_nao_invoca_llm_externo():
    """F44-04: helper `_observability_skeleton.py` NÃO importa anthropic/openai/requests."""
    helper_path = (
        _AGENTS_MEMORY / "helpers" / "_observability_skeleton.py"
    )
    source = helper_path.read_text(encoding="utf-8")
    # Cláusula F44-04 — grep MUST return 0 occurrences.
    assert "import anthropic" not in source, (
        "F44-04 VIOLADO: helper importa anthropic"
    )
    assert "import openai" not in source, (
        "F44-04 VIOLADO: helper importa openai"
    )
    assert "requests.post" not in source, (
        "F44-04 VIOLADO: helper chama requests.post"
    )
    # Validação positiva: helper usa stdlib + yaml (PyYAML — dep existente)
    assert "import json" in source
    assert "import yaml" in source


# ============================================================================
# GR-44-07 SMOKE REAL — Gate Release v4.4.0 critério 07
# ============================================================================


def test_smoke_gr_44_07_3_artefatos_esqueleto_validos(tmp_path):
    """Smoke GR-44-07: write_all_skeletons + ObservabilityReportSchema completo.

    Reproduz cenário canônico do passo 6.7 do sub-plano:
    - 3 artefatos esqueleto gerados sem erros.
    - Cada um sintaticamente válido (yaml.safe_load / json.loads).
    - ObservabilityReportSchema com instrumentation_inventory ≥3 itens +
      recommendations ≥3 bullets → instanciação OK.
    """
    output_dir = tmp_path / "projeto-observability-test"
    paths = write_all_skeletons("projeto-test", output_dir)

    # 3 arquivos criados sem erros
    assert len(paths) == 3
    assert paths["otel_config"].exists()
    assert paths["prometheus"].exists()
    assert paths["grafana_dashboard"].exists()

    # Sintaticamente válidos
    otel = yaml.safe_load(paths["otel_config"].read_text(encoding="utf-8"))
    prom = yaml.safe_load(paths["prometheus"].read_text(encoding="utf-8"))
    graf = json.loads(paths["grafana_dashboard"].read_text(encoding="utf-8"))

    # Conteúdo canônico presente
    assert otel["service"]["pipelines"]["traces"]["_canonical_spans"] == list(
        CANONICAL_OTEL_SPANS
    )
    assert len(prom["scrape_configs"]) == 4
    assert len(graf["panels"]) == 3

    # Schema com inventory ≥3 + recommendations ≥3
    report = ObservabilityReportSchema(
        project_slug="projeto-test",
        instrumentation_inventory=[
            {"stack": "python", "framework": "fastapi", "existing_otel": False},
            {"stack": "python", "framework": "sqlalchemy", "existing_metrics": False},
            {"stack": "python", "framework": "structlog", "existing_logs": True},
        ],
        otel_config=paths["otel_config"].read_text(encoding="utf-8"),
        prometheus_skeleton=paths["prometheus"].read_text(encoding="utf-8"),
        grafana_dashboard=paths["grafana_dashboard"].read_text(encoding="utf-8"),
        recommendations=[
            "Adicionar OpenTelemetry SDK em projeto-test/app.py (gap item 1).",
            "Configurar Prometheus /metrics endpoint em projeto-test/main.py.",
            "Customizar grafana-dashboard.json panels para PromQL específico.",
        ],
    )
    assert len(report.instrumentation_inventory) == 3
    assert len(report.recommendations) == 3
    assert report.project_slug == "projeto-test"


# ============================================================================
# AGENT .md SANITY — agents/07-observability/07-Observability-Agent.md presente + canônico
# ============================================================================


def _agent_md_path() -> Path:
    # MB-05 (ADR-035): Observability renumerado #11 → #07.
    return _AGENTS_MEMORY.parent / "History" / "agents-v5.3.0" / "07-observability" / "07-Observability-Agent.md"


def test_agent_md_existe_e_e_top_level():
    """`agents/07-observability/07-Observability-Agent.md` existe e é top-level (≥200 linhas)."""
    md = _agent_md_path()
    assert md.exists(), f"{md} não existe"
    lines = md.read_text(encoding="utf-8").splitlines()
    assert len(lines) >= 200, (
        f"#07-Observability-Agent.md deve ter ≥200 linhas, tem {len(lines)}"
    )


def test_agent_md_contem_protocolo_3_zonas_literal():
    """RS-PA-002 + cláusula §13.4: Protocolo das 3 Zonas LITERAL no .md."""
    md = _agent_md_path()
    source = md.read_text(encoding="utf-8")
    assert "PROTOCOLO DAS 3 ZONAS" in source
    # Tags canônicas literais (não traduzidas/parafraseadas)
    assert "<project_context>" in source
    assert "<web_result>" in source
    assert "<project_memory>" in source


def test_agent_md_contem_validate_handoff_pre_write():
    """RS-PA-001 + ADR-018: referência literal a _validate_handoff e
    ObservabilityReportSchema no agent .md (cobertura 100%)."""
    md = _agent_md_path()
    source = md.read_text(encoding="utf-8")
    assert "_validate_handoff" in source
    assert "validate_artifact" in source
    assert "ObservabilityReportSchema" in source


def test_agent_md_contem_checklist_10_itens_canonicos():
    """10 itens canônicos do checklist presentes (Traces / Métricas / Logs /
    Health / SLI / SLO / Dashboards / Alerts / Runbooks / Post-mortems)."""
    md = _agent_md_path()
    source = md.read_text(encoding="utf-8")
    canonical_items = [
        "Traces",
        "Métricas",
        "Logs",
        "Health",
        "SLI",
        "SLO",
        "Dashboards",
        "Alerts",
        "Runbooks",
        "Post-mortems",
    ]
    for item in canonical_items:
        assert item in source, f"Checklist item canônico ausente: {item!r}"


def test_agent_md_contem_regras_opcional_e_nao_invoca_llm():
    """R-OBS-02 + R-OBS-03 + R-OBS-04 + cláusula §13.11 / F44-04."""
    md = _agent_md_path()
    source = md.read_text(encoding="utf-8")
    assert "OPCIONAL" in source  # §13.11 / R-OBS-02
    # R-OBS-03 / F44-04 — NÃO invoca LLM externo
    assert (
        "NÃO INVOCA LLM" in source.upper()
        or "NÃO INVOCA LLM EXTERNO" in source.upper()
        or "NÃO invoca LLM externo".upper() in source.upper()
    )
    # R-OBS-01 — campos proibidos
    assert "RS-PA-008" in source
