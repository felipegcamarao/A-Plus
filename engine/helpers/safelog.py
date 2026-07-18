"""
SafeLog — Observabilidade append-only da Pipeline A+ (ADR-006).

Helper Python para registrar execuções de fase em `<project_path>/safelog.jsonl`.
Cada entrada é uma instância do schema `SafeLogEntry` (Pydantic v2) serializada
em JSON Lines. Append-only, atômico (1 linha por chamada), parseável por `jq`.
Seguro para escrita concorrente MULTI-PROCESSO em Windows/NTFS (ADR-076/EN-06:
lock de arquivo não-bloqueante + fila por PID com merge determinístico).

Princípios:
- Type-checking PROÍBE campos sensíveis (`prompt_content`, `output_text`,
  `api_key`, etc.) — `SafeLogEntry` rejeita tentativa via `ValidationError`.
- Falhas de logging NÃO bloqueiam pipeline — emitem warning e seguem.
- LLM esquece de logar = entrada zerada (best-effort, R-01).

API pública:
- `log_execution(...)` — append de uma entrada
- `read_safelog(project_path)` — lê e valida todas as entradas + retorna corruptas separadamente
- `aggregate_run(entries)` — calcula métricas agregadas (latência, tokens, failure rate, top-5 phases)
"""
from __future__ import annotations

import gzip
import json
import os
import shutil
import sys
import threading
import time
import warnings
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Literal
from uuid import UUID, uuid4

# Lock INTRA-processo (threads do mesmo processo). A escrita ENTRE PROCESSOS
# é protegida pelo lock de arquivo + fila por PID (ADR-076 / EN-06) — ver
# `_try_acquire_merge_lock` / `_merge_parts_locked`. NOTA de medição (MB-3,
# benchmark 3.1 em NTFS): o `os.O_APPEND` da CRT do Windows é EMULADO com
# lseek(END)+WriteFile — entre processos ele PERDE e CORROMPE linhas sob
# contenção (563 perdidas + 12 corrompidas em 2000 no cenário 8×250). A
# afirmação histórica "para multi-processo basta o O_APPEND do kernel" era
# FALSA no Windows e foi enterrada pelo ADR-076.
_WRITE_LOCK = threading.Lock()

# schemas/ é módulo irmão do helpers/ — adicionar ao path se ainda não estiver.
_SCHEMAS_PARENT = Path(__file__).resolve().parent.parent
if str(_SCHEMAS_PARENT) not in sys.path:
    sys.path.insert(0, str(_SCHEMAS_PARENT))

from schemas.safelog_schema import MemoryTelemetry, SafeLogEntry  # noqa: E402

# ADR-054 (MB-G): aliases de LEITURA para nomes históricos de agente (pré-ADR-035).
# SSOT co-localizada com `AGENT_NAMES` em `safelog_schema` (mesmo módulo da taxonomia
# de nomes), espelhando como `_LEGACY_ERRORCODE_ALIASES` vive junto da taxonomia de erro.
from schemas.safelog_schema import _LEGACY_AGENT_NAME_ALIASES  # noqa: E402

# ADR-051 (MB-F): aliases de LEITURA para códigos legados/free-form. SSOT no
# módulo-folha `_error_codes` (co-localizado com a taxonomia unificada).
try:
    from ._error_codes import _LEGACY_ERRORCODE_ALIASES  # modo pacote
except ImportError:  # pragma: no cover - modo script/__main__
    from _error_codes import _LEGACY_ERRORCODE_ALIASES

SAFELOG_FILENAME = "safelog.jsonl"
ENV_PROJECT_PATH = "PIPELINE_PROJECT_PATH"

# ─────────────────────────────────────────────────────────────────────
# Escrita concorrente MULTI-PROCESSO (EN-06 / RS-SLG-004 — ADR-076, MB-3)
# ─────────────────────────────────────────────────────────────────────
# Decisão por BENCHMARK medido (NTFS, 8 procs × 250 linhas, critério
# pré-fixado): S2 (fila por PID + merge determinístico) venceu S1 (lock
# msvcrt em spin) — p95 0,948 ms vs 10,104 ms, ambos com zero linha
# perdida/corrompida/duplicada; o status quo (O_APPEND puro) perdeu 563 e
# corrompeu 12. Números completos no [[ADR-076]] e no implementation-log.
#
# Mecanismo (preserva append-only ADR-006/041 e a cadeia anti-leak K-02):
#   - caminho NÃO-contendido: adquire o lock de arquivo (não-bloqueante,
#     sidecar `safelog.jsonl.lock`), faz merge das filas pendentes e apende
#     DIRETO no `safelog.jsonl` (visibilidade síncrona — contrato dos
#     consumidores e testes existentes);
#   - sob CONTENÇÃO (lock ocupado): publica a linha como um arquivo de fila
#     ÚNICO e completo (`safelog.jsonl.<pid>.<uuid>.part`, via tmp + rename
#     atômico, sem espera); o merge fica para o próximo detentor do lock ou
#     para `read_safelog`. CORREÇÃO POSIX (CI migrou p/ Linux): a fila ANTES
#     era UMA por-PID apendada em O_APPEND — no Linux `os.rename` NÃO falha
#     sobre arquivo aberto (diferente do NTFS, onde a violação de
#     compartilhamento fazia o merger PULAR a parte ativa), então o merger
#     podia renomear→ler→remover o inode SOB um escritor ainda apendando, e a
#     linha ia para um inode já desvinculado (perdia ~1 em 480 sob stress). O
#     arquivo único e imutável por escrita elimina a corrida em POSIX e NTFS;
#   - merge determinístico: `os.rename` é o ponto de commit (falha se um
#     escritor segura o handle → a fila fica para o próximo merge; NUNCA
#     perde), o conteúdo é apendado no principal SOB o lock e o
#     intermediário é removido. RS-SLG-004: as linhas da fila são as MESMAS
#     já validadas pelo `SafeLogEntry` (nenhum payload não-sanitizado em
#     repouso fora da cadeia), e são consumidas/removidas no merge.
#   - Crash-safety: um `.part.merging` órfão (crash entre append e remove)
#     NUNCA é re-mesclado automaticamente — zero-duplicata por construção;
#     o conteúdo permanece em disco para recuperação manual (best-effort,
#     R-01).
_MERGE_LOCK_FILENAME = SAFELOG_FILENAME + ".lock"
_PART_GLOB = SAFELOG_FILENAME + ".*.part"

if sys.platform == "win32":
    import msvcrt

    def _lock_file_nb(fd: int) -> None:
        """Lock não-bloqueante do byte 0 (OSError se ocupado)."""
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)

    def _unlock_file(fd: int) -> None:
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
else:  # pragma: no cover — ramo POSIX (paridade de contrato; CI é Windows)
    import fcntl

    def _lock_file_nb(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock_file(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_UN)


def _try_acquire_merge_lock(target_dir: Path) -> int | None:
    """Tenta adquirir o lock de arquivo cross-processo do safelog (não-bloqueante).

    Retorna o fd do lockfile quando adquirido, ou None (ocupado/erro). O
    lockfile sidecar nunca contém dados — só serve de âncora do lock. NUNCA
    levanta (R-01)."""
    try:
        fd = os.open(
            str(Path(target_dir) / _MERGE_LOCK_FILENAME),
            os.O_CREAT | os.O_RDWR,
            0o644,
        )
    except Exception:
        return None
    try:
        _lock_file_nb(fd)
    except Exception:
        os.close(fd)
        return None
    return fd


def _release_merge_lock(fd: int) -> None:
    try:
        _unlock_file(fd)
    except Exception:  # pragma: no cover — close() libera o lock de todo modo
        pass
    finally:
        os.close(fd)


def _append_bytes(target: Path, data: bytes) -> None:
    """Append O_APPEND de um blob já serializado/validado (1+ linhas jsonl)."""
    flags = os.O_APPEND | os.O_CREAT | os.O_WRONLY
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY  # Windows
    fd = os.open(str(target), flags, 0o644)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


def _new_part_path(target_dir: Path) -> Path:
    """Fila por-ESCRITA sob contenção: nome ÚNICO `safelog.jsonl.<pid>.<uuid>.part`.

    Correção POSIX do ADR-076 (CI migrou p/ Linux). A fila ANTERIOR era UMA
    por-PID, apendada em O_APPEND por várias escritas; no Linux isso perdia ~1
    linha sob contenção porque `os.rename` NÃO falha sobre um arquivo aberto
    (diferente do NTFS, onde a violação de compartilhamento fazia o merger PULAR
    a parte ativa e preservava a linha). Assim o merger podia renomear→ler→remover
    o inode ENQUANTO um escritor ainda apendava nele, e a linha ia para um inode
    já desvinculado. Cada escrita passa a produzir um arquivo PRÓPRIO, completo e
    imutável — o merger nunca corre com um escritor ativo no MESMO inode."""
    return Path(target_dir) / f"{SAFELOG_FILENAME}.{os.getpid()}.{uuid4().hex}.part"


def _write_new_part(target_dir: Path, data: bytes) -> None:
    """Publica UMA escrita sob contenção como arquivo de fila único e COMPLETO.

    Escreve num tmp exclusivo (`...<uuid>.tmp`, fora do `_PART_GLOB` do merger) e
    faz `os.rename` — publish atômico. A partir do rename o `.part` está fechado e
    imutável; o merger (`_merge_parts_locked`) só enxerga partes completas e nunca
    corre com um escritor no MESMO inode (zero perda em POSIX/NTFS — RS-SLG-004).
    Best-effort (R-01): erro propaga para o warning do chamador; um `.tmp` órfão
    (crash entre escrita e rename) é inerte — nunca é mesclado (não casa o glob)."""
    part = _new_part_path(target_dir)
    tmp = part.with_name(f"{part.stem}.tmp")  # troca .part->.tmp: não casa _PART_GLOB
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY  # Windows
    fd = os.open(str(tmp), flags, 0o644)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
    os.rename(tmp, part)  # publish atômico: parte completa, sem handle aberto


def _merge_parts_locked(target_dir: Path) -> None:
    """Consome as filas por-PID pendentes no `safelog.jsonl` principal.

    PRÉ-CONDIÇÃO: o chamador SEGURA o merge lock (única escrita no principal).
    Determinístico: partes ordenadas por nome; cada parte é internamente
    ordenada (O_APPEND por PID); `os.rename` é o ponto de commit — se um
    escritor segura o handle da parte, o rename falha e a parte fica INTACTA
    para o próximo merge (zero perda); apenda-se o conteúdo no principal e
    remove-se o intermediário (zero duplicata; RS-SLG-004). Best-effort:
    falha em uma parte não bloqueia as demais nem o pipeline (R-01)."""
    target = Path(target_dir) / SAFELOG_FILENAME
    for part in sorted(Path(target_dir).glob(_PART_GLOB)):
        claimed = part.with_name(part.name + ".merging")
        try:
            os.rename(part, claimed)  # commit-point; falha ⇒ escritor ativo
        except OSError:
            continue
        try:
            data = claimed.read_bytes()
            if data:
                _append_bytes(target, data)
            os.remove(claimed)
        except Exception as e:  # pragma: no cover — só I/O patológico
            warnings.warn(
                f"safelog._merge_parts_locked: falha ao consumir {claimed} — {e}",
                RuntimeWarning,
                stacklevel=2,
            )


def _merge_pending_parts(project_path: Path, max_wait_s: float = 0.25) -> None:
    """Best-effort: consome filas por-PID pendentes ANTES de uma leitura.

    Espera limitada (spin não-bloqueante até `max_wait_s`); se o lock seguir
    ocupado, a leitura prossegue com o principal como está — nunca bloqueia
    nem levanta (R-01)."""
    try:
        target_dir = Path(project_path)
        if not any(target_dir.glob(_PART_GLOB)):
            return
        deadline = time.monotonic() + max_wait_s
        while True:
            fd = _try_acquire_merge_lock(target_dir)
            if fd is not None:
                try:
                    _merge_parts_locked(target_dir)
                finally:
                    _release_merge_lock(fd)
                return
            if time.monotonic() >= deadline:
                return
            time.sleep(0.005)
    except Exception:  # pragma: no cover — leitura nunca é bloqueada por merge
        return

# ─────────────────────────────────────────────────────────────────────
# SLOs de observabilidade formalizados (MB-G / ADR-054 — 7.4)
# ─────────────────────────────────────────────────────────────────────
# Antes os limiares viviam só em PROSA (docstring de `aggregate_run`: "SLO-alvo
# >= 0.95"), antipadrão F9 (prosa atrás do código). Agora são SSOT executável,
# verificáveis a cada gate via `evaluate_slos` (test_observability_slo).
SLO_MAX_FAILURE_RATE: float = 0.02       # failure_rate <= 2%
SLO_MIN_TELEMETRY_COMPLETENESS: float = 0.95  # completeness >= 95%


def evaluate_slos(metrics: dict[str, Any]) -> dict[str, Any]:
    """Avalia os SLOs de observabilidade formalizados sobre o dict de `aggregate_run`.

    Função PURA (ADR-054 / INV-054-06): não lê disco nem muta o input. Compara
    `failure_rate` (<= SLO_MAX_FAILURE_RATE) e `telemetry_completeness`
    (>= SLO_MIN_TELEMETRY_COMPLETENESS) contra os limiares-SSOT. Tolerante a dicts
    parciais (chaves ausentes assumem o pior caso seguro: failure_rate=1.0,
    completeness=0.0), de modo que um run vazio NÃO passa por vácuo.

    Returns:
      dict com os booleans por SLO + agregado `all_ok` + os valores observados e
      os limiares aplicados (auto-documentado p/ relatório de observabilidade).
    """
    failure_rate = float(metrics.get("failure_rate", 1.0))
    completeness = float(metrics.get("telemetry_completeness", 0.0))
    failure_rate_ok = failure_rate <= SLO_MAX_FAILURE_RATE
    completeness_ok = completeness >= SLO_MIN_TELEMETRY_COMPLETENESS
    return {
        "failure_rate": failure_rate,
        "failure_rate_max": SLO_MAX_FAILURE_RATE,
        "failure_rate_ok": failure_rate_ok,
        "telemetry_completeness": completeness,
        "telemetry_completeness_min": SLO_MIN_TELEMETRY_COMPLETENESS,
        "telemetry_completeness_ok": completeness_ok,
        "all_ok": failure_rate_ok and completeness_ok,
    }


def _resolve_project_path(project_path: Path | None) -> Path:
    """Resolve o diretório-destino do safelog na ordem de precedência:
    argumento explícito → env `PIPELINE_PROJECT_PATH` → `safelog_dir()` (engine/).

    ADR-041 (gap #3 — v5.2.0): o DEFAULT passa de `Path.cwd()` para
    `safelog_dir()` (engine/), tornando o destino do safelog CROSS-PROJETO
    estável e independente do CWD/passaporte. Import lazy de `safelog_dir` para
    evitar acoplamento de import-time (helpers ↔ helpers). Degradação graciosa:
    se a resolução via marker falhar (ex.: marker ausente em ambiente atípico),
    cai para `Path.cwd()` — best-effort, nunca bloqueia o pipeline (R-01).
    """
    if project_path is not None:
        return Path(project_path)
    env_path = os.environ.get(ENV_PROJECT_PATH)
    if env_path:
        return Path(env_path)
    try:
        from helpers._paths import safelog_dir  # noqa: PLC0415

        return safelog_dir()
    except Exception:  # pragma: no cover — degradação graciosa (R-01)
        return Path.cwd()


def log_execution(
    run_id: UUID,
    agent_name: str,
    phase: str,
    step: str,
    status: Literal["start", "success", "failure", "skip"],
    tokens_in: int = 0,
    tokens_out: int = 0,
    latency_ms: int = 0,
    artifact_paths: Iterable[Path] | None = None,
    error_code: str | None = None,
    project_path: Path | None = None,
    cost_usd: float | None = None,
    memory_telemetry: MemoryTelemetry | dict | None = None,
) -> SafeLogEntry | None:
    """Append uma entrada validada em `<project_path>/safelog.jsonl`.

    Retorna a `SafeLogEntry` criada em sucesso, ou `None` se a operação falhar
    (não bloqueia o pipeline — apenas emite `RuntimeWarning`).

    `project_path` autodescoberto na ordem: argumento → env `PIPELINE_PROJECT_PATH`
    → `Path.cwd()`.

    `cost_usd` (ADR-016 Sentinel v1.2.0) — opcional; quando presente, deve ser
    >= 0.0 (validador Pydantic). Permite correlação econômica por run com
    `eval_metrics.json`. Quando omitido (default None), agregação trata como 0.0.

    `memory_telemetry` (REL-05.4 / RS-TEL-003) — opcional; evento de uso da
    memória (`memory_surfaced`/`memory_applied`) confinado POR CONSTRUÇÃO a
    ids/contadores/score pelo schema `MemoryTelemetry` (nunca body/trecho —
    ADR-041). Quando omitido (default None), a entrada é idêntica ao legado.

    Critério de atomicidade (ADR-076 / EN-06): `_WRITE_LOCK` serializa threads
    do MESMO processo; entre processos, o lock de arquivo não-bloqueante decide
    o caminho — livre ⇒ merge das filas pendentes + append direto no principal
    (visibilidade síncrona); ocupado ⇒ publica a linha como arquivo de fila
    ÚNICO e completo (`safelog.jsonl.<pid>.<uuid>.part`, tmp + rename atômico),
    consumido no próximo merge. Zero linha perdida/corrompida/duplicada por
    construção (benchmark + stress no MB-3; correção POSIX do arquivo único p/
    o CI Linux); o O_APPEND puro da CRT do Windows NÃO é seguro entre processos.
    """
    try:
        entry = SafeLogEntry(
            run_id=run_id,
            agent_name=agent_name,  # type: ignore[arg-type]
            phase=phase,
            step=step,
            status=status,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            artifact_paths=list(artifact_paths) if artifact_paths else [],
            error_code=error_code,  # type: ignore[arg-type]
            cost_usd=cost_usd,
            memory_telemetry=memory_telemetry,  # type: ignore[arg-type]
        )
    except Exception as e:
        warnings.warn(
            f"safelog.log_execution: validação falhou para agent={agent_name} "
            f"phase={phase} step={step!r} — {type(e).__name__}: {e}",
            RuntimeWarning,
            stacklevel=2,
        )
        return None

    target_dir = _resolve_project_path(project_path)
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        warnings.warn(
            f"safelog.log_execution: não foi possível criar {target_dir} — {e}",
            RuntimeWarning,
            stacklevel=2,
        )
        return None

    # ADR-017 (Sentinel v1.2.0): rotação preguiçosa best-effort.
    # Se o arquivo já passou do limite, rotaciona ANTES do append.
    # Failure é silencioso — nunca bloqueia pipeline (R-01).
    try:
        _rotate_safelog(target_dir)
    except Exception:
        pass

    target = target_dir / SAFELOG_FILENAME
    line = entry.model_dump_json() + "\n"
    line_bytes = line.encode("utf-8")

    try:
        # Apêndice atômico multi-processo (ADR-076): lock de thread + lock de
        # arquivo não-bloqueante; sob contenção, fila por PID (nunca espera).
        with _WRITE_LOCK:
            lock_fd = _try_acquire_merge_lock(target_dir)
            if lock_fd is not None:
                try:
                    # Filas pendentes ANTES da linha nova (ordem por-PID
                    # preservada), depois append direto no principal.
                    _merge_parts_locked(target_dir)
                    _append_bytes(target, line_bytes)
                finally:
                    _release_merge_lock(lock_fd)
            else:
                # Contenção entre processos (ADR-076): publica a linha como um
                # arquivo de fila ÚNICO e completo (tmp + rename atômico), nunca
                # apendando numa fila compartilhada. Elimina a corrida
                # escritor×merger no MESMO inode que perdia 1 linha no Linux
                # (`os.rename` sobre fd aberto NÃO falha em POSIX). Merge fica
                # para o próximo detentor do lock ou para read_safelog.
                _write_new_part(target_dir, line_bytes)
    except Exception as e:
        warnings.warn(
            f"safelog.log_execution: falha ao escrever em {target} — {e}",
            RuntimeWarning,
            stacklevel=2,
        )
        return None

    return entry


def read_safelog(
    project_path: Path,
) -> tuple[list[SafeLogEntry], list[tuple[int, str]]]:
    """Lê e valida cada linha de `<project_path>/safelog.jsonl`.

    Returns:
        (entries, errors) — `entries` lista de `SafeLogEntry` válidos;
        `errors` lista de `(numero_linha_1based, mensagem)` para linhas inválidas
        (linha não-JSON, ou JSON que falha validação Pydantic).

    ADR-076: antes de ler, consome (best-effort, espera limitada) as filas
    por-PID pendentes de escritas sob contenção — a visão retornada é completa
    quando os escritores concluíram.
    """
    _merge_pending_parts(Path(project_path))
    target = Path(project_path) / SAFELOG_FILENAME
    entries: list[SafeLogEntry] = []
    errors: list[tuple[int, str]] = []
    if not target.exists():
        return entries, errors
    with open(target, "r", encoding="utf-8") as f:
        for idx, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                # ADR-051 (MB-F): normaliza códigos legados/free-form na LEITURA
                # (ex.: `pipeline_blocked` → `BLOCKED_NEXT_PHASE`) ANTES de validar,
                # para que entradas históricas não falhem contra a taxonomia
                # unificada. O arquivo append-only NUNCA é reescrito — só a leitura
                # em memória é normalizada (invariante append-only do SafeLog).
                obj = json.loads(line)
                obj = _apply_legacy_errorcode_alias(obj)
                obj = _apply_legacy_agent_name_alias(obj)
                entry = SafeLogEntry.model_validate(obj)
                entries.append(entry)
            except Exception as e:
                errors.append((idx, f"{type(e).__name__}: {e}"))
    return entries, errors


def _apply_legacy_errorcode_alias(obj: Any) -> Any:
    """Normaliza `error_code` legado para a taxonomia unificada (ADR-051).

    Função PURA: recebe o dict desserializado de UMA linha do JSONL e devolve uma
    cópia com o `error_code` remapeado quando ele bate em `_LEGACY_ERRORCODE_ALIASES`.
    Não muta o input nem o arquivo em disco. Entradas sem `error_code` (ou com
    código já canônico) passam inalteradas.
    """
    if not isinstance(obj, dict):
        return obj
    code = obj.get("error_code")
    if isinstance(code, str) and code in _LEGACY_ERRORCODE_ALIASES:
        obj = {**obj, "error_code": _LEGACY_ERRORCODE_ALIASES[code]}
    return obj


def _apply_legacy_agent_name_alias(obj: Any) -> Any:
    """Normaliza `agent_name` histórico para o canônico pós-ADR-035 (ADR-054).

    Função PURA: recebe o dict desserializado de UMA linha do JSONL e devolve uma
    cópia com o `agent_name` remapeado quando ele bate em `_LEGACY_AGENT_NAME_ALIASES`
    (ex.: `08-retrospective` → `12-retrospective`). Não muta o input nem o arquivo
    em disco. Entradas com nome já canônico (faixa estável 00-06 ou cauda nova)
    passam inalteradas — só os 6 literais pré-renumeração são tocados, sem colisão
    com nomes canônicos atuais (INV-054-03).
    """
    if not isinstance(obj, dict):
        return obj
    name = obj.get("agent_name")
    if isinstance(name, str) and name in _LEGACY_AGENT_NAME_ALIASES:
        obj = {**obj, "agent_name": _LEGACY_AGENT_NAME_ALIASES[name]}
    return obj


def _percentile(sorted_values: list[int], pct: float) -> int:
    """Percentil (nearest-rank) sobre uma lista JÁ ORDENADA de inteiros.

    `pct` em [0,100]. Lista vazia → 0. Determinístico, stdlib-only (sem numpy):
    o índice nearest-rank é `ceil(pct/100 * n) - 1`, clamp em [0, n-1].
    """
    n = len(sorted_values)
    if n == 0:
        return 0
    import math

    rank = math.ceil((pct / 100.0) * n)
    idx = min(max(rank - 1, 0), n - 1)
    return sorted_values[idx]


# ─────────────────────────────────────────────────────────────────────
# SLI de uso da memória (REL-05.4 — decisões D-09/Q4)
# ─────────────────────────────────────────────────────────────────────
#: Q4: ciclos consecutivos surfaced-sem-applied que geram CANDIDATURA a decay
#: terminal. A candidatura é INSUMO da curadoria (MB-5) — a deleção continua
#: passando por curadoria + audit, NUNCA é automática.
N_CICLOS_DECAY: int = 3


def memory_usage_metrics(entries: Iterable[SafeLogEntry]) -> dict[str, Any]:
    """SLI applied/surfaced + candidatura a decay terminal (REL-05.4).

    Função PURA sobre entradas SafeLog (mesmo padrão das métricas existentes):
    considera só entradas com `memory_telemetry` (eventos memory_surfaced /
    memory_applied). Um CICLO = um `run_id` com pelo menos um evento de memória
    (o orquestrador correlaciona surfaced+applied pelo run_id do ciclo —
    `_cycle_gate.cycle_run_id`); ciclos ordenados pelo timestamp do primeiro
    evento.

    Métricas:
      memory_surfaced_count / memory_applied_count — ids DISTINTOS no conjunto;
      applied_surfaced_rate — applied/surfaced do conjunto, clamp em 1.0;
        surfaced=0 → 0.0 com flag `surfaced_zero`; applied > surfaced (dados
        sujos) → clamp com flag `applied_gt_surfaced_clamped`;
      memory_sli_flags — sinalizações acima (lista vazia = dados limpos);
      candidatos_decay_terminal — ids surfaced SEM applied em
        >= N_CICLOS_DECAY surfacings consecutivos (contados sobre os ciclos em
        que o id foi surfaced; um applied zera a série — candidatura reflete o
        estado ATUAL, não histórico antigo). Lista para a curadoria.
    """
    surfaced_by_cycle: dict[str, set[str]] = {}
    applied_by_cycle: dict[str, set[str]] = {}
    first_ts: dict[str, datetime] = {}
    for e in entries:
        mt = getattr(e, "memory_telemetry", None)
        if mt is None:
            continue
        cycle = str(e.run_id)
        ts = e.timestamp
        if cycle not in first_ts or ts < first_ts[cycle]:
            first_ts[cycle] = ts
        bucket = (surfaced_by_cycle if mt.event == "memory_surfaced"
                  else applied_by_cycle)
        bucket.setdefault(cycle, set()).update(mt.ids)

    surfaced_all: set[str] = set().union(*surfaced_by_cycle.values()) \
        if surfaced_by_cycle else set()
    applied_all: set[str] = set().union(*applied_by_cycle.values()) \
        if applied_by_cycle else set()
    surfaced_count = len(surfaced_all)
    applied_count = len(applied_all)

    flags: list[str] = []
    if surfaced_count == 0:
        rate = 0.0
        flags.append("surfaced_zero")
        if applied_count > 0:
            flags.append("applied_gt_surfaced_clamped")
    else:
        rate = applied_count / surfaced_count
        if rate > 1.0:
            rate = 1.0
            flags.append("applied_gt_surfaced_clamped")

    # Regra N=3 (Q4): série de surfacings consecutivos sem aplicação, por id.
    cycles_ordered = sorted(first_ts, key=lambda c: first_ts[c])
    streak: dict[str, int] = {}
    for cycle in cycles_ordered:
        for mid in applied_by_cycle.get(cycle, set()):
            streak[mid] = 0  # aplicado neste ciclo → série zera
        for mid in surfaced_by_cycle.get(cycle, set()):
            if mid not in applied_by_cycle.get(cycle, set()):
                streak[mid] = streak.get(mid, 0) + 1
    candidatos = sorted(
        mid for mid, s in streak.items() if s >= N_CICLOS_DECAY
    )
    return {
        "memory_surfaced_count": surfaced_count,
        "memory_applied_count": applied_count,
        "applied_surfaced_rate": rate,
        "memory_sli_flags": flags,
        "candidatos_decay_terminal": candidatos,
    }


def aggregate_run(entries: Iterable[SafeLogEntry]) -> dict[str, Any]:
    """Calcula métricas agregadas para um conjunto de entradas SafeLog.

    Métricas retornadas:
        latency_total_ms_by_agent: dict[agent_name -> int]
        latency_ms_p50 / latency_ms_p95 / latency_ms_p99: int (SLI de latência —
            GAP-099/F3 v5.3.0; percentis nearest-rank sobre TODAS as entradas)
        tokens_in_total: int
        tokens_out_total: int
        failure_rate: float (0.0–1.0)
        slowest_phases_top5: list[tuple[(agent_name, phase, step), latency_ms]]
        loop_detected_count: int
        entries_count: int
        statuses: dict[status -> count]
        cost_usd_total: float (observabilidade econômica — ADR-016)
        cost_usd_by_agent: dict[agent_name -> float] (SLI de custo por agente —
            GAP-099/F3 v5.3.0)
        telemetry_completeness: float (0.0–1.0; fração de entradas com cost_usd
            E latency_ms populados — SLO-alvo >= 0.95 documentado nos docs/MANUAL)
        memory_surfaced_count / memory_applied_count / applied_surfaced_rate /
            memory_sli_flags / candidatos_decay_terminal — SLI de uso da memória
            (REL-05.4; ver `memory_usage_metrics`). Aditivo: métricas existentes
            intactas (retrocompatível).
    """
    items = list(entries)
    n = len(items)
    if n == 0:
        return {
            "entries_count": 0,
            "tokens_in_total": 0,
            "tokens_out_total": 0,
            "latency_total_ms_by_agent": {},
            "latency_ms_p50": 0,
            "latency_ms_p95": 0,
            "latency_ms_p99": 0,
            "failure_rate": 0.0,
            "slowest_phases_top5": [],
            "loop_detected_count": 0,
            "statuses": {},
            "cost_usd_total": 0.0,
            "cost_usd_by_agent": {},
            "telemetry_completeness": 0.0,
            **memory_usage_metrics([]),
        }

    latency_by_agent: dict[str, int] = defaultdict(int)
    cost_by_agent: dict[str, float] = defaultdict(float)
    tokens_in = 0
    tokens_out = 0
    failures = 0
    loop_detected = 0
    statuses: dict[str, int] = defaultdict(int)
    triples: list[tuple[tuple[str, str, str], int]] = []
    cost_usd_total = 0.0  # ADR-016 (Sentinel v1.2.0): observabilidade econômica
    latencies: list[int] = []
    # GAP-099 (F3 v5.3.0): completude de telemetria — quantas entradas têm
    # custo E latência efetivamente populados (não-nulos / > 0).
    telemetry_populated = 0

    for e in items:
        latency_by_agent[e.agent_name] += e.latency_ms
        tokens_in += e.tokens_in
        tokens_out += e.tokens_out
        if e.status == "failure":
            failures += 1
        if e.error_code == "LOOP_DETECTED":
            loop_detected += 1
        statuses[e.status] += 1
        triples.append(((e.agent_name, e.phase, e.step), e.latency_ms))
        latencies.append(e.latency_ms)
        if e.cost_usd is not None:
            cost_usd_total += e.cost_usd
            cost_by_agent[e.agent_name] += e.cost_usd
        if e.cost_usd is not None and e.latency_ms > 0:
            telemetry_populated += 1

    triples.sort(key=lambda t: t[1], reverse=True)
    latencies.sort()
    return {
        "entries_count": n,
        "tokens_in_total": tokens_in,
        "tokens_out_total": tokens_out,
        "latency_total_ms_by_agent": dict(latency_by_agent),
        "latency_ms_p50": _percentile(latencies, 50),
        "latency_ms_p95": _percentile(latencies, 95),
        "latency_ms_p99": _percentile(latencies, 99),
        "failure_rate": failures / n,
        "slowest_phases_top5": triples[:5],
        "loop_detected_count": loop_detected,
        "statuses": dict(statuses),
        "cost_usd_total": cost_usd_total,
        "cost_usd_by_agent": dict(cost_by_agent),
        "telemetry_completeness": telemetry_populated / n,
        **memory_usage_metrics(items),
    }


def _rotate_safelog(
    project_path: Path,
    max_size_mb: int = 10,
) -> Path | None:
    """ADR-017 (Sentinel v1.2.0): rotaciona safelog.jsonl quando excede limite.

    Comportamento (best-effort, R-01 — nunca bloqueia pipeline):
    - Se arquivo não existir ou size < max_size_mb → retorna None (no-op).
    - Caso contrário: comprime para safelog.jsonl.<YYYY-MM>.gz, re-inicializa
      o jsonl, retorna Path do .gz criado.
    - Se o .gz já existir (rotação dupla no mesmo mês), apenda sequência:
      .<YYYY-MM>.<N>.gz.
    - Failure (permissão, disco cheio, etc.) → emite RuntimeWarning + retorna None.

    Política:
    - Nome canônico: safelog.jsonl.{YYYY}-{MM}.gz (mês corrente do tick).
    - Operação atômica em NTFS/ext4: comprime → trunca arquivo original.
    """
    target = Path(project_path) / SAFELOG_FILENAME
    try:
        if not target.exists():
            return None
        size_bytes = target.stat().st_size
        if size_bytes < max_size_mb * 1_048_576:
            return None
    except Exception as e:
        warnings.warn(
            f"_rotate_safelog: stat falhou em {target} — {e}",
            RuntimeWarning,
            stacklevel=2,
        )
        return None

    now = datetime.now(timezone.utc)
    base_name = f"{SAFELOG_FILENAME}.{now.year:04d}-{now.month:02d}"
    candidate = target.parent / f"{base_name}.gz"
    n = 1
    while candidate.exists():
        candidate = target.parent / f"{base_name}.{n}.gz"
        n += 1
        if n > 9999:  # safety cap; nunca deve acontecer
            warnings.warn(
                f"_rotate_safelog: muitas rotações em {now:%Y-%m} (>{n - 1}); abort",
                RuntimeWarning,
                stacklevel=2,
            )
            return None

    try:
        # Sequência: comprime → trunca arquivo original. ADR-076: a truncagem
        # exige o lock de arquivo cross-processo (ninguém pode apendar no
        # principal durante a rotação); lock ocupado ⇒ rotação fica para o
        # próximo tick (best-effort, R-01).
        with _WRITE_LOCK:
            lock_fd = _try_acquire_merge_lock(Path(project_path))
            if lock_fd is None:
                return None
            try:
                with open(target, "rb") as f_in, gzip.open(candidate, "wb") as f_out:
                    shutil.copyfileobj(f_in, f_out)
                # Re-inicializa: trunca arquivo (mantém o path para callers em curso).
                with open(target, "wb"):
                    pass
            finally:
                _release_merge_lock(lock_fd)
        return candidate
    except Exception as e:
        warnings.warn(
            f"_rotate_safelog: falha ao rotacionar {target} → {candidate} — {e}",
            RuntimeWarning,
            stacklevel=2,
        )
        return None
