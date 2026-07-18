"""
_observability_skeleton.py — gera 3 templates esqueleto OSS canônicos
para o `#07-Observability-Agent` (ADR-028 / F44-04).

Princípios canônicos:
- **R-02 custo zero:** apenas stdlib (`json`) + `yaml` (PyYAML — dep
  pré-existente da Pipeline A+, usada em `_yaml_codec.py`).
- **F44-04 / R-OBS-03:** NÃO invoca LLM externo. NÃO importa `anthropic`,
  `openai`, `requests`. Helper é prescritivo + template.
- **R-OBS-04 / §5.5 / §14:** apenas OSS skeleton. NÃO integra Honeycomb /
  Datadog / New Relic.
- **Defesa contra path traversal e injection:** `project_slug` validado
  via regex `^[a-z0-9-]+$` (mesmo do ObservabilityReportSchema).

Funções públicas:
- `generate_otel_config(project_slug, service_name="")` → str YAML.
- `generate_prometheus_skeleton(project_slug, scrape_targets=())` → str YAML.
- `generate_grafana_dashboard(project_slug, panels=3)` → str JSON.
- `write_all_skeletons(project_slug, output_dir)` → dict[str, Path].

Pipeline A+ v4.4.0 — Bloco 06 / F44-04.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable

import yaml  # PyYAML — dep pré-existente da Pipeline A+ (R-02 custo zero)

__all__ = (
    "CANONICAL_OTEL_SPANS",
    "CANONICAL_OTEL_METRICS",
    "CANONICAL_PROMETHEUS_JOBS",
    "CANONICAL_GRAFANA_PANELS",
    "generate_otel_config",
    "generate_prometheus_skeleton",
    "generate_grafana_dashboard",
    "write_all_skeletons",
)

CANONICAL_OTEL_SPANS: tuple[str, ...] = (
    "http.server",
    "db.query",
    "external.api",
)

CANONICAL_OTEL_METRICS: tuple[str, ...] = (
    "request_duration_p99",
    "error_count",
    "throughput_rps",
)

CANONICAL_PROMETHEUS_JOBS: tuple[str, ...] = ("app", "db", "web", "queue")

CANONICAL_GRAFANA_PANELS: tuple[str, ...] = (
    "Latency P50/P95/P99",
    "Error Rate",
    "Throughput RPS",
)

_SLUG_REGEX = re.compile(r"^[a-z0-9-]+$")


def _validate_slug(project_slug: str) -> str:
    """Sanitiza project_slug contra path traversal + injection no template."""
    if not isinstance(project_slug, str):
        raise TypeError(
            f"project_slug deve ser str, recebeu {type(project_slug).__name__}"
        )
    s = project_slug.strip()
    if not _SLUG_REGEX.match(s):
        raise ValueError(
            f"project_slug inválido: {project_slug!r}. Esperado regex "
            f"{_SLUG_REGEX.pattern} — bloqueia path traversal (`../etc`) e "
            "caracteres especiais (`/\\`)."
        )
    if len(s) < 3 or len(s) > 80:
        raise ValueError(
            f"project_slug deve ter entre 3 e 80 chars; recebeu len={len(s)}"
        )
    return s


def generate_otel_config(project_slug: str, service_name: str = "") -> str:
    """Gera otel_config.yaml esqueleto OSS (OpenTelemetry Collector).

    Inclui 3 spans canônicos (http.server / db.query / external.api) e
    3 métricas (request_duration_p99 / error_count / throughput_rps).
    Output é YAML sintaticamente válido (parseável por yaml.safe_load).

    Args:
      project_slug: slug canônico (validado regex `^[a-z0-9-]+$`).
      service_name: nome do serviço para `resource.attributes.service.name`.
                    Default: project_slug.

    Returns:
      str YAML serializado (sort_keys=False — preserva ordem semântica).
    """
    slug = _validate_slug(project_slug)
    service = service_name.strip() if isinstance(service_name, str) and service_name.strip() else slug

    config: dict = {
        "receivers": {
            "otlp": {
                "protocols": {
                    "grpc": {"endpoint": "0.0.0.0:4317"},
                    "http": {"endpoint": "0.0.0.0:4318"},
                },
            },
        },
        "processors": {
            "batch": {
                "timeout": "10s",
                "send_batch_size": 1024,
            },
            "resource": {
                "attributes": [
                    {
                        "key": "service.name",
                        "value": service,
                        "action": "insert",
                    },
                ],
            },
        },
        "exporters": {
            "prometheus": {"endpoint": "0.0.0.0:9464"},
            "logging": {"loglevel": "info"},
        },
        "service": {
            "pipelines": {
                "traces": {
                    "receivers": ["otlp"],
                    "processors": ["batch", "resource"],
                    "exporters": ["logging"],
                    # 3 spans canônicos esperados (instrument no app):
                    "_canonical_spans": list(CANONICAL_OTEL_SPANS),
                },
                "metrics": {
                    "receivers": ["otlp"],
                    "processors": ["batch", "resource"],
                    "exporters": ["prometheus", "logging"],
                    # 3 métricas canônicas esperadas:
                    "_canonical_metrics": list(CANONICAL_OTEL_METRICS),
                },
            },
        },
    }
    return yaml.safe_dump(config, sort_keys=False, allow_unicode=True)


def generate_prometheus_skeleton(
    project_slug: str, scrape_targets: Iterable[str] = ()
) -> str:
    """Gera prometheus.yml esqueleto OSS com 4 jobs canônicos.

    Jobs canônicos: app / db / web / queue.
    Output é YAML sintaticamente válido (parseável por yaml.safe_load).

    Args:
      project_slug: slug canônico (validado).
      scrape_targets: iterable de targets adicionais (host:port).

    Returns:
      str YAML serializado.
    """
    slug = _validate_slug(project_slug)
    extra_targets = [t for t in scrape_targets if isinstance(t, str) and t.strip()]

    # 4 jobs canônicos com targets padrão localhost (operador customiza).
    default_ports = {
        "app": "8000",
        "db": "9187",  # postgres_exporter padrão
        "web": "80",
        "queue": "9121",  # redis_exporter padrão
    }
    scrape_configs = []
    for job in CANONICAL_PROMETHEUS_JOBS:
        targets = [f"localhost:{default_ports[job]}"]
        if extra_targets:
            targets.extend(extra_targets)
        scrape_configs.append(
            {
                "job_name": f"{slug}-{job}",
                "scrape_interval": "15s",
                "static_configs": [{"targets": targets}],
            }
        )

    config: dict = {
        "global": {
            "scrape_interval": "15s",
            "evaluation_interval": "15s",
            "external_labels": {"project": slug},
        },
        "scrape_configs": scrape_configs,
    }
    return yaml.safe_dump(config, sort_keys=False, allow_unicode=True)


def generate_grafana_dashboard(project_slug: str, panels: int = 3) -> str:
    """Gera grafana-dashboard.json esqueleto OSS com 3 panels canônicos.

    Panels canônicos: Latency P50/P95/P99 / Error Rate / Throughput RPS.
    Output é JSON sintaticamente válido (parseável por json.loads).

    Args:
      project_slug: slug canônico (validado).
      panels: número de panels (default 3 — sempre os 3 canônicos).

    Returns:
      str JSON serializado (indent=2).
    """
    slug = _validate_slug(project_slug)
    if not isinstance(panels, int) or panels < 1:
        raise ValueError(f"panels deve ser int >= 1, recebeu {panels!r}")

    panel_list = []
    for i, panel_title in enumerate(CANONICAL_GRAFANA_PANELS[:panels]):
        panel_list.append(
            {
                "id": i + 1,
                "title": panel_title,
                "type": "timeseries",
                "datasource": {"type": "prometheus", "uid": "prometheus"},
                "gridPos": {"h": 8, "w": 12, "x": (i % 2) * 12, "y": (i // 2) * 8},
                "targets": [
                    {
                        "expr": f"# TODO: customize PromQL for {panel_title}",
                        "refId": "A",
                    }
                ],
            }
        )

    dashboard: dict = {
        "uid": f"{slug}-observability",
        "title": f"{slug} — Observability",
        "tags": ["observability", "pipeline-a-plus", "skeleton"],
        "schemaVersion": 38,
        "version": 1,
        "panels": panel_list,
        "templating": {"list": []},
        "time": {"from": "now-1h", "to": "now"},
        "refresh": "30s",
    }
    return json.dumps(dashboard, indent=2, sort_keys=False, ensure_ascii=False)


def write_all_skeletons(
    project_slug: str, output_dir: Path
) -> dict[str, Path]:
    """Escreve os 3 templates esqueleto no `output_dir`.

    Args:
      project_slug: slug canônico (validado regex).
      output_dir: diretório de output (criado se não existir; validado
                  via Path.resolve para defesa contra path traversal).

    Returns:
      dict mapeando nome canônico → Path absoluto do artefato escrito:
        {
          "otel_config": Path(.../otel_config.yaml),
          "prometheus": Path(.../prometheus.yml),
          "grafana_dashboard": Path(.../grafana-dashboard.json),
        }

    Raises:
      ValueError: se project_slug inválido OU output_dir não pode ser
                  resolvido para path absoluto.
    """
    slug = _validate_slug(project_slug)

    if not isinstance(output_dir, Path):
        output_dir = Path(output_dir)
    out = output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    otel_path = out / "otel_config.yaml"
    prom_path = out / "prometheus.yml"
    graf_path = out / "grafana-dashboard.json"

    otel_path.write_text(generate_otel_config(slug), encoding="utf-8")
    prom_path.write_text(generate_prometheus_skeleton(slug), encoding="utf-8")
    graf_path.write_text(generate_grafana_dashboard(slug), encoding="utf-8")

    return {
        "otel_config": otel_path,
        "prometheus": prom_path,
        "grafana_dashboard": graf_path,
    }
