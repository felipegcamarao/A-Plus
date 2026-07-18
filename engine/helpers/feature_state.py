#!/usr/bin/env python3
"""feature_state.py — API ÚNICA de mutação de `features-[slug].json` (REL-05.1).

Estado por projeto do ciclo v6.1.0 (padrão validado 3-0: features JSON com campo
`passes` + progress file + git). Este módulo é a CAMADA 1 da decisão D-03
(defense-in-depth) contra conclusão prematura (RS-FST-001):

  * `load()` — leitura SEMPRE validada contra `FeatureStateSchema`;
  * `toggle_passes()` — a ÚNICA operação de escrita exposta aos agentes:
    recarrega o arquivo do disco, altera SÓ os 3 campos mutáveis
    (`passes`, `verificado_por`, `commit_ref`) da feature alvo e regrava;
  * `save()` — escrita guardada: compara o payload com o estado EM DISCO via
    `structural_diff` e recusa (exceção dedicada) qualquer mutação estrutural
    — editar `descricao`/`criterio_verificavel`/`id`/`slug`, adicionar ou
    remover feature. O bloqueio é por CÓDIGO, não por honra;
  * `structural_diff()` — verificação redundante PURA, consumida também pelo
    gate do orquestrador (`helpers._cycle_gate`) como CAMADA 2 (RS-GRD-006):
    detecta inclusive edição direta do JSON feita FORA deste helper, por
    comparação com o snapshot da avaliação anterior.

Escrita atômica (RS-ATM-004): valida ANTES de tocar disco, grava em tempfile
no MESMO diretório (mesmo volume) e troca com `os.replace` — crash/interrupção
nunca deixa o arquivo truncado; a versão anterior permanece íntegra.

Sem dependência nova; NÃO reusa `memory_writer` (domínios distintos: memória
cross-projeto vs estado por projeto).
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

# Import compatível com os dois modos de invocação (script e pacote): âncora
# o diretório engine/ em sys.path para resolver o pacote `schemas` — mesmo
# idioma de helpers._integrity (sem depender de package install).
_ENGINE_DIR = Path(__file__).resolve().parent.parent
if str(_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(_ENGINE_DIR))

from pydantic import ValidationError  # noqa: E402

from schemas.feature_state_schema import (  # noqa: E402
    MUTABLE_FEATURE_FIELDS,
    FeatureStateSchema,
)

__all__ = [
    "FeatureStateError",
    "FeatureStateInvalidError",
    "FeatureNotFoundError",
    "FeatureStateGuardError",
    "load",
    "save",
    "toggle_passes",
    "structural_diff",
    "pending_ids",
]


# ─────────────────────────────────────────────────────────────────────────────
# Exceções dedicadas (erro claro por classe de falha — exigência do sub-plano)
# ─────────────────────────────────────────────────────────────────────────────
class FeatureStateError(Exception):
    """Base de todas as falhas do estado de features."""


class FeatureStateInvalidError(FeatureStateError):
    """JSON ilegível ou payload que não valida contra FeatureStateSchema.

    Levantada ANTES de qualquer write — arquivo em disco permanece intocado.
    """


class FeatureNotFoundError(FeatureStateError):
    """feature_id inexistente no envelope (a mensagem lista os ids válidos)."""


class FeatureStateGuardError(FeatureStateError):
    """Mutação estrutural NÃO-autorizada bloqueada pelo guard (RS-FST-001).

    Só `passes`/`verificado_por`/`commit_ref` podem mudar após a criação.
    `violations` carrega TODAS as violações detectadas (mensagem acionável).
    """

    def __init__(self, violations: list[str]):
        self.violations = list(violations)
        super().__init__(
            "guard toggle-only (RS-FST-001): mutação estrutural não-autorizada de "
            "features-[slug].json — apenas os campos "
            f"{sorted(MUTABLE_FEATURE_FIELDS)} podem mudar. Violações: "
            + "; ".join(self.violations)
        )


# ─────────────────────────────────────────────────────────────────────────────
# Leitura validada
# ─────────────────────────────────────────────────────────────────────────────
def load(features_path: Path | str) -> FeatureStateSchema:
    """Lê e valida `features-[slug].json` contra o schema (nunca retorna cru).

    Raises:
        FeatureStateError: arquivo ausente.
        FeatureStateInvalidError: JSON mal-formado ou schema violado.
    """
    p = Path(features_path)
    if not p.is_file():
        raise FeatureStateError(f"features file ausente: {p}")
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise FeatureStateInvalidError(
            f"JSON inválido em {p.name}: {exc}"
        ) from exc
    try:
        return FeatureStateSchema.model_validate(raw)
    except ValidationError as exc:
        raise FeatureStateInvalidError(
            f"{p.name} não valida contra FeatureStateSchema: {exc}"
        ) from exc


# ─────────────────────────────────────────────────────────────────────────────
# Diff estrutural (puro — camada 2 / RS-GRD-006)
# ─────────────────────────────────────────────────────────────────────────────
def structural_diff(
    before: FeatureStateSchema, after: FeatureStateSchema
) -> list[str]:
    """Compara dois estados e retorna as mutações FORA dos 3 campos permitidos.

    Lista vazia = mudança legítima (só passes/verificado_por/commit_ref).
    Puro (sem I/O) — usável tanto pelo guard do `save()` quanto pelo gate do
    orquestrador contra o snapshot da fase anterior (RS-GRD-006).
    """
    violations: list[str] = []
    if before.slug != after.slug:
        violations.append(f"slug alterado: {before.slug!r} -> {after.slug!r}")
    if before.schema_version != after.schema_version:
        violations.append(
            "schema_version alterada: "
            f"{before.schema_version!r} -> {after.schema_version!r}"
        )
    before_by_id = {f.id: f for f in before.features}
    after_by_id = {f.id: f for f in after.features}
    for fid in sorted(after_by_id.keys() - before_by_id.keys()):
        violations.append(f"feature adicionada: {fid}")
    for fid in sorted(before_by_id.keys() - after_by_id.keys()):
        violations.append(f"feature removida: {fid}")
    for fid in sorted(before_by_id.keys() & after_by_id.keys()):
        b, a = before_by_id[fid], after_by_id[fid]
        for campo in type(b).model_fields:
            if campo in MUTABLE_FEATURE_FIELDS:
                continue
            if getattr(b, campo) != getattr(a, campo):
                violations.append(
                    f"campo imutável {campo!r} alterado em {fid}"
                )
    return violations


def pending_ids(state: FeatureStateSchema) -> list[str]:
    """Ids com passes=false — insumo do gate de encerramento (100% ou desvio)."""
    return state.pending_ids()


# ─────────────────────────────────────────────────────────────────────────────
# Escrita guardada + atômica
# ─────────────────────────────────────────────────────────────────────────────
def _atomic_write(path: Path, text: str) -> None:
    """tempfile no MESMO diretório + fsync + os.replace (RS-ATM-004).

    O temp órfão é removido no finally se a troca não aconteceu — interrupção
    nunca deixa lixo nem arquivo truncado (a versão anterior fica íntegra).
    """
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    tmp_path = Path(tmp_name)
    replaced = False
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
        replaced = True
    finally:
        if not replaced:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def save(
    features_path: Path | str,
    state: FeatureStateSchema | dict,
    *,
    allow_create: bool = False,
) -> FeatureStateSchema:
    """Persiste o estado com GUARD toggle-only + escrita atômica.

    Sequência: valida o payload contra o schema → carrega o estado EM DISCO e
    roda `structural_diff` (guard — RS-FST-001) → grava atômico (RS-ATM-004) →
    revalida o arquivo gravado (pós-condição). Criar arquivo novo exige
    `allow_create=True` explícito (criação é ato da fase Plan; a mutação de
    rotina dos agentes é sempre sobre arquivo existente).

    Raises:
        FeatureStateInvalidError: payload não valida (nada é gravado).
        FeatureStateGuardError: mutação fora dos 3 campos permitidos.
        FeatureStateError: arquivo ausente sem allow_create.
    """
    p = Path(features_path)
    try:
        new_state = (
            state
            if isinstance(state, FeatureStateSchema)
            else FeatureStateSchema.model_validate(state)
        )
        # Re-serializa e revalida: imuniza contra instâncias adulteradas por
        # mutação in-place que contornem validate_assignment (ex.: append em
        # lista não revalida ids duplicados / passes sem verificador).
        new_state = FeatureStateSchema.model_validate(new_state.model_dump())
    except ValidationError as exc:
        raise FeatureStateInvalidError(
            f"payload não valida contra FeatureStateSchema (nada gravado): {exc}"
        ) from exc

    if p.is_file():
        before = load(p)
        violations = structural_diff(before, new_state)
        if violations:
            raise FeatureStateGuardError(violations)
    elif not allow_create:
        raise FeatureStateError(
            f"features file ausente: {p} — criação exige allow_create=True "
            "(criar features é ato da fase Plan, não mutação de agente)."
        )

    text = json.dumps(new_state.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"
    _atomic_write(p, text)
    return load(p)  # pós-condição: o que está em disco valida


def toggle_passes(
    features_path: Path | str,
    feature_id: str,
    passes: bool,
    verificado_por: str | None = None,
    commit_ref: str | None = None,
) -> FeatureStateSchema:
    """A ÚNICA mutação legítima do estado de features (RS-FST-001).

    Recarrega o arquivo (valida antes), alterna SÓ os 3 campos permitidos da
    feature alvo e regrava com guard + escrita atômica (valida depois).
    `passes=True` exige `verificado_por` (fase v6 verificadora) — invariante
    do schema, rejeitada ANTES do write.

    Raises:
        FeatureNotFoundError: feature_id não existe (mensagem lista os válidos).
        FeatureStateInvalidError: arquivo inválido OU toggle que viola o schema.
    """
    p = Path(features_path)
    state = load(p)
    ids = state.feature_ids()
    if feature_id not in ids:
        raise FeatureNotFoundError(
            f"feature {feature_id!r} inexistente em {p.name}; ids válidos: {ids}"
        )
    payload = state.model_dump(mode="json")
    for entry in payload["features"]:
        if entry["id"] == feature_id:
            entry["passes"] = passes
            entry["verificado_por"] = verificado_por
            entry["commit_ref"] = commit_ref
            break
    return save(p, payload)


# ─────────────────────────────────────────────────────────────────────────────
# CLI mínima (leitura/toggle — dogfooding e operação manual auditável)
# ─────────────────────────────────────────────────────────────────────────────
def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        prog="feature_state",
        description="Estado por projeto (features-[slug].json) — API toggle-only.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate", help="Valida o arquivo contra o schema (exit 0/3).")
    p_val.add_argument("--file", required=True)

    p_tog = sub.add_parser("toggle", help="Alterna passes de UMA feature (unica mutacao).")
    p_tog.add_argument("--file", required=True)
    p_tog.add_argument("--id", required=True)
    p_tog.add_argument("--passes", required=True, choices=["true", "false"])
    p_tog.add_argument("--verificado-por", default=None)
    p_tog.add_argument("--commit-ref", default=None)

    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2

    try:
        if args.cmd == "validate":
            state = load(Path(args.file))
            print(f"OK {Path(args.file).name}: {len(state.features)} features, "
                  f"pendentes={state.pending_ids()}")
            return 0
        if args.cmd == "toggle":
            state = toggle_passes(
                Path(args.file), args.id, args.passes == "true",
                verificado_por=args.verificado_por, commit_ref=args.commit_ref,
            )
            print(f"OK {args.id} passes={args.passes}; pendentes={state.pending_ids()}")
            return 0
    except FeatureStateError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 3
    return 1


if __name__ == "__main__":
    sys.exit(main())
