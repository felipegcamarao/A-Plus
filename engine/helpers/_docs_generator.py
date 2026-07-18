"""
_docs_generator.py — Helper canônico do `#09-Docs-Agent` (NOVO v4.4.0 / F44-05).

ADR-029 (Pipeline A+ v4.4.0): introduz #09-Docs como agente top-level opcional
pós-#08-Staff e pré-#10-Sentinel para gerar README + CHANGELOG (Keep-a-Changelog)
+ diagramas Mermaid + docs/ do produto entregue.

R-07 (REGRA INVIOLÁVEL — pt-BR + inglês básico apenas):
    NÃO ADICIONAR multi-idioma extra (espanhol, francês, alemão, etc.) —
    apenas pt-BR + inglês básico no Overview. R-07 + cláusula §5.5
    fora-do-escopo do escopo-pipeline-a-plus-evolucao-v43-v45.md.

R-02 (custo zero): este módulo usa APENAS stdlib (str.replace, pathlib,
datetime). Sem jinja2, sem mako, sem cookiecutter — placeholders manuais.

DECISÃO REL-04.7j (PR-26; implementada no MB-5 do ciclo `engine-v620`,
v6.2.0/REL-06.6): **manter `str.replace`** — a fragilidade real apontada
(um placeholder renomeado no template quebra SILENCIOSAMENTE: a saída sai
com `{{...}}` órfão) NÃO justifica dependência de template engine para um
gerador de poucos artefatos com placeholders fixos. A mitigação prometida
pela decisão é EXECUTÁVEL: `KNOWN_PLACEHOLDERS` (registro dos placeholders
canônicos) + o guard de saída em `tests/agents/test_docs_generator_mb5.py`
(nenhum `{{placeholder}}` órfão sobrevive em README/CHANGELOG/diagramas/
release-notes gerados; template com placeholder fora do registro fica
vermelho). Reavaliar SÓ se o nº de templates/placeholders crescer muito
(registro na skill `docs` — SKILL.md).

RS-PA-010 (CRÍTICO — cláusula §13.10 do escopo): #09-Docs é READ-ONLY ESTRITO
sobre a pasta `ADRs/` do repo (resolvida via `_paths.adrs_dir()`). Esta guarda é defesa em profundidade
implementada por `_guard_against_adrs_write(path)` — qualquer tentativa de
escrita em paths contendo "ADRs" no parts da resolução absoluta levanta
PermissionError imediatamente.
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

# Adiciona engine/ ao sys.path para imports estáveis quando invocado como
# helper standalone — raiz resolvida via _paths (R-07: SSOT; nunca derivação
# manual de __file__).
try:
    from _paths import engine_dir  # modo script: helpers/ em sys.path[0]
except ImportError:
    from helpers._paths import engine_dir  # modo pacote
_AM_ROOT = engine_dir()
if str(_AM_ROOT) not in sys.path:
    sys.path.insert(0, str(_AM_ROOT))

from schemas.docs_report_schema import (  # noqa: E402
    DocsReportSchema,
    MermaidDiagramEntry,
)

MermaidDiagramType = Literal["flowchart", "sequence", "erd"]

#: REL-04.7j (MB-5): registro CANÔNICO dos placeholders dos templates deste
#: módulo. O guard executável do teste deriva daqui: (a) todo `{{...}}` que
#: aparecer nos templates PRECISA estar neste conjunto (placeholder novo sem
#: registro = vermelho); (b) nenhuma saída gerada pode conter `{{...}}` órfão.
KNOWN_PLACEHOLDERS: frozenset[str] = frozenset({
    "project_slug", "version", "description", "generated_at",
    "generated_at_date", "project_name",
})

# ═════════════════════════════════════════════════════════════════════════
# Templates canônicos (R-07: pt-BR + EN básico apenas — NÃO multi-idioma extra)
# ═════════════════════════════════════════════════════════════════════════

README_TEMPLATE_PTBR = """# {{project_slug}} — v{{version}}

> Gerado por `#09-Docs-Agent` (Pipeline A+ v4.4.0 — ADR-029). Última atualização:
> {{generated_at}}.

{{description}}

---

## Visão Geral

Este projeto entrega capacidades canônicas conforme registrado em:

- `context-{{project_slug}}.md` — passaporte do projeto (Fase 0 — `#00-Brief`)
- `escopo-{{project_slug}}.md` — escopo congelado (Fase 1 — `#01-Brainstorm`)
- `threat-model-{{project_slug}}.md` — modelo de ameaças (Fase 2 — `#02-Threat`)
- `plano-implementacao-{{project_slug}}/` — suíte de sub-planos (Fase 3 — `#03-Plan`)
- `implementation-log.md` — log de execução (Fase 4 — `#04-Executor`)

Para uma visão completa do fluxo de trabalho, consulte o `MANUAL-OPERACIONAL`
da Pipeline A+ (`./MANUAL-OPERACIONAL-PIPELINE-A-PLUS.md`).

### Diferenças vs versões anteriores

Consulte o `CHANGELOG.md` (formato Keep-a-Changelog v1.1.0) para o histórico
completo de versões e mudanças. ADRs (Architecture Decision Records)
referenciados via wikilink `[[ADR-XXX]]` permanecem como fonte canônica
imutável — este README NUNCA edita o conteúdo de `ADRs/` (cláusula RS-PA-010).

---

## Setup

### Pré-requisitos

- Python 3.11+ (recomendado 3.12)
- Dependências documentadas em `requirements.txt` ou `pyproject.toml`
- Variáveis de ambiente seguindo `.env.example` (NUNCA versionar `.env` real)

### Instalação

```bash
# Clone o repositório e entre na pasta
git clone <repo-url>
cd {{project_slug}}

# Crie virtualenv e instale dependências
python -m venv .venv
.venv/Scripts/activate  # Windows / use source .venv/bin/activate em Unix
pip install -r requirements.txt
```

### Execução básica

Consulte `implementation-log.md` para o passo-a-passo executável validado
durante o desenvolvimento. Comandos canônicos vivem em `docs/` (quando
aplicável). Em caso de dúvida, leia o último relatório de Staff Review.

---

## Arquitetura

O projeto segue os ADRs canonizados em `ADRs/` (READ-ONLY para este agente).
Diagramas Mermaid em `docs/architecture.mmd` ilustram componentes principais e
fluxos canônicos.

Decisões arquiteturais relevantes:

- Validação de schemas via Pydantic v2 com `extra='forbid'` LITERAL (R-08)
- Observabilidade estruturada via `safelog.jsonl` (ADR-006)
- Handoffs validáveis pre-write via `_validate_handoff.validate_artifact` (ADR-018)
- Hosting canônico: Railway (Supabase + Vercel banidos para os projetos da organizacao)

Para detalhes técnicos, consulte os ADRs referenciados:
- `[[ADR-001]]`..`[[ADR-NNN]]` no diretório `ADRs/` (não modificáveis por #09-Docs).

---

## Overview (English)

This project delivers canonical capabilities tracked via the Pipeline A+
artifacts (context, scope, threat-model, plan, implementation-log). All
architecture decisions live in `ADRs/` as Architecture Decision Records.
The Mermaid diagrams under `docs/` show component layout and main flows.

Setup: clone, create virtualenv (Python 3.11+), install dependencies, then
follow `implementation-log.md` for executable steps. Hosting target is
Railway (canonical convention).

For contributing guidelines, see `CONTRIBUTING.md` (when present). Bug
reports should reference the relevant `[[ADR-XXX]]` wikilink whenever a
decision needs revisiting.

---

## Licença / License

Consulte `LICENSE` no diretório raiz (quando aplicável).
"""


CHANGELOG_TEMPLATE = """# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Generated by `#09-Docs-Agent` (Pipeline A+ v4.4.0 — ADR-029). Source of truth:
`implementation-log.md` of the project (SSOT invertida — #09-Docs LÊ
implementation-log, NUNCA escreve nele).

## [Unreleased]

### Added
- Placeholder — preencher com novas funcionalidades em desenvolvimento.

### Changed
- Placeholder — preencher com mudanças em funcionalidades existentes.

### Deprecated
- Placeholder — funcionalidades marcadas para remoção futura.

### Removed
- Placeholder — funcionalidades removidas nesta versão.

### Fixed
- Placeholder — correções de bugs.

### Security
- Placeholder — mudanças relacionadas a segurança (RS-XXX, CVEs, etc.).

## [{{version}}] - {{generated_at_date}}

### Added
- Release inicial gerado pelo `#09-Docs-Agent` para `{{project_slug}}`.

### Changed
- N/A para release inicial.

### Deprecated
- N/A para release inicial.

### Removed
- N/A para release inicial.

### Fixed
- N/A para release inicial.

### Security
- N/A para release inicial.
"""


# 3 templates Mermaid canônicos (flowchart / sequence / ERD)
MERMAID_TEMPLATES: dict[MermaidDiagramType, str] = {
    "flowchart": """```mermaid
flowchart LR
    A[Cliente] --> B[{{project_name}} API]
    B --> C[Domain Service]
    C --> D[(Postgres Railway)]
    C --> E[Observability\\nsafelog.jsonl]
    B --> F[#09-Docs Agent\\nREAD-ONLY ADRs/]
```""",
    "sequence": """```mermaid
sequenceDiagram
    participant U as User
    participant A as {{project_name}}
    participant DB as Postgres
    participant Log as SafeLog
    U->>A: Request /resource
    A->>DB: SELECT canonical
    DB-->>A: row
    A->>Log: log_execution(F0X)
    A-->>U: 200 OK
```""",
    "erd": """```mermaid
erDiagram
    {{project_name}}_USER ||--o{ {{project_name}}_RUN : owns
    {{project_name}}_RUN ||--|{ {{project_name}}_HANDOFF : produces
    {{project_name}}_RUN ||--|{ {{project_name}}_SAFELOG : emits
    {{project_name}}_HANDOFF }o--|| {{project_name}}_ADR : references
```""",
}


# ═════════════════════════════════════════════════════════════════════════
# Helper guard — RS-PA-010 (READ-ONLY estrito sobre ADRs/)
# ═════════════════════════════════════════════════════════════════════════


def _guard_against_adrs_write(path: Path) -> None:
    """Defesa em profundidade: RS-PA-010 — recusa escrita em ADRs/.

    Resolve path para forma absoluta canonicalizada e inspeciona `.parts`.
    Se "ADRs" aparece em qualquer segmento, levanta PermissionError. Cobre:

    - Path('ADRs/ADR-999.md')                    → bloqueia
    - Path('./ADRs/x.md')     → bloqueia
    - Path('docs/../ADRs/foo')                   → bloqueia (após resolve)
    - Path('docs/ADRsBackup/')                   → NÃO bloqueia ("ADRs" precisa
                                                    ser um part inteiro, não
                                                    substring de outro part)

    Wikilinks `[[ADR-XXX]]` em conteúdo Markdown NÃO chamam este guard —
    referência textual é permitida, apenas escrita em path com segmento "ADRs"
    é recusada (cláusula §13.10 do escopo).

    Raises:
      PermissionError: se path contém segmento "ADRs" após resolve.
    """
    if not isinstance(path, Path):
        path = Path(path)
    try:
        resolved = path.resolve()
    except (OSError, RuntimeError):
        # resolve() pode falhar em paths inexistentes em alguns sistemas;
        # caímos para análise sintática sobre o path original.
        resolved = path
    if "ADRs" in resolved.parts or "ADRs" in path.parts:
        raise PermissionError(
            f"RS-PA-010 violation: tentativa de escrita em ADRs/ recusada: "
            f"{path}. #09-Docs é READ-ONLY ESTRITO sobre ADRs/ "
            f"(cláusula §13.10 do escopo Pipeline A+ v4.4.0)."
        )


# ═════════════════════════════════════════════════════════════════════════
# Geradores prescritivos (R-02 — sem LLM call dentro do helper Python)
# ═════════════════════════════════════════════════════════════════════════


def generate_readme(
    project_slug: str,
    version: str,
    description: str,
    *,
    language: str = "pt-BR",
) -> str:
    """Gera README.md template com 3 seções pt-BR + sub-seção Overview EN.

    R-07: APENAS pt-BR aceito como `language`. Qualquer outro valor levanta
    ValueError — NÃO multi-idioma extra (cláusula §5.5 fora-do-escopo).

    Args:
      project_slug: slug canônico (validado por DocsReportSchema posterior).
      version: SemVer string (e.g., "1.0.0").
      description: descrição curta (1-3 parágrafos).
      language: deve ser "pt-BR" (default). Qualquer outro → ValueError.

    Returns:
      String com README ≥80 linhas, placeholders substituídos.

    Raises:
      ValueError: se language != "pt-BR".
    """
    if language != "pt-BR":
        raise ValueError(
            f"R-07 violation: language={language!r} não permitido. "
            f"#09-Docs gera APENAS pt-BR + EN básico (sub-seção Overview). "
            f"Multi-idioma extra (es/fr/de/etc.) é fora-do-escopo (§5.5)."
        )
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return (
        README_TEMPLATE_PTBR
        .replace("{{project_slug}}", project_slug)
        .replace("{{version}}", version)
        .replace("{{description}}", description)
        .replace("{{generated_at}}", generated_at)
    )


def generate_changelog(
    project_slug: str,
    version: str,
    changes: dict[str, list[str]] | None = None,
) -> str:
    """Gera CHANGELOG.md no formato Keep-a-Changelog v1.1.0.

    Sub-headings canônicos: Added / Changed / Deprecated / Removed / Fixed /
    Security (ordem fixa Keep-a-Changelog).

    Args:
      project_slug: slug canônico.
      version: SemVer string para entry [X.Y.Z].
      changes: dict opcional {section: [bullets]}. Se None, gera placeholders.

    Returns:
      String com CHANGELOG completo (Unreleased + [version]).
    """
    generated_at_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rendered = (
        CHANGELOG_TEMPLATE
        .replace("{{project_slug}}", project_slug)
        .replace("{{version}}", version)
        .replace("{{generated_at_date}}", generated_at_date)
    )
    if changes:
        # Não substitui o template Unreleased — apenas anexa entry concreta
        # no final. Mantém placeholders para próxima iteração.
        extra_lines = [f"\n## [{version}-actual] - {generated_at_date}\n"]
        for section in (
            "Added", "Changed", "Deprecated", "Removed", "Fixed", "Security",
        ):
            extra_lines.append(f"### {section}\n")
            bullets = changes.get(section, [])
            if bullets:
                extra_lines.extend(f"- {b}" for b in bullets)
            else:
                extra_lines.append("- N/A nesta versão.")
            extra_lines.append("")
        rendered = rendered + "\n".join(extra_lines)
    return rendered


def generate_mermaid_diagram(
    diagram_type: MermaidDiagramType,
    project_name: str,
) -> str:
    """Retorna bloco ```mermaid pronto, com {{project_name}} substituído.

    Args:
      diagram_type: 'flowchart' | 'sequence' | 'erd' (Literal).
      project_name: nome simbólico para placeholder.

    Returns:
      String contendo bloco ```mermaid ... ``` válido.

    Raises:
      KeyError: se diagram_type não é canônico.
    """
    if diagram_type not in MERMAID_TEMPLATES:
        raise KeyError(
            f"diagram_type {diagram_type!r} não é canônico. "
            f"Aceitos: {list(MERMAID_TEMPLATES.keys())}."
        )
    return MERMAID_TEMPLATES[diagram_type].replace("{{project_name}}", project_name)


# ═════════════════════════════════════════════════════════════════════════
# Composição: build_docs_report (chamado pelo #09-Docs-Agent)
# ═════════════════════════════════════════════════════════════════════════


def build_docs_report(
    project_slug: str,
    version: str,
    description: str,
    output_dir: Path,
    diagram_type: MermaidDiagramType = "flowchart",
) -> DocsReportSchema:
    """Compõe artefatos de docs e retorna DocsReportSchema validado.

    Fluxo canônico:
      1. _guard_against_adrs_write(output_dir) — RS-PA-010
      2. Cria output_dir + output_dir/docs/ se ausentes
      3. generate_readme + generate_changelog + generate_mermaid_diagram
      4. Escreve README.md + CHANGELOG.md + release-notes-vX.md +
         docs/architecture.mmd
      5. Constrói e retorna DocsReportSchema (validado por Pydantic v2)

    R-08: schema retornado tem extra='forbid' LITERAL.
    RS-PA-010: NENHUMA escrita em ADRs/ é tolerada.

    Args:
      project_slug: slug canônico.
      version: SemVer (e.g., "1.0.0").
      description: descrição curta para README.
      output_dir: pasta destino (será criada se ausente; NÃO pode conter
                  segmento "ADRs").
      diagram_type: 'flowchart' (default) | 'sequence' | 'erd'.

    Returns:
      DocsReportSchema validado.

    Raises:
      PermissionError: se output_dir contém "ADRs" (RS-PA-010).
      ValueError: se language != pt-BR (R-07).
    """
    output_dir = Path(output_dir)
    _guard_against_adrs_write(output_dir)

    # Garante diretório
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "docs").mkdir(parents=True, exist_ok=True)

    # Geração
    readme_text = generate_readme(project_slug, version, description)
    changelog_text = generate_changelog(project_slug, version)
    mermaid_text = generate_mermaid_diagram(diagram_type, project_slug)

    release_notes_text = (
        f"# Release notes — {project_slug} v{version}\n\n"
        f"Gerado por `#09-Docs-Agent` em {datetime.now(timezone.utc).isoformat()}.\n\n"
        f"## Highlights\n\n- Release inicial via Pipeline A+ v4.4.0 (ADR-029).\n\n"
        f"## Wikilinks ADR\n\n- `[[ADR-029]]` — canonização do `#09-Docs-Agent` "
        f"opcional pós-#08-Staff e pré-#10-Sentinel.\n"
        f"- `[[ADR-018]]` — `_validate_handoff.validate_artifact` pre-write.\n"
    )

    # Paths
    readme_path = output_dir / "README.md"
    changelog_path = output_dir / "CHANGELOG.md"
    release_notes_path = output_dir / f"release-notes-v{version}.md"
    mermaid_path = output_dir / "docs" / "architecture.mmd"

    # RS-PA-010 — guard por cada path antes da escrita (defesa em profundidade)
    for p in (readme_path, changelog_path, release_notes_path, mermaid_path):
        _guard_against_adrs_write(p)

    # Escrita
    readme_path.write_text(readme_text, encoding="utf-8")
    changelog_path.write_text(changelog_text, encoding="utf-8")
    release_notes_path.write_text(release_notes_text, encoding="utf-8")
    mermaid_path.write_text(mermaid_text, encoding="utf-8")

    # Schema (extra='forbid' LITERAL — R-08)
    report = DocsReportSchema(
        project_slug=project_slug,
        readme_path=readme_path,
        changelog_path=changelog_path,
        release_notes_path=release_notes_path,
        mermaid_diagrams=[
            MermaidDiagramEntry(
                type=diagram_type,
                content=mermaid_text,
                position_hint="docs/architecture.mmd",
            ),
        ],
        docs_artifacts=[mermaid_path],
        generated_at=datetime.now(timezone.utc),
    )
    return report


# ═════════════════════════════════════════════════════════════════════════
# SSOT da sequência canônica dos 13 agentes (v5.5.0 / REL-02.8 — fecha GV-07)
# ═════════════════════════════════════════════════════════════════════════
# CÓDIGO é a fonte: as chaves DEVEM espelhar `_paths.PHASE_LABELS` (validado
# em tests/test_sequence_ssot.py). README contém a tabela RENDERIZADA por
# `render_sequence_table()`; MANUAL apenas referencia o README. Editar a
# sequência = editar AQUI (e regenerar a tabela do README).

try:
    from _paths import PHASE_LABELS as _SEQ_PHASE_LABELS  # modo script
except ImportError:
    from helpers._paths import PHASE_LABELS as _SEQ_PHASE_LABELS  # modo pacote

#: por agente: nome de exibição, schema de saída e flag opcional. `proximo` é
#: derivado da ordem (sequência linear 00→12; #12 é TERMINAL — ADR-018).
SEQUENCE_SPEC: dict[str, dict[str, object]] = {
    "00-brief": {"nome": "Brief", "schema": "`ContextSchema`", "opcional": False},
    "01-brainstorm": {"nome": "Brainstorm Orquestrador",
                      "schema": "`EscopoSchema` (via 01e)", "opcional": False},
    "02-threat": {"nome": "Threat Model", "schema": "`ThreatModelSchema`", "opcional": False},
    "03-plan": {"nome": "Plan", "schema": "`PlanoIndexSchema` + N×`SubPlanoSchema`",
                "opcional": False},
    "04-executor": {"nome": "Executor", "schema": "`ImplementationLogSchema`", "opcional": False},
    "05-test": {"nome": "Test", "schema": "`TestReportSchema`", "opcional": False},
    "06-security": {"nome": "Security", "schema": "`SecurityReportSchema`", "opcional": False},
    "07-observability": {"nome": "Observability", "schema": "`ObservabilityReportSchema`",
                         "opcional": True},
    "08-staff": {"nome": "Staff", "schema": "`StaffReviewSchema`", "opcional": False},
    "09-docs": {"nome": "Docs", "schema": "`DocsReportSchema`", "opcional": True},
    "10-sentinel": {"nome": "Sentinel ⭐", "schema": "`SentinelReportSchema`", "opcional": False},
    "11-review": {"nome": "Review", "schema": "`ReviewReportSchema`", "opcional": True},
    "12-retrospective": {"nome": "Retrospective (TERMINAL)", "schema": "`RetrospectiveSchema`",
                         "opcional": False},
}


def render_sequence_rows() -> list[str]:
    """Linhas da tabela canônica, uma por agente, derivadas de PHASE_LABELS +
    SEQUENCE_SPEC (determinístico; ordem = ordem numérica da sequência)."""
    ids = sorted(_SEQ_PHASE_LABELS)  # "00-brief".."12-retrospective" (NN- ordena)
    rows: list[str] = []
    for i, agent_id in enumerate(ids):
        spec = SEQUENCE_SPEC[agent_id]
        nn = agent_id.split("-", 1)[0]
        label = _SEQ_PHASE_LABELS[agent_id]
        arquivo = f"`agents/{agent_id}/{label}-Agent.md`"
        if i + 1 < len(ids):
            proximo = f"#{ids[i + 1].split('-', 1)[0]}"
        else:
            proximo = "(fim — `emit_terminal()`)"
        nome = f"**{spec['nome']}**" + (" (opcional)" if spec["opcional"] else "")
        opc = "**OPCIONAL**" if spec["opcional"] else "—"
        rows.append(f"| {nn} | {nome} | {arquivo} | {spec['schema']} | {proximo} | {opc} |")
    return rows


def render_sequence_table() -> str:
    """Tabela markdown completa (header + 13 linhas) — SSOT renderizada."""
    header = (
        "| # | Agente | Arquivo | Schema de saida | Proximo | Opcional? |\n"
        "|---|---|---|---|---|---|"
    )
    return header + "\n" + "\n".join(render_sequence_rows())
