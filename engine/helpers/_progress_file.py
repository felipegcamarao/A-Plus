#!/usr/bin/env python3
"""_progress_file.py — progress-[slug].md do orquestrador (REL-05.2 / decisão Q3).

Memória de SESSÃO da tríade long-horizon (progress file + features-[slug].json +
git log). O arquivo é escrito pelo TRILHO DETERMINÍSTICO do orquestrador
(`helpers._cycle_gate`) a cada avaliação de gate — nunca por honra do agente —
com timestamp do relógio do PRÓPRIO orquestrador no momento da escrita (PROC-02).

Formato (decisão Q3 do operador — D-08: Markdown curto padronizado, NÃO JSON):
cabeçalho ``# Progress — <slug>`` + 1..N blocos de atualização append-only
``## Atualizacao <timestamp ISO> — <label>``, cada um com linha opcional
``Fase corrente: ...`` e EXATAMENTE as 4 seções obrigatórias:

    ### Feito · ### Falta · ### Bloqueios · ### Proximo passo unico

"Proximo passo unico" tem exatamente 1 item (bullet) — é a instrução de retomada
de uma sessão nova. O parser é FAIL-CLOSED: seção faltante/duplicada, timestamp
não-ISO ou próximo passo ≠ 1 item ⇒ `ProgressFormatError` (o recovery cai no
fallback git em vez de retomar errado).

Escrita atômica (RS-ATM-004): o documento COMPLETO é revalidado pelo próprio
parser antes de tocar disco e gravado via tempfile no mesmo volume + os.replace
(reuso de `helpers.feature_state._atomic_write`) — interrupção nunca deixa o
progress truncado.

O implementation-log-[slug].md NÃO participa da retomada: é narrativa auditável
da execução (G10), não fonte de progresso.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

# Import compatível com os dois modos de invocação (script e pacote) — mesmo
# idioma de helpers.feature_state: âncora engine/ em sys.path.
_ENGINE_DIR = Path(__file__).resolve().parent.parent
if str(_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(_ENGINE_DIR))

from helpers.feature_state import _atomic_write  # noqa: E402  (RS-ATM-004)

__all__ = [
    "REQUIRED_SECTIONS",
    "ProgressFileError",
    "ProgressFormatError",
    "ProgressUpdate",
    "ProgressDoc",
    "render_progress",
    "render_update",
    "parse_progress",
    "load_progress",
    "update_progress",
]

#: As 4 seções obrigatórias, na ordem canônica de render (decisão Q3).
REQUIRED_SECTIONS: tuple[str, ...] = (
    "Feito",
    "Falta",
    "Bloqueios",
    "Proximo passo unico",
)

#: Placeholder para seção de lista sem itens (a seção NUNCA fica vazia).
EMPTY_ITEM = "(nenhum)"

_HEADER_RE = re.compile(r"^#\s+Progress\s+[—-]+\s+(\S+)")
_UPDATE_RE = re.compile(r"^##\s+Atualizacao\s+(\S+)(?:\s+[—-]+\s+(.*))?\s*$")
_SECTION_RE = re.compile(r"^###\s+(.+?)\s*$")
_FASE_RE = re.compile(r"^Fase corrente:\s+(.+?)\s*$")


class ProgressFileError(Exception):
    """Base das falhas do progress file."""


class ProgressFormatError(ProgressFileError):
    """Progress fora do formato Q3 (seção faltante/duplicada, timestamp inválido,
    próximo passo ≠ 1 item, linha órfã). Fail-closed: quem consome NÃO retoma."""


# ─────────────────────────────────────────────────────────────────────────────
# Modelo parseado (puro, sem I/O)
# ─────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class ProgressUpdate:
    """Um bloco `## Atualizacao` parseado e validado (as 4 seções presentes)."""

    timestamp: str
    label: str
    fase: str | None
    feito: list[str] = field(default_factory=list)
    falta: list[str] = field(default_factory=list)
    bloqueios: list[str] = field(default_factory=list)
    proximo_passo_unico: str = ""


@dataclass(frozen=True)
class ProgressDoc:
    """Documento completo parseado — `latest` é o estado de retomada."""

    slug: str
    updates: list[ProgressUpdate] = field(default_factory=list)

    @property
    def latest(self) -> ProgressUpdate:
        return self.updates[-1]


# ─────────────────────────────────────────────────────────────────────────────
# Render (timestamp interno — PROC-02)
# ─────────────────────────────────────────────────────────────────────────────
def _now_iso(now: datetime | None) -> str:
    """Timestamp do relógio de QUEM ESCREVE (o orquestrador), no momento da
    escrita (PROC-02). `now` explícito existe só para determinismo em teste."""
    dt = now if now is not None else datetime.now(timezone.utc).astimezone()
    return dt.isoformat(timespec="seconds")

def _bullets(items: list[str]) -> str:
    """Renderiza itens como bullets `- `; lista vazia vira o placeholder.
    Item multi-linha é indentado (continuação), preservando o parse 1-item."""
    clean = [i.strip() for i in items if i and i.strip()]
    if not clean:
        clean = [EMPTY_ITEM]
    return "\n".join(
        "- " + item.replace("\n", "\n  ") for item in clean
    )


def render_update(
    fase: str,
    feito: list[str],
    falta: list[str],
    bloqueios: list[str],
    proximo_passo_unico: str,
    *,
    label: str = "",
    now: datetime | None = None,
) -> str:
    """Renderiza UM bloco de atualização com as 4 seções obrigatórias (Q3).

    `proximo_passo_unico` é str (exatamente 1 item POR CONSTRUÇÃO); o timestamp
    é gerado internamente (PROC-02 — nunca fornecido pelo subagent).
    """
    if not (proximo_passo_unico or "").strip():
        raise ProgressFormatError(
            "proximo_passo_unico vazio — a retomada exige exatamente 1 item"
        )
    ts = _now_iso(now)
    head = f"## Atualizacao {ts}" + (f" — {label.strip()}" if label.strip() else "")
    parts = [head, "", f"Fase corrente: {fase.strip()}", ""]
    for title, items in (
        ("Feito", feito),
        ("Falta", falta),
        ("Bloqueios", bloqueios),
        ("Proximo passo unico", [proximo_passo_unico]),
    ):
        parts += [f"### {title}", _bullets(items), ""]
    return "\n".join(parts).rstrip() + "\n"


def render_progress(
    slug: str,
    fase: str,
    feito: list[str],
    falta: list[str],
    bloqueios: list[str],
    proximo_passo_unico: str,
    *,
    label: str = "",
    now: datetime | None = None,
) -> str:
    """Documento completo (cabeçalho com slug + 1 bloco de atualização)."""
    header = (
        f"# Progress — {slug}\n"
        "\n"
        "> Escrito pelo TRILHO do orquestrador a cada avaliacao de gate\n"
        "> (REL-05.2; PROC-02: timestamps do orquestrador; 4 secoes — Q3).\n"
        "> Retomada: este arquivo + features-[slug].json + git log.\n"
        "> O implementation-log e narrativa auditavel, NAO fonte de progresso.\n"
        "\n"
    )
    return header + render_update(
        fase, feito, falta, bloqueios, proximo_passo_unico, label=label, now=now
    )


# ─────────────────────────────────────────────────────────────────────────────
# Parse / validação (fail-closed — o teste de recovery consome daqui)
# ─────────────────────────────────────────────────────────────────────────────
def _finish_section(
    sections: dict, section: str | None, items: list[str], where: str
) -> None:
    if section is None:
        return
    if not items:
        raise ProgressFormatError(f"secao '{section}' sem itens em {where}")
    sections[section] = items


def _close_update(update: dict | None, updates: list[ProgressUpdate]) -> None:
    if update is None:
        return
    missing = [s for s in REQUIRED_SECTIONS if s not in update["sections"]]
    if missing:
        raise ProgressFormatError(
            f"atualizacao '{update['timestamp']}' sem secao obrigatoria: {missing} "
            f"(exigidas: {list(REQUIRED_SECTIONS)})"
        )
    proximo = update["sections"]["Proximo passo unico"]
    if len(proximo) != 1:
        raise ProgressFormatError(
            "secao 'Proximo passo unico' exige EXATAMENTE 1 item; "
            f"encontrados {len(proximo)} em '{update['timestamp']}'"
        )
    updates.append(
        ProgressUpdate(
            timestamp=update["timestamp"],
            label=update["label"],
            fase=update["fase"],
            feito=update["sections"]["Feito"],
            falta=update["sections"]["Falta"],
            bloqueios=update["sections"]["Bloqueios"],
            proximo_passo_unico=proximo[0],
        )
    )


def parse_progress(text: str) -> ProgressDoc:
    """Valida o formato Q3 e retorna o documento parseado (PURO, sem I/O).

    Fail-closed: qualquer desvio do formato — cabeçalho sem slug, nenhum bloco
    de atualização, timestamp não-ISO, seção faltante/duplicada/desconhecida,
    próximo passo ≠ 1 item, linha órfã fora de seção — levanta
    `ProgressFormatError`. TODOS os blocos são validados (não só o último):
    um histórico corrompido não é base confiável de retomada.
    """
    lines = text.splitlines()
    slug: str | None = None
    updates: list[ProgressUpdate] = []
    current: dict | None = None
    section: str | None = None
    items: list[str] = []

    for raw in lines:
        m_up = _UPDATE_RE.match(raw)
        if m_up:
            if current is not None:
                _finish_section(current["sections"], section, items,
                                current["timestamp"])
            _close_update(current, updates)
            ts, label = m_up.group(1), (m_up.group(2) or "").strip()
            try:
                datetime.fromisoformat(ts)
            except ValueError as exc:
                raise ProgressFormatError(
                    f"timestamp de atualizacao invalido (ISO exigido): {ts!r}"
                ) from exc
            current = {"timestamp": ts, "label": label, "fase": None, "sections": {}}
            section, items = None, []
            continue
        if current is None:
            if slug is None:
                m_h = _HEADER_RE.match(raw)
                if m_h:
                    slug = m_h.group(1)
            continue  # prosa livre do cabeçalho do documento
        m_sec = _SECTION_RE.match(raw)
        if m_sec:
            _finish_section(current["sections"], section, items,
                            current["timestamp"])
            name = m_sec.group(1)
            if name not in REQUIRED_SECTIONS:
                raise ProgressFormatError(
                    f"secao desconhecida '{name}' em '{current['timestamp']}' "
                    f"(permitidas: {list(REQUIRED_SECTIONS)})"
                )
            if name in current["sections"]:
                raise ProgressFormatError(
                    f"secao duplicada '{name}' em '{current['timestamp']}'"
                )
            section, items = name, []
            continue
        m_fase = _FASE_RE.match(raw)
        if m_fase and section is None:
            current["fase"] = m_fase.group(1)
            continue
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("- "):
            if section is None:
                raise ProgressFormatError(
                    f"item fora de secao em '{current['timestamp']}': {stripped!r}"
                )
            items.append(stripped[2:].strip())
        elif raw.startswith((" ", "\t")) and section is not None and items:
            items[-1] = items[-1] + "\n" + stripped  # continuação do item
        else:
            raise ProgressFormatError(
                f"linha orfa (fora do formato Q3) em '{current['timestamp']}': "
                f"{stripped!r}"
            )

    if current is not None:
        _finish_section(current["sections"], section, items, current["timestamp"])
    _close_update(current, updates)

    if slug is None:
        raise ProgressFormatError(
            "cabecalho '# Progress — <slug>' ausente ou sem slug"
        )
    if not updates:
        raise ProgressFormatError("nenhum bloco '## Atualizacao' no progress file")
    return ProgressDoc(slug=slug, updates=updates)


def load_progress(path: Path | str) -> ProgressDoc:
    """Lê e valida o progress file (fail-closed).

    Raises:
        ProgressFileError: arquivo ausente.
        ProgressFormatError: conteúdo fora do formato Q3 (inclui truncado).
    """
    p = Path(path)
    if not p.is_file():
        raise ProgressFileError(f"progress file ausente: {p}")
    return parse_progress(p.read_text(encoding="utf-8", errors="replace"))


# ─────────────────────────────────────────────────────────────────────────────
# Escrita (trilho do orquestrador — append atômico)
# ─────────────────────────────────────────────────────────────────────────────
def update_progress(
    path: Path | str,
    slug: str,
    fase: str,
    feito: list[str],
    falta: list[str],
    bloqueios: list[str],
    proximo_passo_unico: str,
    *,
    label: str = "",
    now: datetime | None = None,
) -> Path:
    """APPEND de uma atualização (cria o documento se não existir) — PROC-02.

    Sequência fail-closed: se o arquivo existe, ele precisa parsear (não se
    apende histórico a um progress corrompido — `ProgressFormatError` sobe para
    o chamador diagnosticar); o documento NOVO completo é revalidado pelo
    parser ANTES do write; a gravação é atômica (RS-ATM-004: tempfile no mesmo
    volume + os.replace) — interrupção nunca deixa o progress truncado.
    """
    p = Path(path)
    if p.is_file():
        existing = p.read_text(encoding="utf-8", errors="replace")
        doc = parse_progress(existing)  # fail-closed sobre histórico corrompido
        if doc.slug != slug:
            raise ProgressFileError(
                f"slug do progress existente ({doc.slug!r}) difere de {slug!r}"
            )
        new_text = (
            existing.rstrip("\n")
            + "\n\n"
            + render_update(
                fase, feito, falta, bloqueios, proximo_passo_unico,
                label=label, now=now,
            )
        )
    else:
        new_text = render_progress(
            slug, fase, feito, falta, bloqueios, proximo_passo_unico,
            label=label, now=now,
        )
    parse_progress(new_text)  # pré-condição: nunca gravar documento inválido
    _atomic_write(p, new_text)
    return p
