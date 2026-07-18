#!/usr/bin/env python3
"""_integrity.py — hashes SHA-256 de arquivos sensíveis (RS-011).

Schema do `integrity.md`:

    ---
    last_setup: <ISO8601>
    ---

    # Hashes de Integridade
    - file: web_search.py
      sha256: <sha256_hex>
      recorded_at: <ISO8601>
    - file: memory_writer.py
      sha256: <sha256_hex>
      recorded_at: <ISO8601>
    - file: memory_reader.py
      sha256: <sha256_hex>
      recorded_at: <ISO8601>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

try:  # modo script: python helpers\_integrity.py (helpers/ em sys.path[0])
    from _audit import append_audit, make_audit_entry, now_iso8601  # type: ignore
except ImportError:  # modo pacote: python -m helpers._integrity (cwd engine/, PROC-04)
    from helpers._audit import append_audit, make_audit_entry, now_iso8601

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Acesso à pasta schemas/ (mesmo idioma de _context_loader) — split frontmatter/body
# canônico p/ o hash de corpo (RS-SEG-018). Evita dependência de package install (R-02).
_ENGINE_DIR = Path(__file__).resolve().parent.parent
if str(_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(_ENGINE_DIR))

try:  # modo script — resolver SSOT de paths (ADR-040/ADR-043)
    import _paths  # type: ignore  # noqa: E402
except ImportError:  # modo pacote
    from helpers import _paths  # noqa: E402
from schemas._md_loader import load_md_with_frontmatter  # noqa: E402


def compute_file_sha256(path: Path) -> str:
    """SHA-256 hex de um arquivo binário."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ─────────────────────────────────────────────────────────────────────────────
# Hash de CORPO canônico (RS-SEG-018 / AT-04/AT-15) — #04-Executor
#
# O #04 registra `hash_arquivos` dos artefatos que cria/edita e re-lê para
# verificar. Em harness Windows a ESCRITA pode traduzir LF→CRLF e a LEITURA traz
# os `\r` de volta — o hash byte-exato (`compute_file_sha256`) então DIVERGE
# espuriamente entre write e read (AT-04/AT-15). A defesa é canonicalizar o corpo
# IDENTICAMENTE nos dois lados ANTES de hashear, de modo que o hash dependa só do
# conteúdo lógico, não de CRLF/BOM/whitespace de cauda.
# ─────────────────────────────────────────────────────────────────────────────
def canonicalize_body(text: str) -> str:
    """Canonicalização determinística e IDEMPOTENTE de um corpo de texto (RS-SEG-018).

    Aplicada IGUALMENTE no write e no read:
      * remove BOM (U+FEFF);
      * normaliza line-endings CRLF/CR → LF;
      * `rstrip()` por linha (whitespace de cauda);
      * colapsa a cauda em exatamente um ``\\n`` terminal.
    """
    text = text.replace("﻿", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.rstrip() for ln in text.split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def canonical_text_hash(text: str) -> str:
    """SHA-256 hex do texto CANÔNICO (RS-SEG-018) — estável write→read."""
    return hashlib.sha256(canonicalize_body(text).encode("utf-8")).hexdigest()


def canonical_file_hash(path) -> str:
    """SHA-256 do CORPO canônico de um arquivo de texto (RS-SEG-018).

    Para ``.md``, hasheia o BODY (frontmatter YAML EXCLUÍDO) — o frontmatter é
    reserializado pela lib ``frontmatter`` e não é byte-estável; o corpo lógico é.
    Para os demais arquivos de texto (código, .json, .toml), canonicaliza o texto
    inteiro. Lê como UTF-8 (``errors='replace'``). Determinístico write→read.
    """
    p = Path(path)
    if p.suffix == ".md":
        _fm, body = load_md_with_frontmatter(p)
        return canonical_text_hash(body)
    return canonical_text_hash(p.read_text(encoding="utf-8", errors="replace"))


def resolve_repo_path(rel) -> Path:
    """Resolve um path repo-relativo para ABSOLUTO via ``_paths`` (NUNCA cwd ad-hoc).

    abs-paths via _paths (RS-SEG-018 / ADR-043): a âncora é o marker do workspace
    (``find_workspace_root``), não o diretório de trabalho — o hash referencia
    sempre o mesmo arquivo físico, independente de onde o agente foi invocado.
    Paths já absolutos passam inalterados.
    """
    p = Path(rel)
    return p if p.is_absolute() else (_paths._aplus_root() / p)


def record_integrity(file_paths: list, integrity_md: Path) -> dict:
    """Recompõe `integrity.md` com hashes de cada arquivo da lista."""
    now = now_iso8601()
    lines = [
        "---",
        f"last_setup: {now}",
        "---",
        "",
        "# Hashes de Integridade",
    ]
    recorded = []
    for fp in file_paths:
        path = Path(fp)
        if not path.exists():
            raise FileNotFoundError(f"_integrity: arquivo ausente: {fp}")
        h = compute_file_sha256(path)
        lines.append(f"- file: {path.name}")
        lines.append(f"  sha256: {h}")
        lines.append(f"  recorded_at: {now}")
        recorded.append({"file": path.name, "sha256": h})
    integrity_md.parent.mkdir(parents=True, exist_ok=True)
    integrity_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"last_setup": now, "files": recorded}


_INTEGRITY_ENTRY_RE = re.compile(
    r"-\s*file:\s*(?P<file>\S+)\s*\n\s*sha256:\s*(?P<sha256>[a-f0-9]{64})",
    re.MULTILINE,
)


def parse_integrity(integrity_md: Path) -> list:
    """Parse mínimo de `integrity.md` → lista [{file, sha256}, ...]."""
    if not integrity_md.exists():
        return []
    text = integrity_md.read_text(encoding="utf-8")
    return [
        {"file": m.group("file"), "sha256": m.group("sha256")}
        for m in _INTEGRITY_ENTRY_RE.finditer(text)
    ]


def verify_integrity(
    integrity_md: Path,
    project_root: Path,
    audit_file: Path | None = None,
) -> dict:
    """RS-011: recomputa hashes e compara com `integrity.md`.

    Retorna {ok: bool, mismatches: list[dict], checked: int}.
    Se audit_file != None e algum mismatch, anexa entry `integrity_check status: fail`.
    """
    recorded = parse_integrity(integrity_md)
    if not recorded:
        return {"ok": False, "mismatches": [], "checked": 0,
                "reason": "integrity.md vazio ou ausente — execute setup"}
    mismatches = []
    for item in recorded:
        path = project_root / item["file"]
        if not path.exists():
            mismatches.append({"file": item["file"], "reason": "arquivo ausente"})
            continue
        current = compute_file_sha256(path)
        if current != item["sha256"]:
            mismatches.append({
                "file": item["file"],
                "reason": "hash mismatch",
                "expected": item["sha256"],
                "actual": current,
            })
    ok = len(mismatches) == 0
    if not ok and audit_file is not None:
        try:
            append_audit(
                audit_file,
                make_audit_entry(
                    action="integrity_check",
                    entry_id="integrity",
                    module="agent",
                    status="fail",
                    detail=f"mismatches={[m['file'] for m in mismatches]}",
                ),
            )
        except Exception:
            pass
    return {"ok": ok, "mismatches": mismatches, "checked": len(recorded)}


def main(argv) -> int:
    parser = argparse.ArgumentParser(prog="_integrity.py")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_record = sub.add_parser("record", help="Grava hashes em integrity.md.")
    p_record.add_argument("--integrity-md", required=True)
    p_record.add_argument("--files", required=True,
                          help="Lista de paths separada por vírgula.")

    p_verify = sub.add_parser("verify", help="Verifica hashes de integrity.md.")
    p_verify.add_argument("--integrity-md", required=True)
    p_verify.add_argument("--project-root", required=True)
    p_verify.add_argument("--audit-file", default=None)

    args = parser.parse_args(argv)

    if args.cmd == "record":
        files = [s.strip() for s in args.files.split(",") if s.strip()]
        result = record_integrity(files, Path(args.integrity_md))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "verify":
        audit = Path(args.audit_file) if args.audit_file else None
        result = verify_integrity(
            Path(args.integrity_md), Path(args.project_root), audit
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 3

    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
