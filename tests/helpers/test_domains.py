"""test_domains.py — testes do módulo _domains (RS-004).

Cobre P0-11: domain_status com exact-host, root-domain match,
URLs malformadas, vazias, etc.
"""
from __future__ import annotations

import pytest

import _domains


class TestDomainStatus:

    @pytest.mark.parametrize("url,expected", [
        ("https://www.anthropic.com/research/x", "verified"),
        ("https://martinfowler.com/articles/x", "verified"),
        ("https://owasp.org/www-project-top-ten/", "verified"),
        ("https://genai.owasp.org/llm-top-10", "verified"),
        ("https://docs.langchain.com/intro", "verified"),  # subdomain → root match
        ("https://blog.openai.com/some", "verified"),       # exact host na allowlist
        ("https://research.google/pubs/x", "verified"),     # exact host
    ])
    def test_dominios_allowlist_retornam_verified(self, url, expected):
        """
        DADO: URL com host na allowlist (direto ou via root domain)
        QUANDO: domain_status é chamado
        ENTÃO: retorna 'verified'
        """
        assert _domains.domain_status(url) == expected

    @pytest.mark.parametrize("url", [
        "https://random.example/x",
        "https://evil.com/x",
        "http://example.org/path",
    ])
    def test_dominios_fora_allowlist_unverified(self, url):
        assert _domains.domain_status(url) == "unverified"

    def test_url_vazia_retorna_unverified(self):
        assert _domains.domain_status("") == "unverified"
        assert _domains.domain_status(None) == "unverified"  # type: ignore[arg-type]

    def test_url_malformada_retorna_unverified(self):
        # urlparse pode tolerar muito, mas sem netloc é unverified
        assert _domains.domain_status("not a url") == "unverified"

    def test_subdominio_aprofundado_resolve_root(self):
        """sub.docs.langchain.com → root langchain.com → verified."""
        assert _domains.domain_status(
            "https://sub.docs.langchain.com/page",
        ) == "verified"


class TestRootDomain:

    @pytest.mark.parametrize("host,expected", [
        ("docs.langchain.com", "langchain.com"),
        ("www.anthropic.com", "anthropic.com"),
        ("example.com", "example.com"),
        ("sub.deep.example.org", "example.org"),
        ("singletoken", "singletoken"),
    ])
    def test_extracao_root_domain(self, host, expected):
        assert _domains._root_domain(host) == expected
