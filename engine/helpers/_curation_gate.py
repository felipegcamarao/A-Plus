#!/usr/bin/env python3
"""_curation_gate.py — gate executável de curadoria da memória (REL-05.3 / CA-10).

"Retrospectiva não encerra com backlog não-triado": este módulo verifica que
TODO item de `memory/agent-improvement-backlog.md` tem um DESTINO TERMINAL
único registrado —

  * **aplicado** no ciclo (inclui "fechado formalmente"/"resolvida");
  * **DEBT** com ciclo-alvo (DEBT.md/matriz 99 — inclui o vocabulário legado
    "Roteado → REL-NN", cuja autoridade é a matriz do roadmap);
  * **deletado** com justificativa.

"Pendente" NÃO é estado terminal. O parser é TOLERANTE ao formato legado real
(seções `###` de prosa + entradas hash-guarded com frontmatter) e FAIL-CLOSED:
item sem linha de `Status` legível conta como NÃO-triado. Itens com MÚLTIPLAS
linhas de `Status` (append por ciclo) são classificados pela ÚLTIMA linha —
semântica documentada em `_last_status` (decisão OBS-REV-02, MB-5/REL-06).

No mesmo passe o gate checa:
  * **sunset** (REL-02.9 / ADR-058): entrada ativa do catálogo RS-*/R-* com
    `revisar_em` <= versão corrente e sem decisão → bloqueia;
  * **decay terminal** (Q4/REL-05.4): candidatos apontados pela telemetria
    (`aggregate_run.candidatos_decay_terminal`) ainda presentes na memória sem
    decisão (nem deletados nem reconfirmados) → bloqueia.

Integração: `helpers._cycle_gate.evaluate_phase` chama `evaluate_curation_gate`
na fase 7 (retrospective) quando o orquestrador informa o backlog — mesmo
padrão opt-in dos guards de features (ciclos legados/testes E2E intactos).

A saída `--report` gera a TABELA de triagem (item → veredito-proposto →
justificativa) consumida pelo gate humano PRÓPRIO da curadoria (Q1/RS-CUR-002):
a proposta é do código; o veredito final é da retrospective + operador. Este
módulo NUNCA escreve em memória — deleções/reabilitações são exclusivas do
`memory_writer` (RS-015).
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# Âncora engine/ para resolver `schemas` nos dois modos de invocação (mesmo
# idioma de helpers.feature_state).
_ENGINE_DIR = Path(__file__).resolve().parent.parent
if str(_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(_ENGINE_DIR))

try:  # modo script: python helpers\_curation_gate.py
    from _error_codes import ErrorCode  # type: ignore
except ImportError:  # modo pacote: python -m helpers._curation_gate (PROC-04)
    from helpers._error_codes import ErrorCode

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

#: Categorias de destino. TERMINAIS satisfazem o gate; o resto bloqueia.
CATEGORIAS_TERMINAIS: frozenset[str] = frozenset({"aplicado", "debt", "deletado"})
CATEGORIAS_NAO_TERMINAIS: frozenset[str] = frozenset({"pendente", "ilegivel"})

# ── regexes do parser tolerante ───────────────────────────────────────────────
#: Entrada hash-guarded: frontmatter que COMEÇA com `id:` (separadores `---`
#: soltos do formato legado não casam — não são seguidos por `id:`).
_FM_ENTRY_RE = re.compile(
    r"^---[ \t]*\n(?P<fm>id:[^\n]*\n.*?)\n---[ \t]*\n",
    re.DOTALL | re.MULTILINE,
)
_FM_ID_RE = re.compile(r"^id:\s*(?P<id>\S+)", re.MULTILINE)
#: Linha de Status (legado `- **Status**: X` e hash-guarded `  - Status: X`).
_STATUS_LINE_RE = re.compile(
    r"^\s*[-*]?\s*(?:\*\*)?Status(?:\*\*)?\s*:\s*(?P<status>.+?)\s*$",
    re.MULTILINE | re.IGNORECASE,
)
#: Alvo de ciclo aceito num destino DEBT/roteado (REL-NN[.n] ou vN.N.N).
_CICLO_ALVO_RE = re.compile(r"(?:REL-\d+(?:\.\d+)*|v\d+\.\d+(?:\.\d+)?)")
#: Cabeçalho de workflow em prosa ou em entry (`- **WF-12: ...` / `**WF-19 -- ...`).
_WF_HEADER_RE = re.compile(r"\*\*WF-(?P<num>\d{2})\b")
_WF_CONFIRM_RE = re.compile(
    r"[uúUÚ]ltima confirma[cç][aã]o:\s*(?P<data>\d{4}-\d{2}-\d{2})"
)


@dataclass(frozen=True)
class BacklogItem:
    """Um item triável do backlog (seção legada `###` ou entrada hash-guarded)."""

    item_id: str          # heading (legado) ou uuid do frontmatter
    fonte: str            # "legado" | "hash-guarded"
    linha: int            # 1-based, para saída acionável
    status_bruto: str | None
    categoria: str        # aplicado | debt | deletado | pendente | ilegivel

    @property
    def triado(self) -> bool:
        return self.categoria in CATEGORIAS_TERMINAIS


def classify_status(status: str | None) -> str:
    """Classifica a ÚLTIMA linha de Status de um item em categoria de destino.

    Fail-closed: vocabulário desconhecido, DEBT/roteado SEM ciclo-alvo e
    deleção SEM justificativa caem em `ilegivel` (não-terminal).
    """
    if status is None or not status.strip():
        return "ilegivel"
    s = status.strip().lower()
    if s.startswith("pendente"):
        return "pendente"
    if re.match(r"^deletad[oa]\b", s):
        # deleção só é terminal COM justificativa além da palavra
        resto = re.sub(r"^deletad[oa]\b", "", s).strip(" -—:.")
        return "deletado" if len(resto) >= 10 else "ilegivel"
    if re.match(r"^(aplicad[oa]|fechad[oa]|resolvid[oa])\b", s):
        return "aplicado"
    if "rotead" in s or s.startswith("debt"):
        # DEBT/roteado exige ciclo-alvo explícito (REL-NN ou vN.N.N)
        return "debt" if _CICLO_ALVO_RE.search(status) else "ilegivel"
    return "ilegivel"


def _last_status(block: str) -> str | None:
    """Retorna a ÚLTIMA linha `Status:` do bloco do item — semântica DOCUMENTADA.

    DECISÃO OBS-REV-02 (MB-5/REL-06, CA-10): entre "documentar a semântica da
    última linha" e "restringir o regex ao nível do item", fica a PRIMEIRA. O
    backlog real acumula linhas de `Status` por APPEND ao longo dos ciclos — a
    curadoria adiciona uma linha terminal NOVA sem reescrever o histórico do
    item (ex.: gap `5d79f0de`, que carrega `Status: Pendente` seguido de
    `Status: Aplicado em 2026-07-03 (curadoria v6.1.0)` e É terminal). A última
    linha é, por convenção de escrita do trilho, o estado VIGENTE; restringir o
    regex (só o 1º match, ou só bullets de 1º nível) reclassificaria esses
    itens legítimos como não-terminais e quebraria o passe real da curadoria
    v6.1.0. Trade-off aceito e coberto por teste (multi-Status nos DOIS
    sentidos): uma linha `Status:` em conteúdo aninhado conta para o PRÓPRIO
    item — nunca vaza para o vizinho, porque o `block` recebido já vem
    delimitado por heading (região legada) ou por frontmatter (hash-guarded)
    em `parse_backlog`, ANTES de qualquer match. Regressão para estado
    não-terminal via append (ex.: `Aplicado` seguido de `Pendente`) é lida
    como não-terminal — fail-closed correto: o estado mais recente manda.
    """
    matches = _STATUS_LINE_RE.findall(block)
    return matches[-1] if matches else None


def parse_backlog(text: str) -> list[BacklogItem]:
    """Parser tolerante do backlog real (formato misto legado + hash-guarded).

    * Região LEGADA (antes da 1ª entrada com frontmatter): um item por heading
      `### `; headings `## ` são agrupadores; `---` soltos são separadores.
    * Entradas HASH-GUARDED: um item por frontmatter iniciado por `id:`;
      headings dentro do body NÃO abrem item novo (o corpo pertence à entrada).
    * Item sem linha de Status → categoria `ilegivel` (fail-closed).
    """
    items: list[BacklogItem] = []
    fm_matches = list(_FM_ENTRY_RE.finditer(text))
    legacy_end = fm_matches[0].start() if fm_matches else len(text)

    # — região legada: blocos por heading ### —
    legacy = text[:legacy_end]
    heading_re = re.compile(r"^###\s+(?P<titulo>.+?)\s*$", re.MULTILINE)
    headings = list(heading_re.finditer(legacy))
    for i, h in enumerate(headings):
        end = headings[i + 1].start() if i + 1 < len(headings) else len(legacy)
        # o item termina no próximo agrupador ## se vier antes do próximo ###
        next_group = re.search(r"^##\s", legacy[h.end():end], re.MULTILINE)
        block_end = h.end() + next_group.start() if next_group else end
        block = legacy[h.start():block_end]
        status = _last_status(block)
        items.append(BacklogItem(
            item_id=h.group("titulo")[:100],
            fonte="legado",
            linha=legacy[: h.start()].count("\n") + 1,
            status_bruto=status,
            categoria=classify_status(status),
        ))

    # — entradas hash-guarded: frontmatter + body até a próxima entrada —
    for i, m in enumerate(fm_matches):
        end = fm_matches[i + 1].start() if i + 1 < len(fm_matches) else len(text)
        body = text[m.end():end]
        mid = _FM_ID_RE.search(m.group("fm"))
        entry_id = mid.group("id") if mid else "(frontmatter-sem-id)"
        status = _last_status(body)
        items.append(BacklogItem(
            item_id=entry_id,
            fonte="hash-guarded",
            linha=text[: m.start()].count("\n") + 1,
            status_bruto=status,
            categoria=classify_status(status),
        ))
    return items


# ── sunset (REL-02.9 / ADR-058) ───────────────────────────────────────────────
class CurationVersionError(ValueError):
    """Versão malformada no passe de sunset — fail-closed (OBS-REV-03/CA-11).

    Carrega o `error_code` canônico VALIDATION_FAIL; o adaptador do trilho
    (`evaluate_curation_gate`) a converte em BLOQUEIO com código — a comparação
    de sunset nunca estoura ValueError cru nem passa em silêncio.
    """

    error_code: str = ErrorCode.VALIDATION_FAIL.value


def _semver_key(v: str) -> tuple[int, ...]:
    """Chave de comparação semver (`v6.1.0` → ``(6, 1, 0)``).

    OBS-REV-03 (MB-5/REL-06): fail-closed — valor fora de
    ``vMAJOR.MINOR[.PATCH]`` numérico levanta `CurationVersionError`
    (error_code VALIDATION_FAIL) com mensagem acionável, em vez do
    ValueError cru de ``int()``.
    """
    try:
        return tuple(int(p) for p in str(v).lstrip("v").split("."))
    except ValueError:
        raise CurationVersionError(
            f"versao malformada no passe de sunset: {v!r} — esperado "
            "vMAJOR.MINOR.PATCH numerico (ex.: v6.2.0); corrija o valor de "
            "--version ou o revisar_em da entrada de catalogo "
            "(fail-closed, VALIDATION_FAIL)"
        ) from None


def sunset_due_ids(
    current_version: str,
    catalogs: list[dict] | None = None,
) -> list[str]:
    """Ids ATIVOS do catálogo RS-*/R-* com `revisar_em` <= versão corrente.

    `catalogs` é injetável para teste (lista de dicts id→CatalogEntry);
    default = catálogo real (`schemas._rs_catalog`).
    """
    if catalogs is None:
        from schemas._rs_catalog import R_CATALOG, RS_CATALOG
        catalogs = [RS_CATALOG, R_CATALOG]
    cur = _semver_key(current_version)
    return sorted(
        e.id
        for cat in catalogs
        for e in cat.values()
        if e.status == "ativo" and _semver_key(e.revisar_em) <= cur
    )


# ── decay terminal (Q4 — consome candidatos_decay_terminal do aggregate_run) ──
def decay_sem_decisao(
    candidatos: list[str],
    memory_files: list[Path] | None,
) -> list[str]:
    """Candidatos a decay terminal AINDA sem decisão de curadoria.

    Decisão registrada = a entrada foi DELETADA (id ausente dos arquivos) ou
    RECONFIRMADA (`verificado_em` preenchido pela reabilitação). Fail-closed:
    sem `memory_files` para cruzar, TODO candidato conta como sem decisão.
    """
    if not candidatos:
        return []
    if not memory_files:
        return sorted(candidatos)
    try:  # modo script
        from memory_reader import parse_entries  # type: ignore
    except ImportError:  # modo pacote
        from helpers.memory_reader import parse_entries
    vivos: dict[str, dict] = {}
    for f in memory_files:
        for e in parse_entries(Path(f)):  # read-only (sem audit → sem side effect)
            eid = e["frontmatter"].get("id")
            if eid:
                vivos[str(eid)] = e["frontmatter"]
    pendentes = [
        cid for cid in candidatos
        if cid in vivos and not vivos[cid].get("verificado_em")
    ]
    return sorted(pendentes)


# ── resultado + gate ──────────────────────────────────────────────────────────
@dataclass
class CurationResult:
    """Resultado estruturado do passe de verificação (saída acionável)."""

    itens: list[BacklogItem] = field(default_factory=list)
    nao_triados: list[BacklogItem] = field(default_factory=list)
    sunset_vencidas: list[str] = field(default_factory=list)
    decay_pendentes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not (self.nao_triados or self.sunset_vencidas or self.decay_pendentes)

    def detail(self) -> str:
        if self.ok:
            return (
                f"curadoria satisfeita: {len(self.itens)} itens do backlog com "
                "destino terminal; sunset e decay sem pendência"
            )
        parts: list[str] = []
        if self.nao_triados:
            listagem = "; ".join(
                f"{i.item_id} (linha {i.linha}, status={i.status_bruto!r})"
                for i in self.nao_triados
            )
            parts.append(
                f"{len(self.nao_triados)} item(ns) de backlog SEM destino "
                f"terminal (Pendente/ilegível não encerra): {listagem}"
            )
        if self.sunset_vencidas:
            parts.append(
                "sunset vencido (ADR-058) sem decisão: "
                + ", ".join(self.sunset_vencidas)
            )
        if self.decay_pendentes:
            parts.append(
                "candidatos a decay terminal sem decisão (deletar via "
                "memory_writer OU reconfirmar): " + ", ".join(self.decay_pendentes)
            )
        return "RS-CUR-002/CA-10 — " + " | ".join(parts)


def evaluate_curation(
    backlog_path: Path,
    *,
    current_version: str | None = None,
    catalogs: list[dict] | None = None,
    candidatos_decay: list[str] | None = None,
    memory_files: list[Path] | None = None,
) -> CurationResult:
    """Avalia o mandato de curadoria (puro/read-only — nenhuma escrita)."""
    text = Path(backlog_path).read_text(encoding="utf-8")
    itens = parse_backlog(text)
    res = CurationResult(itens=itens)
    res.nao_triados = [i for i in itens if not i.triado]
    if current_version:
        res.sunset_vencidas = sunset_due_ids(current_version, catalogs)
    if candidatos_decay:
        res.decay_pendentes = decay_sem_decisao(candidatos_decay, memory_files)
    return res


def evaluate_curation_gate(
    backlog_path: Path | None,
    *,
    current_version: str | None = None,
    catalogs: list[dict] | None = None,
    candidatos_decay: list[str] | None = None,
    memory_files: list[Path] | None = None,
) -> tuple[bool, str | None, str]:
    """Adaptador para o `_cycle_gate` (fase 7): ``(aplicavel, error_code, detail)``.

    Opt-in como os guards de features: `backlog_path=None` → não-aplicável
    (ciclos legados/testes E2E seguem intactos). Backlog informado mas ausente
    ou ilegível → FAIL-CLOSED (bloqueia).
    """
    if backlog_path is None:
        return (False, None, "curadoria não habilitada (sem backlog informado)")
    p = Path(backlog_path)
    if not p.is_file():
        return (True, ErrorCode.GATE_NOT_SATISFIED.value,
                f"backlog informado e AUSENTE (fail-closed): {p}")
    try:
        res = evaluate_curation(
            p, current_version=current_version, catalogs=catalogs,
            candidatos_decay=candidatos_decay, memory_files=memory_files,
        )
    except CurationVersionError as exc:
        # OBS-REV-03: versão malformada (corrente OU revisar_em de catálogo)
        # bloqueia com código canônico — nunca exceção crua no trilho.
        return (True, exc.error_code, f"sunset fail-closed: {exc}")
    except (OSError, UnicodeDecodeError) as exc:
        return (True, ErrorCode.VALIDATION_FAIL.value,
                f"backlog ilegível (fail-closed): {exc}")
    if res.ok:
        return (True, None, res.detail())
    return (True, ErrorCode.GATE_NOT_SATISFIED.value, res.detail())


# ── suporte à triagem da fase 7: tabela item → veredito → justificativa ──────
_VEREDITO_POR_CATEGORIA: dict[str, tuple[str, str]] = {
    "aplicado": ("manter registro (aplicado)",
                 "destino terminal ja registrado no Status"),
    "debt": ("confirmar DEBT (dono + ciclo-alvo em DEBT.md)",
             "destino DEBT/roteado com ciclo-alvo registrado"),
    "deletado": ("manter registro (deletado)",
                 "delecao com justificativa ja registrada"),
    "pendente": ("triar: aplicado-no-ciclo OU DEBT.md (dono+ciclo) OU deletar",
                 "status Pendente nao e destino terminal"),
    "ilegivel": ("fail-closed: triar manualmente e registrar destino terminal",
                 "sem linha de Status legivel ou vocabulario fora do canonico"),
}


def scan_memory_integrity(memory_files: list[Path]) -> dict[str, list[str]]:
    """Varredura READ-ONLY de MEM-01/MEM-02 nos arquivos de memória.

    Recalcula o hash localmente (NUNCA chama `verify_hash_content`, que tem
    efeito colateral de quarentena in-place) — nenhuma escrita acontece aqui.
    """
    import hashlib

    try:  # modo script
        from memory_reader import parse_entries  # type: ignore
    except ImportError:  # modo pacote
        from helpers.memory_reader import parse_entries

    sem_hash: list[str] = []
    hash_mismatch: list[str] = []
    quarentenadas: list[str] = []
    for f in memory_files:
        for e in parse_entries(Path(f)):
            fm = e["frontmatter"]
            eid = f"{Path(f).name}:{fm.get('id', '(sem-id)')}"
            if fm.get("quarantine") is True:
                quarentenadas.append(eid)
                continue
            expected = fm.get("hash_content")
            if not expected:
                sem_hash.append(eid)
            elif hashlib.sha256(
                    e["body"].encode("utf-8")).hexdigest() != str(expected):
                hash_mismatch.append(eid)
    return {
        "sem_hash": sem_hash,
        "hash_mismatch": hash_mismatch,
        "quarentenadas": quarentenadas,
    }


def scan_workflow_confirmations(workflows_path: Path) -> dict[str, str | None]:
    """Mapa WF-NN → data da última confirmação (None = nunca confirmada).

    Line-based e tolerante: associa cada linha de confirmação ao cabeçalho
    WF-NN mais próximo acima (cobre prosa legada E entradas hash-guarded).
    """
    confirmations: dict[str, str | None] = {}
    current: str | None = None
    for line in Path(workflows_path).read_text(encoding="utf-8").splitlines():
        h = _WF_HEADER_RE.search(line)
        if h:
            current = f"WF-{h.group('num')}"
            confirmations.setdefault(current, None)
        c = _WF_CONFIRM_RE.search(line)
        if c and current:
            prev = confirmations.get(current)
            if prev is None or c.group("data") > prev:
                confirmations[current] = c.group("data")
    return confirmations


def workflow_decay_candidates(
    confirmations: dict[str, str | None], cutoff_iso: str
) -> list[str]:
    """WFs sem confirmação OU com última confirmação anterior ao corte."""
    return sorted(
        wf for wf, data in confirmations.items()
        if data is None or data < cutoff_iso
    )


def build_triage_rows(
    backlog_path: Path,
    *,
    memory_files: list[Path] | None = None,
    workflows_path: Path | None = None,
    cutoff_iso: str | None = None,
    current_version: str | None = None,
    catalogs: list[dict] | None = None,
    candidatos_decay: list[str] | None = None,
) -> list[dict[str, str]]:
    """Linhas da tabela de triagem: item → veredito-PROPOSTO → justificativa.

    A proposta é gerada por CÓDIGO; o veredito final é da retrospective +
    operador (gate humano próprio Q1). Read-only.
    """
    rows: list[dict[str, str]] = []
    for item in parse_backlog(Path(backlog_path).read_text(encoding="utf-8")):
        veredito, justif = _VEREDITO_POR_CATEGORIA[item.categoria]
        rows.append({
            "item": f"backlog {item.fonte}: {item.item_id}",
            "veredito_proposto": veredito,
            "justificativa": f"{justif} (linha {item.linha}, "
                             f"status={item.status_bruto!r})",
        })
    if memory_files:
        integridade = scan_memory_integrity(memory_files)
        for eid in integridade["sem_hash"] + integridade["hash_mismatch"]:
            rows.append({
                "item": f"MEM-01 {eid}",
                "veredito_proposto": "rehabilitate_entry (re-scan + re-hash) "
                                     "OU delete_entry",
                "justificativa": "entrada sem hash_content valido — ilegivel "
                                 "ao reader (RS-012)",
            })
        for eid in integridade["quarentenadas"]:
            rows.append({
                "item": f"MEM-02 {eid}",
                "veredito_proposto": "rehabilitate_entry (re-scan decide) "
                                     "OU delete_entry",
                "justificativa": "entrada em quarentena — saida SO via re-scan "
                                 "com audit (RS-INJ-005)",
            })
    if workflows_path is not None and cutoff_iso:
        confirmations = scan_workflow_confirmations(workflows_path)
        for wf in workflow_decay_candidates(confirmations, cutoff_iso):
            rows.append({
                "item": f"workflow {wf}",
                "veredito_proposto": "confirmar com evidencia (rehabilitate) "
                                     "OU deletar",
                "justificativa": f"ultima confirmacao "
                                 f"{confirmations[wf] or 'ausente'} anterior ao "
                                 f"corte {cutoff_iso}",
            })
    if current_version:
        for rid in sunset_due_ids(current_version, catalogs):
            rows.append({
                "item": f"sunset {rid}",
                "veredito_proposto": "renovar revisar_em OU aposentar "
                                     "(status=aposentado, ADR-058)",
                "justificativa": f"revisar_em vencido para {current_version} "
                                 "(REL-02.9)",
            })
    for cid in decay_sem_decisao(candidatos_decay or [], memory_files):
        rows.append({
            "item": f"decay-terminal {cid}",
            "veredito_proposto": "delete_entry (decay terminal) OU reconfirmar "
                                 "com justificativa",
            "justificativa": "surfaced sem aplicacao por N=3 ciclos "
                             "(telemetria REL-05.4)",
        })
    return rows


def render_triage_table(rows: list[dict[str, str]]) -> str:
    """Tabela markdown `item | veredito-proposto | justificativa` (RS-CUR-002)."""
    def _cell(s: str) -> str:
        return s.replace("|", "/").replace("\n", " ")

    lines = [
        "| item | veredito-proposto | justificativa |",
        "|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {_cell(r['item'])} | {_cell(r['veredito_proposto'])} "
            f"| {_cell(r['justificativa'])} |"
        )
    return "\n".join(lines)


# ── CLI ───────────────────────────────────────────────────────────────────────
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="_curation_gate",
        description="Gate executável de curadoria (REL-05.3): backlog 100% "
                    "triado + sunset + decay; --report gera a tabela de triagem.",
    )
    parser.add_argument("--backlog", required=True,
                        help="Path de memory/agent-improvement-backlog.md.")
    parser.add_argument("--version", default=None,
                        help="Versão corrente p/ o passe de sunset (ex.: v6.1.0).")
    parser.add_argument("--memoria", default=None,
                        help="CSV de arquivos de memória (MEM-01/MEM-02 + decay).")
    parser.add_argument("--workflows", default=None,
                        help="Path de memory/workflows.md (candidatos WF).")
    parser.add_argument("--cutoff", default=None,
                        help="Corte ISO (YYYY-MM-DD) p/ confirmação de workflow.")
    parser.add_argument("--decay-candidates", default=None,
                        help="CSV de ids candidatos a decay terminal "
                             "(saída do aggregate_run).")
    parser.add_argument("--report", action="store_true",
                        help="Modo INFORMATIVO: imprime a tabela de triagem "
                             "(exit 0). Sem --report, modo GATE (exit 0/3).")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2

    memory_files = (
        [Path(s.strip()) for s in args.memoria.split(",") if s.strip()]
        if args.memoria else None
    )
    candidatos = (
        [s.strip() for s in args.decay_candidates.split(",") if s.strip()]
        if args.decay_candidates else None
    )

    if args.report:
        rows = build_triage_rows(
            Path(args.backlog),
            memory_files=memory_files,
            workflows_path=Path(args.workflows) if args.workflows else None,
            cutoff_iso=args.cutoff,
            current_version=args.version,
            candidatos_decay=candidatos,
        )
        print(render_triage_table(rows))
        print(f"\n{len(rows)} linha(s) de triagem geradas (proposta por codigo; "
              "veredito final = retrospective + operador, gate Q1).")
        return 0

    ran, code, detail = evaluate_curation_gate(
        Path(args.backlog), current_version=args.version,
        candidatos_decay=candidatos, memory_files=memory_files,
    )
    if code is None:
        print(f"OK: {detail}")
        return 0
    print(f"BLOQUEADO ({code}): {detail}", file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main())
