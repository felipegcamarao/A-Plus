"""_zero_poluicao.py — gate executável de roteamento de outputs (v5.2.0 / ADR-040).

Prova a MÉTRICA CENTRAL do projeto `roteamento-outputs-higiene`: após uma execução
de pipeline, NENHUM artefato-de-fase deve viver fora de `X/History-<slug>/` — toda
execução grava 100% dos artefatos-de-fase DENTRO da pasta do próprio projeto, sob
`History-<slug>/<NN-Nome>-<slug>/` (R-07 / ADR-040).

Princípio de fronteira (INVIOLÁVEL):
- ROTEIA (artefato-de-fase): context / escopo / threat / plano / impl-log / handoffs /
  relatórios / retrospective / json intra-orquestrador → `History-<slug>/...`.
- NÃO ROTEIA (código-fonte/entregável-de-produto): `tests/`, `pytest.ini`,
  `conftest.py`, src do projeto-alvo.
- NÃO ROTEIA (CROSS-PROJETO): `memory/` (via `memory_dir()`) e `safelog`
  (via `safelog_dir()` → `engine/safelog.jsonl`).

Este módulo é PURO (read-only): varre um diretório e devolve a lista de órfãos.
NÃO escreve, NÃO deleta. Consumido por `tests/helpers/test_zero_poluicao.py`
(fixture end-to-end + scan) e disponível como gate de CI.
"""
from __future__ import annotations

import fnmatch
import sys
from pathlib import Path

# Config única de LAYOUT (ADR-075 — EN-05): o prefixo `History-` tem UMA
# definição no workspace (`engine/config.py`). Import file-relative (mesmo
# idioma self-contained de `_paths` — K-03/ADR-043); as funções leem o atributo
# EM TEMPO DE CHAMADA (renomear o prefixo na config propaga a este gate sem
# edição dupla — RS-CFG-006).
_ENGINE_DIR = str(Path(__file__).resolve().parent.parent)  # engine/
if _ENGINE_DIR not in sys.path:
    sys.path.insert(0, _ENGINE_DIR)
import config as _layout_config  # noqa: E402

# Padrões de nome de ARTEFATO-DE-FASE (o que DEVE viver sob History-<slug>/).
# Glob (case-insensitive na checagem). Cobre os outputs canônicos dos 13 agentes
# (#00..#12) + os JSON intra-orquestrador do #03-Plan.
PHASE_ARTIFACT_PATTERNS: tuple[str, ...] = (
    "context-*.md",
    "escopo-*.md",
    "brainstorm-state-*.json",
    "threat-model-report*.md",
    "implementation-log*.md",
    "test-report*.md",
    "security-report*.md",
    "security-audit-report*.md",
    "observability-report*.md",
    "relatorio-staff*.md",
    "staff-review*.md",
    "docs-report*.md",
    "sentinel-report*.md",
    "review-report*.md",
    "retrospective*.md",
    "MEMORY-updates*.md",
    "handoff-*.json",
    "wbs-draft.json",
    "rs-adr-matrix.json",
    "gate-release.json",
)

# Componentes de path ISENTOS do scan (cross-projeto / código-fonte / arquivamento /
# debris de ambiente). Um arquivo é ignorado se QUALQUER componente do seu path
# (relativo à raiz varrida) estiver neste conjunto.
DEFAULT_EXEMPT_DIRS: frozenset[str] = frozenset(
    {
        "memory",          # conhecimento CROSS-PROJETO (memory_dir())
        "engine",          # runtime + safelog cross-projeto (safelog_dir())
        "tests",           # código-fonte/entregável-de-produto (fronteira #05)
        "_test_fixture",   # projetos-fixture canados usados POR testes (não é execução real)
        "Templates",       # templates canônicos do harness
        "ADRs",            # registros de decisão
        "docs",            # docs do produto
        "History",         # arquivamento top-level do repo (ADR-039)
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".obsidian",
    }
)

# Marca de pasta de histórico-de-projeto: artefato sob qualquer componente que
# comece com este prefixo é CORRETAMENTE roteado (não é órfão). DEFINIÇÃO na
# config única de layout (ADR-075) — aqui vive só o alias de compat de import;
# os scans abaixo leem `_layout_config.HISTORY_PREFIX` em tempo de chamada.
HISTORY_PREFIX = _layout_config.HISTORY_PREFIX


def _is_phase_artifact(name: str) -> bool:
    """True se `name` casa com algum PHASE_ARTIFACT_PATTERN (case-insensitive)."""
    low = name.lower()
    return any(fnmatch.fnmatch(low, pat.lower()) for pat in PHASE_ARTIFACT_PATTERNS)


def find_phase_artifact_orphans(
    root: Path,
    *,
    exempt_dirs: frozenset[str] = DEFAULT_EXEMPT_DIRS,
) -> list[Path]:
    """Varre `root` e retorna os artefatos-de-fase que NÃO estão sob `History-<slug>/`.

    Um arquivo é ÓRFÃO (poluição) quando:
      - o nome casa com `PHASE_ARTIFACT_PATTERNS`, E
      - NENHUM componente do path (relativo a `root`) começa com `History-`, E
      - NENHUM componente está em `exempt_dirs`.

    Saída vazia ⇒ PASS (zero-poluição). Determinístico, ordenado.

    Args:
        root: diretório a varrer (ex.: a pasta do projeto, ou o repo).
        exempt_dirs: componentes de path isentos (cross-projeto/código/arquivo).

    Returns:
        Lista ordenada de Paths órfãos (poluição de artefato-de-fase).
    """
    root = Path(root)
    orphans: list[Path] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        # Isenção por diretório (cross-projeto / código-fonte / arquivamento).
        if any(part in exempt_dirs for part in rel_parts):
            continue
        # Roteado corretamente: sob uma pasta History-<slug>/.
        if any(
            part.startswith(_layout_config.HISTORY_PREFIX) for part in rel_parts
        ):
            continue
        if _is_phase_artifact(p.name):
            orphans.append(p)
    return sorted(orphans)


# Nome canônico do safelog (cross-projeto — ADR-041). Em engine/ é legítimo; sob
# qualquer `History-<slug>/` é um LEAK (gap #3 regredido).
SAFELOG_FILENAME = "safelog.jsonl"


def find_leaked_safelogs(
    root: Path,
    *,
    exempt_dirs: frozenset[str] = DEFAULT_EXEMPT_DIRS,
) -> list[Path]:
    """Varre `root` e retorna os `safelog.jsonl` VAZADOS sob `History-<slug>/`.

    INFO-002 (v5.2.1 / GAP-NEW-097): a LÓGICA INVERSA de
    `find_phase_artifact_orphans`. O safelog é telemetria CROSS-PROJETO (ADR-041)
    e vive APENAS em `engine/safelog.jsonl`; um `safelog.jsonl` sob qualquer
    `History-<slug>/` é o failure-mode do gap #3 (debris vazado). O scan de órfãos
    NÃO o pega — `safelog.jsonl` não casa `PHASE_ARTIFACT_PATTERNS` e o prefixo
    `History-` isenta tudo lá. Esta função fecha o ponto-cego.

    Um arquivo é LEAK quando:
      - `p.name == "safelog.jsonl"`, E
      - NENHUM componente do path (relativo a `root`) está em `exempt_dirs`
        (logo `engine/safelog.jsonl` — canônico — NUNCA é leak), E
      - ALGUM componente começa com `History-` (vazou para a árvore de um projeto).

    Net-aditiva e PURA (read-only): NÃO modifica `find_phase_artifact_orphans` nem
    `PHASE_ARTIFACT_PATTERNS` (R-01-safe). Saída vazia ⇒ PASS. Determinística,
    ordenada.

    Args:
        root: diretório a varrer (ex.: a pasta do projeto, ou o repo).
        exempt_dirs: componentes de path isentos (cross-projeto/código/arquivo).

    Returns:
        Lista ordenada de Paths de safelogs vazados (leaks sob `History-`).
    """
    root = Path(root)
    leaks: list[Path] = []
    for p in root.rglob(SAFELOG_FILENAME):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        # Isenção por diretório (engine/ canônico, cross-projeto, código, arquivo).
        if any(part in exempt_dirs for part in rel_parts):
            continue
        # Vazou: o safelog está sob uma pasta History-<slug>/ de projeto.
        if any(
            part.startswith(_layout_config.HISTORY_PREFIX) for part in rel_parts
        ):
            leaks.append(p)
    return sorted(leaks)
