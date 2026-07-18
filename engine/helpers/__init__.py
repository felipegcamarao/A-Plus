"""
Helpers Python canônicos do workspace claude-pipeline-workspace.

Origem: migrados do Sentinel Agent v1.0.0 em 2026-04-26 (Block 1 da evolução
Pipeline A+ v3.0.0 → v4.0.0 — ver ADR-001 e ADR-003).
"""

__version__ = "3.0.0"

from ._paths import (
    PHASE_LABELS,
    WorkspaceMarkerNotFound,
    adrs_dir,
    agents_dir,
    docs_dir,
    engine_dir,
    ensure_project_scaffold,
    find_workspace_root,
    helpers_dir,
    history_dir,
    manual_dir,
    memory_dir,
    memory_dir_or_warn,
    phase_dir,
    pipeline_dir,
    project_dir,
    project_history_dir,
    safelog_dir,
    schemas_dir,
    templates_dir,
    tests_dir,
)

__all__ = [
    "__version__",
    "WorkspaceMarkerNotFound",
    "find_workspace_root",
    # 4 resolvers originais (layout atual — inalterados em MB-02 por PR-03)
    "helpers_dir",
    "memory_dir",
    "pipeline_dir",
    "schemas_dir",
    # 8 resolvers novos da taxonomia top-level (v5.0.0 — ADR-034/ADR-037)
    "adrs_dir",
    "agents_dir",
    "docs_dir",
    "engine_dir",
    "history_dir",
    "manual_dir",
    "templates_dir",
    "tests_dir",
    # warning explícito de memória ausente (ADR-037 — mata fallback silencioso)
    "memory_dir_or_warn",
    # resolvers de roteamento por projeto/fase (v5.2.0 — ADR-040/ADR-041)
    "PHASE_LABELS",
    "project_dir",
    "project_history_dir",
    "phase_dir",
    "safelog_dir",
    "ensure_project_scaffold",
]
