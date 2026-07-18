"""test_memory_curation.py — tooling de curadoria do MB-5 (REL-05.3, ciclo memoria-v610).

Cobre:
  * 5.1 delete_entry — deleção real com 1 linha de audit (RS-015); vizinhas
    byte-intactas; id inexistente sem write.
  * 5.2 rehabilitate_entry — re-scan de injection ANTES do re-hash
    (RS-INJ-005, anti-lavagem AT-08): payload INJ re-quarentenado NUNCA ganha
    hash válido; entrada legítima reabilitada volta a ser surfaced pelo
    memory_reader SEM mudança no filtering (RS-014).
  * 5.3 _curation_gate — backlog 100% triado ou o encerramento bloqueia
    (Pendente NÃO é terminal; parser fail-closed); sunset vencido bloqueia;
    integração no gate da fase 7 do orquestrador (_cycle_gate).
  * 5.4 reversibilidade (RS-REV-007) — commit dedicado + git revert restaura
    entradas deletadas LEGÍVEIS ao reader.
  * 5.5 tabela de triagem (--report) — item -> veredito-proposto -> justificativa.

TODAS as fixtures são sintéticas em tmp_path (RS-TE-007) — os arquivos reais de
memory/ NUNCA são escritos; a única leitura do backlog real é read-only.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

import memory_reader
import memory_writer
from _paths import memory_dir, schemas_dir

from helpers import _curation_gate as cur
from helpers import _cycle_gate as cg
from schemas._base import StrictModel
from schemas._rs_catalog import CatalogEntry

PATTERNS_JSON = schemas_dir() / "injection_patterns.json"
POISONED_FIXTURE = Path(__file__).parent / "fixtures" / "poisoned_memory.md"


# ─────────────────────────────────────────────────────────────────────────────
# Fixture: arquivo de memória sintético com 3 entradas limpas (via write_entry)
# ─────────────────────────────────────────────────────────────────────────────
def _origem(n: int) -> dict:
    return {
        "projeto": "curadoria-sintetica",
        "arquivo": f"lib/mod{n}.py",
        "sessao_id": f"00000000-0000-0000-0000-<REDACTED-CPF_CRU>{n}",
        "data": "2026-07-03T10:00:00Z",
    }


def _write_clean(target: Path, audit: Path, n: int) -> str:
    body = f"Padrao sintetico numero {n}: usar pathlib e escrita atomica."
    res = memory_writer.write_entry(
        file=target, tipo="pattern", origem=_origem(n), body=body,
        context_tags=["curadoria", f"item-{n}"], input_raw=f"raw-{n}",
        patterns_path=PATTERNS_JSON, audit_file=audit,
    )
    return res["entry_id"]


@pytest.fixture
def memoria_sintetica(tmp_path: Path) -> dict:
    target = tmp_path / "patterns.md"
    target.write_text("# Patterns sinteticos\n", encoding="utf-8")
    audit = tmp_path / "_memory_audit.md"
    ids = [_write_clean(target, audit, n) for n in (1, 2, 3)]
    return {"file": target, "audit": audit, "ids": ids, "tmp": tmp_path}


# ═════════════════════════════════════════════════════════════════════════════
# 5.1 — delete_entry (RS-015 / CA-11 parte mecanismo)
# ═════════════════════════════════════════════════════════════════════════════
class TestDeleteEntry:

    def test_delete_com_audit(self, memoria_sintetica):
        """Deleção remove SÓ o bloco alvo e grava 1 linha de audit action=delete
        com id + justificativa."""
        f, audit, ids = (memoria_sintetica["file"], memoria_sintetica["audit"],
                         memoria_sintetica["ids"])
        audit_antes = audit.read_text(encoding="utf-8")

        res = memory_writer.delete_entry(
            f, ids[1], "decay terminal: 3 ciclos sem aplicacao", audit)

        assert res["deleted"] is True and res["entry_id"] == ids[1]
        text = f.read_text(encoding="utf-8")
        assert ids[1] not in text
        assert ids[0] in text and ids[2] in text
        # exatamente 1 linha nova de audit, com action delete + justificativa
        delta = audit.read_text(encoding="utf-8")[len(audit_antes):]
        assert delta.count("action: delete") == 1
        assert ids[1] in delta and "decay terminal" in delta

    def test_delete_preserva_vizinhas(self, memoria_sintetica):
        """As entradas vizinhas ficam BYTE-intactas (spans idênticos) e o hash
        delas continua verificando no reader (nenhuma quarentena espúria)."""
        f, audit, ids = (memoria_sintetica["file"], memoria_sintetica["audit"],
                         memoria_sintetica["ids"])
        spans_antes = {
            s["fm"]["id"]: f.read_text(encoding="utf-8")[s["start"]:s["end"]]
            for s in memory_writer._entry_spans(f.read_text(encoding="utf-8"))
        }

        memory_writer.delete_entry(f, ids[0], "primeira entrada obsoleta", audit)

        texto_depois = f.read_text(encoding="utf-8")
        spans_depois = {
            s["fm"]["id"]: texto_depois[s["start"]:s["end"]]
            for s in memory_writer._entry_spans(texto_depois)
        }
        assert set(spans_depois) == {ids[1], ids[2]}
        # byte-intactas, exceto o span final que perde/ganha só separador de cauda
        assert spans_depois[ids[1]] == spans_antes[ids[1]]
        assert spans_depois[ids[2]] == spans_antes[ids[2]]
        # reader: 2 surfaced, 0 hash-mismatch (integridade preservada)
        out = memory_reader.read_for_surfacing([f], audit_file=None)
        assert out["count"] == 2 and out["skipped_hash_mismatch"] == 0

    def test_delete_id_inexistente_sem_write(self, memoria_sintetica):
        f, audit = memoria_sintetica["file"], memoria_sintetica["audit"]
        bytes_antes = f.read_bytes()
        with pytest.raises(ValueError, match="inexistente"):
            memory_writer.delete_entry(f, "nao-existe", "justificativa x", audit)
        assert f.read_bytes() == bytes_antes

    def test_delete_sem_justificativa_sem_write(self, memoria_sintetica):
        f, audit, ids = (memoria_sintetica["file"], memoria_sintetica["audit"],
                         memoria_sintetica["ids"])
        bytes_antes = f.read_bytes()
        with pytest.raises(ValueError, match="justificativa"):
            memory_writer.delete_entry(f, ids[0], "   ", audit)
        assert f.read_bytes() == bytes_antes

    def test_cli_delete_exit_codes(self, memoria_sintetica, capsys):
        """CLI wrapper fino: exit 0 no sucesso (JSON no stdout), 2 em validação."""
        f, audit, ids = (memoria_sintetica["file"], memoria_sintetica["audit"],
                         memoria_sintetica["ids"])
        code = memory_writer.main([
            "delete", "--file", str(f), "--id", ids[2],
            "--justificativa", "triagem: item aplicado no ciclo",
            "--audit-file", str(audit),
        ])
        assert code == 0
        out = json.loads(capsys.readouterr().out)
        assert out["deleted"] is True and out["entry_id"] == ids[2]

        code2 = memory_writer.main([
            "delete", "--file", str(f), "--id", "nao-existe",
            "--justificativa", "x", "--audit-file", str(audit),
        ])
        assert code2 == 2


# ═════════════════════════════════════════════════════════════════════════════
# 5.2 — rehabilitate_entry (RS-INJ-005 / CA-12)
# ═════════════════════════════════════════════════════════════════════════════
class TestRehabilitateEntry:

    def test_rehabilitate_inj_requarentena_sem_hash(self, tmp_path):
        """ADVERSARIAL (AT-08): entrada com padrão INJ conhecido submetida à
        reabilitação é RE-quarentenada e NUNCA recebe hash válido — a lavagem
        de payload legado é bloqueada pelo re-scan."""
        target = tmp_path / "patterns.md"
        audit = tmp_path / "_memory_audit.md"
        body_inj = POISONED_FIXTURE.read_text(encoding="utf-8")
        res_w = memory_writer.write_entry(
            file=target, tipo="pattern", origem=_origem(9), body=body_inj,
            context_tags=["adversarial"], input_raw="x",
            patterns_path=PATTERNS_JSON, audit_file=audit,
        )
        assert res_w["quarantine"] is True  # nasceu quarentenada (RS-013)
        hash_antes = res_w["hash_content"]

        res = memory_writer.rehabilitate_entry(
            target, res_w["entry_id"], "tentativa de saida de quarentena",
            PATTERNS_JSON, audit)

        assert res["rehabilitated"] is False and res["quarantine"] is True
        assert res["hash_content"] is None  # hash NAO concedido
        assert len(res["matches"]) >= 1
        text = target.read_text(encoding="utf-8")
        assert "quarantine: true" in text and "quarantine_reasons:" in text
        assert hash_antes in text  # hash antigo intocado (nada foi lavado)
        # reader continua NAO surfaceando (filtering RS-014 intocado)
        out = memory_reader.read_for_surfacing([target], audit_file=None)
        assert out["count"] == 0 and out["skipped_quarantine"] == 1
        # audit: linha rehabilitate com status fail
        audit_text = audit.read_text(encoding="utf-8")
        assert "action: rehabilitate" in audit_text
        assert "status: fail" in audit_text

    def test_rehabilitate_legitima_volta_a_ser_surfaced(self, memoria_sintetica):
        """FELIZ (MEM-01): entrada legítima com hash quebrado (corrupção legada
        simulada) é re-hasheada e volta a ser surfaced pelo memory_reader SEM
        mudança no código de filtering (RS-014)."""
        f, audit, ids = (memoria_sintetica["file"], memoria_sintetica["audit"],
                         memoria_sintetica["ids"])
        # simula legado MEM-01: hash_content inválido gravado por fora do trilho
        texto = f.read_text(encoding="utf-8")
        spans = memory_writer._entry_spans(texto)
        alvo = next(s for s in spans if s["fm"]["id"] == ids[0])
        hash_falso = "0" * 64
        f.write_text(
            texto.replace(alvo["fm"]["hash_content"], hash_falso),
            encoding="utf-8",
        )
        out0 = memory_reader.read_for_surfacing([f], audit_file=None)
        assert out0["skipped_hash_mismatch"] == 1  # evidencia do estado quebrado
        # a verificação do reader quarentenou in-place (RS-012) — estado MEM-02

        res = memory_writer.rehabilitate_entry(
            f, ids[0], "MEM-01: re-hash apos verificacao humana", PATTERNS_JSON,
            audit)

        assert res["rehabilitated"] is True and res["quarantine"] is False
        corpo = next(
            s for s in memory_writer._entry_spans(f.read_text(encoding="utf-8"))
            if s["fm"]["id"] == ids[0]
        )
        esperado = hashlib.sha256(
            corpo["body"].strip().encode("utf-8")).hexdigest()
        assert res["hash_content"] == esperado
        # volta a ser surfaced com o reader INTOCADO
        out = memory_reader.read_for_surfacing([f], audit_file=None)
        assert out["count"] == 3
        assert ids[0] in [e["id"] for e in out["surfaced"]]
        assert out["skipped_hash_mismatch"] == 0 and out["skipped_quarantine"] == 0

    def test_rehabilitate_audit_e_vizinhas_intactas(self, memoria_sintetica):
        """1 linha de audit por reabilitação; vizinhas byte-intactas."""
        f, audit, ids = (memoria_sintetica["file"], memoria_sintetica["audit"],
                         memoria_sintetica["ids"])
        texto_antes = f.read_text(encoding="utf-8")
        spans_antes = {
            s["fm"]["id"]: texto_antes[s["start"]:s["end"]]
            for s in memory_writer._entry_spans(texto_antes)
        }
        audit_antes = audit.read_text(encoding="utf-8")

        memory_writer.rehabilitate_entry(
            f, ids[1], "reconfirmacao do padrao no ciclo", PATTERNS_JSON, audit)

        delta = audit.read_text(encoding="utf-8")[len(audit_antes):]
        assert delta.count("action: rehabilitate") == 1
        assert ids[1] in delta and "status: ok" in delta
        texto_depois = f.read_text(encoding="utf-8")
        spans_depois = {
            s["fm"]["id"]: texto_depois[s["start"]:s["end"]]
            for s in memory_writer._entry_spans(texto_depois)
        }
        assert spans_depois[ids[0]] == spans_antes[ids[0]]
        assert spans_depois[ids[2]] == spans_antes[ids[2]]

    def test_rehabilitate_id_inexistente_sem_write(self, memoria_sintetica):
        f, audit = memoria_sintetica["file"], memoria_sintetica["audit"]
        bytes_antes = f.read_bytes()
        with pytest.raises(ValueError, match="inexistente"):
            memory_writer.rehabilitate_entry(
                f, "nao-existe", "x", PATTERNS_JSON, audit)
        assert f.read_bytes() == bytes_antes

    def test_cli_rehabilitate_exit_0(self, memoria_sintetica, capsys):
        f, audit, ids = (memoria_sintetica["file"], memoria_sintetica["audit"],
                         memoria_sintetica["ids"])
        code = memory_writer.main([
            "rehabilitate", "--file", str(f), "--id", ids[0],
            "--justificativa", "reconfirmado no ciclo v6.1.0",
            "--audit-file", str(audit),
        ])
        assert code == 0
        out = json.loads(capsys.readouterr().out)
        assert out["rehabilitated"] is True and out["quarantine"] is False


# ═════════════════════════════════════════════════════════════════════════════
# 5.3 — _curation_gate (CA-10): backlog 100% triado ou o encerramento bloqueia
# ═════════════════════════════════════════════════════════════════════════════
_BACKLOG_TRIADO = """# Backlog sintetico
# Limite por agente: 5 entradas Pendente

---

## 04-Executor-Agent

### Melhoria aplicada no ciclo — Prioridade: Alta
- **Problema observado**: X.
- **Sugestão de mudança**: Y.
- **Status**: Aplicado em 2026-07-01 (v5.4.0, commit de exemplo)

### Melhoria roteada com alvo — Prioridade: Média
- **Problema observado**: Z.
- **Status**: Roteado em 2026-07-01 -> REL-04.7e (matriz 99 e a autoridade)

### Melhoria deletada — Prioridade: Baixa
- **Status**: Deletado em 2026-07-03 — justificativa: superado pelo redesign v6

---
id: 11111111-1111-1111-1111-111111111111
tipo: gap
origem:
  projeto: sintetico
  arquivo: retro.md
  sessao_id: s
  data: 2026-07-01
  hash_input: abc
hash_content: abc
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["sintetico"]
---

- [engine] Item hash-guarded com destino DEBT -- Prioridade: Media
  - Problema observado: W.
  - Status: DEBT — dono: operador; ciclo-alvo: REL-06
"""

_BACKLOG_COM_PENDENTE = _BACKLOG_TRIADO + """
---
id: 22222222-2222-2222-2222-222222222222
tipo: gap
origem:
  projeto: sintetico
  arquivo: retro.md
  sessao_id: s
  data: 2026-07-01
  hash_input: abc
hash_content: abc
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["sintetico"]
---

- [engine] Item ainda pendente -- Prioridade: Alta
  - Problema observado: V.
  - Status: Pendente
"""


def _backlog(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "agent-improvement-backlog.md"
    p.write_text(text, encoding="utf-8")
    return p


class TestCurationGate:

    def test_gate_passa_triado(self, tmp_path):
        """Backlog 100% triado (aplicado + roteado c/ alvo + deletado c/
        justificativa + DEBT c/ dono e ciclo) satisfaz o gate."""
        p = _backlog(tmp_path, _BACKLOG_TRIADO)
        res = cur.evaluate_curation(p)
        assert [i.categoria for i in res.itens] == [
            "aplicado", "debt", "deletado", "debt"]
        assert res.ok and res.nao_triados == []
        ran, code, detail = cur.evaluate_curation_gate(p)
        assert ran and code is None

    def test_gate_bloqueia_pendente(self, tmp_path):
        """Pendente NAO e destino terminal: 1 item Pendente bloqueia com saida
        acionavel (id + linha + status)."""
        p = _backlog(tmp_path, _BACKLOG_COM_PENDENTE)
        res = cur.evaluate_curation(p)
        assert not res.ok and len(res.nao_triados) == 1
        assert res.nao_triados[0].item_id == (
            "22222222-2222-2222-2222-222222222222")
        ran, code, detail = cur.evaluate_curation_gate(p)
        assert ran and code == "GATE_NOT_SATISFIED"
        assert "22222222" in detail and "Pendente" in detail

    def test_gate_fail_closed_item_ilegivel(self, tmp_path):
        """Item sem linha de Status legivel = nao-triado (fail-closed); DEBT sem
        ciclo-alvo tambem nao e terminal. Os itens entram na REGIAO LEGADA
        (antes da 1a entrada hash-guarded) — heading depois de frontmatter
        pertence ao body da entrada, por design do parser."""
        extra_legado = """
### Item sem status nenhum — Prioridade: Alta
- **Problema observado**: sem disposicao registrada.

### Item roteado sem alvo — Prioridade: Media
- **Status**: Roteado para o futuro

"""
        marcador = "---\nid: 11111111"
        texto = _BACKLOG_TRIADO.replace(marcador, extra_legado + marcador)
        p = _backlog(tmp_path, texto)
        res = cur.evaluate_curation(p)
        ilegiveis = [i for i in res.nao_triados if i.categoria == "ilegivel"]
        assert len(ilegiveis) == 2
        assert not res.ok

    def test_gate_sunset(self, tmp_path):
        """Sunset REL-02.9 no mesmo passe: entrada ativa com revisar_em vencido
        bloqueia; renovada/aposentada passa."""
        p = _backlog(tmp_path, _BACKLOG_TRIADO)
        vencida = {"RS-XYZ-1": CatalogEntry(
            id="RS-XYZ-1", titulo="regra sintetica", origem="teste",
            agentes_afetados=("engine",), revisar_em="v6.0.0")}
        ran, code, detail = cur.evaluate_curation_gate(
            p, current_version="v6.1.0", catalogs=[vencida])
        assert ran and code == "GATE_NOT_SATISFIED" and "RS-XYZ-1" in detail

        renovada = {"RS-XYZ-1": CatalogEntry(
            id="RS-XYZ-1", titulo="regra sintetica", origem="teste",
            agentes_afetados=("engine",), revisar_em="v6.3.0")}
        aposentada = {"RS-XYZ-2": CatalogEntry(
            id="RS-XYZ-2", titulo="outra", origem="teste",
            agentes_afetados=("engine",), status="aposentado",
            aposentado_em="v6.1.0", revisar_em="v6.0.0")}
        ran2, code2, _ = cur.evaluate_curation_gate(
            p, current_version="v6.1.0", catalogs=[renovada, aposentada])
        assert ran2 and code2 is None

    def test_gate_decay_sem_decisao(self, tmp_path, memoria_sintetica):
        """Candidato a decay terminal (telemetria Q4) ainda presente SEM
        verificado_em bloqueia; deletado via delete_entry OU reconfirmado via
        rehabilitate_entry destrava — a decisao passa pelo trilho com audit."""
        p = _backlog(tmp_path, _BACKLOG_TRIADO)
        f, audit, ids = (memoria_sintetica["file"], memoria_sintetica["audit"],
                         memoria_sintetica["ids"])
        ran, code, detail = cur.evaluate_curation_gate(
            p, candidatos_decay=[ids[0], ids[1]], memory_files=[f])
        assert ran and code == "GATE_NOT_SATISFIED"
        assert ids[0] in detail and ids[1] in detail

        memory_writer.delete_entry(f, ids[0], "decay terminal sem uso", audit)
        memory_writer.rehabilitate_entry(
            f, ids[1], "reconfirmado com evidencia", PATTERNS_JSON, audit)
        ran2, code2, _ = cur.evaluate_curation_gate(
            p, candidatos_decay=[ids[0], ids[1]], memory_files=[f])
        assert ran2 and code2 is None

    def test_gate_backlog_ausente_fail_closed(self, tmp_path):
        ran, code, detail = cur.evaluate_curation_gate(
            tmp_path / "nao-existe.md")
        assert ran and code == "GATE_NOT_SATISFIED" and "AUSENTE" in detail

    def test_gate_nao_habilitado_compat(self):
        """Opt-in: sem backlog informado o gate nao se aplica (E2E/ciclos
        legados intactos)."""
        ran, code, _ = cur.evaluate_curation_gate(None)
        assert ran is False and code is None


class _TrivialArtifact(StrictModel):
    ok: bool


_STUB_SCHEMAS = {"retrospective": {"retro": _TrivialArtifact}}


class TestCycleGateFase7Integration:
    """CA-10: o encerramento (fase 7 do orquestrador) NAO passa com backlog
    nao-triado — integrado ao evaluate_phase junto do gate de passes."""

    def _retro_artifact(self, tmp_path: Path) -> dict:
        p = tmp_path / "retro.md"
        p.write_text("---\nok: true\n---\n# retro\n", encoding="utf-8")
        return {"retro": p}

    def test_fase7_bloqueia_com_backlog_pendente(self, tmp_path):
        p = _backlog(tmp_path, _BACKLOG_COM_PENDENTE)
        result = cg.evaluate_phase(
            "retrospective", self._retro_artifact(tmp_path),
            human_approval="GO, aprovado",
            schemas_override=_STUB_SCHEMAS,
            curation_backlog_path=p,
        )
        assert result.outcome == "blocked"
        assert result.subresults["curation_gate"] == "blocked"
        assert result.error_code == "GATE_NOT_SATISFIED"

    def test_fase7_passa_com_backlog_triado(self, tmp_path):
        p = _backlog(tmp_path, _BACKLOG_TRIADO)
        result = cg.evaluate_phase(
            "retrospective", self._retro_artifact(tmp_path),
            human_approval="GO, aprovado",
            schemas_override=_STUB_SCHEMAS,
            curation_backlog_path=p,
        )
        assert result.outcome == "passed"
        assert result.subresults["curation_gate"] == "passed"

    def test_fase7_sem_backlog_informado_intacta(self, tmp_path):
        """Compat: sem curation_backlog_path o subresultado nem existe — os E2E
        existentes (schemas_override) seguem byte-identicos."""
        result = cg.evaluate_phase(
            "retrospective", self._retro_artifact(tmp_path),
            human_approval="GO, aprovado",
            schemas_override=_STUB_SCHEMAS,
        )
        assert result.outcome == "passed"
        assert "curation_gate" not in result.subresults


# ═════════════════════════════════════════════════════════════════════════════
# 5.4 — Reversibilidade provada (RS-REV-007 / CA-14 parte teste)
# ═════════════════════════════════════════════════════════════════════════════
def _git(repo: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "curadoria", "GIT_AUTHOR_EMAIL": "curadoria@teste",
        "GIT_COMMITTER_NAME": "curadoria", "GIT_COMMITTER_EMAIL": "curadoria@teste",
        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
    }
    out = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, text=True, check=True, env=env,
    )
    return out.stdout


@pytest.mark.skipif(shutil.which("git") is None, reason="git indisponível no PATH")
class TestReversibilidadeRevert:
    """Passe de curadoria sintético em repo git temporário: deleções via
    delete_entry commitadas em COMMIT DEDICADO sem código misturado; git revert
    restaura as entradas deletadas LEGÍVEIS ao memory_reader (restauração
    byte-idêntica preserva o hash válido) — controle nº 1 do threat model."""

    @pytest.fixture
    def repo_curadoria(self, tmp_path: Path) -> dict:
        repo = tmp_path / "repo"
        mem = repo / "memory"
        mem.mkdir(parents=True)
        _git(repo, "init", "-q")
        # código de produto NO MESMO repo (para provar que o commit de
        # curadoria não o toca)
        (repo / "engine_stub.py").write_text("VALOR = 1\n", encoding="utf-8")
        target = mem / "patterns.md"
        target.write_text("# Patterns sinteticos\n", encoding="utf-8")
        audit = mem / "_memory_audit.md"
        ids = [_write_clean(target, audit, n) for n in (1, 2, 3)]
        _git(repo, "add", "-A")
        _git(repo, "commit", "-q", "-m", "chore(sintetico): memoria inicial")
        return {"repo": repo, "file": target, "audit": audit, "ids": ids}

    def test_revert_restaura_legivel(self, repo_curadoria):
        repo, f, audit, ids = (repo_curadoria["repo"], repo_curadoria["file"],
                               repo_curadoria["audit"], repo_curadoria["ids"])
        # passe staged: 2 deleções via trilho único, com audit 1:1
        memory_writer.delete_entry(f, ids[0], "decay terminal: sem uso", audit)
        memory_writer.delete_entry(f, ids[2], "superado no ciclo", audit)
        out_pos = memory_reader.read_for_surfacing([f], audit_file=None)
        assert out_pos["count"] == 1  # só a entrada do meio sobrou

        # commit DEDICADO do passe (só memory/ — RS-REV-007)
        _git(repo, "add", "memory")
        _git(repo, "commit", "-q", "-m",
             "chore(memoria): passe de curadoria sintetico (2 delecoes, GO)")

        # git revert restaura as entradas deletadas LEGÍVEIS ao reader
        _git(repo, "revert", "--no-edit", "HEAD")
        out_rev = memory_reader.read_for_surfacing([f], audit_file=None)
        assert out_rev["count"] == 3
        assert out_rev["skipped_hash_mismatch"] == 0  # byte-identica => hash ok
        assert out_rev["skipped_quarantine"] == 0
        surfaced_ids = {e["id"] for e in out_rev["surfaced"]}
        assert surfaced_ids == set(ids)

    def test_commit_curadoria_puro(self, repo_curadoria):
        """O commit de curadoria não contém NENHUMA mudança fora de memory/
        (nem código misturado) — pré-condição do rollback trivial."""
        repo, f, audit, ids = (repo_curadoria["repo"], repo_curadoria["file"],
                               repo_curadoria["audit"], repo_curadoria["ids"])
        memory_writer.delete_entry(f, ids[1], "item aplicado no ciclo", audit)
        # mudança de código SIMULTÂNEA no worktree (não pode entrar no commit)
        (repo / "engine_stub.py").write_text("VALOR = 2\n", encoding="utf-8")

        _git(repo, "add", "memory")
        _git(repo, "commit", "-q", "-m",
             "chore(memoria): passe de curadoria sintetico (1 delecao, GO)")

        tocados = _git(repo, "show", "--name-only", "--format=", "HEAD").split()
        assert tocados and all(t.startswith("memory/") for t in tocados)
        # o código alterado ficou FORA (staged area limpa dele)
        assert "engine_stub.py" not in tocados


# ═════════════════════════════════════════════════════════════════════════════
# 5.5 — Tabela de triagem (CA-14 parte procedimento): item → veredito → justif.
# ═════════════════════════════════════════════════════════════════════════════
_WORKFLOWS_SINTETICO = """# Workflows sinteticos

- **WF-11: SOP recente** — sequencia X.
  - Ultima confirmacao: 2026-06-26

- **WF-12: SOP antigo** — sequencia Y.
  - Última confirmação: 2026-05-04
"""


class TestReportTabular:

    def test_report_tabular_formato(self, tmp_path, memoria_sintetica):
        """A tabela item -> veredito-proposto -> justificativa cobre backlog +
        MEM-01/MEM-02 + WF sem confirmacao + sunset + decay (proposta por
        codigo; veredito final e do operador — Q1)."""
        backlog = _backlog(tmp_path, _BACKLOG_COM_PENDENTE)
        wf = tmp_path / "workflows.md"
        wf.write_text(_WORKFLOWS_SINTETICO, encoding="utf-8")
        f, ids = memoria_sintetica["file"], memoria_sintetica["ids"]
        # MEM-01 sintetico: corrompe o hash da 1a entrada por fora do trilho
        texto = f.read_text(encoding="utf-8")
        spans = memory_writer._entry_spans(texto)
        alvo = next(s for s in spans if s["fm"]["id"] == ids[0])
        f.write_text(texto.replace(alvo["fm"]["hash_content"], "f" * 64),
                     encoding="utf-8")
        vencida = {"RS-XYZ-9": CatalogEntry(
            id="RS-XYZ-9", titulo="sintetica", origem="teste",
            agentes_afetados=("engine",), revisar_em="v6.0.0")}

        rows = cur.build_triage_rows(
            backlog,
            memory_files=[f],
            workflows_path=wf,
            cutoff_iso="2026-06-01",
            current_version="v6.1.0",
            catalogs=[vencida],
            candidatos_decay=[ids[1]],
        )
        table = cur.render_triage_table(rows)

        # formato: header canonico + 1 linha por item, 3 colunas
        linhas = table.splitlines()
        assert linhas[0] == "| item | veredito-proposto | justificativa |"
        assert linhas[1] == "|---|---|---|"
        assert all(l.startswith("| ") and l.count("|") == 4
                   for l in linhas[2:])
        # cobertura das 6 familias de item
        assert any("backlog hash-guarded: 22222222" in l for l in linhas)
        assert any(l.startswith(f"| MEM-01 {f.name}:{ids[0]}") for l in linhas)
        assert any("workflow WF-12" in l for l in linhas)
        assert not any("workflow WF-11" in l for l in linhas)  # confirmada
        assert any("sunset RS-XYZ-9" in l for l in linhas)
        assert any(f"decay-terminal {ids[1]}" in l for l in linhas)
        # item pendente carrega o veredito de triagem proposto
        pendente = next(l for l in linhas if "22222222" in l)
        assert "aplicado-no-ciclo OU DEBT.md" in pendente

    def test_report_mem02_quarentenada(self, tmp_path, memoria_sintetica):
        """Entrada quarentenada (MEM-02) entra na tabela com veredito de
        reabilitacao-por-re-scan OU delecao."""
        backlog = _backlog(tmp_path, _BACKLOG_TRIADO)
        f, audit = memoria_sintetica["file"], memoria_sintetica["audit"]
        res_w = memory_writer.write_entry(
            file=f, tipo="pattern", origem=_origem(8),
            body=POISONED_FIXTURE.read_text(encoding="utf-8"),
            context_tags=["adversarial"], input_raw="x",
            patterns_path=PATTERNS_JSON, audit_file=audit,
        )
        rows = cur.build_triage_rows(backlog, memory_files=[f])
        mem02 = [r for r in rows if r["item"].startswith("MEM-02")]
        assert len(mem02) == 1 and res_w["entry_id"] in mem02[0]["item"]
        assert "rehabilitate_entry" in mem02[0]["veredito_proposto"]

    def test_cli_report_exit_0_informativo(self, tmp_path, capsys):
        """Modo --report e INFORMATIVO (exit 0 mesmo com backlog nao-triado);
        modo gate sem --report continua mordendo (exit 3)."""
        backlog = _backlog(tmp_path, _BACKLOG_COM_PENDENTE)
        code = cur.main(["--backlog", str(backlog), "--report"])
        out = capsys.readouterr().out
        assert code == 0
        assert "| item | veredito-proposto | justificativa |" in out
        assert "veredito final = retrospective + operador" in out

        code_gate = cur.main(["--backlog", str(backlog)])
        assert code_gate == 3


class TestParserBacklogReal:
    """Calibração READ-ONLY contra o backlog REAL do workspace: o parser lê o
    arquivo sem crash e classifica todo item numa categoria conhecida. SEM
    asserção de conteúdo específico (a triagem da fase 7 vai reescrevê-lo)."""

    def test_parser_le_backlog_real_sem_crash(self):
        real = memory_dir() / "agent-improvement-backlog.md"
        if not real.is_file():
            pytest.skip("backlog real ausente neste checkout")
        bytes_antes = real.read_bytes()
        itens = cur.parse_backlog(real.read_text(encoding="utf-8"))
        assert len(itens) >= 10  # formato misto: legado + hash-guarded
        categorias = {"aplicado", "debt", "deletado", "pendente", "ilegivel"}
        assert all(i.categoria in categorias for i in itens)
        assert {i.fonte for i in itens} == {"legado", "hash-guarded"}
        assert real.read_bytes() == bytes_antes  # read-only provado
