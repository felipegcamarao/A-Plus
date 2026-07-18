"""
slo_report — Relatório operacional de SLOs sobre o SafeLog cross-projeto
(REL-06.5 / EN-07 / GAP-NEW-105 / RS-SLO-007 — MB-4 do ciclo engine-v620).

Lê o `safelog.jsonl` agregado (ADR-041; leitura LINEAR via `read_safelog`,
INSUMO read-only — K-02: este módulo NUNCA escreve/reordena o safelog) e
imprime SOMENTE AGREGADOS (RS-TEL-003 / AT-11):

  - p50/p95/p99 de latência (nearest-rank, reuso de `aggregate_run`);
  - custo (USD) por agente e por ciclo;
  - failure-rate vs SLO <= 2% (ADR-054, SSOT `SLO_MAX_FAILURE_RATE`);
  - telemetry-completeness vs SLO >= 95% (`SLO_MIN_TELEMETRY_COMPLETENESS`);
  - SLI applied/surfaced ACUMULADA (REL-05.4, eventos memory_surfaced /
    memory_applied — reuso de `memory_usage_metrics` via `aggregate_run`);
  - tendência entre ciclos (metade antiga vs metade recente da série).

CICLO = `run_id` (mesma semântica canônica de `memory_usage_metrics` /
`_cycle_gate.cycle_run_id`), ordenado pelo timestamp do primeiro evento.

Confinamento (RS-TEL-003): a saída ecoa apenas ids validados por schema
(`run_id` UUID, `agent_name` Literal, ids de memória token-only), contadores,
percentis e score. Campos LIVRES (`step`, `artifact_paths`, `phase` de entrada
específica) e qualquer conteúdo de linha corrupta NUNCA são impressos — linhas
corruptas viram só um CONTADOR.

Exit codes (documentados — CA-08 / RS-SLO-007, alarme que morde):
  0 — SLOs dentro dos limiares (ou `--report-only`, modo cadência/CI sobre o
      safelog real HISTÓRICO, que antecede a instrumentação de custo/latência
      — Sentinel v1.2.0 / GAP-099);
  1 — SLO VIOLADO (sumário da violação impresso; gate de CI fica vermelho);
  2 — erro de uso/leitura (diretório do projeto inexistente).

Uso (CWD = engine/, PROC-04):
  python -m helpers.slo_report                     # safelog real, ENFORCING
  python -m helpers.slo_report --report-only       # cadência/CI: imprime, exit 0
  python -m helpers.slo_report --project-path DIR  # fixture sintética/teste
  python -m helpers.slo_report --max-cycles 20     # tamanho da tabela por ciclo

Sem dependência nova (stdlib + reuso de helpers.safelog). Grafana/dashboards
externos estão FORA por decisão de escopo (anti-creep) — a lente humana é o
`_DASHBOARD.md` (K-07/GV-14).
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

try:  # modo pacote: python -m helpers.slo_report
    from .safelog import (
        SLO_MAX_FAILURE_RATE,
        SLO_MIN_TELEMETRY_COMPLETENESS,
        _resolve_project_path,
        aggregate_run,
        evaluate_slos,
        read_safelog,
    )
except ImportError:  # pragma: no cover - modo script/__main__
    from safelog import (  # type: ignore
        SLO_MAX_FAILURE_RATE,
        SLO_MIN_TELEMETRY_COMPLETENESS,
        _resolve_project_path,
        aggregate_run,
        evaluate_slos,
        read_safelog,
    )

#: Nº default de ciclos exibidos na tabela por-ciclo (os MAIS RECENTES).
DEFAULT_MAX_CYCLES: int = 10

#: Rótulos de direção da tendência (ASCII por design — console PS 5.1).
_DIR_MELHORA = "MELHORA"
_DIR_PIORA = "PIORA"
_DIR_ESTAVEL = "ESTAVEL"


def _group_by_cycle(entries: Iterable[Any]) -> list[tuple[str, datetime, list[Any]]]:
    """Agrupa entradas por ciclo (`run_id`) e ordena pelo primeiro timestamp.

    Retorna lista de `(cycle_id, first_ts, entries_do_ciclo)` — determinística
    (desempate pelo próprio cycle_id).
    """
    by_cycle: dict[str, list[Any]] = {}
    for e in entries:
        by_cycle.setdefault(str(e.run_id), []).append(e)
    keyed = [
        (cid, min(x.timestamp for x in items), items)
        for cid, items in by_cycle.items()
    ]
    keyed.sort(key=lambda t: (t[1], t[0]))
    return keyed


def cycle_metrics(entries: Iterable[Any]) -> list[dict[str, Any]]:
    """Métricas agregadas POR CICLO (run_id), em ordem cronológica.

    Função PURA (mesmo idioma de `aggregate_run`): só agregados por ciclo —
    nenhum campo livre atravessa (RS-TEL-003).
    """
    out: list[dict[str, Any]] = []
    for cid, first_ts, items in _group_by_cycle(entries):
        m = aggregate_run(items)
        out.append(
            {
                "cycle_id": cid,
                "first_ts": first_ts,
                "entries_count": m["entries_count"],
                "failure_rate": m["failure_rate"],
                "telemetry_completeness": m["telemetry_completeness"],
                "latency_ms_p95": m["latency_ms_p95"],
                "cost_usd_total": m["cost_usd_total"],
            }
        )
    return out


def _direction(old: float, new: float, *, higher_is_better: bool) -> str:
    if abs(new - old) <= 1e-9:
        return _DIR_ESTAVEL
    better = new > old if higher_is_better else new < old
    return _DIR_MELHORA if better else _DIR_PIORA


def trend_between_cycles(entries: Iterable[Any]) -> dict[str, Any]:
    """Tendência entre ciclos: metade ANTIGA vs metade RECENTE da série.

    Os ciclos (run_id, ordem cronológica) são divididos ao meio; as ENTRADAS de
    cada metade são reagregadas com `aggregate_run` (ponderação natural pelo
    volume, robusta a ciclos de 1 entrada). Com < 2 ciclos não há tendência
    (`comparavel=False`) — nunca inventa número. Direções: failure_rate e
    latência p95 melhoram CAINDO; completeness melhora SUBINDO; custo médio por
    ciclo é reportado como AUMENTO/QUEDA (neutro — custo maior não é 'pior' por
    si). Função PURA, só agregados.
    """
    grouped = _group_by_cycle(entries)
    n_cycles = len(grouped)
    if n_cycles < 2:
        return {"comparavel": False, "ciclos": n_cycles}
    half = n_cycles // 2
    older = [e for _, _, items in grouped[:half] for e in items]
    newer = [e for _, _, items in grouped[half:] for e in items]
    mo = aggregate_run(older)
    mn = aggregate_run(newer)
    n_older_cycles = half
    n_newer_cycles = n_cycles - half
    cost_older = mo["cost_usd_total"] / n_older_cycles
    cost_newer = mn["cost_usd_total"] / n_newer_cycles
    if abs(cost_newer - cost_older) <= 1e-9:
        cost_dir = _DIR_ESTAVEL
    else:
        cost_dir = "AUMENTO" if cost_newer > cost_older else "QUEDA"
    return {
        "comparavel": True,
        "ciclos": n_cycles,
        "ciclos_antigos": n_older_cycles,
        "ciclos_recentes": n_newer_cycles,
        "entradas_antigas": len(older),
        "entradas_recentes": len(newer),
        "metricas": {
            "failure_rate": {
                "antes": mo["failure_rate"],
                "depois": mn["failure_rate"],
                "direcao": _direction(
                    mo["failure_rate"], mn["failure_rate"], higher_is_better=False
                ),
            },
            "telemetry_completeness": {
                "antes": mo["telemetry_completeness"],
                "depois": mn["telemetry_completeness"],
                "direcao": _direction(
                    mo["telemetry_completeness"],
                    mn["telemetry_completeness"],
                    higher_is_better=True,
                ),
            },
            "latency_ms_p95": {
                "antes": mo["latency_ms_p95"],
                "depois": mn["latency_ms_p95"],
                "direcao": _direction(
                    float(mo["latency_ms_p95"]),
                    float(mn["latency_ms_p95"]),
                    higher_is_better=False,
                ),
            },
            "custo_medio_por_ciclo_usd": {
                "antes": cost_older,
                "depois": cost_newer,
                "direcao": cost_dir,
            },
        },
    }


def build_report(project_path: Path) -> dict[str, Any]:
    """Lê o safelog (linear, read-only) e monta o dict do relatório (só agregados)."""
    entries, errors = read_safelog(Path(project_path))
    agg = aggregate_run(entries)
    return {
        "source_dir": str(project_path),
        "corrupt_lines_count": len(errors),  # CONTADOR apenas — nunca o conteúdo
        "aggregate": agg,
        "slos": evaluate_slos(agg),
        "cycles": cycle_metrics(entries),
        "trend": trend_between_cycles(entries),
    }


def _pct(x: float) -> str:
    return f"{x * 100:.2f}%"


def violation_summary(slos: dict[str, Any]) -> list[str]:
    """Linhas de sumário de violação (vazio = dentro do SLO)."""
    lines: list[str] = []
    if not slos["failure_rate_ok"]:
        lines.append(
            f"VIOLACAO: failure_rate {_pct(slos['failure_rate'])} "
            f"> SLO {_pct(slos['failure_rate_max'])} (ADR-054)"
        )
    if not slos["telemetry_completeness_ok"]:
        lines.append(
            f"VIOLACAO: telemetry_completeness {_pct(slos['telemetry_completeness'])} "
            f"< SLO {_pct(slos['telemetry_completeness_min'])} (ADR-054)"
        )
    return lines


def render_report(data: dict[str, Any], *, max_cycles: int = DEFAULT_MAX_CYCLES) -> str:
    """Renderiza o relatório em texto ASCII — SOMENTE agregados (RS-TEL-003)."""
    agg = data["aggregate"]
    slos = data["slos"]
    cycles = data["cycles"]
    trend = data["trend"]
    L: list[str] = []
    L.append("== SLO REPORT -- SafeLog cross-projeto (RS-SLO-007 / ADR-054) ==")
    L.append(
        "Saida confinada a ids/contadores/percentis/score (RS-TEL-003) -- "
        "nenhum payload/conteudo de memoria."
    )
    L.append(f"Fonte: {data['source_dir']}")
    L.append(
        f"Entradas validas: {agg['entries_count']} | linhas corruptas: "
        f"{data['corrupt_lines_count']} | ciclos (run_id distintos): {len(cycles)}"
    )
    L.append("")
    L.append("-- Latencia (ms, nearest-rank) --")
    L.append(
        f"p50={agg['latency_ms_p50']} p95={agg['latency_ms_p95']} "
        f"p99={agg['latency_ms_p99']}"
    )
    L.append("")
    L.append(f"-- Failure-rate vs SLO (max {_pct(slos['failure_rate_max'])}) --")
    L.append(
        f"failure_rate={_pct(slos['failure_rate'])} "
        f"[{'OK' if slos['failure_rate_ok'] else 'VIOLADO'}]"
    )
    L.append("")
    L.append(
        "-- Telemetry-completeness vs SLO "
        f"(min {_pct(slos['telemetry_completeness_min'])}) --"
    )
    L.append(
        f"telemetry_completeness={_pct(slos['telemetry_completeness'])} "
        f"[{'OK' if slos['telemetry_completeness_ok'] else 'VIOLADO'}]"
    )
    L.append("")
    L.append("-- Custo (USD) --")
    L.append(f"total={agg['cost_usd_total']:.5f}")
    L.append("por agente:")
    by_agent = sorted(
        agg["cost_usd_by_agent"].items(), key=lambda kv: kv[1], reverse=True
    )
    if not by_agent:
        L.append("  (nenhum custo registrado)")
    for agent, cost in by_agent:
        L.append(f"  {agent:<20} {cost:.5f}")
    L.append(f"por ciclo ({min(max_cycles, len(cycles))} mais recentes de {len(cycles)}):")
    L.append(
        "  ciclo(run_id)                         inicio       entradas "
        "fail%    compl%   p95ms  custo_usd"
    )
    for c in cycles[-max_cycles:]:
        L.append(
            f"  {c['cycle_id']:<36}  {c['first_ts'].date().isoformat()}   "
            f"{c['entries_count']:>8} {_pct(c['failure_rate']):>7} "
            f"{_pct(c['telemetry_completeness']):>8} {c['latency_ms_p95']:>6} "
            f"{c['cost_usd_total']:>10.5f}"
        )
    L.append("")
    L.append("-- SLI de memoria applied/surfaced (ACUMULADA, REL-05.4) --")
    L.append(
        f"memory_surfaced={agg['memory_surfaced_count']} "
        f"memory_applied={agg['memory_applied_count']} "
        f"applied/surfaced={agg['applied_surfaced_rate']:.2f}"
    )
    L.append(f"flags={agg['memory_sli_flags']}")
    cand = agg["candidatos_decay_terminal"]
    L.append(f"candidatos_decay_terminal={len(cand)} {cand}")
    L.append("")
    L.append("-- Tendencia entre ciclos (metade antiga vs metade recente) --")
    if not trend["comparavel"]:
        L.append(
            f"insuficiente para tendencia: {trend['ciclos']} ciclo(s) "
            "(minimo 2) -- sem numero inventado."
        )
    else:
        L.append(
            f"janela antiga: {trend['ciclos_antigos']} ciclos "
            f"({trend['entradas_antigas']} entradas) | janela recente: "
            f"{trend['ciclos_recentes']} ciclos ({trend['entradas_recentes']} entradas)"
        )
        m = trend["metricas"]
        L.append(
            f"failure_rate:            {_pct(m['failure_rate']['antes'])} -> "
            f"{_pct(m['failure_rate']['depois'])}  [{m['failure_rate']['direcao']}]"
        )
        L.append(
            f"telemetry_completeness:  {_pct(m['telemetry_completeness']['antes'])} -> "
            f"{_pct(m['telemetry_completeness']['depois'])}  "
            f"[{m['telemetry_completeness']['direcao']}]"
        )
        L.append(
            f"latency_ms_p95:          {m['latency_ms_p95']['antes']} -> "
            f"{m['latency_ms_p95']['depois']} ms  [{m['latency_ms_p95']['direcao']}]"
        )
        c = m["custo_medio_por_ciclo_usd"]
        L.append(
            f"custo medio por ciclo:   {c['antes']:.5f} -> {c['depois']:.5f} USD  "
            f"[{c['direcao']}]"
        )
    L.append("")
    viol = violation_summary(slos)
    if viol:
        L.extend(viol)
        L.append("== SLO: VIOLADO ==")
    else:
        L.append("== SLO: OK (failure_rate <= 2% e completeness >= 95%) ==")
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="slo_report",
        description=(
            "Relatorio operacional de SLOs sobre o SafeLog agregado "
            "(so agregados -- RS-TEL-003). Exit: 0 dentro do SLO (ou "
            "--report-only), 1 SLO violado, 2 erro de uso/leitura."
        ),
    )
    parser.add_argument(
        "--project-path",
        default=None,
        help="Diretorio contendo safelog.jsonl (default: safelog_dir() -- engine/).",
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help=(
            "Imprime o relatorio e retorna SEMPRE exit 0 (cadencia/CI sobre o "
            "safelog real historico). O gate que MORDE e o teste negativo com "
            "fixture sintetica (RS-SLO-007) -- nunca o safelog real."
        ),
    )
    parser.add_argument(
        "--max-cycles",
        type=int,
        default=DEFAULT_MAX_CYCLES,
        help=f"N de ciclos mais recentes na tabela por-ciclo (default {DEFAULT_MAX_CYCLES}).",
    )
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2

    project_dir = (
        Path(args.project_path)
        if args.project_path is not None
        else _resolve_project_path(None)
    )
    if not project_dir.is_dir():
        print(f"ERRO: diretorio do projeto inexistente: {project_dir}", file=sys.stderr)
        return 2

    data = build_report(project_dir)
    print(render_report(data, max_cycles=max(1, args.max_cycles)))
    if data["slos"]["all_ok"]:
        return 0
    if args.report_only:
        print("(modo --report-only: violacao reportada acima; exit 0 por design)")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
