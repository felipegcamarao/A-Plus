"""MB-J / passo 9.1 — enum tipo_projeto de #00-Brief unificado com ContextSchema.

ADR-055 (breaking no enum): o #00-Brief usava `tipo_projeto` divergente
("Ferramenta Interna"/"Outro") do `ContextSchema.TipoProjeto`, causando falha
de gate / roteamento Fast-Track errado (T1). Este teste trava a coerência:

* o enum citado no prompt é EXATAMENTE o conjunto canônico do `ContextSchema`;
* o template inline tem um **frontmatter YAML canônico** (`---`-delimitado) com
  os campos do `ContextSchema` e um `tipo_projeto` canônico;
* o lint MB-A (ADR-048) reporta 0 divergências de `tipo_projeto` e 0 errors
  para o #00-Brief (a SSOT do enum é `ContextSchema`).
"""
from __future__ import annotations

import re
from pathlib import Path

from helpers import prompt_lint as pl
from schemas.context_schema import TipoProjeto

CANONICAL = set(TipoProjeto.__args__)  # type: ignore[attr-defined]


def _brief_path() -> Path:
    for p in pl.discover_agent_files():
        if pl.agent_id_from_path(p) == "00-brief":
            return p
    raise AssertionError("00-Brief-Agent.md não encontrado entre os agentes top-level")


def _inline_template(text: str) -> str:
    """Extrai o bloco ```markdown ... ``` que contém o template canônico do passaporte."""
    m = re.search(r"```markdown\n(.*?)```", text, re.DOTALL)
    assert m, "template inline ```markdown não encontrado no #00-Brief"
    return m.group(1)


def test_brief_tipo_projeto_enum():
    brief = _brief_path()
    text = brief.read_text(encoding="utf-8")

    # (1) a linha de "valores canônicos" lista EXATAMENTE o enum do ContextSchema
    m = re.search(r"valores can[oô]nicos[^\n]*?:\s*`([^`]+)`", text)
    assert m, "linha 'valores canônicos' de tipo_projeto não encontrada"
    listed = {v.strip() for v in m.group(1).split("|")}
    assert listed == CANONICAL, (
        f"enum tipo_projeto do prompt diverge do ContextSchema (ADR-055): "
        f"prompt={sorted(listed)} vs canônico={sorted(CANONICAL)}"
    )

    # nenhum valor legado/drift ("Outro", "Ferramenta Interna") sobrou em contexto de enum
    assert "Ferramenta Interna" not in listed and "Outro" not in listed

    # (2) o template inline tem frontmatter YAML canônico (---) com campos do ContextSchema
    template = _inline_template(text)
    assert template.lstrip().startswith("---"), (
        "template inline não começa com frontmatter YAML canônico (`---`)"
    )
    fm = template.split("---")[1]
    for campo in ("nome_projeto", "slug", "caminho_projeto", "tipo_projeto",
                  "pipeline_position", "run_id", "schema_version"):
        assert re.search(rf"^\s*{campo}\s*:", fm, re.MULTILINE), (
            f"frontmatter canônico do template não declara o campo `{campo}` do ContextSchema"
        )
    # o tipo_projeto materializado no frontmatter é um membro canônico
    fm_tp = re.search(r"^\s*tipo_projeto\s*:\s*\"?([A-Za-z]+)\"?", fm, re.MULTILINE)
    assert fm_tp and fm_tp.group(1) in CANONICAL, (
        f"tipo_projeto do frontmatter não é canônico: {fm_tp and fm_tp.group(1)!r}"
    )

    # (3) lint MB-A: 0 divergências de tipo_projeto e 0 errors para o #00-Brief
    findings = pl.lint_agent(brief)
    tp = [f for f in findings if f.kind == "tipo_projeto"]
    errs = [f for f in findings if f.severity == "error"]
    assert not tp, f"lint ainda acha divergência de tipo_projeto: {[f.as_diff() for f in tp]}"
    assert not errs, f"lint acha errors no #00-Brief: {[f.as_diff() for f in errs]}"
