#!/usr/bin/env python3
"""_search_engines.py — Engines completas (Tavily + DDG) + infra (subprocess + log).

Extraído de helpers/web_search.py (Sentinel v1.2.0 — ADR-013 inicial; Sentinel
v1.3.0 — ADR-022 cumprimento integral).

Responsabilidades:
- TavilyClientWrapper: wrapper preguiçoso para tavily-python.
- _is_tavily_quota_or_network_error: heurística de fallback.
- _annotate_domain_status: enriquecer resultados com domain_status (RS-004).
- _run_subprocess: wrapper único de subprocess hardening (RS-009).
- SafeLogEntry + ALLOWED_LOG_FIELDS: log estruturado (RS-017).
- _tavily_search / _ddg_search: engines completas (orquestração de chamadas
  a Tavily/DDG, telemetria de quota, fallback automático).
- Constantes: CONTENT_TRUNCATE_BYTES, TAVILY_TIMEOUT_S, TAVILY_BASE_URL.

Não-objetivos:
- NÃO contém sanitização — em _sanitize.py.
- NÃO contém CLI nem load_dotenv nem dispatcher do_search — em web_search.py.
- NÃO contém TAVILY_API_KEY caching — `os.getenv` chamado no momento do uso
  para refletir multi-path .env loading que ocorre em web_search.py.

Versão 1.0.0 (2026-04-27 — Sentinel v1.2.0 ADR-013): infra inicial.
Versão 1.1.0 (2026-04-27 — Sentinel v1.3.0 ADR-022): _tavily_search e
_ddg_search migram para cá; mock pattern atualizado para
`patch.object(_search_engines, "TavilyClientWrapper")` nos 3 testes
afetados em test_web_search.py. web_search.py reduz para ~180 linhas
(orquestrador puro: do_search dispatcher + CLI + sanitize_query_arg +
load_dotenv + re-export).
"""
from __future__ import annotations

__version__ = "1.1.0"

import json
import os
import subprocess
import sys
import time

# ADR-022: imports de sanitização para _tavily_search/_ddg_search migrados.
from _sanitize import _safe_redact_payload, sanitize_for_output

CONTENT_TRUNCATE_BYTES = 8000  # defesa DoS Componente 2 (Threat Model)
TAVILY_TIMEOUT_S = 15
TAVILY_BASE_URL = "https://api.tavily.com"  # RS-020: hardcoded

# RS-017: whitelist de campos permitidos em logs estruturados.
ALLOWED_LOG_FIELDS = {
    "run_id",
    "fase",
    "status",
    "error_code",
    "latency_ms",
    "projeto_slug",
}


class SafeLogEntry:
    """RS-017: log estruturado restrito a campos da whitelist."""

    def __init__(self, **kwargs):
        extras = set(kwargs) - ALLOWED_LOG_FIELDS
        if extras:
            raise ValueError(
                f"SafeLogEntry: campo nao permitido: {sorted(extras)}"
            )
        self._data = kwargs

    def to_json(self) -> str:
        return json.dumps(self._data, ensure_ascii=False)


def _run_subprocess(args: list, timeout: int = 30):
    """RS-009: wrapper único para subprocess.run com lista + shell=False.

    Qualquer chamada interna a processo externo PASSA por aqui — proibido
    construir string com operadores de chaining (e.g. `&&`, `;`, `|`,
    `$()`) ou ligar o flag de shell. A lista é passada literalmente.
    """
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise ValueError("_run_subprocess: args deve ser list[str]")
    return subprocess.run(
        args,
        shell=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _annotate_domain_status(results: list) -> list:
    try:
        from _domains import domain_status
    except Exception:
        return results
    for r in results:
        try:
            r["domain_status"] = domain_status(r.get("url") or "")
        except Exception:
            r["domain_status"] = "unverified"
    return results


# ---- Tavily real ----


class TavilyClientWrapper:
    """Wrapper preguiçoso para tavily-python."""

    def __init__(self):
        <REDACTED-CONFIG_KEY_GENERIC>TAVILY_API_KEY")
        if not api_key:
            raise RuntimeError("TAVILY_API_KEY indisponivel")
        from tavily import TavilyClient as _Cli  # lazy import
        # RS-SEG-015/AT-12 (anti-SSRF): PIN do endpoint ao host fixo (TAVILY_BASE_URL),
        # nunca um host/URL derivado de payload/config — egress só para api.tavily.com.
        self._client = _Cli(<REDACTED-CONFIG_KEY_GENERIC> api_base_url=TAVILY_BASE_URL)

    def search(self, query: str, max_results: int = 5) -> dict:
        # RS-SEG-015/AT-13 (anti-DoS): timeout EXPLÍCITO — requisição pendurada não
        # trava a fase (degradação graciosa via fallback DDG no call-site).
        return self._client.search(
            query=query,
            max_results=max_results,
            include_answer=False,
            include_raw_content=False,
            search_depth="basic",
            timeout=TAVILY_TIMEOUT_S,
        )


def _is_tavily_quota_or_network_error(exc: BaseException) -> bool:
    """Heurística: erros que disparam fallback DDG."""
    try:
        from tavily.errors import (
            UsageLimitExceededError,
            TimeoutError as TavilyTimeoutError,
        )
        if isinstance(exc, UsageLimitExceededError):
            return True
        if isinstance(exc, TavilyTimeoutError):
            return True
    except Exception:
        pass
    name = type(exc).__name__.lower()
    return any(
        k in name for k in ("network", "timeout", "connection", "usage", "quota")
    )


# ---- Tavily real (engine completa — ADR-022 Sentinel v1.3.0) ----


def _tavily_search(query: str, max_results: int, run_id: str) -> dict:
    from _quota import increment_quota, quota_warning_message, _load, DEFAULT_QUOTA_PATH

    start = time.monotonic()
    try:
        increment_quota("tavily")
        client = TavilyClientWrapper()
        raw = client.search(query, max_results=max_results)
    except Exception as exc:
        if _is_tavily_quota_or_network_error(exc):
            return _ddg_search(
                query, max_results, run_id, reason=type(exc).__name__,
            )
        msg, _n = sanitize_for_output(str(exc))
        latency = int((time.monotonic() - start) * 1000)
        print(
            SafeLogEntry(
                run_id=run_id, fase="search", status="fail",
                error_code=type(exc).__name__, latency_ms=latency,
            ).to_json(),
            file=sys.stderr,
        )
        return {"engine": "tavily", "error": "search_failed", "message": msg,
                "run_id": run_id, "latency_ms": latency}
    latency = int((time.monotonic() - start) * 1000)
    print(
        SafeLogEntry(
            run_id=run_id, fase="search", status="ok", latency_ms=latency,
        ).to_json(),
        file=sys.stderr,
    )
    results = []
    for r in raw.get("results", []) or []:
        content = (r.get("content") or "")[:CONTENT_TRUNCATE_BYTES]
        results.append({
            "title": r.get("title"),
            "url": r.get("url"),
            "content": content,
            "published_date": r.get("published_date"),
        })
    results = _annotate_domain_status(results)
    payload = {
        "engine": "tavily",
        "results": results,
        "run_id": run_id,
        "latency_ms": latency,
    }
    try:
        warn = quota_warning_message(_load(DEFAULT_QUOTA_PATH))
        if warn:
            payload["quota_warning"] = warn
    except Exception:
        pass
    return _safe_redact_payload(payload)


# ---- DuckDuckGo fallback (engine completa — ADR-022 Sentinel v1.3.0) ----


def _ddg_search(
    query: str, max_results: int, run_id: str, reason: str | None = None,
) -> dict:
    from _quota import increment_quota, get_quota

    start = time.monotonic()
    if get_quota("duckduckgo", today=True) >= 50:
        return _safe_redact_payload({
            "engine": "ddg",
            "error": "ddg_quota_exhausted",
            "message": "DDG client-side cap atingido",
            "run_id": run_id,
            "fallback_reason": reason,
        })
    try:
        increment_quota("duckduckgo")
        from ddgs import DDGS
        with DDGS() as ddgs:
            raw = list(ddgs.text(query, max_results=max_results))
    except Exception as exc:
        msg, _n = sanitize_for_output(str(exc))
        latency = int((time.monotonic() - start) * 1000)
        print(
            SafeLogEntry(
                run_id=run_id, fase="ddg_fallback", status="fail",
                error_code=type(exc).__name__, latency_ms=latency,
            ).to_json(),
            file=sys.stderr,
        )
        return _safe_redact_payload({
            "engine": "ddg",
            "error": "ddg_failed",
            "message": msg,
            "run_id": run_id,
            "fallback_reason": reason,
            "latency_ms": latency,
        })
    latency = int((time.monotonic() - start) * 1000)
    print(
        SafeLogEntry(
            run_id=run_id, fase="ddg_fallback", status="ok",
            latency_ms=latency,
        ).to_json(),
        file=sys.stderr,
    )
    results = []
    for r in raw:
        content = (r.get("body") or "")[:CONTENT_TRUNCATE_BYTES]
        results.append({
            "title": r.get("title"),
            "url": r.get("href"),
            "content": content,
            "published_date": None,
        })
    results = _annotate_domain_status(results)
    payload = {
        "engine": "ddg",
        "fallback_reason": reason,
        "warning": (
            "[⚠️ DuckDuckGo fallback — resultados menos curados; "
            "data nao disponivel]"
        ),
        "results": results,
        "run_id": run_id,
        "latency_ms": latency,
    }
    return _safe_redact_payload(payload)
