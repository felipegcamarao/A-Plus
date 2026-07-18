"""REL-04.4 C12 (ADR-069) — camada de roteamento v6 coexistindo com a leitura v5.

Prova que:
- a camada LEGADA (`phase_dir`, 13 fases v5) continua resolvendo o layout real
  dos projetos v5 (`History-<slug>/08-Staff-<slug>/`) — compat de leitura
  preservada (condição REL-04.4);
- a camada v6 (`phase_dir_v6`, 7 fases) roteia artefatos de ciclo v6;
- as duas camadas são consistentes com as SSOTs (`cycle_state.PHASE_SEQUENCE_V6`);
- a fronteira de vocabulário é limpa (nomes v6 conhecidos; desconhecidos falham).
"""
from __future__ import annotations

import helpers._paths as p
from schemas.cycle_state import PHASE_SEQUENCE_V6


# ── camada legada v5 (leitura) ─────────────────────────────────────────

def test_legacy_v5_layout_resolves(tmp_path, monkeypatch):
    """Um artefato v5 em `History-<slug>/08-Staff-<slug>/` é resolvido pela
    camada legada — protege Slides/Videos/safetrip."""
    monkeypatch.setattr(p, "find_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(p, "_aplus_root", lambda: tmp_path)
    d = p.phase_dir("meu-projeto", "08-staff")
    assert d.name == "08-Staff-meu-projeto"
    assert d.parent.name == "History-meu-projeto"
    # legacy_phase_dir é o alias explícito (mesma resolução)
    assert p.legacy_phase_dir("meu-projeto", "08-Staff") == d


def test_legacy_still_has_13_phases():
    assert len(p.PHASE_LABELS) == 13
    assert "12-retrospective" in p.PHASE_LABELS


# ── camada v6 (escrita) ────────────────────────────────────────────────

def test_v6_layout_resolves_by_short_name(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "find_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(p, "_aplus_root", lambda: tmp_path)
    d = p.phase_dir_v6("piloto", "spec")
    assert d.name == "01-Spec-piloto"
    assert d.parent.name == "History-piloto"
    # aceita também o id NN-nome e o Nome capitalizado
    assert p.phase_dir_v6("piloto", "01-spec") == d
    assert p.phase_dir_v6("piloto", "01-Spec") == d


def test_v6_has_7_phases_aligned_with_cycle_state():
    assert len(p.PHASE_LABELS_V6) == 7
    # cada fase do orquestrador mapeia para um label v6 conhecido
    assert set(p._V6_PHASE_TO_LABEL) == set(PHASE_SEQUENCE_V6)
    for fase in PHASE_SEQUENCE_V6:
        label_key = p._V6_PHASE_TO_LABEL[fase]
        assert label_key in p.PHASE_LABELS_V6


def test_v6_unknown_phase_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "find_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(p, "_aplus_root", lambda: tmp_path)
    import pytest
    with pytest.raises(ValueError):
        p.phase_dir_v6("piloto", "fase-inexistente")


def test_v6_scaffold_creates_7_dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "find_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(p, "_aplus_root", lambda: tmp_path)
    created = p.ensure_project_scaffold_v6("piloto")
    assert len(created) == 7
    for d in created.values():
        assert d.is_dir()


# ── fronteira: as duas camadas não colidem ─────────────────────────────

def test_layers_are_distinct_vocabularies():
    """Os números v6 (01..07 = posição na sequência de 7) e v5 (00..12) têm
    significados distintos; nenhuma confusão de escrita/leitura."""
    # v6 '04-execute' != v5 '04-executor'
    assert "04-execute" in p.PHASE_LABELS_V6
    assert "04-executor" in p.PHASE_LABELS
    assert p.PHASE_LABELS_V6["04-execute"] == "04-Execute"
    assert p.PHASE_LABELS["04-executor"] == "04-Executor"


def test_write_path_modules_do_not_import_legacy_phase_labels():
    """Fronteira (INV-069-01, zero-órfã): os módulos de ESCRITA v6 (cycle_state,
    _cycle_gate) NÃO importam a camada legada `PHASE_LABELS` (13 v5) para seu
    namespace — usam a SSOT v6 (`PHASE_SEQUENCE_V6` / `PHASE_LABELS_V6`).

    Checa o BINDING real (não menções em docstring): nenhum dos módulos deve ter
    `PHASE_LABELS` ligado em seu namespace, e o código executável não deve
    acessá-lo por atributo."""
    import ast
    import inspect
    from helpers import _cycle_gate
    from schemas import cycle_state

    for mod in (_cycle_gate, cycle_state):
        assert not hasattr(mod, "PHASE_LABELS"), (
            f"{mod.__name__} importou a camada legada PHASE_LABELS"
        )
        # AST: nenhuma referência ao NOME PHASE_LABELS no código (ignora strings/docstrings)
        tree = ast.parse(inspect.getsource(mod))
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert "PHASE_LABELS" not in names and "PHASE_LABELS" not in attrs, (
            f"{mod.__name__} referencia o identificador PHASE_LABELS no código"
        )
