"""MB-J / passo 9.5 — egress HTTP controlado anti-SSRF/DoS (RS-SEG-015 / AT-12/AT-13).

O `web_search` só pode falar com o endpoint Tavily FIXO (`api.tavily.com`, HTTPS),
com timeout explícito e degradação graciosa — nunca um host/URL derivado de payload
(query) ou config. Estes testes provam:
  * o endpoint é uma constante HTTPS fixa em `api.tavily.com` (AT-12);
  * o wrapper PINA `api_base_url=TAVILY_BASE_URL` na construção do client (anti-SSRF);
  * a busca passa `timeout=TAVILY_TIMEOUT_S` explícito (anti-DoS / AT-13);
  * o endpoint NÃO muda em função da query (URL não derivada de payload);
  * erro de rede/timeout do Tavily degrada graciosamente p/ DDG (não trava a fase).
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch
from urllib.parse import urlparse

import _search_engines


def test_web_search_egress_fixed(monkeypatch):
    # (1) endpoint é constante HTTPS fixa em api.tavily.com
    parsed = urlparse(_search_engines.TAVILY_BASE_URL)
    assert parsed.scheme == "https", "egress Tavily deve ser HTTPS"
    assert parsed.netloc == "api.tavily.com", f"host de egress inesperado: {parsed.netloc}"
    assert isinstance(_search_engines.TAVILY_TIMEOUT_S, int) and 0 < _search_engines.TAVILY_TIMEOUT_S <= 30

    monkeypatch.setenv("TAVILY_API_KEY", "fake-key-for-test")

    captured = {}

    def _fake_client(**kwargs):
        captured["init_kwargs"] = kwargs
        inst = MagicMock()
        inst.search.return_value = {"results": []}
        captured["instance"] = inst
        return inst

    fake_tavily = MagicMock()
    fake_tavily.TavilyClient = MagicMock(side_effect=_fake_client)

    with patch.dict("sys.modules", {"tavily": fake_tavily}):
        # (2) o wrapper PINA o endpoint fixo na construção (anti-SSRF)
        wrapper = _search_engines.TavilyClientWrapper()
        assert captured["init_kwargs"].get("api_base_url") == _search_engines.TAVILY_BASE_URL, (
            "TavilyClientWrapper não pina api_base_url ao host fixo (anti-SSRF)"
        )

        # (3) + (4) timeout explícito e endpoint INVARIANTE à query (URL não vem do payload)
        for q in ("relatorio seguranca", "http://evil.example/redirect?x=1", "outra query"):
            wrapper.search(q, max_results=3)
            call = captured["instance"].search.call_args
            assert call.kwargs.get("timeout") == _search_engines.TAVILY_TIMEOUT_S, (
                "search() não passa timeout explícito (anti-DoS/AT-13)"
            )
            # a query vai como termo de busca, NUNCA como host/base-url
            assert captured["init_kwargs"].get("api_base_url") == _search_engines.TAVILY_BASE_URL


def test_web_search_graceful_degradation_on_network_error(monkeypatch):
    """AT-13: erro de rede/timeout do Tavily NÃO trava a fase — cai para o fallback DDG."""
    monkeypatch.setenv("TAVILY_API_KEY", "fake-key")

    class _NetworkTimeout(Exception):
        pass

    boom = MagicMock(side_effect=_NetworkTimeout("connection timeout"))
    ddg_called = {}

    def _fake_ddg(query, max_results, run_id, reason=None):
        ddg_called["reason"] = reason
        return {"engine": "ddg", "results": [], "run_id": run_id, "fallback_reason": reason}

    with patch.object(_search_engines, "TavilyClientWrapper", boom), \
            patch.object(_search_engines, "_ddg_search", side_effect=_fake_ddg):
        out = _search_engines._tavily_search("q", 3, "run123")
    assert out["engine"] == "ddg", "erro de rede deveria degradar para DDG"
    assert ddg_called.get("reason") == "_NetworkTimeout"
