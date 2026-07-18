---
project_slug: projeto-test
instrumentation_inventory:
  - stack: python
    framework: fastapi
    existing_otel: false
  - stack: python
    framework: sqlalchemy
    existing_metrics: false
  - stack: python
    framework: structlog
    existing_logs: true
recommendations:
  - Adicionar OpenTelemetry SDK em projeto-test/app.py (gap item 1 Traces).
  - Configurar Prometheus /metrics endpoint em projeto-test/main.py (gap 2).
  - Customizar grafana-dashboard.json panels para PromQL específico.
generated_at: 2026-05-26T12:00:00Z
---
# Observability Report
Content here.
