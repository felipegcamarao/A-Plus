"""
Testes focados do helper `_observability_skeleton.py` (Bloco 06 — F44-04).

Cobre — DoD-6-D2-02 do sub-plano 06-agente-observability.md:
- 3 generators canônicos (`generate_otel_config`, `generate_prometheus_skeleton`,
  `generate_grafana_dashboard`) — output sintaticamente válido + constantes
  canônicas presentes.
- Função de escrita `write_all_skeletons` — 3 arquivos criados + paths corretos.
- Sanitização de `project_slug` (defesa contra path traversal + injection no
  template).
- Cláusula F44-04 — helper NÃO invoca LLM externo (grep `import anthropic|
  openai|requests.post` → 0 no arquivo fonte).

Suite complementar a `test_observability_agent.py` (integração + adversarial)
e a `test_observability_report_schema.py` (schema-focused). Mínimo ≥5 testes
conforme passo 6.3 do sub-plano canônico.

Pipeline A+ v4.4.0 — Bloco 06 / F44-04.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

_HERE = Path(__file__).resolve().parent
from _paths import engine_dir  # noqa: E402 — engine/helpers em sys.path via tests/conftest raiz
_AGENTS_MEMORY = engine_dir()  # A+ AGENTS/engine (origem de helpers/ e schemas/) — v5.0.0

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
# CONSTANTES CANÔNICAS — sanity
# ============================================================================


def test_constantes_canonicas_spans_metrics_jobs_panels():
    """Constantes canônicas têm formato esperado (Bloco 06 — sub-plano §6.3)."""
    assert CANONICAL_OTEL_SPANS == ("http.server", "db.query", "external.api")
    assert CANONICAL_OTEL_METRICS == (
        "request_duration_p99",
        "error_count",
        "throughput_rps",
    )
    assert CANONICAL_PROMETHEUS_JOBS == ("app", "db", "web", "queue")
    assert CANONICAL_GRAFANA_PANELS == (
        "Latency P50/P95/P99",
        "Error Rate",
        "Throughput RPS",
    )


# ============================================================================
# OTEL CONFIG — generator
# ============================================================================


def test_otel_config_yaml_parseavel_e_estrutura_canonica():
    """`generate_otel_config` retorna YAML parseável com 4 seções canônicas."""
    yaml_text = generate_otel_config("meu-projeto")
    parsed = yaml.safe_load(yaml_text)
    # 4 seções canônicas de OpenTelemetry Collector
    for key in ("receivers", "processors", "exporters", "service"):
        assert key in parsed, f"OTel config sem seção canônica {key!r}"
    # Pipelines traces + metrics presentes
    pipelines = parsed["service"]["pipelines"]
    assert "traces" in pipelines
    assert "metrics" in pipelines


def test_otel_config_inclui_service_name_customizado():
    """`service_name` customizado é aceito e injetado no resource.attributes."""
    yaml_text = generate_otel_config(
        "meu-projeto", service_name="orders-api"
    )
    parsed = yaml.safe_load(yaml_text)
    attrs = parsed["processors"]["resource"]["attributes"]
    service_attr = next(a for a in attrs if a["key"] == "service.name")
    assert service_attr["value"] == "orders-api"


def test_otel_config_service_name_vazio_usa_slug():
    """Quando `service_name` é vazio, usa `project_slug` como fallback."""
    yaml_text = generate_otel_config("meu-slug", service_name="")
    parsed = yaml.safe_load(yaml_text)
    attrs = parsed["processors"]["resource"]["attributes"]
    service_attr = next(a for a in attrs if a["key"] == "service.name")
    assert service_attr["value"] == "meu-slug"


# ============================================================================
# PROMETHEUS — generator
# ============================================================================


def test_prometheus_skeleton_4_jobs_canonicos_prefixados_por_slug():
    """`generate_prometheus_skeleton` cria 4 jobs prefixados com slug."""
    yaml_text = generate_prometheus_skeleton("my-app")
    parsed = yaml.safe_load(yaml_text)
    job_names = [j["job_name"] for j in parsed["scrape_configs"]]
    assert len(job_names) == 4
    assert "my-app-app" in job_names
    assert "my-app-db" in job_names
    assert "my-app-web" in job_names
    assert "my-app-queue" in job_names


def test_prometheus_skeleton_aceita_scrape_targets_extras():
    """`scrape_targets` extras são propagados a TODOS os jobs canônicos."""
    yaml_text = generate_prometheus_skeleton(
        "my-app",
        scrape_targets=["metrics.example.com:9090", "stats.example.com:9091"],
    )
    parsed = yaml.safe_load(yaml_text)
    # Cada job tem targets default + 2 extras = ≥3
    for job in parsed["scrape_configs"]:
        targets = job["static_configs"][0]["targets"]
        assert "metrics.example.com:9090" in targets
        assert "stats.example.com:9091" in targets


def test_prometheus_skeleton_global_external_labels_inclui_project():
    """`external_labels.project` é o slug canônico (rótulo Grafana-friendly)."""
    yaml_text = generate_prometheus_skeleton("produto-x")
    parsed = yaml.safe_load(yaml_text)
    assert parsed["global"]["external_labels"]["project"] == "produto-x"


# ============================================================================
# GRAFANA — generator
# ============================================================================


def test_grafana_dashboard_uid_e_title_referenciam_slug():
    """UID e title do dashboard incluem `project_slug`."""
    json_text = generate_grafana_dashboard("meu-produto")
    parsed = json.loads(json_text)
    assert parsed["uid"] == "meu-produto-observability"
    assert parsed["title"].startswith("meu-produto")


def test_grafana_dashboard_3_panels_com_grid_pos_layout_2x2():
    """3 panels canônicos com gridPos calculado (2 colunas × 2 linhas)."""
    json_text = generate_grafana_dashboard("meu-produto")
    parsed = json.loads(json_text)
    panels = parsed["panels"]
    assert len(panels) == 3
    # gridPos.x alterna entre 0 e 12; gridPos.y é 0 para os 2 primeiros
    assert panels[0]["gridPos"] == {"h": 8, "w": 12, "x": 0, "y": 0}
    assert panels[1]["gridPos"] == {"h": 8, "w": 12, "x": 12, "y": 0}
    assert panels[2]["gridPos"] == {"h": 8, "w": 12, "x": 0, "y": 8}


def test_grafana_dashboard_panels_invalid_rejeitado():
    """`panels=0` ou negativo deve ser rejeitado (defesa-em-profundidade)."""
    with pytest.raises(ValueError):
        generate_grafana_dashboard("meu-projeto", panels=0)
    with pytest.raises(ValueError):
        generate_grafana_dashboard("meu-projeto", panels=-1)


# ============================================================================
# SLUG VALIDATION — path traversal + injection
# ============================================================================


def test_slug_invalid_path_traversal_rejeitado():
    """`project_slug` com path traversal `../etc/passwd` é rejeitado."""
    with pytest.raises(ValueError) as exc_info:
        generate_otel_config("../etc/passwd")
    assert "project_slug" in str(exc_info.value).lower()


def test_slug_invalid_slash_rejeitado():
    """`project_slug` com `/` ou `\\` é rejeitado."""
    with pytest.raises(ValueError):
        generate_prometheus_skeleton("foo/bar")
    with pytest.raises(ValueError):
        generate_grafana_dashboard("foo\\bar")


def test_slug_invalid_uppercase_rejeitado():
    """`project_slug` com uppercase é rejeitado pelo regex `^[a-z0-9-]+$`."""
    with pytest.raises(ValueError):
        generate_otel_config("Foo Bar")
    with pytest.raises(ValueError):
        generate_otel_config("MeuProjeto")


def test_slug_invalid_tipo_nao_string_rejeitado():
    """`project_slug` não-str deve ser rejeitado com TypeError."""
    with pytest.raises(TypeError):
        generate_otel_config(123)  # type: ignore[arg-type]


def test_slug_min_max_len_enforced():
    """`project_slug` len 3-80 enforced."""
    with pytest.raises(ValueError):
        generate_otel_config("ab")  # < 3 chars
    long = "a" * 81
    with pytest.raises(ValueError):
        generate_otel_config(long)


# ============================================================================
# WRITE_ALL_SKELETONS — função de escrita integrada
# ============================================================================


def test_write_all_skeletons_cria_3_arquivos_em_tmp_path(tmp_path):
    """`write_all_skeletons` cria 3 arquivos no output_dir."""
    output_dir = tmp_path / "obs-out"
    paths = write_all_skeletons("meu-projeto", output_dir)
    assert set(paths.keys()) == {"otel_config", "prometheus", "grafana_dashboard"}
    assert paths["otel_config"].name == "otel_config.yaml"
    assert paths["prometheus"].name == "prometheus.yml"
    assert paths["grafana_dashboard"].name == "grafana-dashboard.json"
    for p in paths.values():
        assert p.exists() and p.stat().st_size > 0


def test_write_all_skeletons_overwrite_idempotente(tmp_path):
    """Chamadas idempotentes — segunda chamada sobrescreve sem erro."""
    output_dir = tmp_path / "obs-out"
    paths_1 = write_all_skeletons("meu-projeto", output_dir)
    paths_2 = write_all_skeletons("meu-projeto", output_dir)
    assert paths_1 == paths_2
    # Conteúdo determinístico (mesmo slug → mesmo output)
    assert paths_1["otel_config"].read_text(encoding="utf-8") == paths_2[
        "otel_config"
    ].read_text(encoding="utf-8")


def test_write_all_skeletons_aceita_str_path(tmp_path):
    """`output_dir` aceita str além de Path (auto-conversão para Path)."""
    output_dir_str = str(tmp_path / "obs-out-str")
    paths = write_all_skeletons("meu-projeto", output_dir_str)  # type: ignore[arg-type]
    assert all(p.exists() for p in paths.values())


def test_write_all_skeletons_slug_invalido_rejeitado(tmp_path):
    """`write_all_skeletons` rejeita slug com path traversal antes de mkdir."""
    with pytest.raises(ValueError):
        write_all_skeletons("../malicious", tmp_path)


# ============================================================================
# CLÁUSULA F44-04 — NÃO INVOCA LLM EXTERNO
# ============================================================================


def test_clausula_f44_04_helper_sem_anthropic_openai_requests():
    """F44-04: helper NÃO importa anthropic / openai / requests."""
    helper_path = _AGENTS_MEMORY / "helpers" / "_observability_skeleton.py"
    source = helper_path.read_text(encoding="utf-8")
    assert "import anthropic" not in source
    assert "import openai" not in source
    assert "requests.post" not in source
    # Imports positivos esperados — stdlib + PyYAML
    assert "import json" in source
    assert "import yaml" in source


def test_clausula_f44_04_helper_serializa_via_yaml_safe_dump_e_json_dumps():
    """F44-04: helper usa serializadores canônicos (yaml.safe_dump / json.dumps)."""
    helper_path = _AGENTS_MEMORY / "helpers" / "_observability_skeleton.py"
    source = helper_path.read_text(encoding="utf-8")
    assert source.count("yaml.safe_dump") >= 2  # otel + prometheus
    assert source.count("json.dumps") >= 1  # grafana dashboard
