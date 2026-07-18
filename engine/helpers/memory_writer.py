#!/usr/bin/env python3
"""memory_writer.py — write-time quarantine + audit trail.

Pipeline de Validação de Memória — Módulo 1 de 3 (ADR-007).
Único caminho de gravação em sentinel-memory/*.md.

SECURITY:
- RS-013: aplica os 12 patterns canônicos de schemas/injection_patterns.json (canônico do workspace).
- RS-015: frontmatter `origem` completo é gate obrigatório; toda operação
  produz exatamente 1 entrada em audit.md.
- RS-012: hash_content gravado por entrada para verificação no read-time.

Invocação:
    python memory_writer.py \
        --file sentinel-memory/current-practices.md \
        --tipo practice \
        --projeto <slug> --arquivo <rel/path> \
        --sessao_id <uuid> --data <ISO8601> \
        --input-raw-file <path do input bruto> \
        --body-file <path do corpo formatado da entrada> \
        --tags tag1,tag2,tag3 \
        [--patterns-json <auto: schemas/injection_patterns.json via _paths>] \
        [--audit-file sentinel-memory/audit.md]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import uuid
from pathlib import Path

try:  # modo script: python helpers\memory_writer.py (helpers/ em sys.path[0])
    from _audit import append_audit, make_audit_entry, now_iso8601  # type: ignore
    from _paths import schemas_dir  # type: ignore
except ImportError:  # modo pacote: python -m helpers.memory_writer (cwd engine/, PROC-04)
    from helpers._audit import append_audit, make_audit_entry, now_iso8601
    from helpers._paths import schemas_dir

# Block 2 v3.1.0 (ADR-004): integração opcional com MemoryEntrySchema.
# Importação preguiçosa para preservar compat com Sentinel atual.
# R-07: schemas_dir() (já importado de _paths acima) é a SSOT; substitui a
# derivação manual parent.parent / 'schemas' (que contradizia o resolver).
_SCHEMAS_DIR = schemas_dir()
if str(_SCHEMAS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_SCHEMAS_DIR.parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

REQUIRED_FIELDS = {
    "id", "tipo", "origem", "hash_content", "relevance_score",
    "quarantine", "verificado_em", "context_tags",
}
REQUIRED_ORIGEM_FIELDS = {
    "projeto", "arquivo", "sessao_id", "data", "hash_input",
}
DEFAULT_RELEVANCE = 0.7
# Sentinel-style tipos (legacy) + Pipeline-style types (v4.0.0+).
# - practice/gap/source: formato Sentinel original
# - pattern/antipattern/tech_decision/project/workflow: formato Pipeline
#   (canônico via MemoryEntrySchema — ADR-004/ADR-007)
ALLOWED_TIPOS = {
    "practice", "gap", "source",
    "pattern", "antipattern", "tech_decision", "project", "workflow",
}
# Cap individual de tokens por entrada (write-time).
# Workflow é a 4ª categoria de memória procedural (ADR-007); cap mais agressivo.
TOKEN_CAP_BY_TIPO = {
    "workflow": 1500,
    "pattern": 1500,
    "antipattern": 1500,
    "tech_decision": 1000,
    "project": 800,
    # Sentinel-style legacy: cap padrão herdado
    "practice": 1500,
    "gap": 1500,
    "source": 1500,
}


# ----- Codec YAML mínimo (SSOT em _yaml_codec.py — ADR-015 Sentinel v1.2.0) -----

# Re-exports para compat com callers/tests legados.
try:  # modo script
    from _yaml_codec import (  # type: ignore  # noqa: F401
        _SCALAR_NEEDS_QUOTE_RE,
        _emit_scalar,
        serialize_frontmatter,
    )
except ImportError:  # modo pacote
    from helpers._yaml_codec import (  # noqa: F401
        _SCALAR_NEEDS_QUOTE_RE,
        _emit_scalar,
        serialize_frontmatter,
    )


# ----- Patterns / validate_content (RS-013) -----


def load_injection_patterns(path: Path) -> list:
    """Carrega os 12 patterns canônicos. Falta de arquivo → RuntimeError."""
    if not path.exists():
        raise RuntimeError(
            "memory_writer: injection_patterns.json ausente — "
            "Bloco 02 Passo 6 nao foi concluido"
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for p in data["patterns"]:
        out.append({
            "id": p["id"],
            "name": p["name"],
            "regex_compiled": re.compile(p["regex"]),
        })
    return out


def validate_content(text: str, patterns: list) -> dict:
    """RS-013: aplica os 12 patterns; retorna {is_clean, matched}."""
    matched = []
    for p in patterns:
        if p["regex_compiled"].search(text):
            matched.append({"id": p["id"], "name": p["name"]})
    return {"is_clean": len(matched) == 0, "matched": matched}


# ----- Hashes (RS-012) -----


def compute_hashes(input_raw: str, body: str):
    h_in = hashlib.sha256(input_raw.encode("utf-8")).hexdigest()
    h_body = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return h_in, h_body


# ----- Validação de frontmatter (RS-015) -----


def _validate_required(frontmatter: dict) -> None:
    missing_top = REQUIRED_FIELDS - set(frontmatter.keys())
    if missing_top:
        raise ValueError(
            f"memory_writer: frontmatter faltando campos: {sorted(missing_top)}"
        )
    origem = frontmatter.get("origem")
    if not isinstance(origem, dict):
        raise ValueError("memory_writer: origem deve ser dict")
    missing_orig = REQUIRED_ORIGEM_FIELDS - set(origem.keys())
    if missing_orig:
        raise ValueError(
            f"memory_writer: origem faltando campos: {sorted(missing_orig)}"
        )


# ----- write_entry -----


def write_entry(
    file: Path,
    tipo: str,
    origem: dict,
    body: str,
    context_tags: list,
    input_raw: str,
    patterns_path: Path,
    audit_file: Path,
) -> dict:
    if tipo not in ALLOWED_TIPOS:
        raise ValueError(
            f"memory_writer: tipo invalido: {tipo!r} (allowed: {sorted(ALLOWED_TIPOS)})"
        )

    patterns = load_injection_patterns(patterns_path)
    body_canonical = body.strip()
    # ADR-007 v4.0.0: cap de tokens write-time por tipo (multi-dimensional).
    cap = TOKEN_CAP_BY_TIPO.get(tipo)
    if cap is not None:
        approx_tokens = int(len(body_canonical.split()) * 1.33) + 1
        if approx_tokens > cap:
            raise ValueError(
                f"memory_writer: entry tipo={tipo!r} excede TOKEN_CAP "
                f"({approx_tokens} > {cap}). Reduza o conteúdo."
            )
    validation = validate_content(body_canonical, patterns)
    is_clean = validation["is_clean"]

    h_in, h_body = compute_hashes(input_raw, body_canonical)
    origem_full = dict(origem)
    origem_full["hash_input"] = h_in

    entry_id = str(uuid.uuid4())
    frontmatter = {
        "id": entry_id,
        "tipo": tipo,
        "origem": origem_full,
        "hash_content": h_body,
        "relevance_score": DEFAULT_RELEVANCE,
        "quarantine": not is_clean,
        "verificado_em": None,
        "context_tags": list(context_tags),
    }
    if not is_clean:
        frontmatter["quarantine_reasons"] = [m["id"] for m in validation["matched"]]

    _validate_required(frontmatter)

    block = (
        "\n---\n"
        f"{serialize_frontmatter(frontmatter)}\n"
        "---\n\n"
        f"{body_canonical}\n"
    )
    file.parent.mkdir(parents=True, exist_ok=True)
    with open(file, "a", encoding="utf-8") as fh:
        fh.write(block)

    detail = (
        f"tipo={tipo} projeto={origem.get('projeto')} "
        f"quarantine={frontmatter['quarantine']} "
        f"matches={[m['id'] for m in validation['matched']]}"
    )
    append_audit(
        audit_file,
        make_audit_entry(
            action="write",
            entry_id=entry_id,
            module="memory_writer",
            status="ok",
            detail=detail,
        ),
    )

    return {
        "entry_id": entry_id,
        "quarantine": frontmatter["quarantine"],
        "hash_content": h_body,
        "audit_appended": True,
        "matches": validation["matched"],
    }


# ----- Curadoria (v6.1.0 / REL-05.3): delete_entry + rehabilitate_entry -----
#
# Únicas vias de deleção/reabilitação de entrada de memória (RS-015: 1 linha de
# audit por operação; nunca edição direta dos .md). A reabilitação re-executa o
# scan de injection (RS-INJ-005, anti-lavagem AT-08): conteúdo com padrão INJ
# NUNCA recebe hash válido — volta/permanece em quarentena.

# Mesmo formato de bloco do memory_reader (frontmatter --- ... --- + body).
_ENTRY_BLOCK_RE = re.compile(
    r"^---\s*\n(?P<fm>.*?)\n---\s*\n(?P<body>.*?)(?=\n---\s*\n|\Z)",
    re.DOTALL | re.MULTILINE,
)

try:  # modo script
    from _yaml_codec import parse_frontmatter  # type: ignore  # noqa: F401
except ImportError:  # modo pacote
    from helpers._yaml_codec import parse_frontmatter  # noqa: F401


def _atomic_write_text(file: Path, text: str) -> None:
    """tempfile no MESMO diretório + os.replace (mesmo idioma da quarentena
    read-time do memory_reader) — interrupção nunca deixa o .md truncado."""
    fd, tmp_path = tempfile.mkstemp(
        prefix=file.stem + "_", suffix=".tmp", dir=file.parent
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp_path, file)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def _entry_spans(text: str) -> list[dict]:
    """Fatia o arquivo em spans contíguos por entrada (byte-preservantes).

    Cada span vai do `---` de abertura da entrada até o `---` da PRÓXIMA
    (ou o fim do arquivo) — remover/substituir um span não altera 1 byte
    das entradas vizinhas. Frontmatter ilegível → ``fm=None`` (a entrada
    existe mas não é endereçável por id — fail-closed nos chamadores).
    """
    matches = list(_ENTRY_BLOCK_RE.finditer(text))
    spans: list[dict] = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        try:
            fm = parse_frontmatter(m.group("fm"))
        except Exception:
            fm = None
        spans.append({
            "start": start,
            "end": end,
            "fm": fm,
            "body": m.group("body"),
            "last": i + 1 == len(matches),
        })
    return spans


def _locate_entry(text: str, entry_id: str, file: Path) -> tuple[list[dict], int]:
    spans = _entry_spans(text)
    for i, s in enumerate(spans):
        if s["fm"] is not None and s["fm"].get("id") == entry_id:
            return spans, i
    known = [s["fm"].get("id") for s in spans if s["fm"] is not None]
    raise ValueError(
        f"memory_writer: entry id {entry_id!r} inexistente em {file.name} "
        f"(ids legíveis: {known}) — nada foi escrito."
    )


def _require_justificativa(justificativa: str) -> str:
    if not isinstance(justificativa, str) or not justificativa.strip():
        raise ValueError(
            "memory_writer: justificativa obrigatória para operação de "
            "curadoria (RS-015) — nada foi escrito."
        )
    return justificativa.strip()


def delete_entry(
    file: Path,
    entry_id: str,
    justificativa: str,
    audit_file: Path,
) -> dict:
    """Deleção REAL de uma entrada de memória (RS-015 — 1 linha de audit).

    Remove SÓ o bloco canônico da entrada alvo (reescrita atômica; vizinhas
    byte-intactas), grava 1 linha de audit ``action=delete`` com a
    justificativa e retorna resultado estruturado. Id inexistente ou
    justificativa vazia → ``ValueError`` SEM write.
    """
    justificativa = _require_justificativa(justificativa)
    file = Path(file)
    if not file.is_file():
        raise ValueError(f"memory_writer: arquivo de memória ausente: {file}")
    text = file.read_text(encoding="utf-8")
    spans, idx = _locate_entry(text, entry_id, file)
    target = spans[idx]
    new_text = text[: target["start"]] + text[target["end"]:]
    _atomic_write_text(file, new_text)
    append_audit(
        Path(audit_file),
        make_audit_entry(
            action="delete",
            entry_id=entry_id,
            module="memory_writer",
            status="ok",
            detail=f"arquivo={file.name} justificativa={justificativa}",
        ),
    )
    return {
        "entry_id": entry_id,
        "deleted": True,
        "file": str(file),
        "audit_appended": True,
    }


def rehabilitate_entry(
    file: Path,
    entry_id: str,
    justificativa: str,
    patterns_path: Path,
    audit_file: Path,
) -> dict:
    """Reabilitação com re-scan anti-lavagem (RS-INJ-005 / AT-08).

    Via ÚNICA para MEM-01 (re-hash de entrada com hash inválido/ausente) e
    MEM-02 (saída de quarentena): re-executa o scan de injection do writer
    sobre o body canônico ANTES de conceder hash válido/tirar a quarentena.

    - Conteúdo LIMPO → re-hash (``hash_content = sha256(body.strip())``),
      ``quarantine=false``, ``verificado_em`` atualizado — a entrada volta a
      ser surfaceável pelo memory_reader SEM mudança no filtering (RS-014).
    - Conteúdo com padrão INJ → RE-QUARENTENA (``quarantine=true`` +
      ``quarantine_reasons``) e o hash NÃO é tocado — payload legado nunca
      ganha hash válido (lavagem bloqueada).

    Operação id-a-id (sem modo em massa); toda reabilitação gera 1 linha de
    audit ``action=rehabilitate`` (status ``ok``/``fail``).
    """
    justificativa = _require_justificativa(justificativa)
    file = Path(file)
    if not file.is_file():
        raise ValueError(f"memory_writer: arquivo de memória ausente: {file}")
    patterns = load_injection_patterns(Path(patterns_path))
    text = file.read_text(encoding="utf-8")
    spans, idx = _locate_entry(text, entry_id, file)
    target = spans[idx]
    fm = dict(target["fm"])
    body_canonical = target["body"].strip()

    validation = validate_content(body_canonical, patterns)
    is_clean = validation["is_clean"]
    if is_clean:
        new_hash = hashlib.sha256(body_canonical.encode("utf-8")).hexdigest()
        fm["hash_content"] = new_hash
        fm["quarantine"] = False
        fm.pop("quarantine_reasons", None)
        # Reabilitação É um evento de verificação: refresca o decay (RS-014.e).
        fm["verificado_em"] = now_iso8601()
    else:
        new_hash = None
        fm["quarantine"] = True
        fm["quarantine_reasons"] = [m["id"] for m in validation["matched"]]

    block = (
        "---\n"
        f"{serialize_frontmatter(fm)}\n"
        "---\n\n"
        f"{body_canonical}\n"
    )
    if not target["last"]:
        block += "\n"
    new_text = text[: target["start"]] + block + text[target["end"]:]
    _atomic_write_text(file, new_text)

    status = "ok" if is_clean else "fail"
    detail = (
        f"arquivo={file.name} rehabilitated={is_clean} "
        f"matches={[m['id'] for m in validation['matched']]} "
        f"justificativa={justificativa}"
    )
    append_audit(
        Path(audit_file),
        make_audit_entry(
            action="rehabilitate",
            entry_id=entry_id,
            module="memory_writer",
            status=status,
            detail=detail,
        ),
    )
    return {
        "entry_id": entry_id,
        "rehabilitated": is_clean,
        "quarantine": not is_clean,
        "hash_content": new_hash,
        "matches": validation["matched"],
        "audit_appended": True,
    }


# ----- Validação opcional via MemoryEntrySchema (Block 2 v3.1.0) -----


def validate_via_pipeline_schema(
    frontmatter: dict,
    body: str,
    type_mapping: dict[str, str] | None = None,
) -> tuple[bool, str | None]:
    """Tenta validar a entry via `MemoryEntrySchema` (ADR-004).

    Aditivo a `write_entry`: NÃO substitui validação canônica do Sentinel,
    apenas reporta se a entry seria aceita no formato Pipeline-generic.

    Args:
        frontmatter: dict como gerado por `write_entry`.
        body: corpo Markdown da entry.
        type_mapping: dict opcional que mapeia `tipo` Sentinel para
            `type` Pipeline. Default: practice→workflow, gap→antipattern,
            source→tech_decision (mapeamento heurístico).

    Returns:
        (True, None) se válido; (False, motivo) se inválido.
    """
    try:
        from schemas.memory_entry_schema import MemoryEntrySchema
    except ImportError as exc:
        return False, f"MemoryEntrySchema indisponível: {exc}"

    type_mapping = type_mapping or {
        "practice": "workflow",
        "gap": "antipattern",
        "source": "tech_decision",
    }
    sentinel_tipo = frontmatter.get("tipo", "")
    pipeline_type = type_mapping.get(sentinel_tipo, sentinel_tipo)
    origem = frontmatter.get("origem", {}) or {}
    source_project = origem.get("projeto", "")

    candidate = {
        "id": frontmatter.get("id", ""),
        "type": pipeline_type,
        "content": body,
        "relevance_score": frontmatter.get("relevance_score", 0.7),
        "quarantine": frontmatter.get("quarantine", False),
        "context_tags": frontmatter.get("context_tags", []) or ["unspec"],
        "source_project": source_project or "unspec-project",
        "created_at": origem.get("data") or "2026-04-26T00:00:00",
        "hash_content": frontmatter.get("hash_content", ""),
    }
    try:
        MemoryEntrySchema.model_validate(candidate)
        return True, None
    except Exception as exc:
        return False, str(exc)


# ----- CLI -----


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="memory_writer.py")
    p.add_argument("--file", required=True, help="Arquivo destino em sentinel-memory/.")
    p.add_argument("--tipo", required=True, choices=sorted(ALLOWED_TIPOS))
    p.add_argument("--projeto", required=True)
    p.add_argument("--arquivo", required=True, help="Path relativo dentro do projeto analisado.")
    p.add_argument("--sessao_id", required=True)
    p.add_argument("--data", required=True, help="ISO8601 de origem.")
    p.add_argument("--input-raw-file", required=True)
    p.add_argument("--body-file", required=True)
    p.add_argument("--tags", required=True, help="Lista CSV de context_tags.")
    p.add_argument(
        "--patterns-json",
        default=str(schemas_dir() / "injection_patterns.json"),
    )
    p.add_argument(
        "--audit-file",
        default="sentinel-memory/audit.md",
    )
    return p


def _build_curation_parser() -> argparse.ArgumentParser:
    """Subcomandos de curadoria (REL-05.3) — wrappers finos 1:1 das APIs.

    ``--audit-file`` é OBRIGATÓRIO aqui (sem default): curadoria opera sobre a
    memória canônica e deve apontar explicitamente o trilho de audit
    (memory/_memory_audit.md) — nunca um default silencioso divergente.
    """
    p = argparse.ArgumentParser(prog="memory_writer.py <delete|rehabilitate>")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_del = sub.add_parser("delete", help="Deleta UMA entrada (1 linha de audit).")
    p_del.add_argument("--file", required=True)
    p_del.add_argument("--id", required=True)
    p_del.add_argument("--justificativa", required=True)
    p_del.add_argument("--audit-file", required=True)

    p_reh = sub.add_parser(
        "rehabilitate", help="Reabilita UMA entrada (re-scan INJ antes do re-hash)."
    )
    p_reh.add_argument("--file", required=True)
    p_reh.add_argument("--id", required=True)
    p_reh.add_argument("--justificativa", required=True)
    p_reh.add_argument(
        "--patterns-json",
        default=str(schemas_dir() / "injection_patterns.json"),
    )
    p_reh.add_argument("--audit-file", required=True)
    return p


def _main_curation(argv) -> int:
    parser = _build_curation_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2
    try:
        if args.cmd == "delete":
            result = delete_entry(
                file=Path(args.file),
                entry_id=args.id,
                justificativa=args.justificativa,
                audit_file=Path(args.audit_file),
            )
        else:
            result = rehabilitate_entry(
                file=Path(args.file),
                entry_id=args.id,
                justificativa=args.justificativa,
                patterns_path=Path(args.patterns_json),
                audit_file=Path(args.audit_file),
            )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except RuntimeError as e:
        print(json.dumps({"error": "runtime", "message": str(e)},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    except ValueError as e:
        print(json.dumps({"error": "validation", "message": str(e)},
                         ensure_ascii=False), file=sys.stderr)
        return 2


def main(argv) -> int:
    # Subcomandos de curadoria (REL-05.3) — interface legada (write) intacta.
    if argv and argv[0] in ("delete", "rehabilitate"):
        return _main_curation(argv)
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        input_raw = Path(args.input_raw_file).read_text(encoding="utf-8")
        body = Path(args.body_file).read_text(encoding="utf-8")
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        result = write_entry(
            file=Path(args.file),
            tipo=args.tipo,
            origem={
                "projeto": args.projeto,
                "arquivo": args.arquivo,
                "sessao_id": args.sessao_id,
                "data": args.data,
            },
            body=body,
            context_tags=tags,
            input_raw=input_raw,
            patterns_path=Path(args.patterns_json),
            audit_file=Path(args.audit_file),
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except RuntimeError as e:
        print(json.dumps({"error": "runtime", "message": str(e)},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    except ValueError as e:
        print(json.dumps({"error": "validation", "message": str(e)},
                         ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
