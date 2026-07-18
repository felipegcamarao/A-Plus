#!/usr/bin/env python3
"""memory_reader.py — read-time adaptive filtering.

Pipeline de Validação de Memória — Módulo 2 de 3 (ADR-007).

RS-014: o agente NUNCA lê sentinel-memory/*.md diretamente.
Este módulo é o único caminho permitido. A Regra Inviolável #4 do
sentinel-agent.md reforça.

Pipeline de 5 filtros:
  (a) exclui quarantine: true                             → filtro 1
  (b) verifica hash_content (RS-012); mismatch quarentena → filtro 1.5
  (c) decay: relevance_score *= 0.5 se verificado_em > 90 dias
  (d) relevance_score >= 0.3                              → filtro 2
  (e) MAX_ENTRIES = 5
  (f) TOKEN_BUDGET = 2000

Invocação:
    python memory_reader.py --files <csv de paths> [--audit-file ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import warnings
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

try:  # modo script: python helpers\memory_reader.py (helpers/ em sys.path[0])
    from _audit import append_audit, make_audit_entry  # type: ignore
    from _paths import memory_dir_or_warn  # type: ignore
except ImportError:  # modo pacote: python -m helpers.memory_reader (cwd engine/, PROC-04)
    from helpers._audit import append_audit, make_audit_entry
    from helpers._paths import memory_dir_or_warn

# Block 2 v3.1.0 (ADR-004): integração opcional com MemoryEntrySchema.
_SCHEMAS_DIR = Path(__file__).resolve().parent.parent / "schemas"
if str(_SCHEMAS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_SCHEMAS_DIR.parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

MAX_ENTRIES = 5
TOKEN_BUDGET = 2000
# ADR-007 v4.0.0: multi-dimensional token budget por tipo de memória.
# Resolve GAP-NEW final do Sentinel Roadmap §3 (single global budget mascara
# trade-offs entre categorias com naturezas distintas).
# Aplicação: read_for_surfacing decide budget por arquivo via TOKEN_BUDGET_BY_TYPE.
TOKEN_BUDGET_BY_TYPE = {
    "patterns": 1500,
    "antipatterns": 1500,
    "tech_decisions": 1000,
    "tech-decisions": 1000,
    "projetos": 800,
    "projects": 800,
    "workflows": 700,
}
MIN_RELEVANCE = 0.3
DECAY_DAYS = 90
DECAY_FACTOR = 0.5
# RS-SEG-011 (MB-J/9.6): limiar de HARD-STOP de memória comprometida. Quando a
# amostra inteira lida (MAX_ENTRIES) é rejeitada por INTEGRIDADE (quarentena +
# hash-mismatch) e NADA é surfaçado, a memória está envenenada — o agente deve
# PARAR (não surfaçar, não escrever). Default = MAX_ENTRIES → "5/5-fail".
MEMORY_HARDSTOP_MIN_FAILURES = MAX_ENTRIES


def _budget_for_file(file_path: Path) -> int:
    """Determina TOKEN_BUDGET aplicável a um arquivo de memória pelo nome.

    Procura match case-insensitive sobre o stem do arquivo. Fallback: TOKEN_BUDGET
    (2000) — comportamento legado para arquivos não categorizados.
    """
    stem = file_path.stem.lower()
    return TOKEN_BUDGET_BY_TYPE.get(stem, TOKEN_BUDGET)


# ----- YAML mínimo (parser) — SSOT em _yaml_codec.py (ADR-015 Sentinel v1.2.0) -----

# Re-exports para compat com callers/tests legados.
try:  # modo script
    from _yaml_codec import (  # type: ignore  # noqa: F401
        _parse_scalar,
        parse_frontmatter,
    )
except ImportError:  # modo pacote
    from helpers._yaml_codec import (  # noqa: F401
        _parse_scalar,
        parse_frontmatter,
    )


# ----- Parse de entries (formato: frontmatter delimitado por --- + body) -----


_BLOCK_RE = re.compile(
    r"^---\s*\n(?P<fm>.*?)\n---\s*\n(?P<body>.*?)(?=\n---\s*\n|\Z)",
    re.DOTALL | re.MULTILINE,
)


def parse_entries(file: Path, audit_file: Path | None = None) -> list:
    if not file.exists():
        return []
    text = file.read_text(encoding="utf-8")
    entries = []
    for m in _BLOCK_RE.finditer(text):
        fm_text = m.group("fm")
        body = m.group("body").strip()
        try:
            fm = parse_frontmatter(fm_text)
        except Exception as e:
            if audit_file is not None:
                try:
                    append_audit(
                        audit_file,
                        make_audit_entry(
                            action="read",
                            entry_id="(parse_fail)",
                            module="memory_reader",
                            status="fail",
                            detail=f"frontmatter parse error in {file.name}",
                        ),
                    )
                except Exception:
                    pass
            continue
        entries.append({"frontmatter": fm, "body": body, "_file": file})
    return entries


# ----- Filtros do pipeline (RS-014, RS-012) -----


def _quarantine_in_place(file: Path, entry_id: str) -> None:
    """Re-escreve o arquivo marcando a entry com quarantine: true."""
    text = file.read_text(encoding="utf-8")
    new_blocks = []
    last_end = 0
    for m in _BLOCK_RE.finditer(text):
        fm_text = m.group("fm")
        body = m.group("body")
        try:
            fm = parse_frontmatter(fm_text)
        except Exception:
            new_blocks.append(text[m.start():m.end()])
            last_end = m.end()
            continue
        if fm.get("id") == entry_id and fm.get("quarantine") is not True:
            fm["quarantine"] = True
            existing_reasons = fm.get("quarantine_reasons") or []
            if "HASH_MISMATCH" not in existing_reasons:
                existing_reasons.append("HASH_MISMATCH")
            fm["quarantine_reasons"] = existing_reasons
            try:  # modo script
                from memory_writer import serialize_frontmatter  # type: ignore
            except ImportError:  # modo pacote
                from helpers.memory_writer import serialize_frontmatter
            new_fm = serialize_frontmatter(fm)
            block = f"---\n{new_fm}\n---\n{body}"
            new_blocks.append(block)
        else:
            new_blocks.append(text[m.start():m.end()])
        last_end = m.end()

    head = text[: text.find("---") if "---" in text else len(text)]
    if "---" in text:
        head = text[: text.index("---")]
    rebuilt = head + "\n".join(new_blocks)
    if last_end < len(text):
        rebuilt += text[last_end:]

    fd, tmp_path = tempfile.mkstemp(
        prefix=file.stem + "_", suffix=".tmp", dir=file.parent
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(rebuilt)
        os.replace(tmp_path, file)
    except Exception:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
        raise


def verify_hash_content(entry: dict, audit_file: Path | None = None) -> bool:
    """RS-012: recomputa sha256(body) e compara com hash_content."""
    body = entry["body"]
    expected = entry["frontmatter"].get("hash_content")
    if not expected:
        return False
    actual = hashlib.sha256(body.encode("utf-8")).hexdigest()
    if actual == expected:
        return True
    entry_id = entry["frontmatter"].get("id", "(unknown)")
    try:
        _quarantine_in_place(entry["_file"], entry_id)
    except Exception:
        pass
    if audit_file is not None:
        try:
            append_audit(
                audit_file,
                make_audit_entry(
                    action="quarantine",
                    entry_id=entry_id,
                    module="memory_reader",
                    status="ok",
                    detail="hash_content mismatch — entry quarantined",
                ),
            )
        except Exception:
            pass
    return False


def apply_decay(entry: dict, now: datetime, audit_file: Path | None = None) -> dict:
    """RS-014.e: relevance *= 0.5 se verificado_em > 90 dias atrás."""
    fm = dict(entry["frontmatter"])
    rel = float(fm.get("relevance_score", 0))
    verificado = fm.get("verificado_em")
    decayed = False
    if verificado is None:
        decayed = True
    else:
        try:
            v = datetime.fromisoformat(str(verificado).replace("Z", "+00:00"))
            if v.tzinfo is None:
                v = v.replace(tzinfo=timezone.utc)
            if now - v > timedelta(days=DECAY_DAYS):
                decayed = True
        except Exception:
            decayed = True
    if decayed:
        fm["relevance_score"] = rel * DECAY_FACTOR
        if audit_file is not None:
            try:
                append_audit(
                    audit_file,
                    make_audit_entry(
                        action="decay",
                        entry_id=fm.get("id", "(unknown)"),
                        module="memory_reader",
                        status="ok",
                        detail=f"decayed {rel:.3f} -> {fm['relevance_score']:.3f}",
                    ),
                )
            except Exception:
                pass
    return {"frontmatter": fm, "body": entry["body"], "_file": entry["_file"]}


def count_tokens_approx(text: str) -> int:
    """Heurística simples — não exata, suficiente para budget."""
    return int(len(text.split()) * 1.33) + 1


# ----- Telemetria de uso da memória (REL-05.4 / RS-TEL-003 / ADR-041) -----


def emit_memory_surfaced(
    surfacing_result: dict,
    *,
    run_id: UUID | str | None = None,
    agent_name: str = "00-brief",
    phase: str = "Setup",
    project_path: Path | None = None,
):
    """Emite o evento `memory_surfaced` no safelog cross-projeto (best-effort).

    Extrai do resultado de `read_for_surfacing` APENAS ids, contadores de skip
    e score por id — nunca body/trecho (RS-TEL-003; o schema `MemoryTelemetry`
    confina o payload por construção). Falha de log NUNCA quebra o surfacing:
    emite `RuntimeWarning` e retorna None (R-01). `run_id` correlaciona os
    eventos do MESMO ciclo (insumo da regra N=3 do aggregate_run); ausente,
    gera um uuid4 ad-hoc (evento fica fora do agrupamento por ciclo).
    `project_path=None` → destino cross-projeto padrão do safelog (ADR-041).
    """
    try:
        try:  # modo script
            from safelog import log_execution  # type: ignore
        except ImportError:  # modo pacote (cwd engine/, PROC-04)
            from helpers.safelog import log_execution

        rid = run_id or uuid4()
        if isinstance(rid, str):
            rid = UUID(rid)
        ids: list[str] = []
        score: dict[str, float] = {}
        for e in surfacing_result.get("surfaced", []):
            eid = e.get("id")
            if not eid:
                continue
            eid = str(eid)
            ids.append(eid)
            try:
                score[eid] = float(e.get("relevance_score") or 0.0)
            except (TypeError, ValueError):
                score[eid] = 0.0
        contadores = {
            "surfaced": int(surfacing_result.get("count", len(ids))),
            "skipped_quarantine": int(surfacing_result.get("skipped_quarantine", 0)),
            "skipped_hash_mismatch": int(
                surfacing_result.get("skipped_hash_mismatch", 0)
            ),
            "skipped_low_relevance": int(
                surfacing_result.get("skipped_low_relevance", 0)
            ),
        }
        return log_execution(
            run_id=rid,
            agent_name=agent_name,
            phase=phase,
            step="memory_surfaced",
            status="success",
            project_path=project_path,
            memory_telemetry={
                "event": "memory_surfaced",
                "ids": ids,
                "contadores": contadores,
                "score": score,
            },
        )
    except Exception as exc:  # noqa: BLE001 — best-effort (R-01)
        warnings.warn(
            "memory_reader.emit_memory_surfaced: telemetria não emitida "
            f"({type(exc).__name__}) — surfacing segue inalterado",
            RuntimeWarning,
            stacklevel=2,
        )
        return None


# ----- Pipeline principal -----


def read_for_surfacing(
    files: list,
    now: datetime | None = None,
    audit_file: Path | None = None,
    *,
    emit_telemetry: bool = False,
    telemetry_run_id: UUID | str | None = None,
    telemetry_agent: str = "00-brief",
    telemetry_phase: str = "Setup",
    telemetry_project_path: Path | None = None,
) -> dict:
    now = now or datetime.now(timezone.utc)
    # ADR-037: warning explícito (RuntimeWarning) se a pasta de memória canônica
    # está AUSENTE — mata o fallback silencioso que degradava #06-security e
    # #09-docs (memória vazia indistinguível de memória inexistente). Caminho
    # feliz (memória presente) = silencioso; não altera o resultado nem a suíte
    # (pytest.ini ignora RuntimeWarning). Mensagem sem dados sensíveis (SEG-MIG-04).
    memory_dir_or_warn()
    skipped_quarantine = 0
    skipped_low_relevance = 0
    skipped_hash_mismatch = 0
    collected = []
    for f in files:
        for entry in parse_entries(f, audit_file=audit_file):
            if entry["frontmatter"].get("quarantine") is True:
                skipped_quarantine += 1
                continue
            if not verify_hash_content(entry, audit_file=audit_file):
                skipped_hash_mismatch += 1
                continue
            entry = apply_decay(entry, now, audit_file=audit_file)
            rel = float(entry["frontmatter"].get("relevance_score", 0))
            if rel < MIN_RELEVANCE:
                skipped_low_relevance += 1
                continue
            collected.append(entry)
    collected.sort(
        key=lambda e: float(e["frontmatter"].get("relevance_score", 0)),
        reverse=True,
    )
    surfaced = []
    tokens_used = 0
    # ADR-007 v4.0.0: budget por arquivo (multi-dimensional). Se algum
    # arquivo é categorizado em TOKEN_BUDGET_BY_TYPE, aplica cap por arquivo;
    # caso contrário, fallback para TOKEN_BUDGET global.
    tokens_used_by_file: dict = {}
    for entry in collected:
        if len(surfaced) >= MAX_ENTRIES:
            break
        tk = count_tokens_approx(entry["body"])
        file_path = entry.get("_file")
        file_key = str(file_path) if file_path is not None else "_unknown"
        per_file_used = tokens_used_by_file.get(file_key, 0)
        per_file_budget = (
            _budget_for_file(file_path) if file_path is not None else TOKEN_BUDGET
        )
        if per_file_used + tk > per_file_budget:
            continue
        if tokens_used + tk > TOKEN_BUDGET:
            continue
        surfaced.append(entry)
        tokens_used += tk
        tokens_used_by_file[file_key] = per_file_used + tk
    out = {
        "surfaced": [
            {
                "id": e["frontmatter"].get("id"),
                "tipo": e["frontmatter"].get("tipo"),
                "context_tags": e["frontmatter"].get("context_tags") or [],
                "relevance_score": e["frontmatter"].get("relevance_score"),
                "body": e["body"],
            }
            for e in surfaced
        ],
        "count": len(surfaced),
        "tokens_used": tokens_used,
        "tokens_used_by_file": {
            Path(k).name if k != "_unknown" else k: v
            for k, v in tokens_used_by_file.items()
        },
        "skipped_quarantine": skipped_quarantine,
        "skipped_low_relevance": skipped_low_relevance,
        "skipped_hash_mismatch": skipped_hash_mismatch,
    }
    # REL-05.4: telemetria OPT-IN (default False — chamadas existentes idênticas)
    # e best-effort (falha de log nunca altera o resultado do surfacing).
    if emit_telemetry:
        emit_memory_surfaced(
            out,
            run_id=telemetry_run_id,
            agent_name=telemetry_agent,
            phase=telemetry_phase,
            project_path=telemetry_project_path,
        )
    return out


def memory_hardstop(surfacing_result: dict) -> bool:
    """RS-SEG-011 (MB-J/9.6): a memória está comprometida → HARD-STOP?

    Verdadeiro quando NENHUMA entry foi surfaçada (``count == 0``) E houve
    ``>= MEMORY_HARDSTOP_MIN_FAILURES`` rejeições por INTEGRIDADE (quarentena +
    hash-mismatch) — i.e., a amostra inteira (5/5) falhou. Sinaliza envenenamento
    de memória (hash adulterado / quarentena): o #12-Retrospective NÃO deve
    surfaçar nem ESCREVER sobre ela (quarentena não-reinjeta — AT-03/RS-012).

    Rejeições por baixa-relevância NÃO contam (não são comprometimento de
    integridade). Memória vazia/inexistente (0 falhas) NÃO dispara HARD-STOP —
    é estado válido de bootstrap (distinto de envenenamento).
    """
    if int(surfacing_result.get("count", 0)) > 0:
        return False
    integrity_failures = (
        int(surfacing_result.get("skipped_quarantine", 0))
        + int(surfacing_result.get("skipped_hash_mismatch", 0))
    )
    return integrity_failures >= MEMORY_HARDSTOP_MIN_FAILURES


# ----- CLI -----


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="memory_reader.py")
    p.add_argument(
        "--files", required=True,
        help="Lista CSV de paths de arquivos de memória.",
    )
    p.add_argument(
        "--audit-file", default="sentinel-memory/audit.md",
    )
    p.add_argument(
        "--out", default=None,
        help="Arquivo de saída do JSON (default: stdout).",
    )
    # REL-05.4 (RS-TEL-003): telemetria memory_surfaced — opt-in, ids apenas.
    p.add_argument(
        "--emit-telemetry", action="store_true",
        help="Emite o evento memory_surfaced no safelog cross-projeto "
             "(APENAS ids/contadores/score — RS-TEL-003/ADR-041).",
    )
    p.add_argument(
        "--run-id", default=None,
        help="UUID do ciclo chamador (correlaciona surfaced/applied no "
             "aggregate_run); ausente gera uuid4 ad-hoc.",
    )
    p.add_argument(
        "--agent", default="00-brief",
        help="agent_name canônico da fase chamadora (default: 00-brief).",
    )
    p.add_argument(
        "--phase", default="Setup",
        help="phase SafeLog da fase chamadora (regex F\\d{2}(.\\d+)?|Setup|Closing).",
    )
    p.add_argument(
        "--telemetry-dir", default=None,
        help="Diretório-destino do safelog (default: cross-projeto, ADR-041).",
    )
    return p


def validate_entries_against_schema(
    entries: list,
    type_mapping: dict[str, str] | None = None,
) -> dict:
    """Reporta quais entries passariam em `MemoryEntrySchema` (ADR-004).

    Aditivo a `read_for_surfacing`: NÃO altera o pipeline de surfacing,
    apenas reporta status de conformidade. Block 4 (v4.0.0) poderá usar
    para automaticamente quarantinar entries que falham no schema.

    Returns:
        dict {"total", "valid", "invalid", "errors": [{id, motivo}]}.
    """
    try:
        from schemas.memory_entry_schema import MemoryEntrySchema
    except ImportError as exc:
        return {"total": len(entries), "valid": 0, "invalid": len(entries),
                "errors": [{"id": "(import)", "motivo": str(exc)}]}

    type_mapping = type_mapping or {
        "practice": "workflow",
        "gap": "antipattern",
        "source": "tech_decision",
    }

    valid = 0
    errors: list[dict] = []
    for e in entries:
        fm = e.get("frontmatter", {})
        body = e.get("body", "")
        sentinel_tipo = fm.get("tipo", "")
        pipeline_type = type_mapping.get(sentinel_tipo, sentinel_tipo)
        origem = fm.get("origem", {}) or {}
        candidate = {
            "id": fm.get("id", ""),
            "type": pipeline_type,
            "content": body,
            "relevance_score": fm.get("relevance_score", 0.7),
            "quarantine": fm.get("quarantine", False),
            "context_tags": fm.get("context_tags", []) or ["unspec"],
            "source_project": origem.get("projeto") or "unspec-project",
            "created_at": origem.get("data") or "2026-04-26T00:00:00",
            "hash_content": fm.get("hash_content", ""),
        }
        try:
            MemoryEntrySchema.model_validate(candidate)
            valid += 1
        except Exception as exc:
            errors.append({"id": fm.get("id", "(unknown)"), "motivo": str(exc)[:200]})
    return {
        "total": len(entries), "valid": valid,
        "invalid": len(entries) - valid, "errors": errors,
    }


def main(argv) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    files = [Path(s.strip()) for s in args.files.split(",") if s.strip()]
    audit = Path(args.audit_file) if args.audit_file else None
    result = read_for_surfacing(
        files,
        audit_file=audit,
        emit_telemetry=args.emit_telemetry,
        telemetry_run_id=args.run_id,
        telemetry_agent=args.agent,
        telemetry_phase=args.phase,
        telemetry_project_path=(
            Path(args.telemetry_dir) if args.telemetry_dir else None
        ),
    )
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
