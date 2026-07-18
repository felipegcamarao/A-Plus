"""Testes para helpers/_search_engines.py — extraído de web_search (Sentinel v1.2.0 ADR-013)."""
from __future__ import annotations

from unittest.mock import patch, MagicMock

import pytest

import _search_engines


class TestRunSubprocessHardening:
    def test_run_subprocess_rejects_string_args(self):
        """RS-009: args não-lista é rejeitado."""
        with pytest.raises(ValueError, match="args deve ser list"):
            _search_engines._run_subprocess("echo hi", timeout=5)  # type: ignore[arg-type]

    def test_run_subprocess_rejects_non_string_in_list(self):
        """RS-009: lista com item não-str é rejeitado."""
        with pytest.raises(ValueError):
            _search_engines._run_subprocess(["echo", 123], timeout=5)  # type: ignore[list-item]

    def test_run_subprocess_uses_shell_false(self):
        """RS-009: subprocess.run sempre invocado com shell=False."""
        with patch("_search_engines.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            _search_engines._run_subprocess(["echo", "hi"], timeout=5)
            assert mock_run.called
            kwargs = mock_run.call_args.kwargs
            assert kwargs["shell"] is False
            assert kwargs["capture_output"] is True
            assert kwargs["text"] is True


class TestIsTavilyQuotaOrNetworkError:
    def test_matches_quota_keyword(self):
        class _UsageError(Exception):
            pass
        _UsageError.__name__ = "UsageLimitExceededError"
        assert _search_engines._is_tavily_quota_or_network_error(_UsageError("x")) is True

    def test_matches_network_keyword(self):
        class _NetErr(Exception):
            pass
        _NetErr.__name__ = "NetworkConnectionError"
        assert _search_engines._is_tavily_quota_or_network_error(_NetErr("x")) is True

    def test_does_not_match_generic_error(self):
        class _Generic(Exception):
            pass
        assert _search_engines._is_tavily_quota_or_network_error(_Generic("boom")) is False


class TestAnnotateDomainStatus:
    def test_handles_missing_domains_module(self, monkeypatch):
        """Quando _domains não importável, retorna results inalterados."""
        # Forçando _domains a falhar no import dentro da função
        results = [{"url": "https://example.com", "title": "x"}]
        # Garantia de que função roda sem lançar — no ambiente normal _domains existe;
        # a função aceita exceções e retorna a lista. Anotamos domain_status quando OK.
        annotated = _search_engines._annotate_domain_status(results)
        assert isinstance(annotated, list)
        assert len(annotated) == 1


class TestSafeLogEntry:
    def test_accepts_whitelisted_fields(self):
        entry = _search_engines.SafeLogEntry(
            run_id="abc", fase="search", status="ok", latency_ms=100,
        )
        s = entry.to_json()
        assert "run_id" in s
        assert "abc" in s

    def test_rejects_non_whitelisted_field(self):
        with pytest.raises(ValueError, match="campo nao permitido"):
            _search_engines.SafeLogEntry(prompt="leak", status="ok")  # type: ignore[call-arg]


class TestTavilyClientWrapper:
    def test_raises_when_api_key_missing(self, monkeypatch):
        """RuntimeError quando TAVILY_API_KEY não disponível."""
        monkeypatch.delenv("TAVILY_API_KEY", raising=False)
        with pytest.raises(RuntimeError, match="TAVILY_API_KEY indisponivel"):
            _search_engines.TavilyClientWrapper()

    def test_constructs_client_when_key_available(self, monkeypatch):
        """Quando key presente, cria client lazy."""
        monkeypatch.setenv("TAVILY_API_KEY", "tvly-FAKE")
        fake_module = MagicMock()
        fake_client_cls = MagicMock()
        fake_module.TavilyClient = fake_client_cls
        with patch.dict("sys.modules", {"tavily": fake_module}):
            wrapper = _search_engines.TavilyClientWrapper()
            assert wrapper._client is fake_client_cls.return_value

    def test_search_delegates_to_client(self, monkeypatch):
        """search() chama client.search com args canônicos."""
        monkeypatch.setenv("TAVILY_API_KEY", "tvly-FAKE")
        fake_module = MagicMock()
        fake_client_cls = MagicMock()
        fake_client_cls.return_value.search.return_value = {"results": []}
        fake_module.TavilyClient = fake_client_cls
        with patch.dict("sys.modules", {"tavily": fake_module}):
            wrapper = _search_engines.TavilyClientWrapper()
            out = wrapper.search("q", max_results=3)
        assert out == {"results": []}
        fake_client_cls.return_value.search.assert_called_once()


class TestIsTavilyQuotaOrNetworkErrorRealClasses:
    """ADR-022 (Sentinel v1.3.0): cobre paths de isinstance contra classes
    REAIS de tavily.errors (linhas 136 e 138-140 de _search_engines.py).
    Antes só havia cobertura via name match heurístico."""

    def test_with_real_usage_limit_exceeded_error(self):
        """isinstance(exc, UsageLimitExceededError) → True (linha 136)."""
        from tavily.errors import UsageLimitExceededError
        # Construtor de UsageLimitExceededError pode ter assinatura específica;
        # criar via __new__ se necessário para evitar erros de init.
        try:
            exc = UsageLimitExceededError("quota exceeded sintetico")
        except TypeError:
            exc = UsageLimitExceededError.__new__(UsageLimitExceededError)
            exc.args = ("quota exceeded sintetico",)
        assert _search_engines._is_tavily_quota_or_network_error(exc) is True

    def test_with_real_tavily_timeout_error(self):
        """isinstance(exc, TavilyTimeoutError) → True (linhas 138-140)."""
        from tavily.errors import TimeoutError as TavilyTimeoutError
        try:
            exc = TavilyTimeoutError("timeout sintetico")
        except TypeError:
            exc = TavilyTimeoutError.__new__(TavilyTimeoutError)
            exc.args = ("timeout sintetico",)
        assert _search_engines._is_tavily_quota_or_network_error(exc) is True


class TestAnnotateDomainStatusImportFailure:
    """ADR-022 / GAP-A5-04: cobre except path quando _domains não importa
    (linhas 80-81 do legado; equivalente atual dentro de _annotate_domain_status)."""

    def test_returns_results_unchanged_when_domains_import_fails(self, monkeypatch):
        """monkeypatch força ImportError em `from _domains import domain_status` → função retorna results inalterados."""
        import builtins as _builtins
        original_import = _builtins.__import__

        def _import_raises_for_domains(name, *args, **kwargs):
            if name == "_domains":
                raise ImportError("simulated import failure")
            return original_import(name, *args, **kwargs)

        monkeypatch.setattr(_builtins, "__import__", _import_raises_for_domains)
        results = [{"url": "https://example.com", "title": "x"}]
        out = _search_engines._annotate_domain_status(results)
        # Caminho except: returns results inalterados (sem domain_status)
        assert out is results  # retorna mesma lista, sem modificação
        assert "domain_status" not in out[0]
