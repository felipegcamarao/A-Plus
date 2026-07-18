"""MB-07 (v5.2.0) — gate executável zero-poluição (GR-V52-02 / RS-RT-004 / ADR-040).

Monta um projeto-fixture end-to-end (scaffold #00-Brief → artefatos-de-fase nas
subpastas corretas + handoff + cross-projeto memory/safelog) e prova, via o scan
`find_phase_artifact_orphans`, que NENHUM artefato-de-fase vive fora de
`X/History-<slug>/` (memory/ e engine/safelog.jsonl corretamente isentos).

Inclui o CONTROLE NEGATIVO (um artefato plantado na raiz plana É detectado) —
sem ele, "0 órfãos" poderia significar apenas que o scan não acha nada.
"""
from __future__ import annotations

from pathlib import Path

import pytest

import helpers._paths as _paths_mod
from helpers import phase_dir, project_dir
from helpers._zero_poluicao import find_leaked_safelogs, find_phase_artifact_orphans

_SLUG = "fixture-roteamento"


@pytest.fixture
def fixture_repo(workspace_mock):
    """Workspace-fixture via a fábrica canônica `workspace_mock` (REL-03.3) —
    marker + cross-projeto (memory/, engine/safelog.jsonl) + scaffold do projeto.
    Este teste só adiciona os ARTEFATOS roteados (específicos do cenário)."""
    ws = workspace_mock(cross_project=True, scaffold=_SLUG)
    repo = ws.repo

    # Execução end-to-end: cada agente grava o artefato-de-fase na SUA subpasta.
    routed = {
        "00-brief": [f"context-{_SLUG}.md", f"handoff-00-brief-01-brainstorm-abc.json"],
        "01-brainstorm": [f"escopo-{_SLUG}.md", f"brainstorm-state-{_SLUG}.json"],
        "02-threat": [f"threat-model-report-{_SLUG}.md"],
        "03-plan": ["wbs-draft.json", "rs-adr-matrix.json", "gate-release.json"],
        "04-executor": [f"implementation-log-{_SLUG}.md"],
        "05-test": [f"test-report-{_SLUG}.md"],
        "06-security": [f"security-report-{_SLUG}.md"],
        "07-observability": ["observability-report.md"],
        "08-staff": [f"relatorio-staff-{_SLUG}.md"],
        "09-docs": ["docs-report.md"],
        "10-sentinel": [f"sentinel-report-{_SLUG}-2026-05-31.md"],
        "11-review": [f"review-report-{_SLUG}-2026-05-31.md"],
        "12-retrospective": [f"retrospective-{_SLUG}.md", f"MEMORY-updates-{_SLUG}.md"],
    }
    for fase, artefatos in routed.items():
        d = phase_dir(_SLUG, fase)
        for nome in artefatos:
            (d / nome).write_text(f"# {nome}", encoding="utf-8")
    # Sub-suíte do plano (00-INDEX + sub-planos) dentro da subpasta 03-Plan.
    plano = phase_dir(_SLUG, "03-plan") / f"plano-implementacao-{_SLUG}"
    plano.mkdir(parents=True, exist_ok=True)
    (plano / "00-INDEX.md").write_text("# index", encoding="utf-8")
    (plano / f"01-baseline-{_SLUG}.md").write_text("# sub-plano", encoding="utf-8")
    return repo


def test_fixture_routes_everything_under_history(fixture_repo):
    """GR-V52-02: scan da PASTA DO PROJETO retorna 0 artefatos-de-fase órfãos
    (tudo sob History-<slug>/)."""
    proj = project_dir(_SLUG)
    orphans = find_phase_artifact_orphans(proj)
    assert orphans == [], f"poluição detectada na pasta do projeto: {orphans}"


def test_repo_scan_exempts_crossproject(fixture_repo):
    """Scan do REPO inteiro: 0 órfãos. memory/ e engine/safelog.jsonl isentos
    (cross-projeto por design)."""
    orphans = find_phase_artifact_orphans(fixture_repo)
    assert orphans == [], f"poluição detectada no repo: {orphans}"
    # Sanidade: os recursos cross-projeto existem e NÃO foram flagrados.
    assert (fixture_repo / "memory" / "patterns.md").exists()
    assert (fixture_repo / "engine" / "safelog.jsonl").exists()


def test_project_root_contains_only_history(fixture_repo):
    """Opção B: a raiz da pasta do projeto contém APENAS History-<slug>/."""
    proj = project_dir(_SLUG)
    children = {p.name for p in proj.iterdir()}
    assert children == {f"History-{_SLUG}"}, f"raiz do projeto poluída: {children}"


def test_negative_control_flat_artifact_is_detected(fixture_repo):
    """CONTROLE NEGATIVO: um artefato-de-fase plantado na raiz plana do projeto
    (fora de History-<slug>/) DEVE ser detectado como órfão — prova que o scan
    de fato pega poluição (senão '0 órfãos' seria vácuo)."""
    proj = project_dir(_SLUG)
    leak = proj / f"context-{_SLUG}.md"  # vazamento: passaporte na raiz plana
    leak.write_text("# vazou", encoding="utf-8")
    orphans = find_phase_artifact_orphans(proj)
    assert leak in orphans, "scan FALHOU em detectar artefato-de-fase órfão na raiz plana"
    assert len(orphans) == 1


def test_safelog_in_project_is_detected_when_leaked(fixture_repo):
    """Se o gap #3 regredisse e um safelog.jsonl vazasse numa subpasta de FASE,
    ele NÃO é artefato-de-fase (não casa os padrões) — porém um artefato-de-fase
    plantado fora de History É pego. Garante que a allowlist não mascara poluição
    real (handoff plantado na raiz)."""
    proj = project_dir(_SLUG)
    leaked_handoff = proj / "handoff-04-executor-05-test-zzz.json"
    leaked_handoff.write_text("{}", encoding="utf-8")
    orphans = find_phase_artifact_orphans(proj)
    assert leaked_handoff in orphans


# ─────────────────────────────────────────────────────────────────────────────
# INFO-002 / GAP-NEW-097 (v5.2.1 / MB-04 / ADR-041): find_leaked_safelogs.
# Lógica INVERSA de find_phase_artifact_orphans — um safelog.jsonl sob
# History-<slug>/ é um LEAK (gap #3 regredido); engine/safelog.jsonl é isento.
# ─────────────────────────────────────────────────────────────────────────────


def test_leaked_safelog_under_history_is_detected(fixture_repo):
    """CONTROLE POSITIVO: um safelog.jsonl plantado numa subpasta de FASE
    (History-<slug>/<NN-Nome>-<slug>/) É detectado como leak — prova que o gate
    bite (failure-mode do gap #3)."""
    leaked = phase_dir(_SLUG, "00-brief") / "safelog.jsonl"
    leaked.write_text('{"run_id":"x"}\n', encoding="utf-8")
    leaks = find_leaked_safelogs(project_dir(_SLUG))
    assert leaked in leaks, "safelog vazado sob History- NÃO foi detectado"
    assert len(leaks) == 1


def test_clean_fixture_zero_leaks_engine_exempt(fixture_repo):
    """CONTROLE NEGATIVO: a fixture limpa (engine/safelog.jsonl cross-projeto
    presente) → 0 leaks. O safelog canônico sob engine/ NUNCA é falso-positivo."""
    leaks = find_leaked_safelogs(fixture_repo)
    assert leaks == [], f"falso-positivo de leak na fixture limpa: {leaks}"
    # Sanidade: o safelog canônico existe e está isento (componente 'engine').
    assert (fixture_repo / "engine" / "safelog.jsonl").exists()


def test_canonical_engine_safelog_never_leak(fixture_repo):
    """O safelog canônico cross-projeto (engine/safelog.jsonl) é isento mesmo quando
    o scan parte da raiz do repo (componente 'engine' ∈ exempt_dirs)."""
    leaks = find_leaked_safelogs(fixture_repo)
    engine_safelog = fixture_repo / "engine" / "safelog.jsonl"
    assert engine_safelog not in leaks


def test_real_repo_zero_leaked_safelogs():
    """ASSERÇÃO REAL-TREE (GR-V521-04): a árvore real do repo A+ AGENTS → 0 leaks.
    Passa porque o Bloco MB-03 (VULN-001) backfilou→validou→DELETOU os 3 debris.
    Prova que o gate auto-cobre o failure-mode do gap #3 na árvore real. NÃO usa a
    fixture (find_workspace_root real)."""
    aplus = _paths_mod.find_workspace_root() / "A+ AGENTS"
    leaks = find_leaked_safelogs(aplus)
    assert leaks == [], (
        "safelog(s) vazado(s) sob History-<slug>/ na árvore real "
        f"(VULN-001 deveria tê-los deletado): {[str(p) for p in leaks]}"
    )


# ─────────────────────────────────────────────────────────────────────────────
# LACUNA-05T-02 (v5.3.0 / MB-08 / RS-DOS-001): guard is_file() de
# find_leaked_safelogs. Um DIRETÓRIO homônimo (`safelog.jsonl/`) sob History-
# é casado por rglob mas DEVE ser ignorado (não é arquivo) — cobre a linha 162.
# ─────────────────────────────────────────────────────────────────────────────


def test_homonym_directory_named_safelog_jsonl_is_ignored(fixture_repo):
    """Um DIRETÓRIO chamado `safelog.jsonl` sob uma subpasta de FASE (History-<slug>/)
    NÃO é um leak: `find_leaked_safelogs` o IGNORA via guard `is_file()` (RS-DOS-001).

    `rglob('safelog.jsonl')` casa o diretório homônimo; sem o guard ele seria
    erroneamente reportado como leak. Exercita a linha defensiva (97%→100%)."""
    homonym_dir = phase_dir(_SLUG, "00-brief") / "safelog.jsonl"
    homonym_dir.mkdir(parents=True, exist_ok=True)
    # Sanidade: existe, casa o nome e NÃO é arquivo.
    assert homonym_dir.exists() and homonym_dir.is_dir()
    assert homonym_dir.name == "safelog.jsonl"

    leaks = find_leaked_safelogs(project_dir(_SLUG))
    assert homonym_dir not in leaks, "diretório homônimo foi tratado como leak (guard is_file faltou)"
    assert leaks == [], f"falso-positivo na presença de diretório homônimo: {leaks}"


def test_homonym_directory_does_not_mask_real_leak(fixture_repo):
    """Controle: com o diretório homônimo IGNORADO, um safelog.jsonl ARQUIVO real
    vazado sob History- AINDA é detectado (o guard não cega o gate)."""
    homonym_dir = phase_dir(_SLUG, "00-brief") / "safelog.jsonl"
    homonym_dir.mkdir(parents=True, exist_ok=True)
    real_leak = phase_dir(_SLUG, "01-brainstorm") / "safelog.jsonl"
    real_leak.write_text('{"run_id":"x"}\n', encoding="utf-8")

    leaks = find_leaked_safelogs(project_dir(_SLUG))
    assert real_leak in leaks
    assert homonym_dir not in leaks
    assert len(leaks) == 1
