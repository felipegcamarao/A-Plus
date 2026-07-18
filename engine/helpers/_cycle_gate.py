#!/usr/bin/env python3
"""_cycle_gate.py — gate executável por fase do orquestrador /pipeline (REL-04.3 / ADR-073).

Para cada fase v6, o orquestrador `/pipeline` chama este gate ao retorno do subagent:
valida os artefatos da fase contra o schema canônico (`validate_artifact`), aplica os
gates executáveis, atualiza `pipeline-state.json` e registra no SafeLog com `ErrorCode`
canônico em caso de bloqueio. Materializa a corrida m (REL-04.7m): a validação dupla
(intra-agente + pre-emit) da v5 vira UMA chamada aqui.

Aditivo (R-01): consome a engine como biblioteca (`validate_artifact`, schemas,
`safelog`, `_error_codes`); não toca o lockstep de `PHASE_LABELS`. Trabalha sobre o
vocabulário v6 de `schemas.cycle_state` (7 fases) — a reconciliação com `PHASE_LABELS`
é do C12.

Contrato de exit codes (CLI):
  0 — fase passou (avançou) OU entrou em awaiting_human (gate humano com aprovação).
  3 — fase BLOQUEADA (artefato inválido / subresultado faltando / aprovação humana ausente).
  2 — erro de uso (fase inválida, state ilegível).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

try:  # modo script
    from _paths import safelog_dir  # type: ignore
except ImportError:  # modo pacote
    from helpers._paths import safelog_dir

from helpers import _progress_file, feature_state
from helpers._error_codes import ErrorCode
from helpers._validate_handoff import validate_artifact
from schemas.cycle_state import (
    PHASE_SEQUENCE_V6,
    CycleState,
    PhaseResult,
)
from schemas.escopo_schema import EscopoSchema
from schemas.threat_model_schema import ThreatModelSchema
from schemas.plano_index_schema import PlanoIndexSchema
from schemas.implementation_log_schema import ImplementationLogSchema
from schemas.test_report_schema import TestReportSchema
from schemas.security_report_schema import SecurityReportSchema
from schemas.staff_review_schema import StaffReviewSchema
from schemas.review_report_schema import ReviewReportSchema
from schemas.retrospective_schema import RetrospectiveSchema

#: Fase v6 → nomes de artefato esperados e seu schema canônico. A fase `verify` tem
#: DOIS artefatos (test ∥ security) — fan-in: ambos precisam validar.
PHASE_ARTIFACT_SCHEMAS: dict[str, dict[str, type]] = {
    "spec": {"escopo": EscopoSchema},
    "threat": {"threat": ThreatModelSchema},
    "plan": {"plan": PlanoIndexSchema},
    "execute": {"impl_log": ImplementationLogSchema},
    "verify": {"test": TestReportSchema, "security": SecurityReportSchema},
    "review": {"staff": StaffReviewSchema, "review": ReviewReportSchema},
    "retrospective": {"retro": RetrospectiveSchema},
}

STATE_FILENAME = "pipeline-state.json"

#: Estado por projeto (REL-05.1, ciclo memoria-v610): arquivo de features e o
#: snapshot/baseline da última avaliação de gate — mesmo trilho do pipeline-state.
FEATURES_FILENAME_TEMPLATE = "features-{slug}.json"
FEATURES_BASELINE_TEMPLATE = "features-{slug}.baseline.json"

#: Fases 4-7: janelas em que agentes escrevem estado de features — o gate roda a
#: verificação redundante por diff estrutural (RS-GRD-006, camada 2 da decisão D-03).
FEATURE_GUARD_PHASES: frozenset[str] = frozenset(
    {"execute", "verify", "review", "retrospective"}
)

#: Memória de sessão (REL-05.2): progress-[slug].md escrito pelo TRILHO a cada
#: avaliação de gate — mesmo diretório do pipeline-state.json.
PROGRESS_FILENAME_TEMPLATE = "progress-{slug}.md"


def progress_path(project_dir: Path, slug: str) -> Path:
    """Path do progress-[slug].md do projeto (trilho do pipeline-state)."""
    return Path(project_dir) / PROGRESS_FILENAME_TEMPLATE.format(slug=slug)


def features_paths(project_dir: Path, slug: str) -> tuple[Path, Path]:
    """(features_path, baseline_path) do projeto — trilho do pipeline-state."""
    base = Path(project_dir)
    return (
        base / FEATURES_FILENAME_TEMPLATE.format(slug=slug),
        base / FEATURES_BASELINE_TEMPLATE.format(slug=slug),
    )


# ── I/O do estado ─────────────────────────────────────────────────────
def state_path(project_dir: Path) -> Path:
    return Path(project_dir) / STATE_FILENAME


def load_state(project_dir: Path) -> CycleState:
    raw = state_path(project_dir).read_text(encoding="utf-8")
    return CycleState.model_validate_json(raw)


def save_state(project_dir: Path, state: CycleState) -> Path:
    p = state_path(project_dir)
    p.write_text(state.model_dump_json(indent=2), encoding="utf-8")
    return p


# ── verificação redundante do estado de features (RS-GRD-006 / D-03) ──
def evaluate_features_guard(
    features_path: Optional[Path], baseline_path: Optional[Path]
) -> tuple[bool, Optional[str], str]:
    """Camada 2 da decisão D-03: diff estrutural do features-[slug].json entre
    fases. Retorna ``(aplicavel, error_code, detail)`` — puro, sem escrita.

    Aceita APENAS mudanças em passes/verificado_por/commit_ref desde o snapshot
    da avaliação anterior; descrição/critério alterado ou feature adicionada/
    removida bloqueia (detecta inclusive edição direta FORA do helper —
    RS-FST-001 é a camada 1). Baseline ilegível = fail-closed. Projeto sem
    features file (ciclos legados) → guard não-aplicável, gate segue.
    """
    if features_path is None or not Path(features_path).is_file():
        return (False, None, "features-[slug].json ausente — guard não aplicável")
    try:
        current = feature_state.load(features_path)
    except feature_state.FeatureStateError as exc:
        return (True, ErrorCode.VALIDATION_FAIL.value,
                f"features-[slug].json inválido: {exc}")
    if baseline_path is None or not Path(baseline_path).is_file():
        return (True, None,
                "sem snapshot anterior — 1ª avaliação (baseline será gravado no pass)")
    try:
        base = feature_state.load(baseline_path)
    except feature_state.FeatureStateError as exc:
        return (True, ErrorCode.VALIDATION_FAIL.value,
                f"baseline de features ilegível (fail-closed — RS-GRD-006): {exc}")
    violations = feature_state.structural_diff(base, current)
    if violations:
        return (True, ErrorCode.VALIDATION_FAIL.value,
                "RS-GRD-006: mutação estrutural não-autorizada do features-[slug].json "
                "entre fases (apenas passes/verificado_por/commit_ref podem mudar): "
                + "; ".join(violations))
    return (True, None, "diff estrutural ok (toggle-only)")


def evaluate_features_completion(
    features_path: Optional[Path], human_approval: Optional[str]
) -> tuple[bool, Optional[str], str]:
    """Gate de encerramento (fase 7): passes=true em 100% das features OU desvio
    documentado com aprovação humana textual (R-03). Retorna
    ``(aplicavel, error_code, detail)`` — puro, sem escrita.

    O caminho de desvio é EXPLÍCITO e verificável: o texto de ``--approval``
    precisa conter a palavra 'desvio' E citar TODOS os ids pendentes — silêncio
    ou aprovação genérica não destrava (default-deny, mesmo idioma do gate
    humano ADR-060).
    """
    if features_path is None or not Path(features_path).is_file():
        return (False, None, "features-[slug].json ausente — gate de 100% não aplicável")
    try:
        state = feature_state.load(features_path)
    except feature_state.FeatureStateError as exc:
        return (True, ErrorCode.VALIDATION_FAIL.value,
                f"features-[slug].json inválido no encerramento: {exc}")
    pendentes = state.pending_ids()
    if not pendentes:
        return (True, None, "features 100% passes=true")
    ap = human_approval or ""
    if "desvio" in ap.lower() and all(pid in ap for pid in pendentes):
        return (True, None,
                f"desvio documentado + aprovação textual cobre pendentes {pendentes} (R-03)")
    return (True, ErrorCode.GATE_NOT_SATISFIED.value,
            f"R-03: encerramento exige passes=true em 100% — pendentes: {pendentes}. "
            "Desvio só com aprovação textual contendo a palavra 'desvio' e citando "
            "TODOS os ids pendentes.")


# ── relógio de frontmatter monotônico por ciclo (MB-5/REL-06 — PROC-02) ──
def _parse_frontmatter_created_at(path: Path) -> Optional[datetime]:
    """`created_at` do frontmatter de um artefato (.md com `---` ou .json).

    Tolerante POR DESIGN (não quebra artefatos existentes): arquivo ilegível,
    sem frontmatter, sem `created_at` ou com valor não-ISO → None (o artefato
    fica FORA da checagem de relógio; a validação de schema é de outro gate).
    """
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return None
    raw: object = None
    stripped = text.lstrip()
    if stripped.startswith("{"):
        try:
            raw = json.loads(stripped).get("created_at")
        except (ValueError, AttributeError):
            return None
    else:
        m = re.match(
            "^\N{ZERO WIDTH NO-BREAK SPACE}?---[ \\t]*\\n"
            "(?P<fm>.*?)\\n---[ \\t]*(?:\\n|$)",
            text, re.DOTALL)  # BOM opcional tolerado (escritas Windows)
        if not m:
            return None
        try:  # SSOT do parser mínimo (ADR-015 Sentinel)
            from helpers._yaml_codec import parse_frontmatter
            raw = parse_frontmatter(m.group("fm")).get("created_at")
        except Exception:  # noqa: BLE001 — tolerante: fora da checagem
            return None
    if raw is None:
        return None
    try:
        dt = datetime.fromisoformat(str(raw).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    # Comparação homogênea: aware → UTC-naive (artefatos reais usam naive).
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def evaluate_frontmatter_clock(
    artifacts: dict[str, Path], baseline: Optional[datetime]
) -> tuple[bool, Optional[str], str]:
    """Relógio de frontmatter MONOTÔNICO por ciclo (estende PROC-02 aos
    artefatos — carry-over dos desvios REL-04/REL-05). Puro, sem escrita:
    ``(aplicavel, error_code, detail)``.

    Opt-in como os demais guards (mesmo idioma da curadoria): ``baseline=None``
    → não-aplicável (ciclos legados/E2E intactos). Com baseline informado (o
    trilho passa o relógio da avaliação ANTERIOR — ex.: `updated_at` do
    pipeline-state), todo artefato NOVO da fase cujo frontmatter declare
    `created_at` ANTERIOR ao baseline é timestamp REGRESSIVO → bloqueia com
    VALIDATION_FAIL. Artefato sem `created_at` legível fica fora da checagem
    (compat: nem todo artefato tem frontmatter — a convenção morde só quem
    declara o campo).
    """
    if baseline is None:
        return (False, None,
                "relógio de frontmatter não habilitado (sem baseline)")
    if baseline.tzinfo is not None:
        baseline = baseline.astimezone(timezone.utc).replace(tzinfo=None)
    regressivos: list[str] = []
    for name, path in sorted(artifacts.items()):
        if path is None or not Path(path).is_file():
            continue  # ausência é problema do gate de schema, não do relógio
        created = _parse_frontmatter_created_at(Path(path))
        if created is not None and created < baseline:
            regressivos.append(
                f"{name} (created_at={created.isoformat()} < "
                f"baseline={baseline.isoformat()})")
    if regressivos:
        return (True, ErrorCode.VALIDATION_FAIL.value,
                "PROC-02: created_at de artefato do ciclo REGREDIU vs a "
                "avaliação anterior (relógio de frontmatter monotônico): "
                + "; ".join(regressivos))
    return (True, None, "relógio de frontmatter monotônico ok")


def update_features_baseline(
    features_path: Path, baseline_path: Path
) -> Optional[Path]:
    """Persiste o snapshot pós-gate (mesmo trilho do pipeline-state).

    Reusa a escrita guardada+atômica do helper (RS-ATM-004): o próprio update do
    baseline valida o conteúdo e, se um baseline anterior existir, só aceita
    avanço toggle-only. Retorna o path gravado ou None (features ausente).
    """
    if not Path(features_path).is_file():
        return None
    current = feature_state.load(features_path)
    return_path = Path(baseline_path)
    feature_state.save(return_path, current, allow_create=True)
    return return_path


# ── avaliação pura ────────────────────────────────────────────────────
def evaluate_phase(
    phase_name: str,
    artifacts: dict[str, Path],
    *,
    human_approval: Optional[str] = None,
    schemas_override: Optional[dict[str, dict[str, type]]] = None,
    features_path: Optional[Path] = None,
    features_baseline_path: Optional[Path] = None,
    curation_backlog_path: Optional[Path] = None,
    curation_current_version: Optional[str] = None,
    clock_baseline: Optional[datetime] = None,
) -> PhaseResult:
    """Valida os artefatos da fase contra os schemas canônicos (fan-in quando há mais
    de um). Não escreve nem loga — result-pattern. Para fases de gate humano, exige
    `human_approval` textual (ADR-060: silêncio = STOP).

    `schemas_override` permite injetar um mapa fase→artefato→schema (usado pelo E2E
    para exercitar a máquina de estados com um schema trivial, sem construir os 9
    artefatos canônicos).

    Estado de features (REL-05.1, ciclo memoria-v610): quando `features_path` é
    informado e o arquivo existe, as fases 4-7 ganham a verificação redundante por
    diff estrutural contra `features_baseline_path` (RS-GRD-006) e a fase terminal
    (retrospective) ganha o gate de encerramento passes=100%-ou-desvio-aprovado
    (R-03). A persistência do snapshot pós-pass é do CHAMADOR
    (`update_features_baseline`) — esta função permanece pura.

    Curadoria de memória (REL-05.3 / CA-10): quando `curation_backlog_path` é
    informado, a fase terminal ganha o gate executável de curadoria
    (`helpers._curation_gate`) — encerramento BLOQUEIA com item de backlog sem
    destino terminal (Pendente não é terminal), sunset vencido
    (`curation_current_version`) ou decay sem decisão. Opt-in como os guards
    de features: `None` → não-aplicável (ciclos legados/E2E intactos).
    """
    table = schemas_override if schemas_override is not None else PHASE_ARTIFACT_SCHEMAS
    if phase_name not in table:
        raise ValueError(f"fase desconhecida: {phase_name!r}")
    expected = table[phase_name]
    subresults: dict[str, str] = {}
    error_code: str | None = None
    detail_parts: list[str] = []

    for name, schema in expected.items():
        path = artifacts.get(name)
        if path is None or not Path(path).is_file():
            subresults[name] = "blocked"
            error_code = ErrorCode.VALIDATION_FAIL.value
            detail_parts.append(f"artefato '{name}' ausente")
            continue
        result = validate_artifact(Path(path), schema)
        if result.ok:
            subresults[name] = "passed"
        else:
            subresults[name] = "blocked"
            error_code = (result.error_code.value
                          if getattr(result, "error_code", None) is not None
                          else ErrorCode.VALIDATION_FAIL.value)
            detail_parts.append(f"artefato '{name}' inválido")

    from schemas.cycle_state import HUMAN_GATE_PHASES

    # ── relógio de frontmatter monotônico (MB-5/REL-06 — PROC-02 estendido
    # aos artefatos): opt-in via clock_baseline (None → ciclos legados/E2E
    # intactos); created_at regressivo vs a avaliação anterior bloqueia. ──
    ran_ck, code_ck, det_ck = evaluate_frontmatter_clock(artifacts, clock_baseline)
    if ran_ck:
        subresults["frontmatter_clock"] = "blocked" if code_ck else "passed"
        if code_ck:
            error_code = error_code or code_ck
            detail_parts.append(det_ck)

    # ── estado de features (fases 4-7): guard redundante + gate de 100% ──
    if phase_name in FEATURE_GUARD_PHASES:
        ran, code, det = evaluate_features_guard(features_path, features_baseline_path)
        if ran:
            subresults["features_guard"] = "blocked" if code else "passed"
            if code:
                error_code = error_code or code
                detail_parts.append(det)
        if phase_name == PHASE_SEQUENCE_V6[-1]:  # encerramento (retrospective)
            ran7, code7, det7 = evaluate_features_completion(features_path, human_approval)
            if ran7:
                subresults["features_complete"] = "blocked" if code7 else "passed"
                if code7:
                    error_code = error_code or code7
                    detail_parts.append(det7)
            # gate executável de curadoria (REL-05.3/CA-10 — RS-CUR-002):
            # "retrospectiva não encerra com backlog não-triado".
            from helpers._curation_gate import evaluate_curation_gate

            ran_c, code_c, det_c = evaluate_curation_gate(
                curation_backlog_path,
                current_version=curation_current_version,
            )
            if ran_c:
                subresults["curation_gate"] = "blocked" if code_c else "passed"
                if code_c:
                    error_code = error_code or code_c
                    detail_parts.append(det_c)

    all_valid = all(v == "passed" for v in subresults.values())

    # Gate humano (ADR-015/ADR-060): além dos artefatos válidos, exige GO textual.
    if all_valid and phase_name in HUMAN_GATE_PHASES and not (human_approval or "").strip():
        return PhaseResult(
            phase=phase_name, outcome="blocked", subresults=subresults,
            error_code=ErrorCode.GATE_NOT_SATISFIED.value,
            detail="gate humano sem aprovação textual (STOP default-deny — ADR-060)",
        )

    if all_valid:
        return PhaseResult(
            phase=phase_name, outcome="passed", subresults=subresults,
            human_approval=(human_approval or None) if phase_name in HUMAN_GATE_PHASES else None,
            detail="ok",
        )
    return PhaseResult(
        phase=phase_name, outcome="blocked", subresults=subresults,
        error_code=error_code or ErrorCode.VALIDATION_FAIL.value,
        detail="; ".join(detail_parts) or "bloqueado",
    )


def advance_state(state: CycleState, result: PhaseResult, *, now: datetime) -> CycleState:
    """Aplica o resultado ao estado (puro; retorna novo CycleState).

    - blocked → status='blocked' (não avança);
    - passed em gate humano → status='awaiting_human' (aguarda /pipeline resume);
    - passed em fase terminal → status='done';
    - passed em fase intermediária → avança fase_atual, status='running'.
    """
    from schemas.cycle_state import HUMAN_GATE_PHASES

    results = dict(state.results)
    results[result.phase] = result
    data = state.model_dump()
    data["results"] = results
    data["updated_at"] = now

    if result.outcome == "blocked":
        data["status"] = "blocked"
    elif state.is_terminal_phase:
        data["status"] = "done"
    elif result.phase in HUMAN_GATE_PHASES and not (result.human_approval or "").strip():
        data["status"] = "awaiting_human"
    else:
        data["status"] = "running"
        data["fase_atual"] = state.fase_atual + 1
    return CycleState.model_validate(data)


# ── progress file (REL-05.2 — memória de sessão escrita pelo TRILHO) ──
def _default_feito(state_after: CycleState) -> list[str]:
    done = [
        f"fase {PHASE_SEQUENCE_V6.index(name) + 1} ({name}): gate passed"
        for name in PHASE_SEQUENCE_V6
        if state_after.results.get(name) is not None
        and state_after.results[name].outcome == "passed"
    ]
    return done or ["(nenhuma fase concluida ainda)"]


def _default_falta(state_after: CycleState) -> list[str]:
    todo = [
        f"fase {PHASE_SEQUENCE_V6.index(name) + 1} ({name})"
        for name in PHASE_SEQUENCE_V6
        if not (state_after.results.get(name) is not None
                and state_after.results[name].outcome == "passed")
    ]
    return todo or ["(nada — todas as fases passaram)"]


def _proximo_passo_unico(state_after: CycleState, result: PhaseResult) -> str:
    if result.outcome == "blocked":
        return (
            f"corrigir o bloqueio da fase {result.phase} "
            f"(error_code={result.error_code}) e re-rodar o gate"
        )
    if state_after.status == "awaiting_human":
        return (
            f"apresentar STOP/GO ao operador e re-rodar o gate da fase "
            f"{result.phase} com --approval (silencio = STOP)"
        )
    if state_after.status == "done":
        return "ciclo encerrado (status=done) — nada a retomar"
    return (
        f"spawnar o subagent da fase {state_after.current_phase_name} "
        "e rodar o gate ao retorno"
    )


def write_progress_update(
    project_dir: Path,
    state_after: CycleState,
    result: PhaseResult,
    *,
    feito: Optional[list[str]] = None,
    falta: Optional[list[str]] = None,
) -> Path:
    """Escreve/atualiza `progress-[slug].md` após UMA avaliação de gate — pass
    OU bloqueio (REL-05.2 / CA-07). A escrita é do TRILHO determinístico, com
    timestamp do próprio relógio no momento da escrita (PROC-02) — nunca por
    honra do agente. `feito`/`falta` opcionais permitem ao orquestrador
    enriquecer as seções; o default é derivado do estado do ciclo.
    """
    idx = PHASE_SEQUENCE_V6.index(state_after.current_phase_name) + 1
    fase_desc = (
        f"{idx} ({state_after.current_phase_name}) — status {state_after.status}"
    )
    bloqueios: list[str] = []
    if result.outcome == "blocked":
        bloqueios = [f"{result.error_code}: {result.detail}"]
    return _progress_file.update_progress(
        progress_path(project_dir, state_after.slug),
        state_after.slug,
        fase_desc,
        feito if feito else _default_feito(state_after),
        falta if falta else _default_falta(state_after),
        bloqueios,
        _proximo_passo_unico(state_after, result),
        label=f"gate da fase {result.phase}: {result.outcome}",
    )


# ── telemetria memory_applied (REL-05.4 / D-09 / RS-TEL-003) ─────────
def cycle_run_id(state: CycleState) -> UUID:
    """run_id determinístico do CICLO (uuid5 sobre slug+created_at).

    Correlaciona no safelog cross-projeto os eventos de memória do MESMO ciclo
    (memory_surfaced emitido pelas fases via memory_reader + memory_applied do
    trilho) — é a chave de agrupamento da regra N=3 do `aggregate_run`.
    """
    return uuid5(
        NAMESPACE_URL,
        f"pipeline-aplus/cycle/{state.slug}/{state.created_at.isoformat()}",
    )


def emit_memory_applied(retro_path: Path, state: CycleState) -> None:
    """Emite `memory_applied` no safelog a partir do artefato VALIDADO da fase 7.

    Materializa a decisão D-09: applied é julgamento DECLARADO pela
    Retrospective (campo `memoria_aplicada` do RetrospectiveSchema), nunca
    auto-detectado. Payload confinado (RS-TEL-003): só os IDS vão ao safelog —
    a justificativa fica no artefato. Best-effort (R-01): falha vira
    RuntimeWarning, nunca muda o veredito do gate. Campo vazio/ausente
    (retros legadas) → nenhum evento.
    """
    try:
        from helpers._validate_handoff import _detect_and_parse
        from helpers.safelog import log_execution

        parsed, _ = _detect_and_parse(
            Path(retro_path).read_text(encoding="utf-8")
        )
        retro = RetrospectiveSchema.model_validate(parsed)
        if not retro.memoria_aplicada:
            return
        ids = [item.id for item in retro.memoria_aplicada]
        log_execution(
            run_id=cycle_run_id(state),
            agent_name="12-retrospective",
            phase="Closing",
            step="memory_applied",
            status="success",
            project_path=safelog_dir(),
            memory_telemetry={
                "event": "memory_applied",
                "ids": ids,
                "contadores": {"applied": len(ids)},
            },
        )
    except Exception as exc:  # noqa: BLE001 — best-effort (R-01)
        warnings.warn(
            f"_cycle_gate: memory_applied não emitido ({type(exc).__name__})",
            RuntimeWarning, stacklevel=2,
        )


# ── SafeLog (best-effort) ─────────────────────────────────────────────
def _log(phase_name: str, result: PhaseResult, slug: str) -> None:
    try:
        from helpers.safelog import log_execution

        log_execution(
            run_id=uuid4(),
            agent_name="00-brief",  # placeholder canônico até o lockstep v6 (C12)
            phase="Setup",
            step=f"cycle-gate-{phase_name}-{result.outcome}"[:100],
            status="success" if result.outcome == "passed" else "failure",
            error_code=result.error_code,
            project_path=safelog_dir(),
        )
    except Exception as exc:  # noqa: BLE001 — best-effort (R-01)
        warnings.warn(
            f"_cycle_gate: SafeLog indisponível ({type(exc).__name__})",
            RuntimeWarning, stacklevel=2,
        )


# ── CLI ───────────────────────────────────────────────────────────────
def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cycle_gate", description="Gate executável por fase do /pipeline (ADR-073).")
    parser.add_argument("--project-dir", type=Path, required=True,
                        help="Diretório do projeto (onde vive pipeline-state.json).")
    parser.add_argument("--phase", type=int, required=True,
                        help="Índice 1..7 da fase a avaliar.")
    parser.add_argument("--artifact", action="append", default=[],
                        metavar="nome=caminho",
                        help="Artefato da fase (repetível): ex. test=/path, security=/path.")
    parser.add_argument("--approval", default=None,
                        help="Texto de aprovação humana (fases de gate humano).")
    parser.add_argument("--feito", action="append", default=[],
                        help="Item da seção Feito do progress (repetível; "
                             "enriquecimento opcional do orquestrador).")
    parser.add_argument("--falta", action="append", default=[],
                        help="Item da seção Falta do progress (repetível; "
                             "enriquecimento opcional do orquestrador).")
    parser.add_argument("--now", default=None,
                        help="ISO timestamp (para determinismo em teste); default: agora.")
    parser.add_argument("--curation-backlog", type=Path, default=None,
                        help="Backlog de melhorias p/ o gate de curadoria da fase 7 "
                             "(REL-05.3; ausente = gate não-aplicável).")
    parser.add_argument("--curation-version", default=None,
                        help="Versão corrente p/ o passe de sunset no gate de "
                             "curadoria (ex.: v6.1.0).")
    parser.add_argument("--clock-baseline", default=None,
                        help="ISO timestamp da avaliação ANTERIOR p/ o relógio "
                             "de frontmatter monotônico (MB-5/PROC-02; ausente "
                             "= checagem não-aplicável).")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2

    if not (1 <= args.phase <= len(PHASE_SEQUENCE_V6)):
        print(f"ERRO: --phase deve estar em 1..{len(PHASE_SEQUENCE_V6)}", file=sys.stderr)
        return 2
    phase_name = PHASE_SEQUENCE_V6[args.phase - 1]

    artifacts: dict[str, Path] = {}
    for item in args.artifact:
        if "=" not in item:
            print(f"ERRO: --artifact malformado: {item!r} (use nome=caminho)", file=sys.stderr)
            return 2
        k, v = item.split("=", 1)
        artifacts[k.strip()] = Path(v.strip())

    try:
        state = load_state(args.project_dir)
    except Exception as exc:  # noqa: BLE001
        print(f"ERRO: pipeline-state.json ilegível: {exc}", file=sys.stderr)
        return 2

    now = (datetime.fromisoformat(args.now) if args.now
           else datetime.now(timezone.utc))
    feats_p, base_p = features_paths(args.project_dir, state.slug)
    result = evaluate_phase(
        phase_name, artifacts, human_approval=args.approval,
        features_path=feats_p, features_baseline_path=base_p,
        curation_backlog_path=args.curation_backlog,
        curation_current_version=args.curation_version,
        clock_baseline=(datetime.fromisoformat(args.clock_baseline)
                        if args.clock_baseline else None),
    )
    new_state = advance_state(state, result, now=now)
    save_state(args.project_dir, new_state)
    _log(phase_name, result, state.slug)

    # Telemetria memory_applied (REL-05.4 / D-09): quando o gate da fase 7
    # PASSA com artefato retro validado, o TRILHO emite os ids declarados em
    # memoria_aplicada no safelog cross-projeto (best-effort; só ids).
    if (result.outcome == "passed"
            and phase_name == PHASE_SEQUENCE_V6[-1]
            and artifacts.get("retro") is not None):
        emit_memory_applied(artifacts["retro"], state)

    # Memória de sessão (REL-05.2 / CA-07): o TRILHO escreve o progress a cada
    # avaliação — pass OU bloqueio — com timestamp próprio (PROC-02). Falha na
    # escrita não muda o veredito do gate, mas NUNCA é silenciosa.
    try:
        write_progress_update(
            args.project_dir, new_state, result,
            feito=args.feito or None, falta=args.falta or None,
        )
    except (_progress_file.ProgressFileError, OSError) as exc:
        print(f"AVISO: progress-[slug].md não atualizado: {exc}", file=sys.stderr)

    # Snapshot pós-gate (RS-GRD-006): só quando a fase PASSOU — o próximo gate
    # compara contra este estado; escrita guardada+atômica (RS-ATM-004). A fase
    # plan também semeia o baseline: é ela que cria o features-[slug].json, e o
    # 1º gate de execute já compara contra o estado autorizado no 2º gate humano.
    if result.outcome == "passed" and phase_name in (FEATURE_GUARD_PHASES | {"plan"}):
        try:
            update_features_baseline(feats_p, base_p)
        except feature_state.FeatureStateError as exc:
            print(f"AVISO: snapshot de features não atualizado: {exc}", file=sys.stderr)

    if result.outcome == "blocked":
        print(f"BLOQUEADO fase={phase_name}: {result.detail} "
              f"(error_code={result.error_code})", file=sys.stderr)
        return 3
    print(f"OK fase={phase_name} status={new_state.status} "
          f"proxima={new_state.next_phase_name() or '(terminal)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
