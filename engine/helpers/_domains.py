#!/usr/bin/env python3
"""_domains.py — allowlist de domínios confiáveis (RS-004).

URLs cujo domínio (com ou sem subdomínio) está na allowlist recebem
`domain_status: verified`. Demais → `domain_status: unverified`, e o
agente, ao citar, prefixa `[domínio não verificado]` no relatório.
"""
from __future__ import annotations

from urllib.parse import urlparse

ALLOWLIST = {
    "anthropic.com",
    "martinfowler.com",
    "owasp.org",
    "langchain.com",
    "arxiv.org",
    "thoughtworks.com",
    "google.com",
    "deepmind.com",
    "genai.owasp.org",
    "nvidia.com",
    "microsoft.com",
    "blog.openai.com",
    "ai.googleblog.com",
    "simonwillison.net",
    "research.google",
    "openai.com",
}


def _root_domain(host: str) -> str:
    """Reduz subdomínios: 'docs.langchain.com' → 'langchain.com'."""
    parts = host.lower().split(".")
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return host.lower()


def domain_status(url: str) -> str:
    """Retorna 'verified' ou 'unverified'."""
    if not url:
        return "unverified"
    try:
        host = urlparse(url).netloc
    except Exception:
        return "unverified"
    if not host:
        return "unverified"
    host = host.lower()
    if host in ALLOWLIST:
        return "verified"
    root = _root_domain(host)
    if root in ALLOWLIST:
        return "verified"
    return "unverified"
