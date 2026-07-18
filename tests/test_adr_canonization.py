"""MB-02 (v5.2.1) — Gate G-a: canonização de ADR (dangling-ADR = 0).

Disciplina anti-F9 institucionalizada por CÓDIGO (não prosa): um ADR citado-como-
implementado nas fontes canônicas DEVE ter um arquivo físico `ADRs/ADR-NNN*.md` —
salvo os ADRs LEGADOS referenciados-mas-sem-arquivo conscientemente baselineados
(dívida documentada — house pattern, análogo a `memory/wikilinks-baseline.txt`).

Fonte-de-verdade (Q2 resolvida pelo #03-Plan):
  - `agents/**/*.md` (prompts dos 13 agentes + sub-agentes), E
  - `implementation-log*.md` sob QUALQUER componente `History-*` (impl-logs de
    projeto). O arquivamento top-level `History/` é EXCLUÍDO (artefatos congelados,
    não governados por este gate).

`dangling = referenced − physical − baseline`; o gate asserta `dangling == ∅`.
Resolve GAP-NEW-096 / fixa a disciplina de canonização ADR-034..042 (v5.2.1).
Stdlib + pathlib only — zero deps novas (pip-audit preservado).
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

import helpers._paths as _paths

# Token de referência de ADR: exatamente 3 dígitos (ADR-NNN). Captura o ID.
ADR_TOKEN_RE = re.compile(r"ADR-(\d{3})")

# ─────────────────────────────────────────────────────────────────────────────
# BASELINE-ALLOWLIST — ADRs LEGADOS referenciados-mas-sem-arquivo, conscientemente
# NÃO canonizados nesta release. Dívida documentada com proveniência (anti-F9: a
# decisão de NÃO canonizar é explícita e auditável, não silenciosa). Análogo ao
# `wikilinks-baseline.txt` (ADR-033).
#
# GAP-101 (v5.3.0 / MB-08 — FreezingArchRule): o freeze foi ESTREITADO ao mínimo
# REALMENTE referenciado na árvore real (medido por `referenced − physical`),
# removendo IDs do superset que JÁ NÃO bitam o gate. O freeze só pode DIMINUIR,
# nunca crescer (ver test_legacy_freeze_does_not_grow). Removidos em v5.3.0:
#   003 — não referenciado em nenhuma fonte varrida (agents/ + impl-logs).
#   016, 017 — eram referenciados só em comentários de código (engine/), FORA do
#       escopo deste gate; não aparecem nas fontes varridas → não precisam de freeze.
#   999 — sentinel de exemplos adversariais; vive em fixtures (tests/), não nas
#       fontes varridas → não bita o gate, logo sai do freeze (minimalidade).
# v5.5.0 (REL-02.11): os 7 IDs MAIS citados nas fontes do gate foram CANONIZADOS
# retroativamente (regime R-CANON do ciclo governanca-v550) — 005, 006, 007, 009,
# 011, 013, 018 ganharam arquivo físico em ADRs/ e SAÍRAM do freeze (16 → 9).
# Critério documentado para os 9 remanescentes: <10 citações em agents/** (medição
# 2026-07-01: 001=1, 002=2, 004=9, 008=6, 010=2, 012=8, 020=8, 022=3, 023=3) —
# canonizar ou aposentar formalmente no burn-down REL-03.2/REL-04.
# v5.6.0 (REL-03.2/TS-03 — ADR-067): allowlist com PROVENIÊNCIA POR ITEM.
# Cada ID documenta por que é lógico-sem-arquivo + nº de citações em agents/**
# (medição REL-02.11 de 2026-07-01; critério de retenção: <10 citações) e o
# destino no burn-down. O frozenset é DERIVADO do dict — impossível baselinar
# um ID sem justificar. Validado por test_legacy_freeze_has_provenance.
_LEGADO = (
    "ADR lógico pré-v5.0.0, arquivado no reset de memória de 2026-05-29 "
    "(memory/MEMORY.md); "
)
_DESTINO = " Destino: canonizar ou aposentar formalmente no burn-down REL-04."
# v6.0.0 (REL-04 C15 — ADR-072): freeze ESVAZIADO (9 → 0). O burn-down
# (docs/burn-down-adrs-logicos.md, C10) registrou a disposição dos 9 IDs; com o
# arquivamento de agents/ em History/agents-v5.3.0/ (pós-paridade,
# docs/paridade-semantica-v6.md), as citações saíram do escopo varrido
# (`collect_source_files` exclui History/ top-level) e a dívida real caiu a ∅.
# Óbitos de ADR-008/010 (superseded por ADR-005+ADR-070 e ADR-068) no
# CHANGELOG v6.0.0; princípios vivos (004/012/020) seguem embodied no código.
# `_LEGADO`/`_DESTINO` preservados para proveniência de um eventual re-baseline.
LEGACY_LOGICAL_ADR_PROVENANCE: dict[str, str] = {}
LEGACY_LOGICAL_ADRS: frozenset[str] = frozenset(LEGACY_LOGICAL_ADR_PROVENANCE)

# Snapshot do MÁXIMO permitido para o freeze (FreezingArchRule): o freeze atual
# deve ser SUBCONJUNTO deste superset histórico v5.2.1. Encolher é OK; crescer
# além deste teto exige canonizar (ou re-baselinar com proveniência explícita).
_LEGACY_FREEZE_CEILING_V521: frozenset[str] = frozenset(
    {f"{n:03d}" for n in range(1, 14)}  # 001..013
    | {"016", "017", "018", "020", "022", "023"}
    | {"999"}
)


def _aplus_root() -> Path:
    # F4 (v5.3.0/ADR-043): raiz lógica self-contained via SSOT _paths
    # (WORKSPACE_SUBDIR — sem hardcodar o segmento 'A+ AGENTS').
    return _paths._aplus_root()


def collect_source_files(aplus_root: Path | None = None) -> list[Path]:
    """Fonte-de-verdade do gate (determinística, ordenada):
    `agents/**/*.md` + `implementation-log*.md` sob qualquer `History-*`.

    O arquivamento top-level `History/` (componente exatamente "History", sem hífen)
    é EXCLUÍDO — só os `History-<slug>/` de projeto entram.
    """
    root = Path(aplus_root) if aplus_root is not None else _aplus_root()
    files: set[Path] = set()
    agents = root / "agents"
    if agents.is_dir():
        files.update(p for p in agents.rglob("*.md") if p.is_file())
    for p in root.rglob("implementation-log*.md"):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        if any(part.startswith("History-") for part in rel_parts):
            files.add(p)
    return sorted(files)


def collect_referenced_adrs(files: list[Path]) -> set[str]:
    """Coleta os IDs `ADR-NNN` (3 dígitos) referenciados nos `files`. Determinístico."""
    refs: set[str] = set()
    for p in files:
        try:
            text = Path(p).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for m in ADR_TOKEN_RE.finditer(text):
            refs.add(m.group(1))
    return refs


def physical_adrs(adrs_dir: Path | None = None) -> set[str]:
    """IDs de 3 dígitos dos ADRs FÍSICOS em `ADRs/ADR-NNN*.md`."""
    d = Path(adrs_dir) if adrs_dir is not None else _paths.adrs_dir()
    out: set[str] = set()
    if not d.is_dir():
        return out
    for p in d.glob("ADR-*.md"):
        m = re.match(r"ADR-(\d{3})", p.name)
        if m:
            out.add(m.group(1))
    return out


def find_dangling_adrs(
    files: list[Path],
    physical: set[str],
    baseline: frozenset[str] = LEGACY_LOGICAL_ADRS,
) -> set[str]:
    """Função PURA: `referenced(files) − physical − baseline`.

    Retorno `∅` ⇒ PASS (todo ADR citado-como-implementado tem arquivo OU é dívida
    legada baselineada). Reutilizável em corpus sintético (controle negativo).
    """
    return collect_referenced_adrs(files) - set(physical) - set(baseline)


# ─────────────────────────────────────────────────────────────────────────────
# Determinismo
# ─────────────────────────────────────────────────────────────────────────────


def test_collect_referenced_is_deterministic():
    """A coleta reproduz o mesmo conjunto em 2 execuções (gate determinístico)."""
    files = collect_source_files()
    if not files:
        pytest.skip(
            "Réplica pública: a fonte-de-verdade deste gate (implementation-log*.md "
            "sob History-<slug>/) vem do subprojeto apoio-c3, EXCLUÍDO do espelho por "
            "privacidade (discovery C3). No repositório privado de origem o gate roda "
            "normalmente; reativa sozinho se um History-<slug>/ for adicionado."
        )
    a = collect_referenced_adrs(files)
    b = collect_referenced_adrs(files)
    assert a == b
    assert a, "nenhum ADR referenciado coletado — coleta provavelmente quebrada"


# ─────────────────────────────────────────────────────────────────────────────
# Controle POSITIVO (árvore real → ∅) — GR-V521-03
# ─────────────────────────────────────────────────────────────────────────────


def test_no_dangling_adr_after_canonization():
    """Após canonizar ADR-034..042 (MB-01), nenhum ADR citado-como-implementado fica
    sem arquivo físico nem baseline. `dangling == ∅` (GR-V521-03)."""
    files = collect_source_files()
    dangling = find_dangling_adrs(files, physical_adrs())
    assert dangling == set(), (
        "ADRs citados-como-implementados sem arquivo físico e fora do baseline "
        f"(canonizar em ADRs/ ou baselinar com proveniência): {sorted(dangling)}"
    )


def test_canonized_cohort_has_physical_files():
    """GR-V521-02: os 9 ADRs Nygard ADR-034..042 existem fisicamente em ADRs/."""
    phys = physical_adrs()
    cohort = {f"{n:03d}" for n in range(34, 43)}
    missing = cohort - phys
    assert not missing, f"cohort de canonização v5.2.1 ausente em ADRs/: {sorted(missing)}"


def test_baseline_covers_real_tree_debt():
    """Robustez do baseline: TODA a dívida real que hoje bita o gate
    (`referenced − physical`) está coberta pelo baseline — sem isso o controle
    positivo já falharia. Frame complementar de `dangling == ∅`."""
    files = collect_source_files()
    real_debt = collect_referenced_adrs(files) - physical_adrs()
    uncovered = real_debt - LEGACY_LOGICAL_ADRS
    assert not uncovered, f"dívida legada não coberta pelo baseline: {sorted(uncovered)}"


# ─────────────────────────────────────────────────────────────────────────────
# Controle NEGATIVO (o gate BITE — não é vácuo)
# ─────────────────────────────────────────────────────────────────────────────


def test_negative_control_detects_dangling(tmp_path):
    """Um corpus sintético que cita ADR-900 (sem arquivo, fora do baseline) DEVE ser
    detectado como dangling — prova que o gate não é vácuo."""
    corpus = tmp_path / "agents"
    corpus.mkdir()
    (corpus / "fake-agent.md").write_text(
        "Este agente implementa ADR-900 (ADR sintético sem arquivo físico).",
        encoding="utf-8",
    )
    files = sorted(corpus.rglob("*.md"))
    dangling = find_dangling_adrs(files, physical={"033"})
    assert "900" in dangling


def test_baseline_does_not_mask_negative_control(tmp_path):
    """O baseline não mascara o controle negativo. v6.0.0 (REL-04 C15): com o
    freeze ESVAZIADO (ADR-072), NADA está baselineado — tanto o sintético
    ADR-900 quanto o ex-legado ADR-004 (que saiu do freeze com o arquivamento
    da árvore v5) voltam a MORDER se citados em texto vivo sem arquivo físico."""
    assert "900" not in LEGACY_LOGICAL_ADRS
    assert "004" not in LEGACY_LOGICAL_ADRS  # freeze vazio — ex-legado morde de novo
    md = tmp_path / "x.md"
    md.write_text("Refs: ADR-900 (sintético) e ADR-004 (ex-legado).", encoding="utf-8")
    dangling = find_dangling_adrs([md], physical=set())
    assert dangling == {"900", "004"}


def test_out_of_range_unfiled_adr_forces_canonization(tmp_path):
    """IDs fora-de-range sem arquivo (ex.: ADR-077, de um próximo bloco) que
    sejam referenciados-como-implementados FALHAM o gate — forçam canonização
    (a faixa futura não é baselineada).

    v5.3.0 (MB-10): ADR-043/044/045 foram CANONIZADOS → o teste passou a usar ADR-050.
    v6.0.0 (MB-C): ADR-048/049/050 foram CANONIZADOS → o teste passou a usar ADR-060.
    v5.5.0 (REL-02): ADR-057..062 foram CANONIZADOS no ciclo governanca-v550 →
    o teste passou a usar ADR-070.
    v6.0.0 (REL-04): ADR-069..073 foram CANONIZADOS no ciclo redesign-v600 →
    o teste passou a usar ADR-074.
    v6.1.0 (REL-05.6): ADR-074 foi CANONIZADO no ciclo memoria-v610 (enterro da
    memória SQLite) NO MESMO commit daquela migração. Nota anti-colisão: os ids
    074/075 "plan-local" do piloto apoio-c3 nunca foram canonizados nem entram
    nas fontes varridas — sem conflito com a numeração canônica da árvore ADRs/.
    v6.2.0 (REL-06.3): ADR-075 foi CANONIZADO no ciclo engine-v620 (config única
    de layout, MB-2) NO MESMO commit daquela migração.
    v6.2.0 (REL-06.4): ADR-076 foi CANONIZADO no ciclo engine-v620 (safelog
    multi-processo Windows/NTFS, MB-3) NO MESMO commit daquela migração.
    v6.2.0 (REL-06/MB-5): ADR-077 foi CANONIZADO no ciclo engine-v620 (PROC-03,
    pesos do score de processo por fase × tipo de projeto na SSOT
    docs/scoring-engine.md) NO MESMO commit desta migração → o teste passa a
    usar ADR-078 (sem arquivo) como prova de que a faixa futura não-canonizada
    continua mordendo o gate (histórico 050 → 060 → 070 → 074 → 075 → 076 →
    077 → 078). O próximo bloco que canonizar o ADR-078 migrará esta sentinela
    para 079 no commit dele.
    """
    assert "078" not in LEGACY_LOGICAL_ADRS
    assert "078" not in physical_adrs()  # ainda inexistente (sem arquivo físico)
    md = tmp_path / "future.md"
    md.write_text("Conforme ADR-078 (próximo bloco).", encoding="utf-8")
    dangling = find_dangling_adrs([md], physical=physical_adrs())
    assert "078" in dangling


# ─────────────────────────────────────────────────────────────────────────────
# GAP-101 (v5.3.0 / MB-08) — FreezingArchRule: o freeze ENCOLHEU e não cresce
# ─────────────────────────────────────────────────────────────────────────────


def test_legacy_freeze_does_not_grow():
    """FreezingArchRule: o freeze atual é SUBCONJUNTO (estrito) do teto histórico
    v5.2.1 — ele só pode DIMINUIR rumo à minimalidade, nunca crescer. Histórico:
    20 → 16 na v5.3.0 (003/016/017/999 fora da árvore varrida) → **9 na v5.5.0**
    (REL-02.11: 005/006/007/009/011/013/018 canonizados fisicamente)."""
    assert LEGACY_LOGICAL_ADRS <= _LEGACY_FREEZE_CEILING_V521, (
        "freeze CRESCEU além do teto v5.2.1 — canonize o ADR ou re-baselinhe com "
        f"proveniência: {sorted(LEGACY_LOGICAL_ADRS - _LEGACY_FREEZE_CEILING_V521)}"
    )
    # Encolhimento real provado (subconjunto ESTRITO): 9 < 20.
    assert LEGACY_LOGICAL_ADRS < _LEGACY_FREEZE_CEILING_V521
    # v5.6.0 (RS-TE-002): baseline de burn-down — só pode DIMINUIR de 9.
    assert len(LEGACY_LOGICAL_ADRS) <= 9
    assert {"003", "016", "017", "999"}.isdisjoint(LEGACY_LOGICAL_ADRS)
    # v5.5.0: os 7 canonizados não podem voltar ao freeze (têm arquivo físico).
    assert {"005", "006", "007", "009", "011", "013", "018"}.isdisjoint(
        LEGACY_LOGICAL_ADRS
    )


def test_legacy_freeze_has_provenance():
    """v5.6.0 (REL-03.2/TS-03 — ADR-067): TODO ID baselineado tem proveniência
    documentada por item (origem + medição de citações + destino de burn-down).
    O frozenset deriva do dict — um ID sem justificativa é impossível por
    construção; aqui garantimos que a justificativa é SUBSTANTIVA (não stub) e
    que nenhum ID com arquivo físico permanece baselineado (burn-down real)."""
    assert set(LEGACY_LOGICAL_ADRS) == set(LEGACY_LOGICAL_ADR_PROVENANCE)
    for adr_id, reason in LEGACY_LOGICAL_ADR_PROVENANCE.items():
        assert re.fullmatch(r"\d{3}", adr_id), f"ID malformado no freeze: {adr_id!r}"
        assert len(reason) >= 60, f"proveniência de ADR-{adr_id} é stub: {reason!r}"
        assert "Destino:" in reason, f"proveniência de ADR-{adr_id} sem destino"
    # Burn-down real: ID que ganhou arquivo físico DEVE sair do freeze.
    ja_canonizados = LEGACY_LOGICAL_ADRS & physical_adrs()
    assert not ja_canonizados, (
        "IDs no freeze que JÁ têm arquivo físico (remova do baseline): "
        f"{sorted(ja_canonizados)}"
    )


def test_legacy_freeze_is_minimal_no_unused_ids():
    """Minimalidade (GAP-101): NENHUM ID do freeze é supérfluo — todo ID baselineado
    é de fato dívida real (`referenced − physical`) na árvore varrida. Sem isto, o
    freeze poderia mascarar dangling futuro (LACUNA-05T-01)."""
    files = collect_source_files()
    real_debt = collect_referenced_adrs(files) - physical_adrs()
    superfluous = LEGACY_LOGICAL_ADRS - real_debt
    assert not superfluous, (
        "IDs no freeze que NÃO são dívida real (remova-os — o freeze deve ser mínimo): "
        f"{sorted(superfluous)}"
    )


def test_shrunk_freeze_negative_control_still_bites(tmp_path):
    """O freeze encolhido NÃO cega o controle negativo: um ADR fora do freeze
    (ADR-900, sem arquivo) AINDA força canonização (gate bite). Prova que estreitar
    o freeze não tornou o gate vácuo."""
    assert "900" not in LEGACY_LOGICAL_ADRS
    md = tmp_path / "neg.md"
    md.write_text("Implementa ADR-900 (sintético, sem arquivo).", encoding="utf-8")
    dangling = find_dangling_adrs([md], physical=physical_adrs())
    assert dangling == {"900"}


def test_removed_id_now_bites_if_referenced(tmp_path):
    """Um ID REMOVIDO do freeze (ex.: ADR-999) que volte a ser referenciado-como-
    implementado SEM arquivo agora FALHA o gate (antes era mascarado) — prova que o
    encolhimento ENDURECEU a disciplina, não a afrouxou."""
    assert "999" not in LEGACY_LOGICAL_ADRS
    md = tmp_path / "ref999.md"
    md.write_text("Conforme ADR-999 (exemplo sem arquivo físico).", encoding="utf-8")
    dangling = find_dangling_adrs([md], physical=physical_adrs())
    assert "999" in dangling
