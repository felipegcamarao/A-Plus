"""
conftest.py — Configuração compartilhada e fixtures do pytest.
Gerado por: 05-Test-Agent | Data: 2026-04-25
Projeto: Sentinel Agent

Adaptação: o Sentinel Agent não invoca LLM diretamente em código Python.
As fronteiras externas mockáveis são `tavily.TavilyClient.search` e
`ddgs.DDGS.text` (lib renomeada de `duckduckgo_search` em 2026-Q1, ADR-010). As factories canônicas
`llm_response_factory` / `async_llm_response_factory` permanecem
disponíveis (contrato do pipeline A+) e factories adicionais
`tavily_response_factory` / `ddg_response_factory` foram adicionadas.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

# Bootstrap (v5.0.0): engine/ em sys.path para `from helpers._paths import ...`;
# os resolvers _paths (SSOT R-07) então inserem engine/ (pacotes schemas/helpers)
# e engine/helpers (imports bare _quota/_audit/_paths). tests/helpers -> tests ->
# A+ AGENTS -> engine.
_ENGINE = Path(__file__).resolve().parents[2] / "engine"
# Anchor de bootstrap relativo a __file__. engine/helpers -> imports bare
# (from _paths/_audit, import _quota); engine/ -> pacotes (from schemas.*/helpers.*).
for _p in (str(_ENGINE), str(_ENGINE / "helpers")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

FIXTURES_DIR = Path(__file__).parent / "fixtures"
FIXTURES_LLM = FIXTURES_DIR / "llm"
FIXTURES_TAVILY = FIXTURES_DIR / "tavily"
FIXTURES_DDG = FIXTURES_DIR / "ddg"


# =============================================================================
# LLM MOCK FACTORY (síncrona) — contrato canônico do pipeline A+
# =============================================================================

@pytest.fixture
def llm_response_factory():
    """Factory de mocks de resposta LLM síncrona. Carrega de fixture JSON ou texto inline."""

    def _make(
        fixture_name: str | None = None,
        text: str | None = None,
        input_tokens: int = 100,
        output_tokens: int = 50,
    ) -> MagicMock:
        if fixture_name is not None:
            fixture_path = FIXTURES_LLM / fixture_name
            if not fixture_path.exists():
                raise FileNotFoundError(
                    f"Fixture LLM não encontrada: {fixture_path}\n"
                    f"Crie o arquivo com uma resposta LLM representativa real.\n"
                    f'Exemplo mínimo: {{"text": "resposta do modelo aqui"}}'
                )
            data = json.loads(fixture_path.read_text(encoding="utf-8"))
            text = data.get("text", "")

        mock = MagicMock()
        mock.content = [MagicMock(text=text or "mock_response_text")]
        mock.usage = MagicMock(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
        return mock

    return _make


# =============================================================================
# ASYNC LLM MOCK FACTORY — contrato canônico do pipeline A+
# =============================================================================

@pytest.fixture
def async_llm_response_factory():
    """Factory de mocks ASYNC de resposta LLM. Mesmo padrão da versão síncrona."""

    def _make(
        fixture_name: str | None = None,
        text: str | None = None,
        input_tokens: int = 100,
        output_tokens: int = 50,
    ) -> AsyncMock:
        if fixture_name is not None:
            fixture_path = FIXTURES_LLM / fixture_name
            if not fixture_path.exists():
                raise FileNotFoundError(
                    f"Fixture LLM não encontrada: {fixture_path}\n"
                    f"Crie o arquivo com uma resposta LLM representativa real."
                )
            data = json.loads(fixture_path.read_text(encoding="utf-8"))
            text = data.get("text", "")

        mock = AsyncMock()
        mock.content = [MagicMock(text=text or "mock_async_response_text")]
        mock.usage = MagicMock(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
        return mock

    return _make


# =============================================================================
# TAVILY RESPONSE FACTORY (específico do projeto)
# =============================================================================
# Centraliza o schema mockado de tavily.TavilyClient.search().
# Se a API mudar o schema, atualiza-se aqui (1 fixture JSON) em vez de N testes.
#
# Uso:
#   def test_x(tavily_response_factory):
#       resp = tavily_response_factory(fixture_name="benign_results.json")
#       with patch("web_search.TavilyClientWrapper.search", return_value=resp):
#           ...
# =============================================================================

@pytest.fixture
def tavily_response_factory():
    def _make(
        fixture_name: str | None = None,
        results: list | None = None,
    ) -> dict:
        if fixture_name is not None:
            fixture_path = FIXTURES_TAVILY / fixture_name
            if not fixture_path.exists():
                raise FileNotFoundError(
                    f"Fixture Tavily não encontrada: {fixture_path}"
                )
            data = json.loads(fixture_path.read_text(encoding="utf-8"))
            return data
        return {"results": list(results or [])}

    return _make


# =============================================================================
# DDG RESPONSE FACTORY (específico do projeto)
# =============================================================================

@pytest.fixture
def ddg_response_factory():
    def _make(
        fixture_name: str | None = None,
        results: list | None = None,
    ) -> list:
        if fixture_name is not None:
            fixture_path = FIXTURES_DDG / fixture_name
            if not fixture_path.exists():
                raise FileNotFoundError(
                    f"Fixture DDG não encontrada: {fixture_path}"
                )
            return json.loads(fixture_path.read_text(encoding="utf-8"))
        return list(results or [])

    return _make


# =============================================================================
# Helper compartilhado: aponta _quota para um quota.json isolado por teste
# =============================================================================

@pytest.fixture
def isolated_quota_path(tmp_path, monkeypatch):
    """Redireciona DEFAULT_QUOTA_PATH e increment_quota/get_quota para tmp."""
    import _quota
    isolated = tmp_path / "quota.json"
    monkeypatch.setattr(_quota, "DEFAULT_QUOTA_PATH", isolated)
    return isolated
