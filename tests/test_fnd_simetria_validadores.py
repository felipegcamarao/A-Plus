"""test_fnd_simetria_validadores.py — FND-06-001 na superfície v6 (MB-5).

Lição do ciclo Slides v1.0.0 (backlog `79b94964`, DEBT §4): o único achado
MÉDIO nasceu de ASSIMETRIA de validadores (`image.query` com anti-URL,
`image.asset` sem confinamento — path-traversal). A cláusula "ao validar um
campo, aplicar o validador simetricamente a todos os campos da mesma classe
de risco (id/path/url/query/asset)" é incorporada à superfície v6 nos DOIS
pontos onde o desvio nasce e onde ele deveria ser prescrito:

  * `.claude/agents/executor.md` — quem ESCREVE o validador (fase 4);
  * `.claude/agents/plan.md` — quem PRESCREVE o critério de aceite (fase 3).

O teste amarra a cláusula aos prompts REAIS (drift de remoção fica vermelho)
e garante que a adição não estourou o cap ≤300 nem criou drift de protocolo
(lint nativo REL-04.1/04.2).
"""
from __future__ import annotations

import re

import helpers.prompt_lint as pl

_ALVOS = ("executor", "plan")


def _texto(agent: str) -> str:
    path = pl.claude_agents_dir() / f"{agent}.md"
    assert path.is_file(), f"prompt v6 ausente: {path}"
    return path.read_text(encoding="utf-8")


def test_clausula_fnd_06_001_presente_em_executor_e_plan():
    """Os dois prompts citam FND-06-001 e a regra de classe de risco com as
    classes nomeadas — a cláusula é rastreável, não parafraseada ao ponto de
    sumir num rewrite."""
    for agent in _ALVOS:
        texto = _texto(agent)
        assert "FND-06-001" in texto, f"{agent}.md sem a lição FND-06-001"
        assert re.search(r"classe de risco", texto, re.IGNORECASE), (
            f"{agent}.md sem a cláusula de classe de risco")
        assert re.search(r"id\s*/\s*path\s*/\s*url\s*/\s*query", texto), (
            f"{agent}.md sem as classes de risco nomeadas (id/path/url/query)")


def test_clausula_e_simetrica_entre_prescricao_e_execucao():
    """A cláusula existe nos DOIS lados (plan prescreve, executor aplica) —
    corrigir só um lado recriaria a assimetria que gerou o achado."""
    com_clausula = [a for a in _ALVOS if "FND-06-001" in _texto(a)]
    assert com_clausula == list(_ALVOS)


def test_prompts_seguem_dentro_do_cap_e_sem_drift():
    """A adição não estoura o cap ≤300 nem reproduz bloco de protocolo
    (lint nativo dos subagents v6 continua limpo para executor/plan)."""
    findings = pl.native_subagent_findings()
    assert not ({"executor", "plan"} & findings), (
        f"lint nativo acusou executor/plan: {findings}")
