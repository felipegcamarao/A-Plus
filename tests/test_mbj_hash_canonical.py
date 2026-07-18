"""MB-J / passo 9.3 — hash de CORPO canônico do #04-Executor (RS-SEG-018 / AT-04/AT-15).

O #04 registra `hash_arquivos` e re-lê para verificar. Em harness Windows a escrita
pode traduzir LF→CRLF; o hash byte-exato então DIVERGE espuriamente entre write e
read. A defesa (`_integrity.canonicalize_body`) normaliza CRLF/BOM/whitespace de
cauda dos DOIS lados ANTES do hash. Estes testes provam:
  * estabilidade write→read (CRLF == LF == BOM == trailing-ws);
  * controle NÃO-VÁCUO (o hash byte-exato realmente diverge — o bug é real);
  * em `.md`, o hash é do BODY (frontmatter reserializado não afeta);
  * `resolve_repo_path` ancora no workspace (abs-paths via _paths), não no cwd.
"""
from __future__ import annotations

import hashlib

import _integrity as I


def test_impl_log_hash_canonical():
    lf = "passo_id: 9.3\n\n# corpo\nlinha 2\n"
    crlf = lf.replace("\n", "\r\n")
    cr = lf.replace("\n", "\r")
    bom = "﻿" + lf
    trailing = "passo_id: 9.3   \n\n# corpo\t\nlinha 2\n\n\n"  # ws de cauda + linhas extras

    base = I.canonical_text_hash(lf)

    # (1) estabilidade write→read: todas as variações de line-ending/BOM/ws → MESMO hash
    assert I.canonical_text_hash(crlf) == base, "CRLF deveria canonicalizar igual a LF"
    assert I.canonical_text_hash(cr) == base, "CR deveria canonicalizar igual a LF"
    assert I.canonical_text_hash(bom) == base, "BOM deveria ser removido antes do hash"
    assert I.canonical_text_hash(trailing) == base, "whitespace de cauda não deveria afetar o hash"

    # (2) controle NÃO-VÁCUO: o hash byte-exato realmente diverge (o bug AT-04/AT-15 é real)
    assert hashlib.sha256(crlf.encode("utf-8")).hexdigest() != hashlib.sha256(lf.encode("utf-8")).hexdigest()

    # (3) idempotência da canonicalização
    once = I.canonicalize_body(crlf)
    assert I.canonicalize_body(once) == once


def test_impl_log_hash_canonical_md_body(tmp_path):
    """Em `.md`, o hash é do BODY canônico — escrever o mesmo corpo com CRLF ou LF,
    ou com frontmatter formatado diferente, produz o MESMO hash (write→read estável)."""
    body = "# Implementation Log\n\n## Passo 9.3\nstatus: concluido\n"

    f_lf = tmp_path / "a.md"
    f_lf.write_bytes(("---\nslug: x\nrun_id: 1\n---\n" + body).encode("utf-8"))

    f_crlf = tmp_path / "b.md"
    f_crlf.write_bytes(("---\nslug: x\nrun_id: 1\n---\n" + body).replace("\n", "\r\n").encode("utf-8"))

    # mesmo corpo, frontmatter com chaves em ordem distinta / espaçamento distinto
    f_fm = tmp_path / "c.md"
    f_fm.write_bytes(("---\nrun_id:  1\nslug:   x\n---\n" + body).encode("utf-8"))

    h_lf = I.canonical_file_hash(f_lf)
    h_crlf = I.canonical_file_hash(f_crlf)
    h_fm = I.canonical_file_hash(f_fm)
    assert h_lf == h_crlf, "CRLF vs LF no .md deveria dar o mesmo hash de corpo"
    assert h_lf == h_fm, "frontmatter reformatado não deveria mudar o hash do BODY"


def test_resolve_repo_path_anchors_workspace():
    """abs-paths via _paths: relativo → absoluto sob o workspace; absoluto passa inalterado."""
    rel = "engine/helpers/_integrity.py"
    resolved = I.resolve_repo_path(rel)
    assert resolved.is_absolute() and resolved.exists()
    assert resolved.name == "_integrity.py"
    # path já absoluto passa inalterado
    assert I.resolve_repo_path(resolved) == resolved
