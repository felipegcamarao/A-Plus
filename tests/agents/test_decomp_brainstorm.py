"""Testes de regressão da PROFUNDIDADE/DIVERGÊNCIA do #01-Brainstorm (ADR-046 + ADR-047).

GARANTIA estrutural (o "que não volte a acontecer" do <operador>, 2026-06-02): travam
o andaime que a decomposição ADR-009 + caps ADR-027 haviam apagado e que ESTE delta
restaurou. Se um ciclo futuro voltar a esvaziar o 01b, desligar a divergência, re-enquadrar
a pesquisa como custo, ou esconder o prompt copilável só no %TEMP%, estes testes MORDEM.

Determinísticos sobre arquivos (sem invocar o harness). Espelham o padrão de
`test_decomp_threat.py`.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from _paths import helpers_dir, pipeline_dir  # noqa: E402 — engine em sys.path via conftest

_BRAIN = pipeline_dir() / "01-brainstorm"

_ORQ = _BRAIN / "01-Brainstorm-Agent.md"
_01A = _BRAIN / "01a-captura.md"
_01B = _BRAIN / "01b-deep-dive.md"
_01C = _BRAIN / "01c-pesquisa.md"
_01D = _BRAIN / "01d-refinamento.md"
_01E = _BRAIN / "01e-entregavel.md"
_BANCO = _BRAIN / "_banco-perguntas.md"

# As 6 lentes criativas canônicas (devem casar com LenteCriativa no schema).
_LENTES = (
    "inversao", "analogia_setor", "versao_10x",
    "restricao_radical", "combinacao", "premissa_a_derrubar",
)
# Valores de DeepDiveQA.dimensao cobertos pelo banco.
_DIMENSOES = ("produto", "publico", "tecnico", "ux", "negocio", "risco", "outro")


def _read(p: Path) -> str:
    assert p.exists(), f"{p} não existe"
    return p.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Banco de perguntas externo (ADR-046) — restaura o piso mínimo perdido
# ---------------------------------------------------------------------------


def test_banco_perguntas_existe():
    assert _BANCO.exists(), "_banco-perguntas.md ausente (andaime de profundidade perdido)"


def test_banco_cobre_7_dimensoes_com_valores_de_schema():
    txt = _read(_BANCO)
    for dim in _DIMENSOES:
        assert f'dimensao="{dim}"' in txt, f"banco não cobre a dimensão '{dim}'"
    for n in ("2.1", "2.2", "2.3", "2.4", "2.5", "2.6", "2.7"):
        assert n in txt, f"banco não tem a dimensão {n}"


def test_banco_tem_piso_minimo_substancial():
    """Piso mínimo de perguntas COM recomendação — combate causa (a)/(b).

    v5.6.0 (REL-03.2/ADR-067): parsing ESTRUTURAL do banco — recomendações são
    blockquotes com o marcador de formato `(A)`/`(B)` (`> *<rótulo> (A|B):*`).
    Renomear o rótulo cosmético ("Sugestão"→"Dica") NÃO quebra o gate; remover
    recomendações (esvaziar o banco) quebra. Floor=18 (o banco restaurado tem ~24).
    """
    txt = _read(_BANCO)
    reco_re = re.compile(r"^\s*>\s*\*[^*()]+\((?:A|B)\):\*", re.MULTILINE)
    n_reco = len(reco_re.findall(txt))
    assert n_reco >= 18, (
        f"banco com só {n_reco} recomendações estruturais (piso 18) — esvaziado?"
    )


def test_banco_tem_motor_de_divergencia_e_6_lentes():
    txt = _read(_BANCO)
    assert "MOTOR DE DIVERGÊNCIA" in txt
    for lente in _LENTES:
        assert lente in txt, f"banco não define a lente criativa '{lente}'"


def test_banco_tem_criterio_exaustao_e_feature_creep():
    txt = _read(_BANCO)
    assert "exaustão por dimensão" in txt
    assert "Feature-creep" in txt or "feature-creep" in txt.lower()


# ---------------------------------------------------------------------------
# 01b — referencia o banco + roda a divergência + gate de profundidade (ADR-046)
# ---------------------------------------------------------------------------


def test_01b_referencia_banco_externo():
    txt = _read(_01B)
    assert "_banco-perguntas.md" in txt, "01b não referencia o banco externo (ADR-046)"


def test_01b_tem_motor_divergencia_e_secao_obrigatoria():
    txt = _read(_01B)
    assert "MOTOR DE DIVERGÊNCIA" in txt
    assert "## DIVERGÊNCIA & ALTERNATIVAS" in txt, (
        "01b sem a seção obrigatória de saída '## DIVERGÊNCIA & ALTERNATIVAS'"
    )
    assert "alternativas_geradas" in txt


def test_01b_tem_gate_de_profundidade_machine_checkable():
    txt = _read(_01B)
    # piso de ≥3 alternativas expresso de forma verificável
    assert "alternativas_geradas) >= 3" in txt or "alternativas_geradas) < 3" in txt, (
        "01b sem o gate de profundidade ≥3 alternativas (ADR-046)"
    )


# ---------------------------------------------------------------------------
# 01c — pesquisa como ENRIQUECIMENTO (não custo) + Tavily wiring (ADR-046)
# ---------------------------------------------------------------------------


def test_01c_pesquisa_e_enriquecimento_nao_custo():
    txt = _read(_01C)
    assert "ENRIQUECIMENTO" in txt, "01c não reposiciona a pesquisa como enriquecimento"
    # CONTROLE NEGATIVO: o enquadramento antigo (causa (c)) NÃO pode voltar.
    assert "Pular para Fase 4 sem busca web" not in txt, (
        "01c voltou a enquadrar a busca como custo a pular (regressão causa (c))"
    )


def test_01c_wire_web_search_tavily():
    txt = _read(_01C)
    assert "web_search.py" in txt, "01c não cita o helper de busca"
    assert "Tavily" in txt, "01c não menciona o motor Tavily"
    # piso de enriquecimento explícito
    assert "Piso de enriquecimento" in txt or "≥ 1" in txt or ">= 1" in txt


def test_web_search_helper_existe_e_suporta_tavily():
    """A infraestrutura de busca Tavily REALMENTE existe (não é só prosa)."""
    ws = helpers_dir() / "web_search.py"
    assert ws.exists(), "helpers/web_search.py ausente"
    src = ws.read_text(encoding="utf-8")
    assert "TAVILY_API_KEY" in src and "_tavily_search" in src


# ---------------------------------------------------------------------------
# Orquestrador — gate de profundidade no roteamento + Delta não pula (ADR-046)
# ---------------------------------------------------------------------------


def test_orquestrador_tem_gate_de_profundidade():
    txt = _read(_ORQ)
    assert "alternativas_geradas) < 3" in txt, (
        "orquestrador sem o gate de profundidade machine-checkable (ADR-046)"
    )
    assert "ADR-046" in txt


def test_orquestrador_delta_nao_pula_divergencia():
    txt = _read(_ORQ)
    assert "NÃO É PULADO EM MODO DELTA" in txt, (
        "orquestrador não blinda o gate de profundidade no Modo Delta (causa (e))"
    )


# ---------------------------------------------------------------------------
# 01e — prompt copilável SEMPRE no chat (ADR-047)
# ---------------------------------------------------------------------------


def test_01e_regra_inviolavel_4_entrega_no_chat():
    txt = _read(_01E)
    assert "REGRA INVIOLÁVEL #4" in txt, "01e sem a Regra Inviolável #4 (ADR-047)"
    assert "verbatim" in txt
    assert "## PROMPT COPILÁVEL PARA #02" in txt, (
        "01e sem a seção obrigatória de handoff no chat (gate ADR-018/ADR-047)"
    )


def test_01e_exemplo_canonico_passa_deliver_true():
    txt = _read(_01E)
    assert "deliver=True" in txt, "01e não passa deliver=True no exemplo canônico (ADR-047)"


# ---------------------------------------------------------------------------
# Engine — acoplamento entrega↔gate humano presente no fonte (ADR-047)
# ---------------------------------------------------------------------------


def test_auto_handoff_acopla_deliver_ao_gate_humano():
    auto = helpers_dir() / "auto_handoff.py"
    txt = auto.read_text(encoding="utf-8")
    assert "ADR-047" in txt, "auto_handoff.py sem a marca do acoplamento ADR-047"
    # o acoplamento vive dentro do bloco require_user_confirmation
    idx = txt.find("if require_user_confirmation:")
    assert idx != -1
    bloco = txt[idx: idx + 1600]
    assert "deliver = True" in bloco, (
        "acoplamento ausente: require_user_confirmation deve forçar deliver=True (ADR-047)"
    )
