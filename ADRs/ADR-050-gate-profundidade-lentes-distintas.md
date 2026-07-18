# ADR-050 — Gate de profundidade por lentes distintas (MB-C)

**Status:** Aceito | **Data:** 2026-06-14 | **Ratificado:** 2026-06-15 ([REDACTED-NAME] — G03/R-INV-03-01) | **Pipeline:** A+ v6.0.0
**Refina:** [[ADR-046]] (motor de divergência — contava `len(alternativas)>=3`) · **Migração:** [[ADR-036]] (atômica 2 camadas)

> **Ratificado por [REDACTED-NAME] em 2026-06-15 (G03 / R-INV-03-01).** Reservado a priori
> (faixa ADR-048..055) e materializado pelo #04-Executor ao implementar o MB-C.
> Texto ratificado; `status=Aceito`.

---

## Contexto

O gate de profundidade de [[ADR-046]] contava `len(alternativas_geradas) >= 3`,
mas **não** a diversidade de LENTES: 3 alternativas da MESMA lente passavam
(T3/AT-16). Além disso, "premissas desafiadas >= 2" e "dimensões cobertas" eram
**só-prosa** no prompt do orquestrador — não machine-checkable. Resultado:
brainstorm raso passava como profundo, degradando todo o pipeline (insecure
design — RS-SEG-020).

## Decisão

Adicionar um `model_validator(mode="after")` em `BrainstormStateSchema` que, para
estados que **optam** pelo `schema_version == "1.2.0"` E já passaram do deep-dive
(`fase_atual` ∈ {1c,1d,1e,concluido}), exige (tudo machine-checkable):

1. **≥3 LENTES distintas** em `alternativas_geradas` — 3 alternativas da mesma
   lente são REJEITADAS (corrige T3);
2. **≥2 premissas desafiadas** (`premissa_desafiada` preenchida);
3. **`dimensoes_cobertas`** (novo campo) ⊆ dimensões de `deep_dive_qa` e ≥3
   distintas — materializa "dimensões cobertas" como estado, fim do só-prosa.

**Migração atômica 2 camadas ([[ADR-036]]):**
- **Camada 1 (este bloco):** adiciona `"1.2.0"` ao Literal de `schema_version` e o
  validator, mantendo o **default em `"1.1.0"`**. Estados legados (1.0.0/1.1.0) e
  pré-deep-dive são **grandfathered** (validator retorna cedo) → zero quebra.
  `engine/helpers/_migrations.migrate_brainstorm_state()` faz forward-migration
  (backfill de `dimensoes_cobertas` + bump condicional) só de estados que já
  qualificam; os demais permanecem legados **válidos**.
- **Camada 2 (v6.x):** flip do default para `"1.2.0"` quando todos os emissores
  (01b/01d) gravarem a nova versão.

Operacionaliza **RS-SEG-020** (AT-16).

## Alternativas

### Manter contagem simples ([[ADR-046]])
- **Rejeitada:** mantém o bypass T3 (3 alternativas da mesma lente passam).

### Bump direto do default para 1.2.0 (sem camada 2)
- **Rejeitada:** quebraria `test_state_default_alternativas_vazio` (default 1.1.0)
  e invalidaria estados legados em produção sem migração — viola R-01/ADR-036.

## Invariantes

- **INV-050-01** — em 1.2.0 pós-deep-dive, `len({lente}) < 3` ⇒ `ValueError`.
- **INV-050-02** — `premissas_desafiadas < 2` ⇒ `ValueError`.
- **INV-050-03** — `dimensoes_cobertas` fora de `deep_dive_qa` OU `<3` distintas ⇒ `ValueError`.
- **INV-050-04** — estados 1.0.0/1.1.0 e pré-deep-dive permanecem válidos (grandfathered).
- **INV-050-05** — `migrate_brainstorm_state` é idempotente e nunca invalida um estado legado.

## Consequências positivas

- 3 alternativas da mesma lente passam a ser REJEITADAS (gate executável).
- Premissas/dimensões viram estado checável (substituem só-prosa).

## Consequências negativas

- Breaking no schema → exige ADR + migração; o flip do default (camada 2) fica p/ v6.x.
- Emissores 01b/01d precisam gravar `1.2.0` + popular `dimensoes_cobertas` para ativar o gate (carry-over MB-J/prompt).

## Critério de revisão

Reavaliar os limiares (≥3 lentes, ≥2 premissas, ≥3 dimensões) se a base empírica
de brainstorms indicar calibração, ou ao promover a camada 2 (flip do default).

---

*ADR materializado por `04-Executor-Agent` ao implementar o MB-C (Pipeline A+ v6.0.0). Status `Aceito` — ratificado por [REDACTED-NAME] em 2026-06-15 (G03 fechado).*
