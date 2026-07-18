"""auto_handoff — Helper canônico de delegação entre agentes da Pipeline A+
(v4.2.0+). Substitui as ~10 cópias textuais do bloco "PROMPT PARA A PRÓXIMA
ETAPA" hoje espalhadas pelos agentes #01..#10 por UMA SSOT executável.

ADRs operacionalizados (Block 06):
  - ADR-011 (Pydantic gate inviolável): emit() re-valida HandoffSchema antes
    de qualquer side-effect (defesa em profundidade sobre Block 05).
  - ADR-012 (gate executável determinístico): GateNotSatisfiedError +
    render_copilable_template SSOT.
  - ADR-013 REVISADO (default `auto` em Claude Code, fallback `copilable`):
    detect_harness_capabilities + _resolve_mode em ordem env > caps > fallback.
  - ADR-014 (token budget 2500 — caps literais herdados do schema): cap aplicado
    no schema fonte; render_copilable_template emite blob ≤ 2500 tokens.
  - ADR-015 (12 gates humanos inegociáveis): CANONICAL_12_GATES frozenset +
    GateNotSatisfiedError(missing, required) bloqueia emit() pré-side-effect.
  - ADR-018 (#12 terminal): emit_terminal() contrato exclusivo de #12-Retrospective.
  - ADR-006 (SafeLog anti-leak): log_execution kwargs whitelist-ed; nunca
    `api_key`/`prompt_content`/`output_text`.

R-INV aplicáveis (Block 06):
  - R-01 (aditividade): módulo puramente novo; zero mudança em
    helpers/safelog.py, schemas/*, agentes agents/**/*.md.
  - R-03 (humano-no-loop): gates são pre-condition de emit(); helper
    NÃO substitui ratificação textual do agente origem.
  - R-04 (SSOT): render_copilable_template é a ÚNICA fonte do prompt.
  - R-07 (PT-BR): docstrings e mensagens em português.
  - R-08 (extra=forbid): HandoffSchema valida no Block 05; aqui re-validamos.

API pública (4 funções + 3 helpers exportáveis):
  emit(handoff, *, gates_passed, gates_required, ...) -> EmitResult
  emit_terminal(run_id, summary, artifact_paths, project_path, ...) -> EmitResult
  render_copilable_template(handoff, handoff_path, ...) -> str
  detect_harness_capabilities() -> HarnessCapabilities
  HarnessCapabilities (dataclass frozen)
  GateNotSatisfiedError(ValueError)        [.error_code = ErrorCode.GATE_NOT_SATISFIED]
  BlockedNextPhaseError(RuntimeError)      [.error_code = ErrorCode.BLOCKED_NEXT_PHASE]
  CANONICAL_12_GATES (frozenset[str])
  ErrorCode (str, Enum)                    códigos canônicos de erro (F10 — v5.0.0)

Polish-driven alignment com Block 05 schema canonizado (15 ajustes em
relação ao sub-plano original — documentados no implementation-log
"divergencias_block05_vs_subplano_06"):
  previous_agent     (era from_agent)
  next_agent: str    (era next_agent.name + .gates_required object)
  context_summary    (era summary)
  decision_log       (era decisions)
  created_at         (era emitted_at)
  EmitResult.mode    (era mode_used)
  EmitResult.prompt  (era prompt_text)
  EmitResult.invoked (era invoke_status: ok|fail)
  gates_required vira parâmetro de emit() (não é campo do schema)
  project_path vira parâmetro de emit() (não é campo do schema)
  carry_overs/gates_satisfied/pipeline_version viram parâmetros opcionais
    (não existem no schema canonizado)
  EmitResult.harness_name e safelog_entry_id foram droppados do schema
"""
from __future__ import annotations

import json
import os
import sys
import time
import warnings
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Callable, Iterable, Literal, Optional
from uuid import UUID

# schemas/ é módulo irmão do helpers/ — adicionar ao path se ainda não estiver.
_SCHEMAS_PARENT = Path(__file__).resolve().parent.parent
if str(_SCHEMAS_PARENT) not in sys.path:
    sys.path.insert(0, str(_SCHEMAS_PARENT))

from schemas.handoff_schema import (  # noqa: E402
    DecisionEntry,
    EmitResult,
    HandoffSchema,
)
from schemas.context_budget_schema import ContextHealthSummary  # noqa: E402
from helpers.safelog import log_execution  # noqa: E402
from helpers._paths import safelog_dir  # noqa: E402
from helpers._context_budget import ContextBudget  # noqa: E402


# ─────────────────────────────────────────────────────────────────────
# Constantes canônicas
# ─────────────────────────────────────────────────────────────────────

CANONICAL_12_GATES: frozenset[str] = frozenset({
    "G01_brainstorm_satisfaction_23_23",
    "G02_threat_model_signoff",
    "G03_plan_dod_18_18",
    "G04_block_dod_per_milestone",
    "G05_test_phase_5_quality_gate",
    "G06_sentinel_score_min_6_0",
    "G07_security_audit_signoff",
    "G08_retro_publication",
    "G09_release_gate_binary",
    "G10_release_tag_official",
    "G11_observability_evidence",
    "G12_hosting_canonico_railway",
})

_DEFAULT_MODE_FALLBACK: Literal["copilable", "auto", "hybrid"] = "copilable"
# Versão do HARNESS/Pipeline A+ (campo "Versão Pipeline:" do prompt copilável).
# BUMP A CADA RELEASE (era "v4.2.0", stale desde então — F9 corrigido em v5.2.1).
# NÃO confundir com o "auto-handoff v4.2.0" do cabeçalho do COPILABLE_TEMPLATE,
# que versiona o FORMATO da primitiva de handoff (HandoffSchema), não o release.
_PIPELINE_VERSION: str = "v5.2.1"

_ENV_MODE = "PIPELINE_HANDOFF_MODE"
_ENV_CLAUDE_CODE = "CLAUDE_CODE"
_ENV_ANTHROPIC_SDK = "ANTHROPIC_AGENT_SDK"
_ENV_COPILOT = "COPILOT_AGENT_MODE"
_ENV_PROJECT_PATH = "PIPELINE_PROJECT_PATH"
_ENV_MCP_SERVERS = "MCP_SERVERS"

# ─────────────────────────────────────────────────────────────────────
# Observabilidade econômica (GAP-099 / ADR-016 — F3 v5.3.0)
# ─────────────────────────────────────────────────────────────────────
# Tarifas USD/token de REFERÊNCIA p/ ESTIMATIVA (não billing real). Existem só
# para que `cost_usd` deixe de ser 100% nulo nos call-sites de handoff (o campo
# já estava declarado/whitelisted em SafeLogEntry — ADR-016). São NÚMEROS puros:
# RS-LOG-001/ADR-006 preservado (nenhum prompt_content/api_key/output_text atravessa).
# Valores conservadores da ordem de grandeza Sonnet-class 2026 (input/output USD/Mtok);
# overridáveis por env p/ correlação com `eval_metrics.json` sem editar código.
_COST_USD_PER_INPUT_TOKEN: float = 3.0 / 1_000_000   # ~US$3 / 1M tokens (entrada)
_COST_USD_PER_OUTPUT_TOKEN: float = 15.0 / 1_000_000  # ~US$15 / 1M tokens (saída)
_ENV_COST_IN_PER_MTOK = "PIPELINE_COST_USD_PER_MTOK_IN"
_ENV_COST_OUT_PER_MTOK = "PIPELINE_COST_USD_PER_MTOK_OUT"


def _estimate_cost_usd(tokens_in: int, tokens_out: int) -> float:
    """Estima o custo em USD de uma fase a partir das contagens de tokens (GAP-099).

    Determinística, sem efeito colateral. Lê tarifas override de env
    (`PIPELINE_COST_USD_PER_MTOK_IN/OUT`, USD por 1M tokens) quando presentes —
    caindo para as tarifas de referência. NUNCA levanta (best-effort, R-01): env
    inválido → tarifa default. Retorna >= 0.0 (compatível com o validador
    `cost_usd >= 0.0` de SafeLogEntry).
    """
    def _rate(env_name: str, default_per_mtok_token: float) -> float:
        raw = os.environ.get(env_name)
        if not raw:
            return default_per_mtok_token
        try:
            return max(0.0, float(raw) / 1_000_000)
        except (TypeError, ValueError):
            return default_per_mtok_token

    rate_in = _rate(_ENV_COST_IN_PER_MTOK, _COST_USD_PER_INPUT_TOKEN)
    rate_out = _rate(_ENV_COST_OUT_PER_MTOK, _COST_USD_PER_OUTPUT_TOKEN)
    ti = max(0, int(tokens_in or 0))
    to = max(0, int(tokens_out or 0))
    return round(ti * rate_in + to * rate_out, 6)


# ─────────────────────────────────────────────────────────────────────
# Códigos de erro canônicos (F10 — Pipeline A+ v5.0.0)
# ─────────────────────────────────────────────────────────────────────
# Delta v1.1 / A1: `ErrorCode` vive em `_error_codes.py` (módulo-folha sem deps)
# para que a cadeia de reuso leve do engine não puxe `auto_handoff → schemas.*`.
# Re-importado dual-mode (pacote/script) e re-exportado AQUI — preserva
# `from helpers.auto_handoff import ErrorCode` (identidade do enum preservada).
try:
    from ._error_codes import ErrorCode  # modo pacote
except ImportError:  # pragma: no cover - modo script/__main__
    from _error_codes import ErrorCode


# ─────────────────────────────────────────────────────────────────────
# Exceções customizadas (ADR-015 — gate executável)
# ─────────────────────────────────────────────────────────────────────

class GateNotSatisfiedError(ValueError):
    """Erro levantado quando emit() detecta gates humanos faltantes (R-03/ADR-015).

    Atributos:
      - error_code: ErrorCode.GATE_NOT_SATISFIED (F10 — diagnóstico canônico).
      - missing: lista ordenada dos gates que faltam (∈ CANONICAL_12_GATES)
      - required: lista ordenada completa dos gates requeridos pela fase

    Mensagem segue padrão pt-BR (R-07) para diagnóstico humano direto.
    """

    error_code: ErrorCode = ErrorCode.GATE_NOT_SATISFIED

    def __init__(self, missing: list[str], required: list[str]) -> None:
        self.missing = missing
        self.required = required
        super().__init__(
            f"Gates obrigatórios não satisfeitos: {missing}. "
            f"Lista completa requerida: {required}."
        )


class BlockedNextPhaseError(RuntimeError):
    """Erro levantado quando handoff.block_next_phase=True (ex.: Sentinel score<6.0).

    Usado para que o helper NÃO emita handoff JSON nem invoque próximo agente
    quando o agente origem sinalizou bloqueio (ex.: gate de qualidade reprovou).

    Atributos:
      - error_code: ErrorCode.BLOCKED_NEXT_PHASE (F10 — diagnóstico canônico).
    """

    error_code: ErrorCode = ErrorCode.BLOCKED_NEXT_PHASE


# ─────────────────────────────────────────────────────────────────────
# Capacidades de harness (ADR-013 REVISADO)
# ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class HarnessCapabilities:
    """Capacidades runtime do harness detectado (best-effort).

    Campos:
      - supports_spawn: True quando harness suporta invocação nativa de
        subagente (ex.: Task tool em Claude Code, Anthropic SDK Agents).
      - harness_name: identidade canônica do harness.
      - invoke_subagent: closure (agent_name, handoff_path) -> "ok"|"fail";
        None quando spawn não suportado.
      - mcp_available: True quando MCP servers estão configurados.
    """

    supports_spawn: bool
    harness_name: Literal["claude-code", "copilot", "anthropic-sdk", "unknown"]
    invoke_subagent: Optional[Callable[[str, Path], Literal["ok", "fail"]]] = None
    mcp_available: bool = False


# ─────────────────────────────────────────────────────────────────────
# Stubs das 4 funções públicas (preenchidos em 6.2..6.5)
# ─────────────────────────────────────────────────────────────────────

def _probe_task_tool() -> bool:
    """Tenta importar Task tool nativo (Claude Code / Anthropic SDK Agents).

    Best-effort: ImportError → False; sucesso → True. NÃO invoca o Task em
    runtime (apenas import-check) — spawn real ocorre em
    `_claude_code_invoker()` com try/except próprio.
    """
    try:
        # Tentativa primária: Anthropic SDK Agents (claude-agent-sdk)
        from anthropic.agents import Task  # type: ignore # noqa: F401

        return True
    except Exception:
        pass
    try:
        # Tentativa secundária: Claude Code internal Task tool (best-effort)
        import claude_agent_sdk  # type: ignore # noqa: F401

        return True
    except Exception:
        return False


def _claude_code_invoker() -> Callable[[str, Path], Literal["ok", "fail"]]:
    """Closure que invoca o próximo agente via Task tool nativo do Claude Code.

    Retorna 'ok' em sucesso, 'fail' em qualquer exceção. NÃO levanta —
    helper trata fail e decide se faz fallback ou raise RuntimeError em
    modo `auto` puro (regra do emit()).
    """
    def _invoke(agent_name: str, handoff_path: Path) -> Literal["ok", "fail"]:
        try:
            from anthropic.agents import Task  # type: ignore

            Task(agent_name=agent_name, handoff_path=str(handoff_path))
            return "ok"
        except Exception as exc:
            warnings.warn(
                f"_claude_code_invoker: falha ao invocar {agent_name} — "
                f"{type(exc).__name__}: {exc}",
                RuntimeWarning,
                stacklevel=2,
            )
            return "fail"

    return _invoke


def _probe_mcp() -> bool:
    """Detecta presença de MCP servers configurados via env."""
    return bool(os.environ.get(_ENV_MCP_SERVERS, "").strip())


def _resolve_mode(
    override: Optional[Literal["auto", "copilable", "hybrid"]],
    caps: HarnessCapabilities,
) -> Literal["auto", "copilable", "hybrid"]:
    """Resolve modo efetivo na ordem: override > env var > caps > fallback.

    - override: parâmetro explícito da chamada (precedência máxima).
    - env var PIPELINE_HANDOFF_MODE: força modo (ex.: usuário com `copilable`).
    - caps.supports_spawn + invoke_subagent != None → "auto".
    - fallback: _DEFAULT_MODE_FALLBACK ("copilable").
    """
    if override is not None:
        return override
    env_mode = os.environ.get(_ENV_MODE)
    if env_mode in ("auto", "copilable", "hybrid"):
        return env_mode  # type: ignore[return-value]
    if caps.supports_spawn and caps.invoke_subagent is not None:
        return "auto"
    return _DEFAULT_MODE_FALLBACK


def detect_harness_capabilities() -> HarnessCapabilities:
    """Detecta harness runtime via env vars + marker files (best-effort).

    Ordem de precedência (ADR-013 REVISADO):
      1. Env var CLAUDE_CODE=1 → claude-code (supports_spawn ↔ Task tool import)
      2. Env var ANTHROPIC_AGENT_SDK=1 → anthropic-sdk
      3. Env var COPILOT_AGENT_MODE=1 → copilot (supports_spawn=False)
      4. Marker file ~/.claude/claude.json → claude-code (supports_spawn=False)
      5. Marker file .copilot-agent-marker (CWD) → copilot
      6. Fallback → unknown (supports_spawn=False)

    Trade-off: detecção é best-effort; usuário pode forçar via
    PIPELINE_HANDOFF_MODE=copilable se errar (ADR-013 REVISADO).
    """
    if os.environ.get(_ENV_CLAUDE_CODE) == "1":
        spawn = _probe_task_tool()
        return HarnessCapabilities(
            supports_spawn=spawn,
            harness_name="claude-code",
            invoke_subagent=_claude_code_invoker() if spawn else None,
            mcp_available=_probe_mcp(),
        )
    if os.environ.get(_ENV_ANTHROPIC_SDK) == "1":
        spawn = _probe_task_tool()
        return HarnessCapabilities(
            supports_spawn=spawn,
            harness_name="anthropic-sdk",
            invoke_subagent=_claude_code_invoker() if spawn else None,
            mcp_available=_probe_mcp(),
        )
    if os.environ.get(_ENV_COPILOT) == "1":
        return HarnessCapabilities(
            supports_spawn=False,
            harness_name="copilot",
            invoke_subagent=None,
            mcp_available=_probe_mcp(),
        )
    claude_marker = Path.home() / ".claude" / "claude.json"
    if claude_marker.exists():
        return HarnessCapabilities(
            supports_spawn=False,
            harness_name="claude-code",
            invoke_subagent=None,
            mcp_available=_probe_mcp(),
        )
    copilot_marker = Path.cwd() / ".copilot-agent-marker"
    if copilot_marker.exists():
        return HarnessCapabilities(
            supports_spawn=False,
            harness_name="copilot",
            invoke_subagent=None,
            mcp_available=_probe_mcp(),
        )
    return HarnessCapabilities(
        supports_spawn=False,
        harness_name="unknown",
        invoke_subagent=None,
        mcp_available=_probe_mcp(),
    )


COPILABLE_TEMPLATE: str = """\
═══════════════════════════════════════════════════════════════════════
  PROMPT PARA A PRÓXIMA ETAPA — Pipeline A+ (auto-handoff v4.2.0)
═══════════════════════════════════════════════════════════════════════

Agente que entregou:    {previous_agent}
Próximo agente:         {next_agent}
Project path:           {project_path}
Handoff JSON:           {handoff_path}
Run ID:                 {run_id}
Versão Pipeline:        {pipeline_version}
Schema version:         {schema_version}
Timestamp emissão:      {created_at}

───────────────────────────────────────────────────────────────────────
RESUMO ENTREGÁVEL
───────────────────────────────────────────────────────────────────────
{context_summary}

───────────────────────────────────────────────────────────────────────
ARTEFATOS GERADOS ({artifacts_count} itens)
───────────────────────────────────────────────────────────────────────
{artifacts_bullets}

───────────────────────────────────────────────────────────────────────
EXPECTED ARTIFACTS (validação obrigatória pelo próximo agente)
───────────────────────────────────────────────────────────────────────
{expected_artifacts_bullets}

───────────────────────────────────────────────────────────────────────
DECISÕES TOMADAS ({decisions_count} itens)
───────────────────────────────────────────────────────────────────────
{decisions_bullets}

───────────────────────────────────────────────────────────────────────
CARRY-OVERS / BLOQUEADORES
───────────────────────────────────────────────────────────────────────
{carry_overs_bullets}

───────────────────────────────────────────────────────────────────────
GATES SATISFEITOS NESTA FASE
───────────────────────────────────────────────────────────────────────
{gates_satisfied_bullets}

───────────────────────────────────────────────────────────────────────
SAFE-TO-SKIP (gates que o próximo agente pode pular se já cobertos)
───────────────────────────────────────────────────────────────────────
{safe_to_skip_bullets}

───────────────────────────────────────────────────────────────────────
INSTRUÇÕES PARA O PRÓXIMO AGENTE
───────────────────────────────────────────────────────────────────────
1. Carregue o handoff JSON: {handoff_path}
2. Valide via HandoffSchema.model_validate_json(open(handoff_path).read())
3. Execute sua fase respeitando R-01..R-08 e ADR-015 (12 gates inegociáveis)
4. Ao concluir, chame auto_handoff.emit(...) com seu próprio HandoffSchema
5. NUNCA pule gates marcados como bloqueante=True
═══════════════════════════════════════════════════════════════════════
"""


def _format_bullets(items: Iterable[str], empty_label: str = "(nenhum)") -> str:
    bullets = [f"  - {item}" for item in items]
    return "\n".join(bullets) if bullets else f"  {empty_label}"


# ─────────────────────────────────────────────────────────────────────
# RS-HAN-001 / AT-09 (Pipeline A+ v5.3.0 — MB-02) — entrega encoding-safe
# do prompt copilável (fix crash cp1252 sem quebrar a SSOT R-04).
#
# DEFEITO: em console Windows cp1252, `print(EmitResult.prompt)` crasha com
# UnicodeEncodeError porque o COPILABLE_TEMPLATE usa chars de moldura
# (═ ─) + acentos PT-BR que NÃO existem em cp1252. Efeito: o operador fica
# SEM o prompt → o gate manual R-03 (transição copilável) trava.
#
# FIX: `deliver_prompt()` consome o prompt JÁ RENDERIZADO por
# `render_copilable_template` (R-04 — NÃO há segunda cópia do texto) e o
# escreve de forma robusta: (1) tenta reconfigurar o stream p/ UTF-8;
# (2) se não der, transcodifica para o encoding do stream substituindo
# determinísticamente APENAS os chars de moldura/acento por ASCII. Nunca
# levanta UnicodeEncodeError. Não imprime nada além do prompt (ADR-006:
# o prompt copilável jamais contém api_key/prompt_content/output_text).
# ─────────────────────────────────────────────────────────────────────

# Transliteração determinística dos caracteres não-cp1252 do template para
# ASCII puro. Cobre os chars de moldura do COPILABLE_TEMPLATE; os acentos
# PT-BR (á, é, ç, …) JÁ pertencem a cp1252 e não precisam de entrada aqui —
# o fallback genérico (NFKD → ascii drop) cobre qualquer resíduo.
_ASCII_FRAME_MAP: dict[str, str] = {
    "═": "=",
    "─": "-",
    "━": "-",
    "│": "|",
    "┃": "|",
}


def _ascii_safe(text: str) -> str:
    """Transcreve `text` para ASCII determinístico (fallback de último recurso).

    Substitui os chars de moldura conhecidos por seus equivalentes ASCII e
    decompõe o restante via NFKD, descartando combining marks. É idempotente
    e puramente derivado do prompt JÁ renderizado — NÃO reconstrói o template
    (R-04 intacta). Usado SOMENTE quando o stream de saída não suporta UTF-8.
    """
    import unicodedata

    for src, dst in _ASCII_FRAME_MAP.items():
        text = text.replace(src, dst)
    normalized = unicodedata.normalize("NFKD", text)
    return normalized.encode("ascii", "ignore").decode("ascii")


def _stream_is_utf8(stream) -> bool:
    """True quando o stream JÁ encoda em UTF-8 (preserva moldura/acentos)."""
    enc = getattr(stream, "encoding", None)
    return bool(enc) and enc.lower().replace("-", "") in ("utf8", "utf")


def _flush(stream) -> None:
    flush = getattr(stream, "flush", None)
    if flush is not None:
        try:
            flush()
        except Exception:  # pragma: no cover — flush best-effort
            pass


def deliver_prompt(prompt: str, *, stream=None) -> str:
    """Entrega o prompt copilável de forma encoding-safe (RS-HAN-001 / AT-09).

    Garante que o operador SEMPRE recebe o prompt da próxima fase mesmo em
    console Windows cp1252, SEM jamais levantar UnicodeEncodeError e SEM
    duplicar o texto do template (R-04 — `prompt` é a saída de
    `render_copilable_template`).

    Estratégia (em ordem, com try real — não confia só em metadado de encoding):
      1. Se o stream já é UTF-8, escreve o texto integral (moldura/acentos intactos).
      2. Caso contrário, tenta reconfigurar o stream para UTF-8 (Python 3.7+) e
         escreve integral.
      3. Em QUALQUER UnicodeEncodeError (console cp1252 legado que não reconfigura),
         escreve a versão ASCII-safe determinística (moldura → '='/'-'; acentos NFKD).
    Nunca levanta UnicodeEncodeError. Não imprime nada além do prompt (ADR-006).

    Args:
        prompt: texto JÁ renderizado por render_copilable_template (SSOT R-04).
        stream: destino (default sys.stdout). Aceita qualquer objeto file-like.

    Returns:
        A string EFETIVAMENTE escrita (UTF-8 integral OU versão ASCII-safe) —
        permite ao caller/teste asseverar a entrega sem reler o stream.
    """
    out = stream if stream is not None else sys.stdout

    # 1. Stream já-UTF-8 → escrita integral direta.
    if _stream_is_utf8(out):
        try:
            out.write(prompt + "\n")
            _flush(out)
            return prompt
        except UnicodeEncodeError:  # pragma: no cover — UTF-8 não deveria falhar
            pass
    else:
        # 2. Tenta promover o stream a UTF-8 (best-effort) e escrever integral.
        reconfigure = getattr(out, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
                out.write(prompt + "\n")
                _flush(out)
                return prompt
            except UnicodeEncodeError:
                # reconfigure não pegou no terminal real → cai no fallback ASCII.
                pass
            except Exception:  # pragma: no cover — stream recusa reconfigure
                pass

    # 3. Fallback determinístico ASCII-safe (cp1252 e afins) — NUNCA crasha.
    safe = _ascii_safe(prompt)
    out.write(safe + "\n")
    _flush(out)
    return safe


def render_copilable_template(
    handoff: HandoffSchema,
    handoff_path: Path,
    *,
    project_path: Optional[Path] = None,
    carry_overs: Optional[Iterable[str]] = None,
    gates_satisfied: Optional[Iterable[str]] = None,
    pipeline_version: str = _PIPELINE_VERSION,
) -> str:
    """Renderiza bloco "PROMPT PARA A PRÓXIMA ETAPA" canônico (SSOT — R-04/ADR-012).

    Substitui as ~10 cópias textuais hoje espalhadas pelos agentes #01..#10.
    Determinístico e idempotente: 2 chamadas com mesma input produzem string
    bit-a-bit idêntica (sha256 igual). Token budget ≤ 2500 (ADR-014).

    Args:
        handoff: HandoffSchema canônico (Block 05).
        handoff_path: Caminho absoluto do .handoff.json que será gravado.
        project_path: Caminho do projeto (None → "(implícito)").
        carry_overs: Lista de pendências para próxima fase (None → vazia).
        gates_satisfied: Gates satisfeitos nesta fase (None → vazia).
        pipeline_version: Versão Pipeline A+ (default v4.2.0).

    Returns:
        String formatada (template literal preenchido com .format()).
    """
    carry_overs = list(carry_overs or [])
    gates_satisfied = list(gates_satisfied or [])
    artifacts_bullets = _format_bullets(
        [str(p) for p in handoff.artifact_paths]
    )
    expected_artifacts_bullets = _format_bullets(
        [f"{p} (schema={schema_name})" for p, schema_name in handoff.expected_artifacts]
    )
    decisions_bullets = _format_bullets(
        [
            f"[{d.agent_name} @ {d.timestamp.isoformat()}] {d.decision}"
            for d in handoff.decision_log
        ]
    )
    carry_overs_bullets = _format_bullets(carry_overs)
    gates_satisfied_bullets = _format_bullets(gates_satisfied)
    safe_to_skip_bullets = _format_bullets(list(handoff.safe_to_skip))

    return COPILABLE_TEMPLATE.format(
        previous_agent=handoff.previous_agent,
        next_agent=handoff.next_agent,
        project_path=str(project_path) if project_path else "(implícito)",
        handoff_path=str(handoff_path),
        run_id=str(handoff.run_id),
        pipeline_version=pipeline_version,
        schema_version=handoff.schema_version,
        created_at=handoff.created_at.isoformat(),
        context_summary=handoff.context_summary,
        artifacts_count=len(handoff.artifact_paths),
        artifacts_bullets=artifacts_bullets,
        expected_artifacts_bullets=expected_artifacts_bullets,
        decisions_count=len(handoff.decision_log),
        decisions_bullets=decisions_bullets,
        carry_overs_bullets=carry_overs_bullets,
        gates_satisfied_bullets=gates_satisfied_bullets,
        safe_to_skip_bullets=safe_to_skip_bullets,
    )


# ─────────────────────────────────────────────────────────────────────
# R-INV#4 GENERALIZADA (ADR-047 / MB-J 9.6) — entrega copilável no chat
#
# A Regra Inviolável #4 (ADR-047) exigia que, em modo copilável, o agente de
# handoff COLASSE o prompt VERBATIM num bloco cercado sob `## PROMPT COPILÁVEL
# PARA #NN` — mas só estava codificada no 01e. Aqui ela vira regra do ENGINE:
# todo `emit()` em modo copilable/hybrid devolve `EmitResult.copilable_section`
# pronta, de modo que TODOS os handoffs #00..#11 a entregam uniformemente
# (#12 é terminal — sem próximo agente, sem seção). R-04 preservada: o texto do
# prompt continua vindo de `render_copilable_template` (SSOT única).
# ─────────────────────────────────────────────────────────────────────
COPILABLE_SECTION_PREFIX = "## PROMPT COPILÁVEL PARA #"


def copilable_section_title(next_agent: str) -> str:
    """Título canônico da seção R-INV#4 (ADR-047) — `## PROMPT COPILÁVEL PARA #NN`."""
    nn = _canonical_agent_name(next_agent).split("-", 1)[0]
    return f"{COPILABLE_SECTION_PREFIX}{nn}"


def render_copilable_section(handoff: HandoffSchema, handoff_path: Path, **kwargs) -> str:
    """R-INV#4 SSOT generalizada: título + prompt copilável VERBATIM em bloco cercado.

    Entrega PRIMÁRIA no chat (`%TEMP%`/arquivo é só backup — INV-047-03). Reusa
    `render_copilable_template` como ÚNICA fonte do texto (R-04 — sem 2ª cópia).
    """
    prompt = render_copilable_template(handoff, handoff_path, **kwargs)
    return f"{copilable_section_title(handoff.next_agent)}\n\n```text\n{prompt}\n```\n"


_CANONICAL_AGENT_PREFIXES: tuple[str, ...] = (
    # Pipeline A+ v5.0.0 — MB-05 (ADR-035): renumeração LINEAR 00→12, onde
    # número = POSIÇÃO de execução. A faixa estável 00-06 (inclui subagentes
    # 01a-e/02a-d/03a-c) NÃO muda; só a cauda foi renumerada preservando a
    # identidade de cada agente: 07-observability (era 11), 08-staff (era 07),
    # 09-docs (era 12), 10-sentinel (era 09), 11-review (era 10),
    # 12-retrospective (era 08, TERMINAL — maior número). SSOT acoplada a
    # safelog_schema.AGENT_NAMES (migrar SEMPRE em lockstep). CANONICAL_12_GATES
    # é position-agnostic e NÃO se renumera. Sem aliases (R-04).
    "00-brief", "01-brainstorm", "02-threat", "03-plan", "04-executor",
    "05-test", "06-security",
    "07-observability", "08-staff", "09-docs", "10-sentinel", "11-review",
    "12-retrospective",
)

# Sub-agentes do #01-Brainstorm (orquestrador → 01a-captura → 01b-deep-dive →
# 01c-pesquisa → 01d-refinamento → 01e-entregavel) reportam SafeLog sob o
# literal canônico "01-brainstorm" — eles são fases internas do mesmo agente
# Pipeline, não agentes distintos no contrato CANONICAL_12_GATES.
# Patch Pipeline A+ v4.2.0 Block 08 — endereça warning capturado em test_handoff_e2e.
_CANONICAL_AGENT_MAP: dict[str, str] = {
    "01a-captura": "01-brainstorm",
    "01b-deep-dive": "01-brainstorm",
    "01c-pesquisa": "01-brainstorm",
    "01d-refinamento": "01-brainstorm",
    "01e-entregavel": "01-brainstorm",
    # Pipeline A+ v5.0.0 — MB-05 (ADR-035): subagentes do Sentinel renumerados
    # sob o novo número 10 (sufixos a-d). Necessário porque o prefix-match itera
    # _CANONICAL_AGENT_PREFIXES e "10a-..." NÃO startswith "10-sentinel" (o único
    # prefixo "10-") — sem estas entradas o SafeLog rejeitaria o nome (fallback
    # silencioso; ADR-035 alerta). O MAP é consultado ANTES dos PREFIXES em
    # _canonical_agent_name. Cobre 10d-score-dim27 e 10d-score-comparativo via "10d".
    "10a": "10-sentinel",
    "10b": "10-sentinel",
    "10c": "10-sentinel",
    "10d": "10-sentinel",
}


def _canonical_agent_name(name: str) -> str:
    """Normaliza nome de agente ao formato literal aceito por SafeLogEntry.

    Mapeia variações capitalized/long-form para canônico lowercase (ADR-006):
      "01-Brainstorm"             → "01-brainstorm"
      "06-Security-Agent"         → "06-security"
      "#12-Retrospective"         → "12-retrospective"
      "10-Sentinel-Agent"         → "10-sentinel"

    Sub-agentes 01a..01e mapeados explicitamente para "01-brainstorm" via
    `_CANONICAL_AGENT_MAP` (Pipeline A+ v4.2.0 Block 08 — patch ADR-018).

    Retorna `name` original (sem alteração) quando nenhum prefixo canônico
    é detectado — o caller decide se quer enforçar via SafeLogEntry.
    """
    stripped = name.lstrip("#").strip().lower()
    for src, dst in _CANONICAL_AGENT_MAP.items():
        if stripped.startswith(src):
            return dst
    for prefix in _CANONICAL_AGENT_PREFIXES:
        if stripped.startswith(prefix):
            return prefix
    return name


def _resolve_project_path(project_path: Optional[Path]) -> Path:
    """Resolve project_path arg → env PIPELINE_PROJECT_PATH → cwd (mesmo padrão safelog)."""
    if project_path is not None:
        return Path(project_path)
    env_path = os.environ.get(_ENV_PROJECT_PATH)
    if env_path:
        return Path(env_path)
    return Path.cwd()


# ─────────────────────────────────────────────────────────────────────
# ADR-024 (Pipeline A+ v4.3.0) — context_health opt-in para EmitResult
# ─────────────────────────────────────────────────────────────────────

_ENV_RUNTIME_TELEMETRY = "PIPELINE_RUNTIME_TELEMETRY"
_ENV_CONTEXT_BUDGET = "PIPELINE_CONTEXT_BUDGET"


def _compute_context_health(agent_name: str) -> ContextHealthSummary | None:
    """Computa ContextHealthSummary opt-in para EmitResult.context_health.

    Retorna None imediatamente quando QUALQUER das duas flags está unset
    (R-01 / RS-PA-004 — backward-compat bit-a-bit v4.2.0). Apenas quando
    AMBAS PIPELINE_RUNTIME_TELEMETRY=1 AND PIPELINE_CONTEXT_BUDGET=1 estão
    setadas, instancia ContextBudget local + snapshot + computa pct/remaining.

    Degradação graciosa: qualquer exceção (snapshot, env, etc.) emite
    warning e retorna None — telemetria nunca bloqueia emit() (cláusula
    §4.4.4 do escopo "DEGRADAÇÃO GRACIOSA").
    """
    if os.environ.get(_ENV_RUNTIME_TELEMETRY) != "1":
        return None
    if os.environ.get(_ENV_CONTEXT_BUDGET) != "1":
        return None
    try:
        budget = ContextBudget(agent_name=agent_name)
        snapshot = budget.snapshot()
        if snapshot.max_tokens == 0:
            return None
        pct = snapshot.tokens_used / snapshot.max_tokens
        remaining = max(snapshot.max_tokens - snapshot.tokens_used, 0)
        return ContextHealthSummary(
            tokens_used_pct=pct,
            tokens_remaining_estimate=remaining,
            warnings_count=snapshot.warnings_count,
            next_agent_estimated_load=None,
        )
    except Exception as exc:  # pragma: no cover — degradação graciosa
        warnings.warn(
            f"_compute_context_health[{agent_name}]: "
            f"{type(exc).__name__} — retornando None (telemetria não bloqueia)",
            RuntimeWarning,
            stacklevel=2,
        )
        return None


def emit(
    handoff: HandoffSchema,
    *,
    gates_passed: Iterable[str] = (),
    gates_required: Iterable[str] = (),
    harness_caps: Optional[HarnessCapabilities] = None,
    mode_override: Optional[Literal["auto", "copilable", "hybrid"]] = None,
    project_path: Optional[Path] = None,
    carry_overs: Optional[Iterable[str]] = None,
    require_user_confirmation: bool = False,
    deliver: bool = False,
) -> EmitResult:
    """Emite handoff canônico — gate executável + write + dispatch + SafeLog.

    Sequência (ADR-012 — fluxo determinístico):
      1. Re-valida HandoffSchema (defesa em profundidade sobre Block 05).
      2. Gate-check (R-03/ADR-015): missing = gates_required - gates_passed,
         intersectado com CANONICAL_12_GATES → GateNotSatisfiedError se faltar.
      3. Block-next-phase (handoff.block_next_phase=True) → BlockedNextPhaseError.
      4. Resolve project_path (arg → env → cwd) e cria diretório se ausente.
      5. Grava JSON: <project>/handoff-<from>-<to>-<handoff_id>.json
         (atomicidade NTFS/ext4 garantida para arquivos <4KB do mesmo processo;
         nome inclui handoff_id UUID v4 → colisão estatisticamente impossível).
      6. Resolve modo: require_user_confirmation > override > env > caps > "copilable".
      7. Dispatch conforme modo:
         - copilable/hybrid → render_copilable_template (SSOT R-04)
         - auto/hybrid → caps.invoke_subagent (com fallback automático para
           copilable + warning quando invoke_subagent=None; raise RuntimeError
           apenas em modo auto puro quando invoke retorna "fail")
      8. SafeLog (RS-017 anti-leak): kwargs WHITELIST-ED enviados a
         log_execution — nunca api_key / prompt_content / output_text;
         SafeLogEntry rejeita campos sensíveis via Pydantic extra=forbid.
      9. Retorna EmitResult tipado (schema Block 05).

    Args:
        require_user_confirmation: ADR-024 — quando True, força mode='copilable'
            independente das capabilities do harness e do mode_override. O
            próximo agente NÃO é spawnado automaticamente. Use em transições
            com gate humano R-03 bloqueante (#00→#01, #01e→#02/#03). Default
            False preserva backwards-compat com v4.2.0.
        deliver: RS-HAN-001 / AT-09 (v5.3.0) — quando True E houver prompt
            copilável renderizado (mode copilable/hybrid), entrega o prompt no
            stdout de forma ENCODING-SAFE via deliver_prompt() (UTF-8 reconfigure
            + fallback ASCII), garantindo que o operador o receba sem
            UnicodeEncodeError em console cp1252. Default False preserva o
            comportamento bit-a-bit do path auto e dos call-sites existentes
            (EmitResult.prompt continua sendo a fonte; deliver só ROTEIA a saída).
            ADR-047 (v5.4.0): quando `require_user_confirmation=True`, `deliver` é
            FORÇADO a True (entrega acoplada ao gate humano — numa transição
            copilável sem auto-spawn o operador precisa receber o prompt). Esse
            acoplamento é net-zero para quem NÃO usa require_user_confirmation.

    Raises:
        pydantic.ValidationError: handoff inválido na re-validação.
        GateNotSatisfiedError: gates obrigatórios não satisfeitos.
        BlockedNextPhaseError: handoff.block_next_phase=True.
        RuntimeError: invoke_subagent retornou "fail" em modo "auto" puro.
    """
    # GAP-099 (F3 v5.3.0): cronômetro da operação de emit — alimenta `latency_ms`
    # no SafeLog (campo whitelisted; número puro, RS-LOG-001 preservado).
    _emit_start = time.perf_counter()

    # 1. Re-validação Pydantic (defesa em profundidade)
    handoff = HandoffSchema.model_validate(handoff.model_dump())

    # 2. Gate-check (R-03 / ADR-015) — apenas gates ∈ CANONICAL_12_GATES
    required_set = set(gates_required) & CANONICAL_12_GATES
    passed_set = set(gates_passed)
    missing = sorted(required_set - passed_set)
    if missing:
        raise GateNotSatisfiedError(
            missing=missing,
            required=sorted(required_set),
        )

    # 3. Block-next-phase
    if handoff.block_next_phase:
        # AT-05 / RS-SEG-012 (MB-F / ADR-051): o bloqueio é o evento de auditoria
        # MAIS importante do pipeline e DEVE deixar trilha ANTES de levantar.
        # Antes, emit() levantava aqui e nunca alcançava o SafeLog (passo 8) — o
        # #06 afirmava ter gravado `pipeline_blocked`, código que jamais existiu em
        # ERROR_CODES (cairia no except do helper, perdendo a trilha). Agora grava
        # o código de bloqueio canônico `BLOCKED_NEXT_PHASE` (taxonomia unificada).
        # Anti-leak (ADR-006/R-06): só o rótulo fixo + step fixo — NUNCA o
        # block_reason (dado de runtime). Best-effort: log_execution nunca bloqueia.
        # MB-G (ADR-054 / INV-054-01): popula latency_ms (cronômetro real desde
        # _emit_start) e cost_usd (=0.0 — o bloqueio ocorre ANTES de renderizar
        # qualquer prompt, logo zero tokens). Antes ficavam nulos (latency 0 /
        # cost None), fazendo o evento de auditoria MAIS importante (ADR-051)
        # entrar como entrada INCOMPLETA no denominador de telemetry_completeness.
        # Números puros — RS-LOG-001 preservado (nenhum conteúdo sensível atravessa).
        _blocked_latency_ms = max(0, int((time.perf_counter() - _emit_start) * 1000))
        log_execution(
            run_id=handoff.run_id,
            agent_name=_canonical_agent_name(handoff.previous_agent),
            phase="Closing",
            step="auto_handoff_blocked",
            status="failure",
            error_code=ErrorCode.BLOCKED_NEXT_PHASE.value,
            latency_ms=_blocked_latency_ms,
            cost_usd=_estimate_cost_usd(0, 0),
            project_path=safelog_dir(),
        )
        raise BlockedNextPhaseError(
            f"handoff.block_next_phase=True — motivo: {handoff.block_reason}"
        )

    # 4-5. Resolve path + write JSON
    resolved_project_path = _resolve_project_path(project_path)
    handoff_filename = (
        f"handoff-{handoff.previous_agent}-{handoff.next_agent}-{handoff.handoff_id}.json"
    )
    handoff_path = resolved_project_path / handoff_filename
    try:
        resolved_project_path.mkdir(parents=True, exist_ok=True)
        handoff_path.write_text(
            handoff.model_dump_json(indent=2),
            encoding="utf-8",
        )
    except PermissionError as exc:
        # F10 (MB-10/10.3): padroniza o diagnóstico de erro de permissão do S.O.
        # SEM alterar comportamento — a MESMA PermissionError propaga (re-raise);
        # apenas anexa o código canônico. R-06/SEG-MIG-04: anexa só o rótulo fixo
        # ErrorCode.PERMISSION_ERROR (não path de segredo nem conteúdo de credencial).
        exc.error_code = ErrorCode.PERMISSION_ERROR  # type: ignore[attr-defined]
        raise

    # 6. Resolve mode + caps
    caps = harness_caps if harness_caps is not None else detect_harness_capabilities()
    mode: Literal["auto", "copilable", "hybrid"] = _resolve_mode(mode_override, caps)

    # ADR-024: gate humano executável — força copilable mesmo em Claude Code,
    # com precedência sobre mode_override / env / caps. Quando flag=True, o
    # próximo agente NÃO é spawnado automaticamente — usuário precisa colar
    # manualmente o prompt em sessão nova.
    if require_user_confirmation:
        if mode_override == "auto":
            warnings.warn(
                "require_user_confirmation=True força mode='copilable'; "
                "mode_override='auto' será ignorado (ADR-024).",
                RuntimeWarning,
                stacklevel=2,
            )
        mode = "copilable"
        # ADR-047: numa transição com gate humano (copilável, SEM auto-spawn) o
        # operador OBRIGATORIAMENTE precisa receber o prompt da próxima fase — não
        # faz sentido renderizá-lo só no EmitResult e silenciar o stdout. Acoplamos
        # a entrega encoding-safe ao gate humano: liga `deliver` automaticamente.
        # Net-zero p/ os call-sites/tests que NÃO passam require_user_confirmation
        # (lá `deliver` mantém o default False — `test_emit_deliver_false_is_net_zero`
        # continua valendo). A entrega definitiva no CHAT é responsabilidade do
        # agente LLM (colar EmitResult.prompt verbatim — não há subprocesso aqui);
        # este stdout é a defesa secundária encoding-safe (RS-HAN-001 / AT-09).
        deliver = True

    # 7. Dispatch
    prompt_text: Optional[str] = None
    invoked = False
    error_msg: Optional[str] = None

    if mode in ("copilable", "hybrid"):
        prompt_text = render_copilable_template(
            handoff,
            handoff_path,
            project_path=resolved_project_path,
            carry_overs=carry_overs,
            gates_satisfied=sorted(passed_set & CANONICAL_12_GATES),
        )

    if mode in ("auto", "hybrid"):
        if caps.invoke_subagent is None:
            warnings.warn(
                f"mode={mode!r} mas invoke_subagent=None — fallback para copilable",
                RuntimeWarning,
                stacklevel=2,
            )
            if prompt_text is None:
                prompt_text = render_copilable_template(
                    handoff,
                    handoff_path,
                    project_path=resolved_project_path,
                    carry_overs=carry_overs,
                    gates_satisfied=sorted(passed_set & CANONICAL_12_GATES),
                )
            mode = "copilable"
        else:
            invoke_status = caps.invoke_subagent(handoff.next_agent, handoff_path)
            invoked = invoke_status == "ok"
            if invoke_status == "fail" and mode == "auto":
                raise RuntimeError(
                    f"invoke_subagent retornou 'fail' para próximo agente "
                    f"{handoff.next_agent!r} em modo auto puro"
                )
            if invoke_status == "fail":
                error_msg = (
                    f"invoke_subagent retornou 'fail' (modo hybrid; "
                    f"prompt copilable disponível)"
                )

    # 7b. Entrega encoding-safe (RS-HAN-001 / AT-09) — opt-in via deliver=True.
    # Só roteia para o stdout o prompt JÁ renderizado (R-04: nenhuma segunda
    # cópia do template). Net-zero para mode=auto (lá prompt_text é None salvo
    # fallback→copilable) e para os call-sites que não passam deliver. Anti-leak:
    # deliver_prompt só escreve o prompt copilável (ADR-006 — sem segredo).
    if deliver and prompt_text is not None:
        deliver_prompt(prompt_text)

    # 8. SafeLog (whitelist-only kwargs — anti-leak por construção)
    # ADR-041 (gap #3): o safelog é CROSS-PROJETO e vai para safelog_dir()
    # (engine/), DESACOPLADO de resolved_project_path — que continua roteando
    # APENAS o handoff JSON (linha 671) para a pasta do projeto/phase_dir.
    # `artifact_paths` ainda referencia o handoff (por-projeto) — só o DESTINO
    # do log muda. Comportamento de log inalterado (R-01); anti-leak preservado.
    # GAP-099 (F3 v5.3.0): popula latency_ms (cronômetro real desta operação) e
    # cost_usd (estimativa determinística a partir dos tokens) — ambos campos JÁ
    # whitelisted/declarados em SafeLogEntry (ADR-006/ADR-016). São números puros:
    # nenhum prompt_content/api_key/output_text atravessa (RS-LOG-001). Antes
    # ficavam 100% nulos (latency_ms default 0, cost_usd default None) porque o
    # call-site não os passava.
    _tokens_out = (len(prompt_text) // 4) if prompt_text else 0
    _latency_ms = max(0, int((time.perf_counter() - _emit_start) * 1000))
    safelog_kwargs = {
        "run_id": handoff.run_id,
        "agent_name": _canonical_agent_name(handoff.previous_agent),
        "phase": "Closing",
        "step": "auto_handoff_emit",
        "status": "success",
        "artifact_paths": [handoff_path],
        "tokens_out": _tokens_out,
        "latency_ms": _latency_ms,
        "cost_usd": _estimate_cost_usd(0, _tokens_out),
        "project_path": safelog_dir(),
    }
    log_execution(**safelog_kwargs)

    # R-INV#4 generalizada (ADR-047/MB-J 9.6): seção copilável pronta-para-chat em
    # modo copilable/hybrid. Reusa prompt_text JÁ renderizado (R-04 — sem 2ª cópia).
    copilable_section = (
        f"{copilable_section_title(handoff.next_agent)}\n\n```text\n{prompt_text}\n```\n"
        if prompt_text is not None else None
    )

    # 9. Return EmitResult (schema Block 05; v4.3.0 ADR-024: context_health opt-in)
    return EmitResult(
        mode=mode,
        invoked=invoked,
        handoff_path=handoff_path,
        prompt=prompt_text,
        copilable_section=copilable_section,
        terminal=False,
        error=error_msg,
        context_health=_compute_context_health(
            _canonical_agent_name(handoff.previous_agent)
        ),
    )


def emit_terminal(
    run_id: UUID,
    summary: str,
    artifact_paths: Iterable[Path],
    project_path: Path,
    *,
    pipeline_version: str = _PIPELINE_VERSION,
) -> EmitResult:
    """Emite evento terminal — contrato exclusivo de #12-Retrospective (Block 04/ADR-018).

    Diferenças vs emit():
      - NÃO grava handoff JSON (não há próximo agente)
      - NÃO invoca detect_harness_capabilities (não há spawn)
      - Apenas grava SafeLog entry step="terminal_event" status="success"
      - Retorna EmitResult com mode="terminal", handoff_path=None, terminal=True

    Raises:
        ValueError: summary vazio (após strip) ou artifact_paths vazio.
    """
    # GAP-099 (F3 v5.3.0): cronômetro p/ latency_ms do evento terminal.
    _term_start = time.perf_counter()

    if not summary.strip():
        raise ValueError("emit_terminal: summary obrigatório (não pode ser vazio)")
    artifact_list = list(artifact_paths)
    if not artifact_list:
        raise ValueError(
            "emit_terminal: artifact_paths não pode ser vazio (ao menos 1 entregável final)"
        )

    project_path = Path(project_path)
    project_path.mkdir(parents=True, exist_ok=True)

    # ADR-041 (gap #3): safelog terminal é CROSS-PROJETO → safelog_dir() (engine/),
    # desacoplado do project_path terminal. emit_terminal NÃO grava handoff (não há
    # próximo agente); artifact_paths permanecem os entregáveis finais do projeto.
    # GAP-099: latency_ms/cost_usd populados (campos whitelisted; números puros,
    # RS-LOG-001 preservado — nenhum conteúdo sensível atravessa).
    _term_tokens_out = len(summary) // 4
    _term_latency_ms = max(0, int((time.perf_counter() - _term_start) * 1000))
    log_execution(
        run_id=run_id,
        agent_name="12-retrospective",
        phase="Closing",
        step="terminal_event",
        status="success",
        artifact_paths=artifact_list,
        tokens_out=_term_tokens_out,
        latency_ms=_term_latency_ms,
        cost_usd=_estimate_cost_usd(0, _term_tokens_out),
        project_path=safelog_dir(),
    )

    return EmitResult(
        mode="terminal",
        invoked=False,
        handoff_path=None,
        prompt=None,
        terminal=True,
        error=None,
        context_health=_compute_context_health("12-retrospective"),
    )


__all__ = [
    "CANONICAL_12_GATES",
    "ErrorCode",
    "BlockedNextPhaseError",
    "GateNotSatisfiedError",
    "HarnessCapabilities",
    "deliver_prompt",
    "detect_harness_capabilities",
    "emit",
    "emit_terminal",
    "render_copilable_template",
    "render_copilable_section",
    "copilable_section_title",
    "COPILABLE_SECTION_PREFIX",
]
