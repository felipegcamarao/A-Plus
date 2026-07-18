"""Smoke tests do _paths.py — Block 1 Passo 1.2 (Pipeline A+ Evolução v3.0.0).

MB-02 (v5.0.0): estende a cobertura para os 8 novos resolvers da taxonomia
top-level (ADR-034/ADR-037), o warning de memória ausente (memory_dir_or_warn)
e um teste anti-hardcode (R-07). Os testes legados são preservados (R-01).
"""
import re
import warnings
from pathlib import Path

import pytest

import helpers._paths as _paths_mod
from helpers import (
    WorkspaceMarkerNotFound,
    adrs_dir,
    agents_dir,
    docs_dir,
    engine_dir,
    find_workspace_root,
    helpers_dir,
    history_dir,
    manual_dir,
    memory_dir,
    memory_dir_or_warn,
    pipeline_dir,
    templates_dir,
)
# NB: `tests_dir` é referenciado via `_paths_mod.tests_dir` (NÃO importado por
# nome) porque o nome começa com "test" e o pytest o coletaria como teste.


def test_find_workspace_root_returns_existing_dir():
    root = find_workspace_root()
    assert root.is_dir()
    assert (root / ".workspace-marker.json").is_file()


def test_memory_dir_exists():
    assert memory_dir().is_dir()


def test_pipeline_dir_exists():
    # MB-04: pipeline_dir() delega a agents_dir() (agents/ top-level). O 00-Brief
    # é o primeiro agente canônico, agora aninhado em agents/00-brief/ (pasta-por-agente).
    p = pipeline_dir()
    assert p.is_dir()
    assert (p / "00-brief" / "00-Brief-Agent.md").is_file()


def test_helpers_dir_exists():
    assert helpers_dir().is_dir()


def test_marker_not_found_raises(tmp_path):
    # `tmp_path` é um diretório isolado SEM `.workspace-marker.json` em nenhum
    # ancestral — cross-platform (Windows: sob o Temp do usuário; Linux: sob
    # /tmp). Antes usava-se `Path("C:/Windows")`: no Windows é ABSOLUTO e sobe
    # até `C:\` sem marker (ok), mas no Linux é RELATIVO — `.resolve()` o ancora
    # em `<cwd>/C:/Windows` e a subida encontra o marker da raiz do repo,
    # produzindo um falso negativo (DID NOT RAISE) no CI ubuntu.
    with pytest.raises(WorkspaceMarkerNotFound):
        find_workspace_root(start=tmp_path)


# ─────────────────────────────────────────────────────────────────────────────
# MB-02 (v5.0.0) — 8 novos resolvers da taxonomia top-level (ADR-034/ADR-037).
# F4 (v5.3.0/ADR-043): workspace self-contained — o marker vive na RAIZ de
# `A+ AGENTS`, então find_workspace_root() JÁ é a raiz lógica e os resolvers
# compõem direto a partir dela (WORKSPACE_SUBDIR == ""; segmento "A+ AGENTS"
# eliminado). Alvos absolutos resolvidos são IDÊNTICOS aos de antes da migração.
# ─────────────────────────────────────────────────────────────────────────────

# (resolver, segmentos relativos ao workspace root self-contained — pós-F4)
_NEW_RESOLVERS = [
    ("engine_dir", ("engine",)),
    ("agents_dir", ("History", "agents-v5.3.0")),  # arquivada pos-paridade em REL-04 C15 (ADR-072)
    ("tests_dir", ("tests",)),
    ("templates_dir", ("Templates",)),
    ("adrs_dir", ("ADRs",)),
    ("docs_dir", ("docs",)),
    ("history_dir", ("History",)),
    ("manual_dir", ("manual",)),
]


@pytest.mark.parametrize("resolver_name,segments", _NEW_RESOLVERS)
def test_new_resolver_uses_find_workspace_root(tmp_path, monkeypatch, resolver_name, segments):
    """Cada novo resolver resolve via find_workspace_root() (não path absoluto)
    e mapeia os segmentos esperados do layout self-contained pós-F4 (ADR-043)."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    resolver = getattr(_paths_mod, resolver_name)
    assert resolver() == tmp_path.joinpath(*segments)


def test_new_resolvers_point_at_existing_dirs():
    """Layout v5.0.0 (pós-MB-03): todos os 8 resolvers apontam para dirs
    existentes (engine/, tests/, memory/, manual/ promovidos/criados em MB-03)."""
    assert engine_dir().is_dir()
    assert agents_dir().is_dir()
    assert _paths_mod.tests_dir().is_dir()
    assert templates_dir().is_dir()
    assert adrs_dir().is_dir()
    assert docs_dir().is_dir()
    assert history_dir().is_dir()
    assert manual_dir().is_dir()  # criado em MB-03 (3.1); recebe o MANUAL em 3.6


def test_templates_dir_consolidated_no_husk():
    """MB-09/F8 (SEG-MIG-03, R-04): templates canônicos consolidados em
    `Templates/` — os 6 Templater + o `implementation-log.md` movido da husk
    `Agents Memory/templates/` (MB-09); a husk `Agents Memory/` não existe mais
    (zero cópia órfã de template)."""
    tdir = templates_dir()
    present = {p.name for p in tdir.glob("*.md")}
    expected = {
        "escopo.md",
        "passaporte.md",
        "retrospective.md",
        "sub-plano.md",
        "threat-model.md",
        "_VALIDATE_HOOKS.md",
        "implementation-log.md",
    }
    assert expected <= present, f"templates ausentes em {tdir}: {expected - present}"
    assert not (tdir.parent / "Agents Memory").exists(), (
        "husk 'Agents Memory/' deveria ter sido removida em MB-09 (R-04 zero-órfã)"
    )


def test_pipeline_dir_delegates_to_agents_dir():
    """MB-04: pipeline_dir() é delegação documentada de agents_dir() (mesmo path agents/)."""
    assert pipeline_dir() == agents_dir()
    assert agents_dir().name == "agents-v5.3.0"


# ─────────────────────────────────────────────────────────────────────────────
# MB-04 (v5.0.0) — taxonomia pasta-por-agente: agents/NN-<nome>/ (numeração ATUAL).
# Orquestradores em agents/NN-<nome>/NN-Nome-Agent.md; subagentes aninhados no pai;
# zero .prompt.md (07/09 -> .md). GR-50-04 / SEG-MIG-02.
# ─────────────────────────────────────────────────────────────────────────────

# MB-05 (ADR-035): cauda renumerada LINEAR (número = posição de execução).
# Identidade preservada (número muda, agente não): 07-observability (era 11),
# 08-staff (era 07), 09-docs (era 12), 10-sentinel (era 09), 11-review (era 10),
# 12-retrospective (era 08). Faixa 00-06 + subagentes 01a-e estáveis.
_ORCHESTRATORS = {
    "00-brief": "00-Brief-Agent.md",
    "01-brainstorm": "01-Brainstorm-Agent.md",
    "02-threat": "02-Threat-Agent.md",
    "03-plan": "03-Plan-Agent.md",
    "04-executor": "04-Executor-Agent.md",
    "05-test": "05-Test-Agent.md",
    "06-security": "06-Security-Agent.md",
    "07-observability": "07-Observability-Agent.md",
    "08-staff": "08-Staff-Agent.md",
    "09-docs": "09-Docs-Agent.md",
    "10-sentinel": "10-Sentinel-Agent.md",
    "11-review": "11-Review-Agent.md",
    "12-retrospective": "12-Retrospective-Agent.md",
}
_SUBAGENTS = {
    "01-brainstorm": ["01a-captura.md", "01b-deep-dive.md", "01c-pesquisa.md",
                      "01d-refinamento.md", "01e-entregavel.md"],
    "02-threat": ["02a-stride.md", "02b-owasp.md", "02c-dread.md", "02d-rs-consolidation.md"],
    "03-plan": ["03a-wbs.md", "03b-rs-adr-matrix.md", "03c-gate-release.md"],
    "10-sentinel": ["10a-inventario.md", "10b-web-search.md", "10c-gap-analysis.md",
                    "10d-score-dim27.md"],
}


def test_agents_dir_exists():
    """MB-04 (4.1/SEG-MIG-02): agents/ top-level existe e resolve via marker (R-07).
    F4/ADR-043: workspace self-contained — agents_dir() == root/'agents' (sem segmento)."""
    assert agents_dir().is_dir()
    assert agents_dir() == find_workspace_root() / "History" / "agents-v5.3.0"


@pytest.mark.parametrize("folder,fname", sorted(_ORCHESTRATORS.items()))
def test_agents_orchestrator_files_exist(folder, fname):
    """MB-04 (4.2/GR-50-04): cada orquestrador NN reside em agents/NN-<nome>/."""
    assert (agents_dir() / folder / fname).is_file(), f"{folder}/{fname} ausente"


@pytest.mark.parametrize(
    "parent,sub",
    [(p, s) for p, subs in sorted(_SUBAGENTS.items()) for s in subs],
)
def test_subagents_nested_under_parent(parent, sub):
    """MB-04 (4.3/GR-50-04): subagentes vivem DENTRO da pasta do orquestrador-pai."""
    assert (agents_dir() / parent / sub).is_file(), f"{parent}/{sub} ausente"


def test_no_prompt_md_extension():
    """MB-04 (4.4/GR-50-04): zero arquivos *.prompt.md sob agents_dir() (07/09 -> .md)."""
    offenders = sorted(str(p) for p in agents_dir().rglob("*.prompt.md"))
    assert offenders == [], f".prompt.md remanescente em agents/: {offenders}"


# ── Warning explícito de memória ausente (ADR-037 — mata fallback silencioso) ──

def test_memory_dir_warns_when_memory_missing(tmp_path, monkeypatch):
    """memory_dir_or_warn() emite RuntimeWarning quando a pasta de memória
    está ausente, mas RETORNA o mesmo Path de memory_dir() (degradação graciosa)."""
    (tmp_path / ".workspace-marker.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    expected = tmp_path / "memory"  # F4/ADR-043: self-contained (sem segmento "A+ AGENTS")
    assert not expected.exists()
    with pytest.warns(RuntimeWarning, match="ausente"):
        result = _paths_mod.memory_dir_or_warn()
    assert result == expected


def test_memory_dir_present_no_warning(tmp_path, monkeypatch):
    """Caminho feliz: memória presente → memory_dir_or_warn() é silencioso."""
    md = tmp_path / "memory"  # F4/ADR-043: self-contained
    md.mkdir(parents=True)
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)  # qualquer RuntimeWarning → falha
        result = _paths_mod.memory_dir_or_warn()
    assert result == md


# ── Anti-hardcode (R-07): _paths.py não contém path absoluto de drive ──

def test_paths_source_has_no_hardcoded_vscode_path():
    """_paths.py é a SSOT e resolve via marker — nunca path absoluto hardcoded.

    Cobre TAMBÉM os 4 novos resolvers de roteamento (project_dir/
    project_history_dir/phase_dir/safelog_dir) — vivem no mesmo arquivo (R-07).
    """
    src = Path(_paths_mod.__file__).read_text(encoding="utf-8").lower()
    assert "c:/vs code" not in src
    assert "c:\\vs code" not in src


# ── F4 (v5.3.0/ADR-043): workspace self-contained — WORKSPACE_SUBDIR + _aplus_root ──

def test_workspace_subdir_is_empty_self_contained():
    """ADR-043: o marker vive na RAIZ de A+ AGENTS, logo WORKSPACE_SUBDIR == ""
    (segmento eliminado). Trava de regressão: reintroduzir o literal 'A+ AGENTS'
    como segmento quebraria a resolução self-contained (RS-RT-002)."""
    assert _paths_mod.WORKSPACE_SUBDIR == ""


def test_aplus_root_equals_find_workspace_root(tmp_path, monkeypatch):
    """_aplus_root() (SSOT de composição) == find_workspace_root() quando o
    workspace é self-contained — alvos absolutos IDÊNTICOS aos de antes da
    migração (NOTA-CHAVE R-01 / sem duplicar segmento 'A+ AGENTS')."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    assert _paths_mod._aplus_root() == tmp_path


def test_no_aplus_segment_literal_in_runtime_resolvers():
    """R-07/ADR-043: zero composição de Path com o segmento literal 'A+ AGENTS'
    em _paths.py. O segmento agora vem de WORKSPACE_SUBDIR (parametrizado), nunca
    hardcoded nos resolvers. Detecta o idioma de composição `/ "A+ AGENTS"`
    (que não aparece em docstrings/comentários de prosa)."""
    src = Path(_paths_mod.__file__).read_text(encoding="utf-8")
    compose_re = re.compile(r"/\s*[\"']A\+ AGENTS[\"']")
    offenders = compose_re.findall(src)
    assert offenders == [], f"composição com segmento 'A+ AGENTS' hardcoded: {offenders}"


# ─────────────────────────────────────────────────────────────────────────────
# MB-02 (v5.2.0) — resolvers de ROTEAMENTO POR PROJETO/FASE (ADR-040/ADR-041).
# project_dir / project_history_dir / phase_dir / safelog_dir + PHASE_LABELS +
# sanitização de slug (anti path-traversal RS-RT-001). Fiscaliza GR-V52-03.
# ─────────────────────────────────────────────────────────────────────────────

from helpers import (  # noqa: E402  (import agrupado com os demais de helpers)
    PHASE_LABELS,
    phase_dir,
    project_dir,
    project_history_dir,
    safelog_dir,
)

# id-do-agente → Nome capitalizado esperado (Opção A naming). SSOT em _paths.
_EXPECTED_PHASE_LABELS = {
    "00-brief": "00-Brief",
    "01-brainstorm": "01-Brainstorm",
    "02-threat": "02-Threat",
    "03-plan": "03-Plan",
    "04-executor": "04-Executor",
    "05-test": "05-Test",
    "06-security": "06-Security",
    "07-observability": "07-Observability",
    "08-staff": "08-Staff",
    "09-docs": "09-Docs",
    "10-sentinel": "10-Sentinel",
    "11-review": "11-Review",
    "12-retrospective": "12-Retrospective",
}


def test_phase_labels_completa():
    """PHASE_LABELS é a SSOT do naming NN-Nome (Opção A): 13 entradas 00..12,
    todas capitalizadas e estáveis."""
    assert PHASE_LABELS == _EXPECTED_PHASE_LABELS
    assert len(PHASE_LABELS) == 13


def test_project_dir_resolves(tmp_path, monkeypatch):
    """project_dir(slug) resolve via find_workspace_root() — A+ AGENTS/<slug>
    (sem path absoluto hardcoded — R-07)."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    assert project_dir("meu-projeto") == tmp_path / "meu-projeto"  # F4/ADR-043 self-contained


def test_project_history_dir_resolves(tmp_path, monkeypatch):
    """project_history_dir(slug) deriva de project_dir → History-<slug>."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    assert (
        project_history_dir("meu-projeto")
        == tmp_path / "meu-projeto" / "History-meu-projeto"  # F4/ADR-043 self-contained
    )


def test_phase_dir_resolves(tmp_path, monkeypatch):
    """phase_dir(slug, fase) compõe History-<slug>/<NN-Nome>-<slug> via PHASE_LABELS.
    Aceita id-do-agente e Nome capitalizado (normalização case-insensitive)."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    base = tmp_path / "meu-projeto" / "History-meu-projeto"  # F4/ADR-043 self-contained
    assert phase_dir("meu-projeto", "04-executor") == base / "04-Executor-meu-projeto"
    # Forma capitalizada equivalente resolve para o MESMO destino.
    assert phase_dir("meu-projeto", "08-Staff") == phase_dir("meu-projeto", "08-staff")
    assert phase_dir("meu-projeto", "08-staff") == base / "08-Staff-meu-projeto"


@pytest.mark.parametrize("fase_label", sorted(_EXPECTED_PHASE_LABELS))
def test_phase_dir_resolves_all_phases(tmp_path, monkeypatch, fase_label):
    """Todas as 13 fases resolvem para a subpasta capitalizada correta."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    expected_name = f"{_EXPECTED_PHASE_LABELS[fase_label]}-meu-projeto"
    assert phase_dir("meu-projeto", fase_label).name == expected_name


@pytest.mark.parametrize("bad_slug", ["..", "../etc", "a/b", "..\\win", "UPPER", "", "x"])
def test_phase_dir_rejects_traversal_slug(bad_slug):
    """RS-RT-001: slug com path-traversal / fora de ^[a-z0-9-]+$ / curto demais
    levanta ValueError ANTES de compor a pasta (defesa na fronteira da SSOT)."""
    with pytest.raises(ValueError):
        phase_dir(bad_slug, "00-brief")


@pytest.mark.parametrize("resolver", [project_dir, project_history_dir])
def test_project_resolvers_reject_traversal_slug(resolver):
    """project_dir/project_history_dir também sanitizam o slug (RS-RT-001)."""
    with pytest.raises(ValueError):
        resolver("..")


def test_phase_dir_rejects_unknown_label():
    """fase_label fora de PHASE_LABELS é rejeitado com erro explícito (ADR-040)."""
    with pytest.raises(ValueError, match="fase_label desconhecido"):
        phase_dir("meu-projeto", "99-bogus")


def test_safelog_dir_resolves_engine(tmp_path, monkeypatch):
    """safelog_dir() → engine_dir() (DIRETÓRIO cross-projeto — ADR-041).
    NÃO é a pasta do projeto (distinção inviolável)."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    assert safelog_dir() == tmp_path / "engine"  # F4/ADR-043 self-contained
    assert safelog_dir() == engine_dir()


def test_routing_resolvers_are_pure_no_mkdir(tmp_path, monkeypatch):
    """Resolvers de roteamento são PUROS: não criam diretório (mkdir fica no #00-Brief)."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    p = phase_dir("meu-projeto", "00-brief")
    assert not p.exists()
    assert not project_dir("meu-projeto").exists()


# ─────────────────────────────────────────────────────────────────────────────
# MB-04 (v5.2.0) — scaffold idempotente do #00-Brief (ensure_project_scaffold).
# Opção B: raiz do projeto contém APENAS History-<slug>/; subpastas 00..12 criadas.
# Fiscaliza GR-V52-06 (parte scaffold).
# ─────────────────────────────────────────────────────────────────────────────

from helpers import ensure_project_scaffold  # noqa: E402


def test_ensure_project_scaffold_creates_history_and_13_phases(tmp_path, monkeypatch):
    """#00-Brief scaffold: cria History-<slug>/ + 13 subpastas de fase (00..12)."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    created = ensure_project_scaffold("meu-projeto")
    hist = tmp_path / "meu-projeto" / "History-meu-projeto"  # F4/ADR-043 self-contained
    assert hist.is_dir()
    assert len(created) == 13
    for fase_id, label in _EXPECTED_PHASE_LABELS.items():
        d = hist / f"{label}-meu-projeto"
        assert d.is_dir(), f"subpasta de fase ausente: {d}"
        assert created[fase_id] == d


def test_ensure_project_scaffold_root_contains_only_history(tmp_path, monkeypatch):
    """Opção B: a raiz da pasta do projeto contém APENAS History-<slug>/
    (nada vivo na raiz)."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    ensure_project_scaffold("meu-projeto")
    proj = tmp_path / "meu-projeto"  # F4/ADR-043 self-contained
    children = {p.name for p in proj.iterdir()}
    assert children == {"History-meu-projeto"}, f"raiz do projeto poluída: {children}"


def test_ensure_project_scaffold_idempotent(tmp_path, monkeypatch):
    """Re-execução do scaffold NÃO duplica nem falha (mkdir exist_ok=True)."""
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: tmp_path)
    first = ensure_project_scaffold("meu-projeto")
    # cria um artefato dentro de uma subpasta para garantir que o re-run o preserva
    sentinel = first["04-executor"] / "implementation-log-meu-projeto.md"
    sentinel.write_text("x", encoding="utf-8")
    second = ensure_project_scaffold("meu-projeto")  # idempotente
    assert first == second
    assert sentinel.exists(), "re-run do scaffold não pode apagar artefatos existentes"


def test_ensure_project_scaffold_rejects_traversal_slug():
    """RS-RT-001: scaffold valida o slug antes de criar qualquer pasta."""
    with pytest.raises(ValueError):
        ensure_project_scaffold("..")
