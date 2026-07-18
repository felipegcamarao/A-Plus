#!/usr/bin/env python3
"""_runtime_telemetry_hook.py — script CLI canônico do hook PostToolUse
(F43-02, Pipeline A+ v4.3.0 — Bloco 02 sub-plano 02-runtime-telemetry.md).

Função pública canônica:
  summarize_recent_run(safelog_path: Path, max_chars: int = 200,
                       n_recent: int = 10) -> str

Invariantes (RS-PA-009 CRÍTICO + cláusula §13.7 do escopo):
  - max_chars é hard-cap defensivo aplicado APÓS sanitize_for_output().
  - sanitize_for_output() roda ANTES do truncate (dupla camada defensiva).
  - Saída literalmente bounded pela whitelist de campos SafeLogEntry
    (`extra=forbid` por construção — nenhum campo PROIBIDO aparece).
  - Opt-in via PIPELINE_RUNTIME_TELEMETRY=1; ausência OU "0" = no-op
    silencioso (R-01 / RS-PA-004 — paridade bit-a-bit v4.2.0).
  - Degradação graciosa: qualquer exceção interna → warnings.warn +
    retorno fallback / exit 0 (hook NUNCA bloqueia tool call Claude Code).

Sumário canônico (cap ≤200c):
  "agent=<n> | tok_in=<x> tok_out=<y> | lat_avg=<z>ms | last_err=<code>"

Stdlib-only (sem deps externas — pip-audit zero linha nova). R-07 PT-BR
nas docstrings e mensagens.
"""
from __future__ import annotations

import argparse
import os
import statistics
import sys
import warnings
from pathlib import Path
from typing import Iterable, Optional

# Adicionar engine/ ao sys.path se ausente — raiz resolvida via _paths
# (R-07: SSOT de caminhos; nunca derivação manual de __file__).
try:
    from _paths import engine_dir  # modo script: helpers/ em sys.path[0]
except ImportError:
    from helpers._paths import engine_dir  # modo pacote
_AGENTS_MEMORY = engine_dir()
if str(_AGENTS_MEMORY) not in sys.path:
    sys.path.insert(0, str(_AGENTS_MEMORY))

from helpers.safelog import aggregate_run, read_safelog  # noqa: E402
from helpers._sanitize import sanitize_for_output  # noqa: E402

_ENV_FLAG = "PIPELINE_RUNTIME_TELEMETRY"
_DEFAULT_MAX_CHARS = 200
_DEFAULT_N_RECENT = 10
_NO_ENTRIES_FALLBACK = "telemetry: no entries yet"


def _resolve_last_error(entries: Iterable) -> Optional[str]:
    """Itera reverso, retorna primeiro error_code != None.

    Invariante: aceita Iterable mas materializa para reversed-iteration.
    """
    materialized = list(entries)
    for entry in reversed(materialized):
        code = getattr(entry, "error_code", None)
        if code is not None:
            return str(code)
    return None


def _format_summary(
    agg: dict, last_error: Optional[str], n_unique_agents: int, lat_avg_ms: int
) -> str:
    """Monta string canônica do sumário (ANTES de sanitize/truncate)."""
    tok_in = int(agg.get("tokens_in_total", 0))
    tok_out = int(agg.get("tokens_out_total", 0))
    err = last_error if last_error else "none"
    return (
        f"agent={n_unique_agents} | tok_in={tok_in} tok_out={tok_out} "
        f"| lat_avg={lat_avg_ms}ms | last_err={err}"
    )


def summarize_recent_run(
    safelog_path: Path,
    max_chars: int = _DEFAULT_MAX_CHARS,
    n_recent: int = _DEFAULT_N_RECENT,
) -> str:
    """Lê SafeLog, agrega últimas N entries, retorna sumário ≤max_chars.

    Args:
        safelog_path: Path do diretório que contém safelog.jsonl.
        max_chars: hard-cap defensivo aplicado APÓS sanitize_for_output.
        n_recent: quantas entries finais agregar (tail).

    Returns:
        String sanitizada e truncada (≤ max_chars), pronta para print
        terminal. Fallback ``"telemetry: no entries yet"`` quando
        SafeLog ausente, vazio ou todas as linhas inválidas.

    Defesa em profundidade contra leak (RS-PA-009):
        1. SafeLogEntry.extra=forbid bloqueia campos PROIBIDOS por construção.
        2. sanitize_for_output() redacta TODOS os padrões da SSOT
           ``helpers._sanitize.SECRET_REGEXES`` (RS-SAN-005 — este hook não
           define redação própria; o conjunto vigente vive SÓ em _sanitize).
        3. truncate text[:max_chars] hard-cap defensivo final.
    """
    try:
        entries, _errors = read_safelog(Path(safelog_path))
    except Exception as exc:
        warnings.warn(
            f"summarize_recent_run: erro lendo safelog em {safelog_path!s}: "
            f"{type(exc).__name__} — retornando fallback",
            RuntimeWarning,
            stacklevel=2,
        )
        return _NO_ENTRIES_FALLBACK[:max_chars]

    if not entries:
        return _NO_ENTRIES_FALLBACK[:max_chars]

    tail = entries[-n_recent:]

    try:
        agg = aggregate_run(tail)
    except Exception as exc:
        warnings.warn(
            f"summarize_recent_run: aggregate_run falhou: "
            f"{type(exc).__name__} — retornando fallback",
            RuntimeWarning,
            stacklevel=2,
        )
        return _NO_ENTRIES_FALLBACK[:max_chars]

    unique_agents = {
        getattr(e, "agent_name", "?") for e in tail if hasattr(e, "agent_name")
    }
    latencies = [
        int(getattr(e, "latency_ms", 0) or 0)
        for e in tail
        if getattr(e, "latency_ms", 0)
    ]
    lat_avg = int(statistics.mean(latencies)) if latencies else 0

    last_error = _resolve_last_error(tail)
    raw = _format_summary(agg, last_error, len(unique_agents), lat_avg)

    sanitized, _n_redactions = sanitize_for_output(raw)
    return sanitized[:max_chars]


def main(argv: Optional[list[str]] = None) -> int:
    """CLI entry-point. Opt-in via PIPELINE_RUNTIME_TELEMETRY=1.

    Wrapper try/except global garante exit 0 mesmo em falha catastrófica
    (cláusula §13 — hook NUNCA bloqueia tool call Claude Code).
    """
    parser = argparse.ArgumentParser(
        prog="runtime_telemetry_hook",
        description="Hook PostToolUse SafeLog runtime — Pipeline A+ v4.3.0 (ADR-024).",
    )
    parser.add_argument(
        "--safelog-path",
        type=Path,
        default=None,
        help="Path do diretório com safelog.jsonl (default: $PIPELINE_PROJECT_PATH ou cwd)",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=_DEFAULT_MAX_CHARS,
        help=f"Cap defensivo do sumário (default {_DEFAULT_MAX_CHARS}).",
    )
    parser.add_argument(
        "--n-recent",
        type=int,
        default=_DEFAULT_N_RECENT,
        help=f"Quantas entries finais agregar (default {_DEFAULT_N_RECENT}).",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suprime stdout — apenas exit code (uso CI/smoke).",
    )

    try:
        args = parser.parse_args(argv)
    except SystemExit:
        # argparse já tratou --help / parse failure
        return 0

    # Opt-in estrito (RS-PA-004): unset OR "0" = no-op silencioso
    if os.environ.get(_ENV_FLAG, "0") != "1":
        return 0

    try:
        safelog_path = args.safelog_path
        if safelog_path is None:
            env_path = os.environ.get("PIPELINE_PROJECT_PATH")
            safelog_path = Path(env_path) if env_path else Path.cwd()
        summary = summarize_recent_run(
            safelog_path=safelog_path,
            max_chars=args.max_chars,
            n_recent=args.n_recent,
        )
        if not args.quiet:
            print(summary)
        return 0
    except Exception as exc:  # pragma: no cover — wrapper defensivo
        warnings.warn(
            f"runtime_telemetry_hook.main: exceção interna {type(exc).__name__}: "
            f"{exc} — retornando 0 (hook nunca bloqueia tool call)",
            RuntimeWarning,
            stacklevel=2,
        )
        return 0


if __name__ == "__main__":
    sys.exit(main())
