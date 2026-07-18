"""Testes do gate inter-bloco `is_block_complete` (Pipeline A+ v3.1.0 — Passo 3.4).

Cobre o requisito GAP-NEW-021: "Bloco N+1 só inicia após N marcado ✅".
"""
from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest

from _context_loader import is_block_complete


def _write_log(path: Path, frontmatter: str) -> None:
    """Escreve um arquivo .md com frontmatter YAML estruturado."""
    path.write_text(f"---\n{frontmatter}---\n\n# Implementation Log (test)\n",
                    encoding="utf-8")


def _frontmatter_block(slug: str, run_id: str, blocos_yaml: str,
                       bloco_atual: int = 1, status: str = "em_andamento") -> str:
    return (
        f"slug: {slug}\n"
        f"run_id: \"{run_id}\"\n"
        f"created_at: \"2026-04-26T00:00:00\"\n"
        f"bloco_atual: {bloco_atual}\n"
        f"status_geral: \"{status}\"\n"
        f"blocos:\n{blocos_yaml}"
    )


def test_returns_false_when_log_absent(tmp_path: Path):
    """Sem implementation-log-[slug].md → False (modo seguro)."""
    assert is_block_complete(tmp_path, "fake-slug", 1) is False


def test_returns_false_when_block_in_progress(tmp_path: Path):
    """Bloco com passo `em_andamento` → False (não desbloqueia próximo)."""
    slug = "fake-slug"
    run_id = str(uuid4())
    log_path = tmp_path / f"implementation-log-{slug}.md"
    blocos_yaml = (
        '  "1":\n'
        '    - passo_id: "1.1"\n'
        '      status: "em_andamento"\n'
    )
    _write_log(log_path, _frontmatter_block(slug, run_id, blocos_yaml,
                                            bloco_atual=1,
                                            status="em_andamento"))
    assert is_block_complete(tmp_path, slug, 1) is False


def test_returns_true_when_all_steps_concluido(tmp_path: Path):
    """Todos os passos do bloco com `concluido` → True (libera próximo)."""
    slug = "fake-slug"
    run_id = str(uuid4())
    log_path = tmp_path / f"implementation-log-{slug}.md"
    blocos_yaml = (
        '  "1":\n'
        '    - passo_id: "1.1"\n'
        '      status: "concluido"\n'
        '    - passo_id: "1.2"\n'
        '      status: "concluido"\n'
    )
    _write_log(log_path, _frontmatter_block(slug, run_id, blocos_yaml,
                                            bloco_atual=2,
                                            status="em_andamento"))
    assert is_block_complete(tmp_path, slug, 1) is True


def test_returns_false_when_one_step_blocked(tmp_path: Path):
    """Um passo `bloqueado` no meio → False (semantic correctness)."""
    slug = "fake-slug"
    run_id = str(uuid4())
    log_path = tmp_path / f"implementation-log-{slug}.md"
    blocos_yaml = (
        '  "2":\n'
        '    - passo_id: "2.1"\n'
        '      status: "concluido"\n'
        '    - passo_id: "2.2"\n'
        '      status: "bloqueado"\n'
    )
    _write_log(log_path, _frontmatter_block(slug, run_id, blocos_yaml,
                                            bloco_atual=2,
                                            status="em_andamento"))
    assert is_block_complete(tmp_path, slug, 2) is False


def test_returns_false_when_block_missing_in_log(tmp_path: Path):
    """Bloco N inexistente no log → False (não criamos passos por mágica)."""
    slug = "fake-slug"
    run_id = str(uuid4())
    log_path = tmp_path / f"implementation-log-{slug}.md"
    blocos_yaml = (
        '  "1":\n'
        '    - passo_id: "1.1"\n'
        '      status: "concluido"\n'
    )
    _write_log(log_path, _frontmatter_block(slug, run_id, blocos_yaml,
                                            bloco_atual=1,
                                            status="em_andamento"))
    # Bloco 3 nunca existiu
    assert is_block_complete(tmp_path, slug, 3) is False


def test_returns_false_on_invalid_frontmatter(tmp_path: Path):
    """Frontmatter inválido (parse falha) → False, sem exceção."""
    slug = "fake-slug"
    log_path = tmp_path / f"implementation-log-{slug}.md"
    log_path.write_text("este arquivo é prosa narrativa sem frontmatter\n",
                        encoding="utf-8")
    # Não levanta — apenas retorna False
    assert is_block_complete(tmp_path, slug, 1) is False
