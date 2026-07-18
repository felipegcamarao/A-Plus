"""config.py — CONFIG ÚNICA DE LAYOUT do workspace (ADR-075 — Pipeline A+ v6.2.0,
REL-06.3 / EN-05).

SSOT do VOCABULÁRIO DE LAYOUT que antes vivia hardcoded em `helpers/_paths.py`
(e duplicado em `helpers/_zero_poluicao.py`): tabelas de fase (`PHASE_LABELS`,
`PHASE_LABELS_V6`), prefixo das pastas de histórico-de-projeto (`HISTORY_PREFIX`)
e o layout do arquivamento de `agents/` (`AGENTS_ARCHIVE_SEGMENTS`).

NORMATIVO (edite AQUI, e apenas aqui):
- Renomear uma fase = editar UMA entrada de tabela neste arquivo. Os resolvers de
  `helpers/_paths.py` (e o gate `_zero_poluicao`) leem estes atributos NO MOMENTO
  DA CHAMADA — a mudança propaga sem edição dupla (aceite REL-06.3 / RS-CFG-006).
- Config É CÓDIGO (decisão da fase plan — critério do escopo D-04/L3): formato
  `.py` importável, zero parser novo (env vars e TOML rejeitados — ver ADR-075);
  a validação estrutural roda NO IMPORT (`_validate()` abaixo) — config inválida
  falha alto e cedo, nunca silenciosamente.
- SELF-CONTAINED (K-03 / ADR-043): este módulo importa APENAS stdlib (`re`) e não
  lê env var, cwd nem filesystem — `_paths` o localiza relativo a `__file__`,
  preservando o marker único como âncora e a portabilidade REL-03.8.
- Mapas DERIVADOS nunca viram segunda tabela: `v6_short_name_to_id()` DERIVA o
  mapa nome-curto→id de `PHASE_LABELS_V6` em tempo de chamada (renomear a fase na
  tabela propaga ao mapa por construção — anti edição dupla).

FICA FORA desta config (decisão de escopo, EN-05):
- `WORKSPACE_MARKER` / `WORKSPACE_SUBDIR`: MECANISMO de âncora (ADR-003/ADR-043),
  não vocabulário de layout — permanecem em `_paths` (K-03 intocável).
- Nomes das pastas top-level estáveis (`engine`, `memory`, `tests`, `Templates`,
  `ADRs`, `docs`, `History`, `manual`): sem caso de renomeação e sem duplicação;
  extrair seria parametrização especulativa.
- `PHASE_ARTIFACT_PATTERNS` / `DEFAULT_EXEMPT_DIRS` (`_zero_poluicao`): política
  do gate de higiene, não naming de layout.
"""
from __future__ import annotations

import re as _re

# ─────────────────────────────────────────────────────────────────────────────
# Prefixo das pastas de histórico-de-projeto: `<slug>/History-<slug>/` (ADR-040).
# Consumido por `_paths.project_history_dir` (composição) e pelo gate
# `_zero_poluicao` (classificação roteado × órfão).
# ─────────────────────────────────────────────────────────────────────────────
HISTORY_PREFIX: str = "History-"

# ─────────────────────────────────────────────────────────────────────────────
# Layout do arquivamento da árvore de agentes v5 (ADR-072): segmentos, sob a raiz
# do workspace, onde `agents/` vive ARQUIVADA pós-paridade v6. Consumido por
# `_paths.agents_dir()` (camada de LEITURA do texto v5 congelado).
# ─────────────────────────────────────────────────────────────────────────────
AGENTS_ARCHIVE_SEGMENTS: tuple[str, ...] = ("History", "agents-v5.3.0")

# ─────────────────────────────────────────────────────────────────────────────
# PHASE_LABELS (Opção A naming): id-do-agente → Nome capitalizado da subpasta de
# fase `NN-Nome`. CAMADA DE COMPAT-LEITURA v5 (LEGADA — ADR-069): vocabulário de
# LEITURA/ROTEAMENTO dos artefatos v5 (Slides/Videos/safetrip) e do harness de
# eval v5 — NÃO é mutada para 7 fases (racional completo no ADR-069).
# ─────────────────────────────────────────────────────────────────────────────
PHASE_LABELS: dict[str, str] = {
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

# ─────────────────────────────────────────────────────────────────────────────
# PHASE_LABELS_V6 — vocabulário de ESCRITA das 7 fases v6 (ADR-069). Espelha
# `schemas.cycle_state.PHASE_SEQUENCE_V6` (SSOT da SEQUÊNCIA do orquestrador)
# com o naming de subpasta `NN-Nome`. Os NÚMEROS 01..07 têm significado v6
# (posição na sequência de 7), distintos dos 00..12 v5.
# ─────────────────────────────────────────────────────────────────────────────
PHASE_LABELS_V6: dict[str, str] = {
    "01-spec": "01-Spec",
    "02-threat": "02-Threat",
    "03-plan": "03-Plan",
    "04-execute": "04-Execute",
    "05-verify": "05-Verify",
    "06-review": "06-Review",
    "07-retrospective": "07-Retrospective",
}


def v6_short_name_to_id() -> dict[str, str]:
    """Mapa DERIVADO nome-curto-da-fase → id `NN-nome` (ex.: `'spec' → '01-spec'`).

    Substitui a segunda tabela `_V6_PHASE_TO_LABEL` que vivia em `_paths` (edição
    dupla — EN-05): derivação em tempo de chamada a partir de `PHASE_LABELS_V6`,
    logo renomear/mover uma fase na tabela propaga aqui por construção
    (RS-CFG-006). Consumido por `_paths.phase_dir_v6`.
    """
    return {phase_id.split("-", 1)[1]: phase_id for phase_id in PHASE_LABELS_V6}


# ─────────────────────────────────────────────────────────────────────────────
# Validação POR IMPORT (decisão plan: config é código — falha alto no import).
# Estrutura, não conteúdo: contagens/valores exatos são oráculo dos TESTES
# (tests/helpers/test_paths.py, tests/test_paths_v6.py — independentes desta
# config por literal hardcoded, anti-tautologia RS-CFG-006).
# ─────────────────────────────────────────────────────────────────────────────
_PHASE_ID_RE = _re.compile(r"^\d{2}-[a-z][a-z0-9-]*$")
_PHASE_NAME_RE = _re.compile(r"^\d{2}-[A-Z][A-Za-z0-9-]*$")
_PATH_SEPARATORS = ("/", "\\")


def _validate() -> None:
    """Valida a ESTRUTURA do vocabulário de layout. Levanta ValueError no import."""
    for nome_tabela, tabela in (
        ("PHASE_LABELS", PHASE_LABELS),
        ("PHASE_LABELS_V6", PHASE_LABELS_V6),
    ):
        if not tabela:
            raise ValueError(f"config layout: {nome_tabela} vazia")
        for fase_id, fase_nome in tabela.items():
            if not _PHASE_ID_RE.match(fase_id):
                raise ValueError(
                    f"config layout: id de fase inválido em {nome_tabela}: {fase_id!r} "
                    f"(esperado regex {_PHASE_ID_RE.pattern})"
                )
            if not _PHASE_NAME_RE.match(fase_nome):
                raise ValueError(
                    f"config layout: Nome de fase inválido em {nome_tabela}: {fase_nome!r} "
                    f"(esperado regex {_PHASE_NAME_RE.pattern})"
                )
            if fase_id.split("-", 1)[0] != fase_nome.split("-", 1)[0]:
                raise ValueError(
                    f"config layout: NN divergente entre id e Nome em {nome_tabela}: "
                    f"{fase_id!r} → {fase_nome!r}"
                )
    if not HISTORY_PREFIX or not HISTORY_PREFIX.endswith("-"):
        raise ValueError(
            f"config layout: HISTORY_PREFIX deve ser não-vazio e terminar em '-': "
            f"{HISTORY_PREFIX!r}"
        )
    segmentos = (HISTORY_PREFIX, *AGENTS_ARCHIVE_SEGMENTS)
    if not AGENTS_ARCHIVE_SEGMENTS:
        raise ValueError("config layout: AGENTS_ARCHIVE_SEGMENTS vazio")
    for seg in segmentos:
        if not seg or seg in (".", "..") or any(s in seg for s in _PATH_SEPARATORS):
            raise ValueError(
                f"config layout: segmento de path inválido (vazio/traversal/separador): {seg!r}"
            )


_validate()
