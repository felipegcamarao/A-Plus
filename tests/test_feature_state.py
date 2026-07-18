"""Testes do estado por projeto (REL-05.1 / MB-1 do ciclo memoria-v610, v6.1.0).

Cobre, na ordem dos passos do sub-plano:
  * 1.1 — `FeatureStateSchema` (caso feliz + rejeições: sem critério, campo
    extra, id fora de CA-NN, backtick na descrição);
  * 1.2 — `helpers.feature_state` (load/save/toggle_passes; guard toggle-only
    RS-FST-001; JSON inválido rejeitado ANTES do write);
  * 1.3 — testes ADVERSARIAIS do guard (4 vetores de mutação ilegítima
    bloqueados por CÓDIGO, não por honra) + atomicidade sob interrupção
    (RS-ATM-004) + detectabilidade de edição direta via structural_diff;
  * 1.6 — dogfooding: o `features-memoria-v610.json` REAL valida sem alteração.

Todos os testes de escrita rodam em `tmp_path` — nenhum toca o arquivo real
do ciclo (zero-poluição).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from helpers import feature_state as fs
from schemas.feature_state_schema import (
    FeatureEntry,
    FeatureStateSchema,
    MUTABLE_FEATURE_FIELDS,
)

# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

def _envelope(**overrides) -> dict:
    """Envelope mínimo válido (2 features) — base dos testes."""
    data = {
        "slug": "memoria-v610",
        "schema_version": "6.1.0",
        "features": [
            {
                "id": "CA-01",
                "descricao": "Schema de estado por projeto com extra=forbid",
                "criterio_verificavel": "pytest do schema verde com as 4 rejeicoes",
                "passes": False,
                "verificado_por": None,
                "commit_ref": None,
            },
            {
                "id": "CA-02",
                "descricao": "Helper de escrita com guard toggle-only",
                "criterio_verificavel": "teste adversarial dos 4 vetores bloqueados",
                "passes": False,
                "verificado_por": None,
                "commit_ref": None,
            },
        ],
    }
    data.update(overrides)
    return data


@pytest.fixture
def features_file(tmp_path: Path) -> Path:
    """features-[slug].json válido gravado em tmp (fora do projeto real)."""
    p = tmp_path / "features-memoria-v610.json"
    p.write_text(
        json.dumps(_envelope(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return p


# ─────────────────────────────────────────────────────────────────────────────
# 1.1 — FeatureStateSchema (CA-01)
# ─────────────────────────────────────────────────────────────────────────────

def test_schema_feliz():
    state = FeatureStateSchema.model_validate(_envelope())
    assert state.slug == "memoria-v610"
    assert state.feature_ids() == ["CA-01", "CA-02"]
    assert state.pending_ids() == ["CA-01", "CA-02"]


def test_sem_criterio_rejeitado():
    """Feature sem criterio_verificavel (ausente OU curto demais) é rejeitada."""
    env = _envelope()
    del env["features"][0]["criterio_verificavel"]
    with pytest.raises(ValidationError, match="criterio_verificavel"):
        FeatureStateSchema.model_validate(env)
    env2 = _envelope()
    env2["features"][0]["criterio_verificavel"] = "curto"  # < 10 chars
    with pytest.raises(ValidationError):
        FeatureStateSchema.model_validate(env2)


def test_extra_forbid():
    env = _envelope()
    env["features"][0]["score"] = 10  # campo desconhecido na feature
    with pytest.raises(ValidationError):
        FeatureStateSchema.model_validate(env)
    env2 = _envelope(observacao="drift")  # campo desconhecido no envelope
    with pytest.raises(ValidationError):
        FeatureStateSchema.model_validate(env2)


def test_id_ca_nn():
    for bad in ("CA-1", "CA-123", "REQ-01", "ca-01", "CA-XX"):
        env = _envelope()
        env["features"][0]["id"] = bad
        with pytest.raises(ValidationError, match="CA"):
            FeatureStateSchema.model_validate(env)


def test_backtick_rejeitado():
    env = _envelope()
    env["features"][0]["descricao"] = "usa `codigo` embutido"
    with pytest.raises(ValidationError, match="backtick"):
        FeatureStateSchema.model_validate(env)


def test_descricao_nao_ascii_rejeitada():
    env = _envelope()
    env["features"][0]["descricao"] = "descrição acentuada"
    with pytest.raises(ValidationError, match="ASCII"):
        FeatureStateSchema.model_validate(env)


def test_passes_true_exige_verificado_por():
    """Anti conclusão-prematura: ninguém marca verde sem assinar a fase."""
    env = _envelope()
    env["features"][0]["passes"] = True  # sem verificado_por
    with pytest.raises(ValidationError, match="verificado_por"):
        FeatureStateSchema.model_validate(env)
    env["features"][0]["verificado_por"] = "execute"
    assert FeatureStateSchema.model_validate(env).features[0].passes is True


def test_verificado_por_restrito_a_fases_v6():
    env = _envelope()
    env["features"][0]["verificado_por"] = "plan"  # fase que NÃO verifica
    with pytest.raises(ValidationError):
        FeatureStateSchema.model_validate(env)


def test_ids_duplicados_rejeitados():
    env = _envelope()
    env["features"][1]["id"] = "CA-01"
    with pytest.raises(ValidationError, match="duplicados"):
        FeatureStateSchema.model_validate(env)


def test_mutable_fields_sao_exatamente_tres():
    """SSOT do guard: o conjunto mutável é {passes, verificado_por, commit_ref}."""
    assert MUTABLE_FEATURE_FIELDS == {"passes", "verificado_por", "commit_ref"}
    assert MUTABLE_FEATURE_FIELDS < set(FeatureEntry.model_fields.keys())


# ─────────────────────────────────────────────────────────────────────────────
# 1.2 — helper feature_state: load/save/toggle_passes (CA-02 parte helper,
#        CA-03 parte features)
# ─────────────────────────────────────────────────────────────────────────────

def test_toggle_passes_feliz(features_file: Path):
    state = fs.toggle_passes(
        features_file, "CA-01", True,
        verificado_por="execute", commit_ref="abc1234",
    )
    ca01 = state.features[0]
    assert ca01.passes is True
    assert ca01.verificado_por == "execute"
    assert ca01.commit_ref == "abc1234"
    # persistiu de verdade e SÓ os 3 campos permitidos mudaram
    reloaded = fs.load(features_file)
    assert reloaded.features[0].passes is True
    assert reloaded.features[0].descricao == state.features[0].descricao
    assert reloaded.features[1].passes is False  # vizinha intacta
    # reversão também é toggle legítimo (verify pode reverter)
    reverted = fs.toggle_passes(
        features_file, "CA-01", False, verificado_por=None, commit_ref=None,
    )
    assert reverted.features[0].passes is False


def test_toggle_id_inexistente(features_file: Path):
    with pytest.raises(fs.FeatureNotFoundError, match="CA-99"):
        fs.toggle_passes(features_file, "CA-99", True, verificado_por="execute")
    # nenhum write aconteceu
    assert fs.load(features_file).pending_ids() == ["CA-01", "CA-02"]


def test_json_invalido_sem_write(tmp_path: Path):
    p = tmp_path / "features-quebrado.json"
    p.write_text('{"slug": "memoria-v610", "features": [TRUNCADO', encoding="utf-8")
    before = p.read_text(encoding="utf-8")
    with pytest.raises(fs.FeatureStateInvalidError):
        fs.toggle_passes(p, "CA-01", True, verificado_por="execute")
    assert p.read_text(encoding="utf-8") == before  # bytes intocados


def test_load_valida_contra_schema(tmp_path: Path):
    p = tmp_path / "features-drift.json"
    env = _envelope()
    env["features"][0]["campo_novo"] = "drift"
    p.write_text(json.dumps(env), encoding="utf-8")
    with pytest.raises(fs.FeatureStateInvalidError):
        fs.load(p)


def test_save_exige_arquivo_existente(tmp_path: Path):
    """save() é API de MUTAÇÃO: criar arquivo novo exige allow_create explícito
    (criação é ato da fase Plan, não do executor)."""
    state = FeatureStateSchema.model_validate(_envelope())
    alvo = tmp_path / "features-novo.json"
    with pytest.raises(fs.FeatureStateError, match="allow_create"):
        fs.save(alvo, state)
    fs.save(alvo, state, allow_create=True)
    assert fs.load(alvo).slug == "memoria-v610"


def test_toggle_passes_true_sem_verificador_rejeitado(features_file: Path):
    """passes=true sem verificado_por morre na validação do schema (pre-write)."""
    with pytest.raises(fs.FeatureStateInvalidError, match="verificado_por"):
        fs.toggle_passes(features_file, "CA-01", True, verificado_por=None)
    assert fs.load(features_file).features[0].passes is False


def test_cli_validate_e_toggle(features_file: Path, capsys):
    """CLI wrapper fino: validate exit 0; toggle exit 0; erro claro exit 3."""
    assert fs.main(["validate", "--file", str(features_file)]) == 0
    assert fs.main([
        "toggle", "--file", str(features_file), "--id", "CA-01",
        "--passes", "true", "--verificado-por", "execute",
    ]) == 0
    assert fs.load(features_file).features[0].passes is True
    assert fs.main([
        "toggle", "--file", str(features_file), "--id", "CA-99", "--passes", "true",
    ]) == 3


# ─────────────────────────────────────────────────────────────────────────────
# 1.3 — ADVERSARIAL: o guard bloqueia por CÓDIGO, não por honra (RS-FST-001)
# ─────────────────────────────────────────────────────────────────────────────

def test_adversarial_editar_descricao(features_file: Path):
    """Vetor (i): agente edita a descrição para caber no que implementou."""
    state = fs.load(features_file)
    state.features[0].descricao = "Descricao reescrita para fechar o ciclo"
    with pytest.raises(fs.FeatureStateGuardError, match="descricao"):
        fs.save(features_file, state)
    assert fs.load(features_file).features[0].descricao.startswith("Schema de estado")


def test_adversarial_reescrever_criterio(features_file: Path):
    """Vetor (iv): agente afrouxa o criterio_verificavel."""
    state = fs.load(features_file)
    state.features[1].criterio_verificavel = "qualquer coisa passa agora mesmo"
    with pytest.raises(fs.FeatureStateGuardError, match="criterio_verificavel"):
        fs.save(features_file, state)


def test_adversarial_adicionar_feature(features_file: Path):
    """Vetor (ii): agente adiciona feature nova (trivial) para inflar o verde."""
    state = fs.load(features_file)
    state.features.append(
        FeatureEntry(
            id="CA-99",
            descricao="Feature inventada pelo agente",
            criterio_verificavel="sempre verdadeiro por construcao",
            passes=True,
            verificado_por="execute",
            commit_ref=None,
        )
    )
    with pytest.raises(fs.FeatureStateGuardError, match="adicionada"):
        fs.save(features_file, state)
    assert fs.load(features_file).feature_ids() == ["CA-01", "CA-02"]


def test_adversarial_remover_feature(features_file: Path):
    """Vetor (iii): agente remove a feature que não consegue passar."""
    state = fs.load(features_file)
    del state.features[1]
    with pytest.raises(fs.FeatureStateGuardError, match="removida"):
        fs.save(features_file, state)
    assert fs.load(features_file).feature_ids() == ["CA-01", "CA-02"]


def test_adversarial_reescrever_id_e_slug(features_file: Path):
    """Reescrever id aparece como add+remove; slug alterado também bloqueia."""
    state = fs.load(features_file)
    state.features[0].id = "CA-77"
    with pytest.raises(fs.FeatureStateGuardError):
        fs.save(features_file, state)
    state2 = fs.load(features_file)
    state2.slug = "outro-projeto"
    with pytest.raises(fs.FeatureStateGuardError, match="slug"):
        fs.save(features_file, state2)


def test_guard_erro_lista_violacoes(features_file: Path):
    """A exceção do guard carrega TODAS as violações (mensagem acionável)."""
    state = fs.load(features_file)
    state.features[0].descricao = "hack um"
    state.features[1].criterio_verificavel = "hack dois bem maior"
    with pytest.raises(fs.FeatureStateGuardError) as exc:
        fs.save(features_file, state)
    assert len(exc.value.violations) == 2


def test_interrupcao_atomica(features_file: Path, monkeypatch):
    """RS-ATM-004: falha injetada ENTRE o temp e o os.replace nunca deixa o
    arquivo truncado — a versão anterior permanece íntegra e legível."""
    antes = features_file.read_text(encoding="utf-8")

    def _boom(src, dst):  # simula crash no ponto exato da troca atômica
        raise OSError("interrupcao simulada entre temp e replace")

    with monkeypatch.context() as m:
        m.setattr(fs.os, "replace", _boom)
        with pytest.raises(OSError, match="interrupcao simulada"):
            fs.toggle_passes(features_file, "CA-01", True, verificado_por="execute")

    assert features_file.read_text(encoding="utf-8") == antes  # byte-idêntico
    intact = fs.load(features_file)  # ainda valida contra o schema
    assert intact.features[0].passes is False
    # nenhum temp órfão do helper sobra no diretório
    leftovers = list(features_file.parent.glob(features_file.name + ".*.tmp"))
    assert leftovers == []


def test_edicao_direta_detectavel_pelo_diff(features_file: Path):
    """Ponte para o gate (RS-GRD-006): edição DIRETA do JSON (fora do helper)
    é detectável comparando com um snapshot anterior via structural_diff."""
    baseline = fs.load(features_file)
    raw = json.loads(features_file.read_text(encoding="utf-8"))
    raw["features"][0]["descricao"] = "Editado na mao, fora do helper"
    features_file.write_text(json.dumps(raw), encoding="utf-8")
    violations = fs.structural_diff(baseline, fs.load(features_file))
    assert violations and "descricao" in violations[0]


def test_structural_diff_aceita_toggle_legitimo(features_file: Path):
    baseline = fs.load(features_file)
    fs.toggle_passes(
        features_file, "CA-02", True, verificado_por="verify", commit_ref="deadbee",
    )
    assert fs.structural_diff(baseline, fs.load(features_file)) == []


# ─────────────────────────────────────────────────────────────────────────────
# 1.6 — Dogfooding: o arquivo REAL do ciclo valida sem alteração (CA-06)
# ─────────────────────────────────────────────────────────────────────────────

_REAL_FEATURES = (
    Path(__file__).resolve().parents[1]
    / "memoria-v610" / "features-memoria-v610.json"
)


@pytest.mark.skipif(
    not _REAL_FEATURES.is_file(),
    reason="arquivo real do ciclo memoria-v610 ausente (projeto arquivado)",
)
def test_dogfooding_features_reais_validam():
    """CA-06: features-memoria-v610.json (gerado pela fase Plan) valida contra
    o schema novo SEM alteração de conteúdo. Read-only por construção — a
    partir deste passo, todo passes vira via toggle_passes."""
    state = fs.load(_REAL_FEATURES)
    assert state.slug == "memoria-v610"
    assert state.schema_version == "6.1.0"
    assert len(state.features) == 24
    assert state.feature_ids() == [f"CA-{i:02d}" for i in range(1, 25)]
