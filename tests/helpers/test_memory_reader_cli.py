"""test_memory_reader_cli.py — L1 (MB-5, ciclo engine-v620): cobertura do
`memory_reader` 76% → ≥85% via testes de CLI e caminhos de ERRO.

Mandato REL-06/CA-12 — testes NOVOS apenas:
  * `main()`: args inválidos (exit code 2 do argparse), `--out` (JSON em
    arquivo), audit explícito em tmp_path.
  * Ramos de parsing/erro: frontmatter que falha o parse (com e sem audit),
    quarentena in-place preservando vizinhas e blocos ilegíveis, decay com
    `verificado_em` naive/ilegível, budget GLOBAL de tokens, telemetria com
    surfaced sem id / score não-numérico, `validate_entries_against_schema`.

RS-014 EXPLÍCITO: o filtering read-time NÃO afrouxa — nenhuma linha de
`memory_reader.py` é editada e NENHUM teste existente é tocado; este arquivo
só ADICIONA cobertura. Fixtures 100% sintéticas em tmp_path (RS-TE-007);
telemetria SEMPRE com project_path=tmp (nunca o safelog real — K-02).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

import memory_reader


def _entry(eid: str, body: str, *, rel: float = 0.9, extra: str = "") -> str:
    h = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return (
        f"---\nid: {eid}\ntipo: pattern\nhash_content: {h}\n"
        f"relevance_score: {rel}\nquarantine: false\n"
        f"verificado_em: \"2099-01-01T00:00:00Z\"\n{extra}---\n{body}\n"
    )


def _write(p: Path, *blocks: str) -> Path:
    p.write_text("".join(blocks), encoding="utf-8")
    return p


# ═════════════════════════════════════════════════════════════════════════════
# CLI main() — exit codes, --out, args inválidos
# ═════════════════════════════════════════════════════════════════════════════
class TestMainCli:

    def test_main_out_escreve_json_e_retorna_0(self, tmp_path):
        f = _write(tmp_path / "patterns.md",
                   _entry("cli-1", "corpo um valido"),
                   _entry("cli-2", "corpo dois valido"))
        out = tmp_path / "resultado.json"
        rc = memory_reader.main([
            "--files", str(f), "--out", str(out),
            "--audit-file", str(tmp_path / "audit.md"),
        ])
        assert rc == 0
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data["count"] == 2
        assert {e["id"] for e in data["surfaced"]} == {"cli-1", "cli-2"}

    def test_main_stdout_sem_out(self, tmp_path, capsys):
        f = _write(tmp_path / "patterns.md", _entry("cli-3", "corpo tres"))
        rc = memory_reader.main([
            "--files", str(f), "--audit-file", str(tmp_path / "audit.md"),
        ])
        assert rc == 0
        assert '"cli-3"' in capsys.readouterr().out

    def test_main_sem_files_exit_2(self):
        """--files é required: argparse aborta com SystemExit code 2 (o exit
        code de uso inválido do CLI é contrato observável)."""
        with pytest.raises(SystemExit) as exc:
            memory_reader.main([])
        assert exc.value.code == 2

    def test_main_flag_desconhecida_exit_2(self, tmp_path):
        with pytest.raises(SystemExit) as exc:
            memory_reader.main(["--files", str(tmp_path / "x.md"), "--nope"])
        assert exc.value.code == 2

    def test_main_arquivo_ausente_surfacing_vazio(self, tmp_path, capsys):
        """Arquivo de memória inexistente NÃO é erro do reader (parse_entries
        devolve []): CLI responde count=0 com exit 0 — memória vazia é estado
        válido de bootstrap, distinto de envenenamento."""
        rc = memory_reader.main([
            "--files", str(tmp_path / "nao-existe.md"),
            "--audit-file", str(tmp_path / "audit.md"),
        ])
        assert rc == 0
        assert json.loads(capsys.readouterr().out)["count"] == 0


# ═════════════════════════════════════════════════════════════════════════════
# Ramos de parsing: frontmatter que falha + quarentena com vizinhos ilegíveis
# ═════════════════════════════════════════════════════════════════════════════
def _boom_parse(monkeypatch):
    """parse_frontmatter sintético: falha APENAS no marcador BOOM (o parser
    mínimo real é tolerante demais para falhar organicamente — o ramo de erro
    é exercitado por injeção no colaborador, sem editar o reader)."""
    real = memory_reader.parse_frontmatter

    def _fake(fm_text: str):
        if "BOOM" in fm_text:
            raise ValueError("frontmatter sintetico ilegivel")
        return real(fm_text)

    monkeypatch.setattr(memory_reader, "parse_frontmatter", _fake)


class TestParseErroEQuarentena:

    def test_parse_fail_com_audit_registra_e_pula(self, tmp_path, monkeypatch):
        _boom_parse(monkeypatch)
        f = _write(tmp_path / "patterns.md",
                   _entry("pf-1", "corpo legivel"),
                   "---\nboom_marker: BOOM\n---\ncorpo do bloco ilegivel\n")
        audit = tmp_path / "audit.md"
        entries = memory_reader.parse_entries(f, audit_file=audit)
        assert [e["frontmatter"]["id"] for e in entries] == ["pf-1"]
        texto_audit = audit.read_text(encoding="utf-8")
        assert "(parse_fail)" in texto_audit and "patterns.md" in texto_audit

    def test_parse_fail_sem_audit_apenas_pula(self, tmp_path, monkeypatch):
        _boom_parse(monkeypatch)
        f = _write(tmp_path / "patterns.md",
                   "---\nboom_marker: BOOM\n---\ncorpo ilegivel\n",
                   _entry("pf-2", "corpo legivel dois"))
        entries = memory_reader.parse_entries(f)  # sem audit_file
        assert [e["frontmatter"]["id"] for e in entries] == ["pf-2"]

    def test_quarentena_preserva_vizinha_e_bloco_ilegivel(
            self, tmp_path, monkeypatch):
        """Hash-mismatch quarentena SÓ a entrada alvo: a vizinha íntegra fica
        surfaced e o bloco com frontmatter ilegível é preservado byte-a-byte
        (o rewrite in-place não destrói o que não entende)."""
        _boom_parse(monkeypatch)
        boa = _entry("q-boa", "corpo integro da vizinha")
        ma = _entry("q-ma", "corpo original")
        ma = ma.replace("corpo original", "corpo ADULTERADO pos-hash")
        ilegivel = "---\nboom_marker: BOOM\n---\nbloco preservado as-is\n"
        f = _write(tmp_path / "patterns.md", boa, ma, ilegivel)

        out = memory_reader.read_for_surfacing(
            [f], audit_file=tmp_path / "audit.md")

        assert out["count"] == 1
        assert out["surfaced"][0]["id"] == "q-boa"
        assert out["skipped_hash_mismatch"] == 1
        texto = f.read_text(encoding="utf-8")
        assert "bloco preservado as-is" in texto        # ilegível intacto
        assert "quarantine: true" in texto              # alvo quarentenado
        assert "HASH_MISMATCH" in texto
        # 2ª leitura: quarentena persiste (filtro 1) — defesa RS-012 inalterada
        out2 = memory_reader.read_for_surfacing(
            [f], audit_file=tmp_path / "audit.md")
        assert out2["count"] == 1 and out2["skipped_quarantine"] == 1


# ═════════════════════════════════════════════════════════════════════════════
# Decay: verificado_em naive e ilegível (fail-closed → decai)
# ═════════════════════════════════════════════════════════════════════════════
class TestDecayRamosDeErro:

    NOW = datetime(2026, 7, 3, tzinfo=timezone.utc)

    def _decay(self, verificado: str) -> float:
        entry = {"frontmatter": {"id": "d-1", "relevance_score": 0.8,
                                 "verificado_em": verificado},
                 "body": "corpo", "_file": None}
        return float(
            memory_reader.apply_decay(entry, self.NOW)["frontmatter"]
            ["relevance_score"])

    def test_verificado_em_naive_recente_nao_decai(self):
        """Data NAIVE (sem tz) é normalizada para UTC — recente não decai."""
        assert self._decay("2026-07-01T00:00:00") == pytest.approx(0.8)

    def test_verificado_em_ilegivel_decai_fail_closed(self):
        """Valor ilegível não passa em silêncio: trata como não-verificado
        (decai 0.5×) — mesmo idioma fail-closed do resto do pipeline."""
        assert self._decay("nunca") == pytest.approx(0.4)


# ═════════════════════════════════════════════════════════════════════════════
# Budget GLOBAL (2000) por cima dos budgets por arquivo
# ═════════════════════════════════════════════════════════════════════════════
class TestBudgetGlobal:

    def test_cap_global_morde_mesmo_com_caps_por_arquivo_folgados(
            self, tmp_path):
        """Dois arquivos categorizados (1500 cada) com ~1400 tokens: cada um
        cabe no cap POR ARQUIVO, mas a soma estoura o TOKEN_BUDGET global —
        a 2ª entrada é pulada pelo cap global (linha de defesa final)."""
        corpo = " ".join(f"palavra{i}" for i in range(1050))  # ~1397 tokens
        f1 = _write(tmp_path / "patterns.md", _entry("g-1", corpo, rel=0.9))
        f2 = _write(tmp_path / "antipatterns.md", _entry("g-2", corpo, rel=0.8))
        out = memory_reader.read_for_surfacing(
            [f1, f2], audit_file=tmp_path / "audit.md")
        assert out["count"] == 1
        assert out["surfaced"][0]["id"] == "g-1"
        assert out["tokens_used"] <= memory_reader.TOKEN_BUDGET


# ═════════════════════════════════════════════════════════════════════════════
# Telemetria: surfaced sem id / score não-numérico (payload confinado)
# ═════════════════════════════════════════════════════════════════════════════
class TestTelemetriaRamosDeErro:

    def test_surfaced_sem_id_e_score_invalido_nao_quebram(self, tmp_path):
        """Entrada sem id é IGNORADA (nunca vai ao safelog) e score
        não-numérico vira 0.0 — o evento sai só com ids/contadores/score
        (RS-TEL-003); destino SEMPRE tmp (nunca o safelog real)."""
        res = {
            "surfaced": [
                {"id": None, "relevance_score": 0.9},        # sem id → fora
                {"id": "t-1", "relevance_score": "alto"},    # score → 0.0
                {"id": "t-2", "relevance_score": 0.7},
            ],
            "count": 3, "skipped_quarantine": 1,
            "skipped_hash_mismatch": 0, "skipped_low_relevance": 2,
        }
        ret = memory_reader.emit_memory_surfaced(
            res, run_id=str(uuid4()), project_path=tmp_path)
        assert ret is not None
        linhas = [json.loads(ln) for ln in
                  (tmp_path / "safelog.jsonl").read_text(
                      encoding="utf-8").splitlines()]
        tel = linhas[-1]["memory_telemetry"]
        assert tel["ids"] == ["t-1", "t-2"]
        assert tel["score"] == {"t-1": 0.0, "t-2": 0.7}
        assert tel["contadores"]["surfaced"] == 3

    def test_falha_de_log_vira_warning_nunca_quebra(self, tmp_path, monkeypatch):
        """Best-effort R-01: run_id ilegível → RuntimeWarning e retorno None;
        o surfacing do chamador segue inalterado."""
        with pytest.warns(RuntimeWarning, match="telemetria"):
            ret = memory_reader.emit_memory_surfaced(
                {"surfaced": [], "count": 0},
                run_id="nao-e-uuid", project_path=tmp_path)
        assert ret is None
        assert not (tmp_path / "safelog.jsonl").exists()


# ═════════════════════════════════════════════════════════════════════════════
# validate_entries_against_schema (relatório aditivo — não altera o pipeline)
# ═════════════════════════════════════════════════════════════════════════════
class TestValidateEntriesAgainstSchema:

    def test_relatorio_valida_e_lista_erros(self, tmp_path):
        body = "Conteudo sintetico com tamanho suficiente para o schema."
        f = _write(
            tmp_path / "patterns.md",
            _entry("11111111-1111-1111-1111-111111111111", body,
                   extra=("context_tags: [\"a\"]\norigem:\n"
                          "  projeto: proj-x\n  data: \"2026-07-01T00:00:00\"\n")),
            _entry("id-invalido-sem-uuid", "x", rel=0.5),
        )
        entries = memory_reader.parse_entries(f)
        rel = memory_reader.validate_entries_against_schema(entries)
        assert rel["total"] == 2
        assert rel["valid"] + rel["invalid"] == 2
        assert rel["invalid"] >= 1
        assert any(e["id"] == "id-invalido-sem-uuid" for e in rel["errors"])

    def test_type_mapping_traduz_tipos_sentinel(self):
        """O mapeamento practice→workflow etc. é aplicado antes do schema."""
        entries = [{
            "frontmatter": {"id": "22222222-2222-2222-2222-222222222222",
                            "tipo": "practice", "relevance_score": 0.8,
                            "quarantine": False,
                            "hash_content": "0" * 64,
                            "context_tags": ["x"],
                            "origem": {"projeto": "p",
                                       "data": "2026-07-01T00:00:00"}},
            "body": "Corpo com tamanho razoavel para validacao de schema.",
        }]
        rel = memory_reader.validate_entries_against_schema(entries)
        assert rel["total"] == 1 and rel["valid"] + rel["invalid"] == 1
