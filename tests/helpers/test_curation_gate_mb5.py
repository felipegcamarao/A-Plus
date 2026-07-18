"""test_curation_gate_mb5.py — carry-overs OBS-REV-02/03 (MB-5, ciclo engine-v620).

Cobre (v6.2.0 / REL-06):
  * 5.1 OBS-REV-02 (CA-10): semântica da ÚLTIMA linha `Status:` do parser do
    `_curation_gate` — decisão DOCUMENTADA (última linha vence; itens reais
    acumulam Status por append, ex. gap 5d79f0de da curadoria v6.1.0). Testes
    com item multi-Status nos DOIS sentidos e nos DOIS formatos (legado ###
    e hash-guarded), incluindo o guard de não-vazamento entre vizinhos.
  * 5.2 OBS-REV-03 (CA-11): `_semver_key` fail-closed — versão malformada
    produz VALIDATION_FAIL canônico com mensagem acionável (nunca ValueError
    cru), tanto no uso direto quanto atravessando o gate da fase 7.

Fixtures 100% sintéticas em tmp_path (RS-TE-007); comportamento do gate de
curadoria REL-05 preservado (RS-CUR herdado — nenhum teste existente editado).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from helpers import _curation_gate as cur
from helpers._error_codes import ErrorCode


def _backlog(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "agent-improvement-backlog.md"
    p.write_text(text, encoding="utf-8")
    return p


_FM = """---
id: {eid}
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
"""


# ═════════════════════════════════════════════════════════════════════════════
# 5.1 — OBS-REV-02 (CA-10): última linha Status vence (semântica documentada)
# ═════════════════════════════════════════════════════════════════════════════
class TestUltimaLinhaStatusVence:

    def test_hash_guarded_pendente_depois_aplicado_e_terminal(self, tmp_path):
        """O caso REAL da curadoria v6.1.0 (idioma do gap 5d79f0de): o item
        carrega `Status: Pendente` histórico + `Status: Aplicado ...` apendado
        — a ÚLTIMA linha classifica; o item é terminal e o gate passa."""
        texto = (
            _FM.format(eid="aaaaaaaa-0000-0000-0000-000000000001")
            + "\n- [engine] Item com historico de Status -- Prioridade: Media\n"
              "  - Problema observado: X.\n"
              "  - Status: Pendente\n"
              "  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): fechado\n"
        )
        res = cur.evaluate_curation(_backlog(tmp_path, texto))
        assert len(res.itens) == 1
        assert res.itens[0].categoria == "aplicado"
        assert "Aplicado em 2026-07-03" in res.itens[0].status_bruto
        assert res.ok

    def test_hash_guarded_regressao_para_pendente_bloqueia(self, tmp_path):
        """Sentido inverso: o estado mais recente manda TAMBÉM quando regride —
        `Aplicado` seguido de `Pendente` é não-terminal (fail-closed)."""
        texto = (
            _FM.format(eid="aaaaaaaa-0000-0000-0000-000000000002")
            + "\n- [engine] Item reaberto -- Prioridade: Media\n"
              "  - Status: Aplicado em 2026-07-01 (v6.1.0)\n"
              "  - Status: Pendente\n"
        )
        res = cur.evaluate_curation(_backlog(tmp_path, texto))
        assert res.itens[0].categoria == "pendente"
        assert not res.ok

    def test_legado_multi_status_ultima_linha_classifica(self, tmp_path):
        """Formato legado (### heading): 2 linhas de Status no mesmo item →
        última vence; a linha antiga não reclassifica o item."""
        texto = (
            "# Backlog sintetico\n\n## 04-Executor-Agent\n\n"
            "### Item legado com historico — Prioridade: Alta\n"
            "- **Problema observado**: Y.\n"
            "- **Status**: Pendente\n"
            "- **Status**: Roteado em 2026-07-03 -> REL-06 (matriz 99)\n"
        )
        res = cur.evaluate_curation(_backlog(tmp_path, texto))
        assert [i.categoria for i in res.itens] == ["debt"]
        assert res.ok

    def test_status_nao_vaza_entre_itens_vizinhos(self, tmp_path):
        """Guard da decisão: o match é confinado ao bloco do item (delimitado
        ANTES do regex) — o Status terminal do item 1 não tria o item 2."""
        texto = (
            "# Backlog sintetico\n\n## Agente\n\n"
            "### Item um triado — Prioridade: Alta\n"
            "- **Status**: Aplicado em 2026-07-01 (v6.1.0)\n\n"
            "### Item dois sem status — Prioridade: Media\n"
            "- **Problema observado**: sem disposicao.\n"
        )
        res = cur.evaluate_curation(_backlog(tmp_path, texto))
        assert [i.categoria for i in res.itens] == ["aplicado", "ilegivel"]
        assert not res.ok  # o vizinho continua fail-closed


# ═════════════════════════════════════════════════════════════════════════════
# 5.2 — OBS-REV-03 (CA-11): _semver_key fail-closed (VALIDATION_FAIL canônico)
# ═════════════════════════════════════════════════════════════════════════════
_TRIADO_MIN = (
    "# Backlog sintetico\n\n## Agente\n\n"
    "### Item triado — Prioridade: Alta\n"
    "- **Status**: Aplicado em 2026-07-01 (v6.1.0)\n"
)


class TestSemverKeyFailClosed:

    @pytest.mark.parametrize("ruim", ["banana", "v6..1", "v6.x.0", "", "6.1.0-rc1"])
    def test_malformada_levanta_erro_canonico_acionavel(self, ruim):
        """Versão malformada NUNCA estoura ValueError cru: levanta
        CurationVersionError com error_code=VALIDATION_FAIL e mensagem
        acionável (cita o valor e o formato esperado)."""
        with pytest.raises(cur.CurationVersionError) as exc:
            cur._semver_key(ruim)
        assert exc.value.error_code == ErrorCode.VALIDATION_FAIL.value
        assert "vMAJOR.MINOR.PATCH" in str(exc.value)
        assert repr(ruim) in str(exc.value)

    @pytest.mark.parametrize("ok, esperado", [
        ("v6.1.0", (6, 1, 0)), ("6.2.0", (6, 2, 0)), ("v10.0", (10, 0)),
    ])
    def test_bem_formada_inalterada(self, ok, esperado):
        assert cur._semver_key(ok) == esperado

    def test_gate_fase7_falha_fechado_com_versao_malformada(self, tmp_path):
        """Atravessando o adaptador do trilho: `current_version` malformada →
        gate BLOQUEIA com VALIDATION_FAIL (fail-closed), nunca exceção crua."""
        p = _backlog(tmp_path, _TRIADO_MIN)
        ran, code, detail = cur.evaluate_curation_gate(
            p, current_version="not-a-version")
        assert ran is True
        assert code == ErrorCode.VALIDATION_FAIL.value
        assert "not-a-version" in detail and "vMAJOR.MINOR.PATCH" in detail

    def test_catalogo_com_revisar_em_malformado_falha_fechado(self, tmp_path):
        """Entrada de catálogo com `revisar_em` ilegível também cai no
        fail-closed canônico (a comparação de sunset nunca é silenciosa)."""
        class _EntradaRuim:
            id = "RS-RUIM-1"
            status = "ativo"
            revisar_em = "quando-der"

        p = _backlog(tmp_path, _TRIADO_MIN)
        ran, code, detail = cur.evaluate_curation_gate(
            p, current_version="v6.2.0",
            catalogs=[{"RS-RUIM-1": _EntradaRuim()}])
        assert ran is True and code == ErrorCode.VALIDATION_FAIL.value
        assert "quando-der" in detail
