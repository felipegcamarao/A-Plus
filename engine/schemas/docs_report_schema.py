"""
DocsReportSchema — output canônico do `#09-Docs-Agent` (NOVO top-level v4.4.0).

ADR-029 (Pipeline A+ v4.4.0 — F44-05): introduz agente opcional pós-#08-Staff e
pré-#10-Sentinel para gerar README.md + CHANGELOG.md (Keep-a-Changelog) +
diagramas Mermaid + docs/ do produto entregue.

ADR-018 (Sentinel v1.2.0): cobertura `_validate_handoff.validate_artifact`
pre-write em 100% dos agentes novos. Este schema é serializado em
docs-report.md e validado ANTES do `auto_handoff.emit()` final para #10-Sentinel.

R-07 (pt-BR + inglês básico apenas): este schema NÃO suporta multi-idioma
extra (espanhol, francês, alemão, etc.). Cláusula §5.5 fora-do-escopo.

R-08 (extra='forbid' LITERAL): `model_config = ConfigDict(extra='forbid')` é
gravado LITERALMENTE em ambas classes via herança de StrictModel (cláusula
§13.3 do escopo). Adversarial: campo `prompt_content` em payload externo
(SafeLog PROIBIDO — R-06) é rejeitado com ValidationError.

RS-PA-010 (importante — READ-ONLY ADRs/): este schema valida estrutura mas
NÃO valida conteúdo de paths — quem garante que nenhum artefato aponta para
ADRs/ é o helper `_docs_generator._guard_against_adrs_write()` (defesa em
profundidade — cláusula §13.10 do escopo).
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, slug_validator

MermaidDiagramType = Literal["flowchart", "sequence", "erd"]


class MermaidDiagramEntry(StrictModel):
    """Entry canônica de um diagrama Mermaid embutido em docs/.

    Sub-schema de `DocsReportSchema.mermaid_diagrams`. `extra='forbid'` herdado
    de StrictModel (R-08 — cláusula §13.3 do escopo).
    """

    type: MermaidDiagramType
    content: str = Field(min_length=10, max_length=5000)
    position_hint: str = Field(min_length=1, max_length=80)


class DocsReportSchema(StrictModel):
    """Output canônico do `#09-Docs-Agent` (ADR-029 — F44-05).

    Serializado em `<projeto>/docs-report.md` (YAML frontmatter) e validado
    pre-emit via `helpers/_validate_handoff.validate_artifact()` antes do
    `auto_handoff.emit()` final para #10-Sentinel-Agent.

    Caps canônicos:
      - mermaid_diagrams: max_length=5 (suficiente para README + arquitetura +
        sequência + ERD principal + 1 extra)
      - docs_artifacts: max_length=20 (README + CHANGELOG + release-notes +
        17 arquivos em docs/ — cap conservador anti-bloat)

    R-08 (extra='forbid' LITERAL): herdado de StrictModel (cláusula §13.3).
    R-07 (pt-BR + EN básico): aplicado em _docs_generator, NÃO neste schema —
    schema é estrutural, idioma é responsabilidade do generator.
    """

    project_slug: str = Field(
        min_length=3,
        max_length=60,
        description="Slug canônico do projeto (regex ^[a-z0-9-]+$, ADR-008).",
    )
    readme_path: Path
    changelog_path: Path
    release_notes_path: Path
    mermaid_diagrams: list[MermaidDiagramEntry] = Field(
        default_factory=list,
        max_length=5,
        description="Diagramas Mermaid gerados (cap 5 — anti-bloat).",
    )
    docs_artifacts: list[Path] = Field(
        default_factory=list,
        max_length=20,
        description="Artefatos auxiliares em docs/ (cap 20).",
    )
    generated_at: datetime

    @field_validator("project_slug")
    @classmethod
    def _validate_project_slug(cls, v: str) -> str:
        return slug_validator(v)
