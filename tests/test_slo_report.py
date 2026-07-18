"""MB-4 engine-v620 (REL-06.5 / EN-07 / GAP-NEW-105) — helpers.slo_report.

Cobre CA-07 (CLI imprime TODAS as métricas exigidas só com agregados +
adversarial anti-payload RS-TEL-003) e CA-08 (teste NEGATIVO permanente:
fixture de safelog sintético em violação => exit != 0 com sumário; fixture
dentro do SLO => exit 0 — RS-SLO-007, o alarme MORDE, nunca decorativo).

Fixtures 100% sintéticas geradas via `log_execution` em tmp_path (a MESMA
cadeia validada do escritor canônico) — o safelog REAL jamais é lido ou
escrito por estes testes (K-02). Segredos/payloads adversariais construídos
por CONCATENAÇÃO (nenhum literal casável por SECRET_REGEXES no source).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from schemas.safelog_schema import SafeLogEntry
from helpers.slo_report import (
    DEFAULT_MAX_CYCLES,
    build_report,
    cycle_metrics,
    main,
    render_report,
    trend_between_cycles,
    violation_summary,
)
from helpers.safelog import log_execution, read_safelog


# ─────────────────────────────────────────────────────────────────────────────
# Builders de fixture sintética (nunca o safelog real — RS-SLO-007/K-02)
# ─────────────────────────────────────────────────────────────────────────────


def _log(project_dir: Path, *, n=1, status="success", latency_ms=120,
         cost_usd=0.001, agent="04-executor", phase="F04", run_id=None,
         step_prefix="s", memory_telemetry=None):
    rid = run_id or uuid4()
    for i in range(n):
        entry = log_execution(
            run_id=rid, agent_name=agent, phase=phase,
            step=f"{step_prefix}-{i}", status=status, latency_ms=latency_ms,
            cost_usd=cost_usd, tokens_in=10, tokens_out=20,
            project_path=project_dir, memory_telemetry=memory_telemetry,
        )
        assert entry is not None, "fixture sintética inválida — builder quebrado"
    return rid


_T0 = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)  # passado fixo


def _write_cycle(project_dir: Path, *, minute: int, n=1, status="success",
                 latency_ms=120, cost_usd=0.001, agent="04-executor",
                 phase="F04"):
    """Ciclo com timestamps EXPLÍCITOS e determinísticos (ordem cronológica
    garantida — sem depender da granularidade do relógio do host). Linhas
    schema-validadas (SafeLogEntry) apendadas direto na fixture sintética."""
    rid = uuid4()
    with open(project_dir / "safelog.jsonl", "a", encoding="utf-8") as f:
        for i in range(n):
            e = SafeLogEntry(
                run_id=rid, agent_name=agent, phase=phase, step=f"s-{i}",
                status=status, latency_ms=latency_ms, cost_usd=cost_usd,
                tokens_in=10, tokens_out=20,
                timestamp=_T0 + timedelta(minutes=minute, seconds=i),
            )
            f.write(e.model_dump_json() + "\n")
    return rid


def _fixture_saudavel(project_dir: Path) -> None:
    """Dentro dos DOIS SLOs: 0 falhas, cost+latency 100% populados, 2 ciclos."""
    _log(project_dir, n=20, latency_ms=150, cost_usd=0.002)
    _log(project_dir, n=20, latency_ms=90, cost_usd=0.001, agent="05-test",
         phase="F05")


def _fixture_viola_failure_rate(project_dir: Path) -> None:
    """failure_rate = 5/50 = 10% > 2%; completeness = 100% (só um SLO viola)."""
    _log(project_dir, n=45, latency_ms=100, cost_usd=0.001)
    _log(project_dir, n=5, status="failure", latency_ms=100, cost_usd=0.001,
         agent="06-security", phase="F06")


def _fixture_viola_completeness(project_dir: Path) -> None:
    """completeness = 10/20 = 50% < 95%; failure_rate = 0% (só um SLO viola)."""
    _log(project_dir, n=10, latency_ms=100, cost_usd=0.001)
    _log(project_dir, n=10, latency_ms=0, cost_usd=None, agent="05-test",
         phase="F05")


# ─────────────────────────────────────────────────────────────────────────────
# CA-07 — CLI imprime todas as métricas exigidas, só com agregados
# ─────────────────────────────────────────────────────────────────────────────


def test_cli_imprime_todas_as_metricas_exigidas(tmp_path, capsys):
    """p50/p95/p99 + failure-rate vs 2% + completeness vs 95% + custo por
    agente/ciclo + SLI applied/surfaced acumulada + tendência entre ciclos."""
    _fixture_saudavel(tmp_path)
    _log(tmp_path, n=1, memory_telemetry={
        "event": "memory_surfaced", "ids": ["mem-a", "mem-b"],
        "contadores": {"surfaced": 2},
    })
    rc = main(["--project-path", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    for token in (
        "p50=", "p95=", "p99=",                      # percentis de latência
        "failure_rate=", "SLO (max 2.00%)",          # failure-rate vs SLO 2%
        "telemetry_completeness=", "min 95.00%",     # completeness vs SLO 95%
        "por agente:", "por ciclo (",                # custo por agente/ciclo
        "04-executor", "05-test",
        "memory_surfaced=", "memory_applied=", "applied/surfaced=",  # SLI
        "Tendencia entre ciclos",                    # tendência
        "RS-TEL-003",                                # disclaimer de confinamento
    ):
        assert token in out, f"métrica exigida ausente da saída: {token!r}"


def test_exit_0_dentro_do_slo(tmp_path, capsys):
    """CA-08 (metade OK): fixture dentro dos SLOs => exit 0 e status OK."""
    _fixture_saudavel(tmp_path)
    rc = main(["--project-path", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "== SLO: OK" in out
    assert "VIOLACAO" not in out


# ─────────────────────────────────────────────────────────────────────────────
# CA-08 — teste NEGATIVO permanente: o alarme MORDE (RS-SLO-007)
# ─────────────────────────────────────────────────────────────────────────────


def test_negativo_failure_rate_violado_exit_nao_zero(tmp_path, capsys):
    """Fixture sintética violando failure-rate => exit != 0 + sumário."""
    _fixture_viola_failure_rate(tmp_path)
    rc = main(["--project-path", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 1
    assert "VIOLACAO: failure_rate 10.00% > SLO 2.00%" in out
    assert "== SLO: VIOLADO ==" in out


def test_negativo_completeness_violado_exit_nao_zero(tmp_path, capsys):
    """Fixture sintética violando completeness => exit != 0 + sumário."""
    _fixture_viola_completeness(tmp_path)
    rc = main(["--project-path", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 1
    assert "VIOLACAO: telemetry_completeness 50.00% < SLO 95.00%" in out
    assert "== SLO: VIOLADO ==" in out


def test_safelog_vazio_nao_passa_por_vacuo(tmp_path, capsys):
    """Diretório existente sem safelog => completeness 0.0 => VIOLADO, exit 1
    (mesma semântica anti-vácuo de evaluate_slos/ADR-054)."""
    rc = main(["--project-path", str(tmp_path)])
    assert rc == 1
    assert "VIOLACAO" in capsys.readouterr().out


def test_diretorio_inexistente_exit_2(tmp_path, capsys):
    """Erro de uso/leitura documentado: exit 2 (nunca 0 nem 1)."""
    rc = main(["--project-path", str(tmp_path / "nao-existe")])
    assert rc == 2
    assert "ERRO" in capsys.readouterr().err


def test_report_only_reporta_violacao_mas_exit_0(tmp_path, capsys):
    """Modo cadência/CI sobre histórico: a violação É reportada (nunca
    decorativo-mudo) mas exit=0 por design — o gate que morde é o teste
    negativo acima, sobre fixture sintética, nunca o safelog real."""
    _fixture_viola_failure_rate(tmp_path)
    rc = main(["--project-path", str(tmp_path), "--report-only"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "VIOLACAO" in out
    assert "report-only" in out


# ─────────────────────────────────────────────────────────────────────────────
# Adversarial RS-TEL-003 — payload sintético no jsonl NÃO aparece na saída
# ─────────────────────────────────────────────────────────────────────────────


def test_adversarial_payload_no_jsonl_nao_vaza_para_saida(tmp_path, capsys):
    """Entradas com payload sintético em campos LIVRES (`step`,
    `artifact_paths`) atravessam o safelog, mas o relatório NÃO os ecoa —
    saída confinada a ids/contadores/percentis/score (RS-TEL-003/AT-11)."""
    # Segredo sintético por concatenação (fonte limpa p/ hook ADR-070);
    # em runtime casa o formato de API key.
    segredo = "sk-" + "Zq7" * 8
    prosa = "PAYLOAD_DE_MEMORIA_CONFIDENCIAL_XYZZY"
    path_payload = tmp_path / "PASTA_SECRETA_PLUGH" / "nota.md"
    entry = log_execution(
        run_id=uuid4(), agent_name="03-plan", phase="F03",
        step=f"consulta {prosa} chave={segredo}"[:100], status="success",
        latency_ms=50, cost_usd=0.001, artifact_paths=[path_payload],
        project_path=tmp_path,
    )
    assert entry is not None
    _fixture_saudavel(tmp_path)
    # O payload ESTÁ no jsonl (senão o teste seria vácuo)...
    raw = (tmp_path / "safelog.jsonl").read_text(encoding="utf-8")
    assert prosa in raw and "PASTA_SECRETA_PLUGH" in raw
    rc = main(["--project-path", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc in (0, 1)  # relatório renderiza normalmente
    # ...mas NUNCA na saída do relatório.
    assert prosa not in out
    assert segredo not in out
    assert "PASTA_SECRETA_PLUGH" not in out
    assert "sk-" not in out


def test_linha_corrupta_vira_contador_nunca_conteudo(tmp_path, capsys):
    """Linha corrupta no jsonl => só o CONTADOR sobe; o conteúdo dela nunca é
    ecoado (nem em erro)."""
    _fixture_saudavel(tmp_path)
    lixo = '{"run_id": "nao-e-uuid", "CONTEUDO_CORROMPIDO_Y2XWV": 1}'
    with open(tmp_path / "safelog.jsonl", "a", encoding="utf-8") as f:
        f.write(lixo + "\n")
    rc = main(["--project-path", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0  # linha corrupta não entra na agregação (fixture saudável)
    assert "linhas corruptas: 1" in out
    assert "CONTEUDO_CORROMPIDO_Y2XWV" not in out


# ─────────────────────────────────────────────────────────────────────────────
# SLI applied/surfaced ACUMULADA + tendência entre ciclos
# ─────────────────────────────────────────────────────────────────────────────


def test_sli_applied_surfaced_acumulada(tmp_path, capsys):
    """Acumulada sobre TODOS os ciclos: ids distintos surfaced=3, applied=1
    => rate 0.33 (REL-05.4, mesma semântica de memory_usage_metrics)."""
    _log(tmp_path, n=1, memory_telemetry={
        "event": "memory_surfaced", "ids": ["m1", "m2"],
        "contadores": {"surfaced": 2}})
    _log(tmp_path, n=1, memory_telemetry={
        "event": "memory_applied", "ids": ["m1"],
        "contadores": {"applied": 1}})
    _log(tmp_path, n=1, agent="05-test", phase="F05", memory_telemetry={
        "event": "memory_surfaced", "ids": ["m2", "m3"],
        "contadores": {"surfaced": 2}})
    main(["--project-path", str(tmp_path)])
    out = capsys.readouterr().out
    assert "memory_surfaced=3" in out
    assert "memory_applied=1" in out
    assert "applied/surfaced=0.33" in out


def test_tendencia_entre_ciclos_detecta_melhora(tmp_path):
    """Ciclo antigo ruim (falhas) -> ciclo recente saudável => MELHORA em
    failure_rate; completeness estável em 100%."""
    _write_cycle(tmp_path, minute=0, n=8, status="failure", latency_ms=200,
                 cost_usd=0.002)
    _write_cycle(tmp_path, minute=10, n=2, latency_ms=100, cost_usd=0.002)
    _write_cycle(tmp_path, minute=20, n=10, latency_ms=100, cost_usd=0.001,
                 agent="05-test", phase="F05")
    entries, errors = read_safelog(tmp_path)
    assert errors == []
    trend = trend_between_cycles(entries)
    assert trend["comparavel"] is True
    fr = trend["metricas"]["failure_rate"]
    assert fr["antes"] > fr["depois"]
    assert fr["direcao"] == "MELHORA"
    p95 = trend["metricas"]["latency_ms_p95"]
    assert p95["direcao"] == "MELHORA"  # 200ms -> 100ms


def test_tendencia_com_um_ciclo_nao_e_comparavel(tmp_path, capsys):
    """1 ciclo só => sem tendência inventada (comparavel=False + aviso)."""
    rid = uuid4()
    _log(tmp_path, n=5, run_id=rid)
    entries, _ = read_safelog(tmp_path)
    assert trend_between_cycles(entries) == {"comparavel": False, "ciclos": 1}
    main(["--project-path", str(tmp_path)])
    assert "insuficiente para tendencia" in capsys.readouterr().out


def test_cycle_metrics_ordena_por_timestamp_e_agrega_por_run_id(tmp_path):
    """Ciclo = run_id (semântica canônica); ordem cronológica; custo por ciclo."""
    r2 = _write_cycle(tmp_path, minute=30, n=2, cost_usd=0.005, agent="05-test",
                      phase="F05")  # escrito ANTES, mas cronologicamente DEPOIS
    r1 = _write_cycle(tmp_path, minute=0, n=3, cost_usd=0.002)
    cycles = cycle_metrics(read_safelog(tmp_path)[0])
    assert [c["cycle_id"] for c in cycles] == [str(r1), str(r2)]
    assert cycles[0]["entries_count"] == 3
    assert cycles[0]["cost_usd_total"] == pytest.approx(0.006)
    assert cycles[1]["cost_usd_total"] == pytest.approx(0.010)


def test_tabela_por_ciclo_limita_aos_mais_recentes(tmp_path, capsys):
    """--max-cycles N => só os N ciclos MAIS RECENTES na tabela (o mais antigo
    sai; contagem total permanece no cabeçalho)."""
    rids = [_write_cycle(tmp_path, minute=10 * i, n=1) for i in range(4)]
    main(["--project-path", str(tmp_path), "--max-cycles", "2"])
    out = capsys.readouterr().out
    assert "por ciclo (2 mais recentes de 4):" in out
    assert str(rids[0]) not in out  # o mais antigo fica fora da tabela
    assert str(rids[-1]) in out


def test_default_max_cycles_documentado():
    assert DEFAULT_MAX_CYCLES == 10


def test_violation_summary_vazio_quando_ok(tmp_path):
    _fixture_saudavel(tmp_path)
    data = build_report(tmp_path)
    assert violation_summary(data["slos"]) == []
    assert "VIOLACAO" not in render_report(data)
