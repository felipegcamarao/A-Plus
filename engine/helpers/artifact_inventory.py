#!/usr/bin/env python3
"""artifact_inventory.py — SSOT do inventário de artefatos de um projeto (MB-I / passo 10).

Unifica as TRÊS reimplementações do inventário de artefatos — `10a-inventario`
(Sentinel F04), `11-Review §3` (descoberta) e `12-Retrospective §0.6` (leitura) —
num único scan DETERMINÍSTICO do projeto-alvo, eliminando o drift direto entre os
agentes de fechamento (apoia RS-SEG-021). Os três agentes passam a consumir
`build_inventory(...)` → inventário IDÊNTICO por construção.

Stdlib + pathlib only (R-02 — zero deps novas, pip-audit preservado). Non-breaking
(helper novo; nenhum schema/contrato alterado). Determinístico e idempotente: duas
chamadas com a mesma árvore produzem o mesmo `ArtifactInventory` (paths ordenados).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

# Diretórios ignorados no scan (ruído / sensível) — espelha os guardrails dos agentes.
_IGNORE_DIRS = frozenset({
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".pytest_cache",
})

# Stems canônicos dos artefatos de fase da Pipeline A+ → globs por-tipo (recursivos).
# Ordem ESTÁVEL (determinismo). Espelha CANONICAL_ARTIFACT_STEMS de prompt_lint.
CANONICAL_ARTIFACTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("context",             ("context-*.md", "context.md")),
    ("escopo",              ("escopo-*.md", "escopo_*.md")),
    ("brainstorm-state",    ("brainstorm-state-*.md", "*brainstorm-state*.json")),
    ("plano-implementacao", ("00-INDEX.md", "plano-implementacao-*.md")),
    ("implementation-log",  ("implementation-log-*.md", "implementation-log.md")),
    ("threat-model-report", ("threat-model-report-*.md", "threat-model-report.md")),
    ("test-report",         ("test-report-*.md", "test-report.md")),
    ("security-report",     ("security-report-*.md", "security-audit-report*.md")),
    ("observability-report",("observability-report-*.md",)),
    ("relatorio-staff",     ("relatorio-staff-*.md", "staff-review-*.md")),
    # v6.2.0 (MB-5/REL-06.6, PR-26): inclui o nome PLANO `docs-report.md` —
    # carry-over ENGINE do Videos Agent: o #09 gerava o arquivo sem sufixo de
    # slug e o inventário o marcava FALSO-AUSENTE (mesmo idioma dos pares
    # context.md / implementation-log.md / test-report.md acima).
    ("docs-report",         ("docs-report-*.md", "docs-report.md")),
    ("sentinel-report",     ("sentinel-report-*.md",)),
    ("review-report",       ("review-report-*.md",)),
    ("retrospective",       ("retrospective-*.md", "retrospective-v*.md")),
)

_ADR_RE = re.compile(r"^ADR-\d{3}.*\.md$")


@dataclass(frozen=True)
class ArtifactEntry:
    """Um artefato canônico: presença + paths repo-relativos (ordenados)."""

    stem: str
    present: bool
    paths: tuple[str, ...]


@dataclass(frozen=True)
class ArtifactInventory:
    """Inventário canônico de um projeto (SSOT consumida por 10a/11/12)."""

    project_slug: str
    artifacts: tuple[ArtifactEntry, ...]
    agent_count: int
    helper_count: int
    schema_count: int
    adr_count: int
    all_md_count: int

    def present_stems(self) -> tuple[str, ...]:
        return tuple(a.stem for a in self.artifacts if a.present)

    def get(self, stem: str) -> ArtifactEntry | None:
        for a in self.artifacts:
            if a.stem == stem:
                return a
        return None

    def as_dict(self) -> dict:
        return {
            "project_slug": self.project_slug,
            "artifacts": [
                {"stem": a.stem, "present": a.present, "paths": list(a.paths)}
                for a in self.artifacts
            ],
            "agent_count": self.agent_count,
            "helper_count": self.helper_count,
            "schema_count": self.schema_count,
            "adr_count": self.adr_count,
            "all_md_count": self.all_md_count,
        }


def _iter_files(root: Path):
    """Itera arquivos do projeto pulando `_IGNORE_DIRS` (determinístico, ordenado)."""
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in _IGNORE_DIRS for part in p.relative_to(root).parts):
            continue
        yield p


def _rel(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def build_inventory(
    project_root,
    project_slug: str = "",
    *,
    max_paths: int = 500,
) -> ArtifactInventory:
    """Constrói o inventário canônico de `project_root` (SSOT — MB-I/10).

    Determinístico: paths repo-relativos POSIX ordenados; conjunto de stems = ordem
    de ``CANONICAL_ARTIFACTS``. `max_paths` limita os paths por artefato (limite do
    SentinelInventorySchema). Diretórios em `_IGNORE_DIRS` e arquivos sensíveis são
    pulados (mesmos guardrails dos agentes).

    Raises:
        FileNotFoundError: se `project_root` não existir ou não for diretório.
    """
    root = Path(project_root)
    if not root.is_dir():
        raise FileNotFoundError(f"artifact_inventory: project_root inexistente: {root}")

    files = list(_iter_files(root))
    md_files = [p for p in files if p.suffix == ".md"]

    artifacts: list[ArtifactEntry] = []
    for stem, patterns in CANONICAL_ARTIFACTS:
        matched: set[Path] = set()
        for pat in patterns:
            for p in root.rglob(pat):
                if not p.is_file():
                    continue
                if any(part in _IGNORE_DIRS for part in p.relative_to(root).parts):
                    continue
                matched.add(p)
        rel_paths = tuple(sorted(_rel(p, root) for p in matched))[:max_paths]
        artifacts.append(ArtifactEntry(stem=stem, present=bool(rel_paths), paths=rel_paths))

    def _count_under(dirname: str, suffix: str) -> int:
        return sum(1 for p in files if p.suffix == suffix and dirname in p.relative_to(root).parts)

    adr_count = sum(1 for p in md_files if _ADR_RE.match(p.name))

    return ArtifactInventory(
        project_slug=project_slug,
        artifacts=tuple(artifacts),
        agent_count=_count_under("agents", ".md"),
        helper_count=_count_under("helpers", ".py"),
        schema_count=_count_under("schemas", ".py"),
        adr_count=adr_count,
        all_md_count=len(md_files),
    )
