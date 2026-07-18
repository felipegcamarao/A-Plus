#!/usr/bin/env python3
"""web_search.py — Helper de busca web do Sentinel Agent (orquestrador + engines).

Estado: integração real (Bloco 04, Passos 12–15).
- Primária: Tavily Free API (1000 queries/mês).
- Fallback automático: ddgs (cap client-side 50/dia; lib renomeada de duckduckgo_search em 2026-Q1, ADR-010).
- Allowlist de domínios (RS-004), telemetria de quota (RS-021),
  sanitização de output (RS-002), allowlist de chars na query (RS-010),
  subprocess hardening (RS-009), base URL Tavily hardcoded (RS-020).

SECURITY (RS-009): toda invocação subprocess.run usa lista + shell=False
(implementada em _search_engines._run_subprocess; re-exportada aqui para compat).

Versão 1.0.1 (2026-04-26):
- Patch LACUNA-01: regex `\\S+` → `[^\\s"]+` em SECRET_REGEXES[4] para evitar
  greedy capture do quote de fechamento quando credencial está no fim da string JSON.

Versão 1.0.2 (2026-04-27):
- ADR-009: load_dotenv com discovery multi-path (workspace root + Sentinel-local;
  last wins via override=True). Permite chave per-projeto sem mistura de escopos.
- ADR-010: migração `duckduckgo_search` → `ddgs` (lib renomeada upstream).
  API DDGS().text() idêntica; elimina RuntimeWarning persistente.

Versão 1.1.0 (2026-04-27 — Sentinel v1.2.0 ADR-013 + ADR-014):
- Extrai sanitização (SECRET_REGEXES + sanitize_for_output + sanitize_report_output
  + _safe_redact_payload + _redact_in_place — Refactor B recursivo) para
  helpers/_sanitize.py.
- Extrai infra de engines (TavilyClientWrapper + _is_tavily_quota_or_network_error
  + _annotate_domain_status + _run_subprocess + SafeLogEntry + ALLOWED_LOG_FIELDS
  + constantes Tavily) para helpers/_search_engines.py.
- _tavily_search e _ddg_search PERMANECEM aqui (orquestração) — preserva pattern
  de testes que mockam TavilyClientWrapper via patch.object(web_search, ...).
- API pública preservada via re-exports — testes/callers existentes continuam
  importando de `web_search` sem mudança.

Versão 1.2.0 (2026-04-27 — Sentinel v1.3.0 ADR-022):
- Migra _tavily_search e _ddg_search para helpers/_search_engines.py
  (cumpre ADR-013 ideal na íntegra).
- web_search.py reduz para ~180 linhas — orquestrador puro: do_search dispatcher
  + CLI + sanitize_query_arg + load_dotenv multi-path + bloco re-export para compat.
- Pattern de mock atualizado em 3 testes específicos: patch.object(_search_engines,
  "TavilyClientWrapper") em vez de patch.object(web_search, "TavilyClientWrapper").
- API pública preservada: `from helpers.web_search import _tavily_search` continua
  funcionando via re-export.
"""
from __future__ import annotations

__version__ = "1.2.0"

import argparse
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path

# RS-010: allowlist de chars + max length para a query.
QUERY_ALLOWLIST_RE = re.compile(r"^[a-zA-Z0-9 \-\.\,\:\?\/\(\)]+$")
MAX_QUERY_LEN = 512

# Encoding explícito (Windows cp1252 default — antipattern conhecido).
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ADR-022 (Pipeline A+ v4.1.0): resolução .env multi-path workspace-of-agents canônico.
# Ordem: workspace-of-agents → workspace root (legado, fallback transitório) → Sentinel-local.
# Última vence (override=True). Coexiste com ADR-009 (Sentinel v1.1.0).
# Política R-06: nunca lemos o conteúdo dos .env; load_dotenv usa apenas o path
# como argumento e o resultado é exposto exclusivamente via os.getenv().
# R-07 (v5.0.0): paths derivados de find_workspace_root() (SSOT _paths), nunca
# literais absolutos hardcoded — o workspace root é a pasta-âncora do marker.
# Import irmão bare (mesma convenção de _sanitize/_search_engines abaixo): este
# módulo já requer helpers/ em sys.path para seus demais imports.
from _paths import _aplus_root, find_workspace_root
try:
    _WS_ROOT = find_workspace_root()
    _ENV_PATHS_PRIORITY: tuple[Path, ...] = (
        _aplus_root() / ".env",  # ADR-022/faixa-043 workspace-of-agents canônico (raiz self-contained)
        _WS_ROOT / ".env",  # legado — fallback transitório (pasta-pai do workspace)
    )
except Exception:  # pragma: no cover - marker ausente (ambiente quebrado)
    _ENV_PATHS_PRIORITY = ()  # sem candidatos .env → TAVILY_API_KEY vem do ambiente

try:
    from dotenv import load_dotenv

    for _p in _ENV_PATHS_PRIORITY:
        if _p.exists():
            load_dotenv(dotenv_path=_p, override=True)
except Exception:
    pass

TAVILY_<REDACTED-CONFIG_KEY_GENERIC>TAVILY_API_KEY")

# ADR-013 (Sentinel v1.2.0): re-export para compat com callers/tests legados.
from _sanitize import (  # noqa: E402, F401
    SECRET_REGEXES,
    _redact_in_place,
    _safe_redact_payload,
    sanitize_for_output,
    sanitize_report_output,
)
from _search_engines import (  # noqa: E402, F401
    ALLOWED_LOG_FIELDS,
    CONTENT_TRUNCATE_BYTES,
    SafeLogEntry,
    TAVILY_BASE_URL,
    TAVILY_TIMEOUT_S,
    TavilyClientWrapper,
    _annotate_domain_status,
    _ddg_search,  # ADR-022 (Sentinel v1.3.0): re-export para compat
    _is_tavily_quota_or_network_error,
    _run_subprocess,
    _tavily_search,  # ADR-022 (Sentinel v1.3.0): re-export para compat
)


def sanitize_query_arg(raw: str) -> str:
    """RS-010: aceita apenas allowlist de chars; rejeita > 512 chars."""
    if not isinstance(raw, str):
        raise ValueError("query: tipo invalido")
    if len(raw) > MAX_QUERY_LEN:
        raise ValueError(
            f"query: comprimento {len(raw)} excede {MAX_QUERY_LEN}"
        )
    if not QUERY_ALLOWLIST_RE.match(raw):
        raise ValueError("query: contem caracteres nao permitidos")
    return raw


def _max_results_type(value: str) -> int:
    try:
        ivalue = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError(
            "max_results: precisa ser inteiro 1..10"
        )
    if ivalue < 1 or ivalue > 10:
        raise argparse.ArgumentTypeError(
            "max_results: fora do range 1..10"
        )
    return ivalue


# ---- _tavily_search / _ddg_search ----
# ADR-022 (Sentinel v1.3.0): definições MIGRADAS para helpers/_search_engines.py.
# Permanecem disponíveis via re-export no bloco `from _search_engines import (...)` acima
# para compat de callers externos. Testes específicos (3 em test_web_search.py) atualizados
# para usar `patch.object(_search_engines, "TavilyClientWrapper")` em vez de
# `patch.object(web_search, "TavilyClientWrapper")`.


# ---- do_search dispatcher ----


def do_search(query: str, max_results: int, run_id: str, engine: str = "auto") -> dict:
    if engine == "ddg":
        return _ddg_search(query, max_results, run_id, reason="forced")
    if engine == "tavily":
        return _tavily_search(query, max_results, run_id)
    if not TAVILY_API_KEY:
        return _ddg_search(
            query, max_results, run_id, reason="MISSING_TAVILY_KEY",
        )
    return _tavily_search(query, max_results, run_id)


# ---- CLI ----


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="web_search.py",
        description="Helper de busca web do Sentinel Agent.",
    )
    parser.add_argument("--query", required=True, type=str)
    parser.add_argument("--max_results", type=_max_results_type, default=5)
    parser.add_argument("--debug", action="store_true", default=False)
    parser.add_argument("--out", type=str, default=None)
    parser.add_argument(
        "--engine",
        choices=("auto", "tavily", "ddg"),
        default="auto",
        help="auto = tavily com fallback DDG; força um engine específico se necessário.",
    )
    return parser


def _emit(payload: dict, out_path) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        print(text)


def main(argv) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    run_id = uuid.uuid4().hex[:12]

    if args.debug:
        print(
            "⚠️ DEBUG MODE — nao use em analises reais",
            file=sys.stderr,
        )
        if not TAVILY_API_KEY:
            print(
                SafeLogEntry(
                    run_id=run_id, fase="bootstrap", status="fail",
                    error_code="MISSING_TAVILY_KEY",
                ).to_json(),
                file=sys.stderr,
            )

    try:
        query = sanitize_query_arg(args.query)
    except ValueError as e:
        msg, _ = sanitize_for_output(str(e))
        print(
            SafeLogEntry(
                run_id=run_id, fase="sanitize_query",
                status="rejected", error_code="RS-010",
            ).to_json(),
            file=sys.stderr,
        )
        print(msg, file=sys.stderr)
        return 2

    try:
        result = do_search(query, args.max_results, run_id, engine=args.engine)
        _emit(result, args.out)
        return 0
    except Exception as e:
        redacted, n = sanitize_for_output(str(e))
        print(
            SafeLogEntry(
                run_id=run_id, fase="search", status="fail",
                error_code="DISPATCH_FAIL",
            ).to_json(),
            file=sys.stderr,
        )
        print(
            json.dumps(
                {"error": "search_failed", "message": redacted, "redacted": n},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except BaseException as e:
        redacted, _ = sanitize_for_output(str(e))
        print(
            json.dumps(
                {"error": "fatal", "message": redacted}, ensure_ascii=False
            ),
            file=sys.stderr,
        )
        sys.exit(1)
