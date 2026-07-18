"""conftest.py — Fixtures globais da eval suite (ADR-010).

- `pipeline_dir`: path da Pipeline (resolved via _paths quando possível,
  senão fallback relativo ao próprio arquivo).
- `requires_api`: skip automático quando ANTHROPIC_API_KEY ausente.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Bootstrap (v5.0.0): engine/ em sys.path para `from helpers._paths import ...`;
# os resolvers _paths (SSOT R-07) então inserem engine/ (pacotes schemas/helpers)
# e engine/helpers (imports bare _quota/_audit/_paths). Layout: tests/agents ->
# tests -> A+ AGENTS -> engine.
_ENGINE = Path(__file__).resolve().parents[2] / "engine"
# Anchor de bootstrap relativo a __file__ (não há _paths antes de _paths estar
# importável). engine/helpers -> imports bare (from _paths/_audit, import _quota);
# engine/ -> pacotes (from schemas.* / from helpers.*). NB: import bare de _paths
# (não `helpers._paths`) p/ evitar colisão com o pacote de testes `tests.helpers`.
for _p in (str(_ENGINE), str(_ENGINE / "helpers")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from _paths import pipeline_dir as _pipeline_dir, schemas_dir as _schemas_dir  # noqa: E402


@pytest.fixture(scope="session")
def pipeline_dir() -> Path:
    """Path dos agentes (`A+ AGENTS/agents/`) via _paths (SSOT R-07; MB-04: pipeline_dir delega a agents_dir)."""
    return _pipeline_dir()


@pytest.fixture(scope="session")
def schemas_dir() -> Path:
    """Path canônico dos schemas (`engine/schemas`) via _paths (SSOT R-07)."""
    return _schemas_dir()


def _eval_real_enabled() -> bool:
    """True se algum modo de eval real está disponível (Claude Code local OU SDK)."""
    if os.environ.get("PIPELINE_EVAL_MODE", "").strip().lower() == "claude-code":
        return True
    if os.environ.get("ANTHROPIC_API_KEY"):
        return True
    return False


@pytest.fixture
def requires_api():
    """Skip explícito quando nenhum modo de eval real está disponível.

    Modos válidos:
    - PIPELINE_EVAL_MODE=claude-code → quota da sessão Claude Code local
    - ANTHROPIC_<REDACTED-CONFIG_KEY_GENERIC>   → Anthropic SDK direto

    Use como dependency no parâmetro de teste:
        def test_x(requires_api): ...
    """
    if not _eval_real_enabled():
        pytest.skip(
            "Nenhum modo de eval real disponível. Defina "
            "PIPELINE_EVAL_MODE=claude-code (quota local — sem custo) "
            "ou ANTHROPIC_API_KEY (Anthropic SDK)."
        )
