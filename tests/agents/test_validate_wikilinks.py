"""Suíte canônica de testes para `helpers/_validate_wikilinks.py` (ADR-033 / RS-PA-011 / GR-45-06).

13 cenários: resolução cross-pasta (ADR/sub-plano/memory/pipeline), broken, modo
--staged (subprocess mockado), modo --scope=new (baseline R-06), case sensitivity,
whitespace, fenced/inline code ignorados, performance 1000 arquivos <3s, arquivo vazio.

Todos os testes usam `tmp_path` — isolamento total; zero side-effect no workspace.
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import pytest

import helpers._validate_wikilinks as vw
from helpers._validate_wikilinks import (
    ValidationReport,
    Wikilink,
    parse_wikilinks,
    resolve_wikilink,
    validate_workspace,
)


def _make_vault(tmp_path: Path) -> Path:
    (tmp_path / "ADRs").mkdir()
    (tmp_path / "ADRs" / "ADR-014-test.md").write_text("# ADR-014", encoding="utf-8")
    (tmp_path / "ADRs" / "ADR-031-test.md").write_text("# ADR-031", encoding="utf-8")
    # Segmento de agentes derivado da SSOT do resolver (_AGENTS_SEG) — pós-C15
    # (ADR-072) ele aponta p/ o arquivamento History/agents-v5.3.0 e a fixture segue.
    agents_seg = tmp_path / vw._AGENTS_SEG
    agents_seg.mkdir(parents=True)
    (agents_seg / "10-Sentinel-Agent.md").write_text("# Sentinel", encoding="utf-8")
    sub = tmp_path / "plano-implementacao-test"
    sub.mkdir()
    (sub / "12-obsidian-wikilinks.md").write_text("# Bloco 12", encoding="utf-8")
    mem = tmp_path / "memory"
    mem.mkdir(parents=True)
    (mem / "rs-log.md").write_text("## RS-PA-011\nCI roda --all.\n", encoding="utf-8")
    (mem / "workflows.md").write_text("### WF-17 wikilinks canonical\n", encoding="utf-8")
    return tmp_path


def test_resolve_adr_existing(tmp_path):
    vault = _make_vault(tmp_path)
    roots = vw._search_roots(vault)
    p = resolve_wikilink("ADR-014", roots)
    assert p is not None and p.name == "ADR-014-test.md"


def test_resolve_subplan(tmp_path):
    vault = _make_vault(tmp_path)
    roots = vw._search_roots(vault)
    p = resolve_wikilink("12-obsidian-wikilinks", roots)
    assert p is not None and p.name == "12-obsidian-wikilinks.md"


def test_resolve_memory_entry(tmp_path):
    vault = _make_vault(tmp_path)
    roots = vw._search_roots(vault)
    p = resolve_wikilink("RS-PA-011", roots)
    assert p is not None and p.name == "rs-log.md"


def test_resolve_pipeline_agent(tmp_path):
    vault = _make_vault(tmp_path)
    roots = vw._search_roots(vault)
    p = resolve_wikilink("10-Sentinel-Agent", roots)
    assert p is not None and p.name == "10-Sentinel-Agent.md"


def test_broken_wikilink_returns_error(tmp_path):
    vault = _make_vault(tmp_path)
    (vault / "test.md").write_text("Ver [[NAO-EXISTE-XYZ]] aqui.\n", encoding="utf-8")
    report = validate_workspace("all", vault)
    assert isinstance(report, ValidationReport)
    targets = [b.target for b in report.broken]
    assert "NAO-EXISTE-XYZ" in targets
    bad = next(b for b in report.broken if b.target == "NAO-EXISTE-XYZ")
    assert bad.line == 1 and bad.file.name == "test.md"


def test_staged_mode_reads_git_diff(monkeypatch, tmp_path):
    vault = _make_vault(tmp_path)

    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(
            args=args,
            returncode=0,
            stdout="ADRs/ADR-031-test.md\nREADME.md\nimage.png\n",
            stderr="",
        )

    monkeypatch.setattr(vw.subprocess, "run", fake_run)
    staged = vw._get_staged_md_files(vault)
    names = sorted(p.name for p in staged)
    assert names == ["ADR-031-test.md", "README.md"]  # image.png filtrado


def test_scope_new_ignores_baseline(tmp_path):
    (tmp_path / "ADRs").mkdir()
    (tmp_path / "ADRs" / "ADR-014-legacy.md").write_text("Ver [[BROKEN]] legado.\n", encoding="utf-8")
    drafts = tmp_path / "ADRs" / "_drafts"
    drafts.mkdir()
    (drafts / "novo.md").write_text("Ver [[BROKEN]] novo.\n", encoding="utf-8")
    mem = tmp_path / "memory"
    mem.mkdir(parents=True)
    (mem / "wikilinks-baseline.txt").write_text("ADRs/ADR-014-legacy.md\n", encoding="utf-8")

    report = validate_workspace("new", tmp_path)
    files_broken = {b.file.name for b in report.broken}
    assert "novo.md" in files_broken
    assert "ADR-014-legacy.md" not in files_broken  # ignorado (baseline — R-06)


def test_case_sensitivity_default(tmp_path):
    vault = _make_vault(tmp_path)
    roots = vw._search_roots(vault)
    assert resolve_wikilink("ADR-014", roots) is not None
    assert resolve_wikilink("adr-014", roots) is None  # case mismatch (canônico)


def test_whitespace_handling(tmp_path):
    f = tmp_path / "ws.md"
    f.write_text("Ver [[ ADR-031 ]] com espacos.\n", encoding="utf-8")
    wls = parse_wikilinks(f)
    assert len(wls) == 1 and wls[0].target == "ADR-031"


def test_fenced_code_blocks_ignored(tmp_path):
    f = tmp_path / "fenced.md"
    f.write_text("[[FORA]]\n\n```\nexemplo [[DENTRO]] no bloco\n```\n", encoding="utf-8")
    targets = [w.target for w in parse_wikilinks(f)]
    assert targets == ["FORA"]


def test_inline_code_ignored(tmp_path):
    f = tmp_path / "inline.md"
    f.write_text("Veja `[[INTERNAL]]` e tambem [[REAL-WIKILINK]] aqui.\n", encoding="utf-8")
    targets = [w.target for w in parse_wikilinks(f)]
    assert targets == ["REAL-WIKILINK"]


def _build_1000_file_vault(tmp_path: Path) -> Path:
    """Monta um vault com 1000 .md citando o mesmo ADR (corpus de escala)."""
    (tmp_path / "ADRs").mkdir()
    (tmp_path / "ADRs" / "ADR-031-ref.md").write_text("# ref", encoding="utf-8")
    for i in range(1000):
        (tmp_path / f"file_{i}.md").write_text("Ver [[ADR-031]].\n", encoding="utf-8")
    return tmp_path


def test_scale_1000_files_functional(tmp_path):
    """OBS-02/GAP-103 — asserção FUNCIONAL (no GATE de release): em escala de 1000
    arquivos, 0 wikilinks quebrados. SEM asserção de tempo (a métrica de TEMPO
    vive em `test_perf_1000_files_timing`, marcada `perf`, FORA do exit de release).
    """
    vault = _build_1000_file_vault(tmp_path)
    report = validate_workspace("all", vault)
    assert report.broken == [], report.broken[:3]
    assert report.files_scanned >= 1000  # corpus de escala realmente varrido


@pytest.mark.perf
def test_perf_1000_files_timing(tmp_path):
    """OBS-02/GAP-103 — harness de PERFORMANCE (marcado `perf`, deselecionado do
    gate por `-m "not perf"`). Preserva a detecção de blow-up O(n^2): se a
    resolução voltasse a ser quadrática, o cap de 5.0s mordería. Esta asserção de
    TEMPO NÃO afeta o exit-code de release — elimina o falso-negativo flaky que
    poluía o gate (visto 3.03-4.43s sob carga concorrente; verde isolado/idle).
    Rode sob demanda: `pytest -m perf`.
    """
    vault = _build_1000_file_vault(tmp_path)
    start = time.perf_counter()
    report = validate_workspace("all", vault)
    elapsed = time.perf_counter() - start
    assert report.broken == []
    assert elapsed < 5.0, f"performance: {elapsed:.2f}s >= 5s (regressão O(n^2)?)"


def test_empty_md_file(tmp_path):
    f = tmp_path / "empty.md"
    f.write_text("", encoding="utf-8")
    assert parse_wikilinks(f) == []


# ─────────────────────────────────────────────────────────────────────────────
# GAP-102 (v5.3.0 / MB-08) — G-b lint: wikilink de ADR BARE na prosa fora de backtick.
# Controle NEGATIVO (lint morde) + exceção ADR-033 (ADRs/ isentos, INV-033-01).
# ─────────────────────────────────────────────────────────────────────────────


def test_gb_lint_bites_bare_adr_in_prose(tmp_path):
    """CONTROLE NEGATIVO (lint MORDE): um [[ADR-NNN]] bare na prosa (fora de backtick)
    de um arquivo NÃO-ADR é reportado como violação — prova que o gate não é vácuo."""
    doc = tmp_path / "agents" / "00-Brief-Agent.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("Conforme [[ADR-031]] o roteamento é por fase.\n", encoding="utf-8")
    violations = vw.lint_bare_adr_wikilinks([doc])
    assert len(violations) == 1
    assert violations[0].raw == "[[ADR-031]]"
    assert violations[0].line == 1


def test_gb_lint_ignores_backticked_adr(tmp_path):
    """Wikilink de ADR em INLINE-CODE/backtick é OK (não viola) — a disciplina
    correta. Também ignora fenced code."""
    doc = tmp_path / "memory" / "workflows.md"
    doc.parent.mkdir(parents=True)
    doc.write_text(
        "Use `[[ADR-031]]` em backtick.\n\n```\nexemplo [[ADR-032]] no bloco\n```\n",
        encoding="utf-8",
    )
    assert vw.lint_bare_adr_wikilinks([doc]) == []


def test_gb_lint_respects_adr033_exception(tmp_path):
    """EXCEÇÃO ADR-033 / INV-033-01: arquivos sob `ADRs/` usam [[ADR-NNN]] bare por
    design (lente Obsidian) — o lint NÃO os fiscaliza."""
    adr = tmp_path / "ADRs" / "ADR-040-routing.md"
    adr.parent.mkdir(parents=True)
    adr.write_text("Este ADR relaciona-se a [[ADR-041]] e [[ADR-042]].\n", encoding="utf-8")
    assert vw.lint_bare_adr_wikilinks([adr]) == []


def test_gb_lint_only_targets_adr_wikilinks(tmp_path):
    """O lint G-b mira SÓ wikilinks de ADR — wikilinks não-ADR bare (ex.: [[WF-17]],
    [[10-Sentinel-Agent]]) NÃO são fiscalizados por esta regra (escopo do antipadrão)."""
    doc = tmp_path / "agents" / "x.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("Ver [[WF-17]] e [[10-Sentinel-Agent]] (não-ADR, não mordem G-b).\n", encoding="utf-8")
    assert vw.lint_bare_adr_wikilinks([doc]) == []


def test_gb_lint_text_helper_line_numbers(tmp_path):
    """O helper PURO reporta a LINHA correta da violação (mascaramento preserva linhas)."""
    text = "linha 1 ok\n```\n[[ADR-033]] dentro de fence (linha 3)\n```\nlinha 5 com [[ADR-031]] bare\n"
    violations = vw.lint_bare_adr_wikilinks_in_text(text, file=tmp_path / "f.md")
    assert len(violations) == 1
    assert violations[0].line == 5
    assert violations[0].raw == "[[ADR-031]]"


def test_gb_lint_respects_obsidian_dashboard_lens(tmp_path):
    """EXCEÇÃO de LENTE Obsidian: um arquivo `tipo: dashboard` no frontmatter (view
    read-only Dataview, ex.: _DASHBOARD.md) usa [[ADR-NNN]] bare POR DESIGN — mesma
    justificativa da exceção ADR-033 — e NÃO é fiscalizado pelo lint G-b."""
    dash = tmp_path / "agents" / "_DASHBOARD.md"
    dash.parent.mkdir(parents=True)
    dash.write_text(
        "---\ntipo: dashboard\natualizado_em: 2026-06-02\n---\n\n"
        "Memória SSOT — Obsidian é LENTE ([[ADR-032]] e [[ADR-033|alias]]).\n",
        encoding="utf-8",
    )
    assert vw.lint_bare_adr_wikilinks([dash]) == []


def test_gb_lint_real_tree_is_clean():
    """A árvore real do workspace (varrida) não tem [[ADR-NNN]] bare na prosa fora de
    backtick (a disciplina crônica foi mantida). G-b passa no estado atual."""
    root = vw._default_workspace_root()
    files = vw._iter_workspace_md(root)
    violations = vw.lint_bare_adr_wikilinks(files)
    assert violations == [], (
        "wikilink de ADR bare na prosa (use backtick — exceção só p/ ADRs/): "
        + "; ".join(f"{v.file}:{v.line} {v.raw}" for v in violations[:5])
    )


def test_gb_lint_cli_returns_1_on_violation(tmp_path, capsys):
    """CLI `--lint-bare-adr`: retorna exit-code 1 quando há violação (gate de CI)."""
    mem = tmp_path / "memory"
    mem.mkdir()
    (mem / "notes.md").write_text("Conforme [[ADR-031]] na prosa.\n", encoding="utf-8")
    rc = vw.main(["--lint-bare-adr", "--workspace-root", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 1
    assert "G-b lint" in out and "[[ADR-031]]" in out


def test_gb_lint_cli_returns_0_when_clean(tmp_path, capsys):
    """CLI `--lint-bare-adr`: retorna exit-code 0 quando não há bare ADR na prosa."""
    mem = tmp_path / "memory"
    mem.mkdir()
    (mem / "notes.md").write_text("Tudo em backtick: `[[ADR-031]]`.\n", encoding="utf-8")
    adrs = tmp_path / "ADRs"
    adrs.mkdir()
    (adrs / "ADR-031-x.md").write_text("Relaciona [[ADR-032]] (ADRs/ isento).\n", encoding="utf-8")
    rc = vw.main(["--lint-bare-adr", "--workspace-root", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "OK" in out
