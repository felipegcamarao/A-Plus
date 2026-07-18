"""
Path discovery helpers — ADR-003 (Pipeline A+ Evolução v3.0.0).

Resolve workspace root dinamicamente subindo na árvore de diretórios até encontrar
`.workspace-marker.json`. Elimina paths absolutos hardcoded em agentes.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────────────
# Config única de LAYOUT (ADR-075 — EN-05): as tabelas de fase, o prefixo
# `History-` e o layout do arquivamento de `agents/` vivem em `engine/config.py`
# — ÚNICA definição no workspace. Import FILE-RELATIVE (self-contained, K-03/
# ADR-043): `engine/` é localizado a partir de `__file__` (mesmo idioma do
# bootstrap de `schemas` em `_slug_or_raise`), sem env var, cwd ou path absoluto
# — o marker segue como única âncora do WORKSPACE; a config é âncora de CÓDIGO.
# Os resolvers leem os atributos NO MOMENTO DA CHAMADA (`_layout_config.X`):
# renomear uma fase na config propaga sem edição dupla (RS-CFG-006). Os aliases
# módulo-nível abaixo (PHASE_LABELS etc.) são camada de COMPAT de import para os
# consumidores históricos — mesmo objeto da config, nunca cópia.
# ─────────────────────────────────────────────────────────────────────────────
_ENGINE_DIR = str(Path(__file__).resolve().parent.parent)  # engine/
if _ENGINE_DIR not in sys.path:
    sys.path.insert(0, _ENGINE_DIR)
import config as _layout_config  # noqa: E402

WORKSPACE_MARKER = ".workspace-marker.json"

# ─────────────────────────────────────────────────────────────────────────────
# WORKSPACE_SUBDIR (ADR-043 — workspace self-contained / migração 2-camadas
# ADR-036). Segmento que separa o diretório do marker (`find_workspace_root()`)
# da raiz lógica do workspace `A+ AGENTS`. Com o marker self-contained na RAIZ de
# `A+ AGENTS` (ADR-043) o segmento é VAZIO e os resolvers compõem
# `find_workspace_root() / WORKSPACE_SUBDIR / ...` == `find_workspace_root() / ...`
# (em pathlib, `Path / "" / "x" == Path / "x"`). Parametrizar aqui mata o literal
# hardcoded espalhado pelos resolvers (R-07) e torna a âncora do workspace a
# ÚNICA fonte de verdade. NÃO reintroduzir o literal `"A+ AGENTS"` inline.
#
# Marker self-contained (ADR-043): a âncora `find_workspace_root()` JÁ é a raiz
# de `A+ AGENTS`, logo WORKSPACE_SUBDIR = "" e os resolvers compõem direto a
# partir dela (segmento eliminado — alvos absolutos IDÊNTICOS aos de antes da
# migração). Migração 2-camadas concluída (ADR-036): marker movido p/ a raiz de
# `A+ AGENTS` + flip do segmento NO MESMO passo (sem janela de root ambíguo).
WORKSPACE_SUBDIR = ""


def _aplus_root() -> Path:
    """Raiz lógica do workspace `A+ AGENTS` (SSOT de composição — R-07).

    `find_workspace_root()` (âncora do marker) + `WORKSPACE_SUBDIR`. Com o marker
    self-contained (ADR-043) `WORKSPACE_SUBDIR == ""`, então isto é IDÊNTICO a
    `find_workspace_root()`. Todos os resolvers compõem a partir daqui — zero
    literal `"A+ AGENTS"` inline (anti path-traversal RS-RT-001 inalterado: a
    validação de `slug` continua ANTES de compor, nos resolvers de roteamento).
    """
    return find_workspace_root() / WORKSPACE_SUBDIR


class WorkspaceMarkerNotFound(Exception):
    """Raised when find_workspace_root() chega à raiz do filesystem sem encontrar o marker."""


def find_workspace_root(start: Path | None = None) -> Path:
    """Sobe na árvore via `Path.parents` até encontrar `.workspace-marker.json`.

    Args:
        start: diretório inicial. Default: `Path(__file__).resolve().parent`.

    Returns:
        Path do diretório que contém o marker (workspace root).

    Raises:
        WorkspaceMarkerNotFound: se nenhum marker for encontrado até a raiz.
    """
    if start is None:
        start = Path(__file__).resolve().parent
    else:
        start = Path(start).resolve()

    current = start if start.is_dir() else start.parent
    candidates = [current, *current.parents]
    for candidate in candidates:
        if (candidate / WORKSPACE_MARKER).is_file():
            return candidate
    raise WorkspaceMarkerNotFound(
        f"`.workspace-marker.json` não encontrado a partir de {start}. "
        "Crie o marker na raiz do workspace (ver ADR-003)."
    )


def memory_dir() -> Path:
    """Pasta canônica de memória do workspace (top-level — v5.0.0/ADR-034)."""
    return _aplus_root() / "memory"


def helpers_dir() -> Path:
    """Pasta canônica dos helpers Python (`engine/helpers` — v5.0.0/ADR-034)."""
    return _aplus_root() / "engine" / "helpers"


def schemas_dir() -> Path:
    """Pasta canônica dos schemas e contratos (`engine/schemas` — v5.0.0/ADR-034)."""
    return _aplus_root() / "engine" / "schemas"


def pipeline_dir() -> Path:
    """DEPRECATED (v5.0.0/MB-04): delegação documentada para agents_dir().

    A pasta de agentes (antes `Pipeline`) passou a `agents/` em MB-04. Retorna o
    MESMO Path de agents_dir() (não há alias físico nem literal 'Pipeline'). Call
    sites legados migram p/ agents_dir() em MB-05/MB-06 (R-04 zero-alias na
    entrega final). NÃO reintroduzir o literal 'Pipeline'.
    """
    return agents_dir()


# ─────────────────────────────────────────────────────────────────────────────
# Resolvers da taxonomia top-level (v5.0.0 — ADR-034/ADR-037).
# Internals repointados em MB-03 para o layout novo: engine/ (runtime), e
# memory/ + tests/ promovidos a top-level. agents_dir() repointada de `Pipeline`
# agents/ em MB-04 (pipeline_dir() agora delega a agents_dir()). Todos resolvem
# via find_workspace_root() (marker), nunca path absoluto (R-07).
# ─────────────────────────────────────────────────────────────────────────────


def engine_dir() -> Path:
    """Pasta do ENGINE (helpers/ e schemas/ como siblings) — `A+ AGENTS/engine`."""
    return _aplus_root() / "engine"


def agents_dir() -> Path:
    """Pasta dos agentes v5 ARQUIVADA — `A+ AGENTS/History/agents-v5.3.0` (ADR-072).

    v6.0.0 (REL-04 C15): com a paridade v6 provada (docs/paridade-semantica-v6.md),
    `agents/` foi arquivada em `History/agents-v5.3.0/` (ADR-039: arquivar, nunca
    deletar). Este resolver passa a ser CAMADA DE LEITURA do texto v5 congelado —
    consumidores (lint, evals v5, testes de compat) seguem funcionando; nenhum
    caminho de ESCRITA v6 o utiliza (a v6 vive em `.claude/agents/`, cap ≤300 —
    ADR-071/ADR-073). Repointada de `Pipeline` p/ `agents/` em MB-04 (R-07/PR-03).
    Resolve via .workspace-marker.json (nunca path absoluto hardcoded — R-07).
    Segmentos do arquivamento vêm da config única de layout (ADR-075 — EN-05).
    """
    return _aplus_root().joinpath(*_layout_config.AGENTS_ARCHIVE_SEGMENTS)


def tests_dir() -> Path:
    """Pasta canônica de testes — `A+ AGENTS/tests` (top-level, unifica agents/schemas/helpers)."""
    return _aplus_root() / "tests"


def templates_dir() -> Path:
    """Pasta canônica de templates — `A+ AGENTS/Templates` (top-level).

    Consolidação com a antiga pasta de templates do engine fica para MB-09/F8.
    """
    return _aplus_root() / "Templates"


def adrs_dir() -> Path:
    """Pasta canônica dos ADRs (`A+ AGENTS/ADRs`). Sem mudança de alvo prevista."""
    return _aplus_root() / "ADRs"


def docs_dir() -> Path:
    """Pasta canônica de docs do produto (`A+ AGENTS/docs`). Sem mudança de alvo."""
    return _aplus_root() / "docs"


def history_dir() -> Path:
    """Pasta canônica de histórico/arquivamento (`A+ AGENTS/History`).

    Destino de ARCHIVE (R-05) e região isenta do gate grep zero-órfã (ADR-039).
    """
    return _aplus_root() / "History"


def manual_dir() -> Path:
    """Pasta canônica do manual operacional (`A+ AGENTS/manual`).

    ALVO (MB-03): ainda NÃO existe fisicamente — hoje o manual é o arquivo
    top-level `MANUAL-OPERACIONAL-PIPELINE-A-PLUS.md`. MB-03 cria a pasta e
    move o manual para dentro. O resolver já aponta para o path pretendido
    (retorna um Path inexistente até lá — não levanta por si).
    """
    return _aplus_root() / "manual"


def memory_dir_or_warn() -> Path:
    """Como `memory_dir()`, mas emite `RuntimeWarning` explícito quando a pasta
    de memória está AUSENTE — matando o fallback silencioso que degradava
    `#06-security` e `#09-docs` (ADR-037).

    Retorna SEMPRE o mesmo Path de `memory_dir()` (degradação graciosa: nunca
    aborta a execução). A mensagem contém APENAS o caminho do diretório —
    nunca conteúdo de entradas, `prompt_content`, `api_key` ou segredos
    (SEG-MIG-04 / ADR-006). `RuntimeWarning` é ignorado por `helpers/pytest.ini`
    (sem regressão de suíte), mas aparece em runs CLI/interativos.
    """
    md = memory_dir()
    if not md.is_dir():
        warnings.warn(
            f"_paths: diretório de memória ausente em {md} — memória será "
            "tratada como vazia (degradação graciosa). Verifique o layout do "
            "workspace e o .workspace-marker.json.",
            RuntimeWarning,
            stacklevel=2,
        )
    return md


# ─────────────────────────────────────────────────────────────────────────────
# Resolvers de ROTEAMENTO POR PROJETO/FASE (v5.2.0 — ADR-040 / ADR-041).
#
# SSOT do roteamento de outputs (R-07): toda execução futura grava os
# artefatos-DE-FASE em `A+ AGENTS/<slug>/History-<slug>/<NN-Nome>-<slug>/`.
# `slug_validator` (ADR-008) é aplicado DENTRO dos resolvers ANTES de compor
# qualquer pasta — defesa anti path-traversal na FRONTEIRA da SSOT (RS-RT-001).
#
# DISTINÇÃO INVIOLÁVEL: `memory_dir()` e `safelog_dir()` permanecem CROSS-PROJETO
# (no repo/engine) — NUNCA na pasta do projeto. Só artefatos-de-fase roteiam.
# Todos resolvem via `find_workspace_root()` (.workspace-marker.json) — zero
# path absoluto hardcoded (R-07).
# ─────────────────────────────────────────────────────────────────────────────

# PHASE_LABELS (Opção A naming): id-do-agente → Nome capitalizado da subpasta de
# fase `NN-Nome`. 13 entradas (00..12). DEFINIÇÃO na config única de layout
# (`engine/config.py` — ADR-075/EN-05); aqui vive apenas o ALIAS de compat de
# import (mesmo objeto). CAMADA DE COMPAT-LEITURA v5 (LEGADA — REL-04.4/ADR-069):
# vocabulário de LEITURA/ROTEAMENTO dos artefatos v5 (Slides/Videos/safetrip) e
# do harness de eval v5 — NÃO é mutada para 7 fases; a consolidação 13→7 é
# ADITIVA na camada v6 (`PHASE_LABELS_V6` + `phase_dir_v6`; racional completo da
# coexistência versionada no ADR-069, exceção sancionada pelo ADR-036/ADR-067).
PHASE_LABELS: dict[str, str] = _layout_config.PHASE_LABELS

# PHASE_LABELS_V6 — vocabulário de ESCRITA das 7 fases v6 (ADR-069). Espelha
# `schemas.cycle_state.PHASE_SEQUENCE_V6` com o naming de subpasta `NN-Nome`.
# DEFINIÇÃO em `engine/config.py` (ADR-075); alias de compat (mesmo objeto).
# Os NÚMEROS 01..07 têm significado v6, distintos dos 00..12 v5.
PHASE_LABELS_V6: dict[str, str] = _layout_config.PHASE_LABELS_V6

#: Mapa fase-do-orquestrador (cycle_state) → chave de `PHASE_LABELS_V6`.
#: DERIVADO de `config.PHASE_LABELS_V6` (`v6_short_name_to_id()` — ADR-075):
#: deixou de ser segunda tabela mantida à mão. Alias módulo-nível para compat;
#: `phase_dir_v6` deriva EM TEMPO DE CHAMADA (renomear na config propaga).
_V6_PHASE_TO_LABEL: dict[str, str] = _layout_config.v6_short_name_to_id()


def _slug_or_raise(slug: str) -> str:
    """Valida `slug` via a SSOT única `schemas/_base.slug_validator` (ADR-008).

    Import lazy + bootstrap de `sys.path` (engine/): evita ciclo de import-time
    (helpers ↔ schemas) e funciona tanto em modo pacote (`helpers._paths`) quanto
    standalone (`import _paths`). É a defesa anti path-traversal na FRONTEIRA da
    SSOT de roteamento (RS-RT-001) — rejeita slug `..`, vazio, com barra ou
    qualquer caractere fora de `^[a-z0-9-]+$` ANTES de compor qualquer pasta.

    Raises:
        ValueError: slug inválido (delegado ao slug_validator canônico).
    """
    engine = Path(__file__).resolve().parent.parent  # engine/
    if str(engine) not in sys.path:
        sys.path.insert(0, str(engine))
    from schemas._base import slug_validator  # noqa: E402,PLC0415

    return slug_validator(slug)


def project_dir(slug: str) -> Path:
    """Pasta-raiz do projeto X — `A+ AGENTS/<slug>` (resolve via marker — R-07).

    `slug` é validado (ADR-008) ANTES de compor a pasta (anti path-traversal —
    RS-RT-001). Resolver PURO: NÃO cria diretório.
    """
    safe = _slug_or_raise(slug)
    return _aplus_root() / safe


def project_history_dir(slug: str) -> Path:
    """Pasta de histórico do projeto X — `A+ AGENTS/<slug>/History-<slug>` (R-07).

    `slug` validado antes de compor (RS-RT-001). Resolver PURO (sem mkdir).
    """
    safe = _slug_or_raise(slug)
    return project_dir(safe) / f"{_layout_config.HISTORY_PREFIX}{safe}"


def phase_dir(slug: str, fase_label: str) -> Path:
    """Subpasta-de-fase do projeto X — `History-<slug>/<NN-Nome>-<slug>` (ADR-040).

    `fase_label` aceita o id-do-agente (`'08-staff'`) OU o Nome capitalizado
    (`'08-Staff'`) — normalizado (case-insensitive) para a chave canônica de
    `PHASE_LABELS`. Label desconhecido ⇒ `ValueError` (nenhum caller compõe
    paths de fase à mão). `slug` validado antes de compor (RS-RT-001). Resolver
    PURO: NÃO cria diretório (o mkdir fica no #00-Brief — MB-04).

    Raises:
        ValueError: slug inválido OU fase_label fora de PHASE_LABELS.
    """
    safe = _slug_or_raise(slug)
    labels = _layout_config.PHASE_LABELS  # leitura em tempo de chamada (ADR-075)
    key = str(fase_label).strip().lower()
    if key not in labels:
        raise ValueError(
            f"fase_label desconhecido: {fase_label!r}. Esperado um de "
            f"{sorted(labels)} (id do agente) ou o Nome capitalizado "
            "equivalente (ex.: '08-staff' ou '08-Staff')."
        )
    return project_history_dir(safe) / f"{labels[key]}-{safe}"


def legacy_phase_dir(slug: str, fase_label: str) -> Path:
    """Alias explícito de `phase_dir` para LEITURA de artefatos v5 (ADR-069).

    Semanticamente idêntico a `phase_dir` — existe para tornar EXPLÍCITO, no
    call-site, que se está lendo o layout LEGADO v5 (`History-<slug>/08-Staff-<slug>/`
    etc.). Nenhum caminho de ESCRITA v6 deve chamar esta função (v6 escreve via
    `phase_dir_v6`). Resolver PURO (sem mkdir).
    """
    return phase_dir(slug, fase_label)


def phase_dir_v6(slug: str, fase: str) -> Path:
    """Subpasta-de-fase v6 — `History-<slug>/<NN-Nome>-<slug>` (ADR-069).

    `fase` aceita o nome curto da fase do orquestrador (`'spec'`, `'execute'`,
    `'verify'`…, de `cycle_state.PHASE_SEQUENCE_V6`), o id `NN-nome` de
    `PHASE_LABELS_V6` (`'01-spec'`) OU o Nome capitalizado (`'01-Spec'`).
    Label desconhecido ⇒ `ValueError`. `slug` validado antes de compor
    (RS-RT-001). Resolver PURO (sem mkdir). Camada de ESCRITA v6 — distinta da
    camada de leitura legada (`phase_dir`/`legacy_phase_dir`, 13 fases v5).

    Raises:
        ValueError: slug inválido OU fase fora de PHASE_LABELS_V6.
    """
    safe = _slug_or_raise(slug)
    labels_v6 = _layout_config.PHASE_LABELS_V6  # leitura em tempo de chamada (ADR-075)
    short_to_id = _layout_config.v6_short_name_to_id()  # DERIVADO, nunca 2ª tabela
    raw = str(fase).strip()
    key = short_to_id.get(raw.lower(), raw.lower())
    if key not in labels_v6:
        raise ValueError(
            f"fase v6 desconhecida: {fase!r}. Esperado um nome de "
            f"cycle_state.PHASE_SEQUENCE_V6 {sorted(short_to_id)}, "
            f"um id {sorted(labels_v6)} ou o Nome capitalizado equivalente."
        )
    return project_history_dir(safe) / f"{labels_v6[key]}-{safe}"


def ensure_project_scaffold_v6(slug: str) -> dict[str, Path]:
    """Cria (idempotente) as 7 subpastas-de-fase v6 do projeto. ÚNICA função v6
    com side-effect (mkdir). Retorna dict `{fase_id_v6: caminho}`."""
    safe = _slug_or_raise(slug)
    out: dict[str, Path] = {}
    for fase_id in _layout_config.PHASE_LABELS_V6:  # tempo de chamada (ADR-075)
        d = phase_dir_v6(safe, fase_id)
        d.mkdir(parents=True, exist_ok=True)
        out[fase_id] = d
    return out


def safelog_dir() -> Path:
    """Destino CROSS-PROJETO do safelog — `A+ AGENTS/engine` (ADR-041 — gap #3).

    Retorna um DIRETÓRIO (não arquivo): `log_execution(project_path=...)` recebe
    um diretório e apende `safelog.jsonl` dentro. Distinção inviolável: o safelog
    é telemetria CROSS-PROJETO e vive no runtime (`engine/`), NUNCA na pasta do
    projeto. Resolve via marker (R-07). Consumido por `safelog.py` e
    `auto_handoff` (emit/emit_terminal) em MB-03.
    """
    return engine_dir()


def ensure_project_scaffold(slug: str) -> dict[str, Path]:
    """Cria (IDEMPOTENTE) o scaffold de roteamento do projeto X (MB-04 — Opção B).

    Estrutura criada sob `A+ AGENTS/<slug>/`:
        History-<slug>/
            00-Brief-<slug>/   01-Brainstorm-<slug>/   ...   12-Retrospective-<slug>/

    A raiz da pasta do projeto passa a conter APENAS `History-<slug>/` — os
    artefatos vivos (passaporte/impl-log) nascem dentro de
    `History-<slug>/00-Brief-<slug>/` (Opção B ratificada). Diferente dos
    resolvers PUROS (`project_dir`/`phase_dir`), esta é a ÚNICA função do módulo
    com efeito colateral (mkdir) — sinalizado pelo verbo `ensure_`. Usa
    `mkdir(parents=True, exist_ok=True)`: re-execução NÃO duplica nem falha.

    Consumida pelo #00-Brief ao iniciar um projeto (MB-04 §4.1). `slug` validado
    (RS-RT-001) antes de qualquer criação.

    Returns:
        dict {fase_label_id: phase_dir} das 13 subpastas garantidas (00..12).
    """
    safe = _slug_or_raise(slug)
    project_history_dir(safe).mkdir(parents=True, exist_ok=True)
    created: dict[str, Path] = {}
    for fase_id in _layout_config.PHASE_LABELS:  # tempo de chamada (ADR-075)
        d = phase_dir(safe, fase_id)
        d.mkdir(parents=True, exist_ok=True)
        created[fase_id] = d
    return created
