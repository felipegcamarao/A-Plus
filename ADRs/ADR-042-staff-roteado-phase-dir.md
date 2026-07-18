# ADR-042 — #08-Staff roteado para a pasta do projeto (fim do único HARDCODED-REPO `engine/Relatórios Staff/`)

**Status:** Aceito | **Data:** 2026-05-31 | **Pipeline:** A+ v5.2.0 | **Canonizado em:** v5.2.1 (Bloco MB-01 — backfill Nygard físico; fonte = `implementation-log` do #04-Executor v5.2.0, MB-06)
**Refina / Replica:** [[ADR-040]] (`phase_dir` como SSOT — este ADR aplica o roteamento ao último call-site hardcoded) · [[ADR-041]] (após o safelog, era a última fonte de poluição em `engine/`)

---

## Contexto

O **#08-Staff** era o **ÚNICO** agente **HARDCODED-REPO**: gravava
`relatorio-staff-[X].md` em `'engine/Relatórios Staff/'` via
`_paths.helpers_dir().parent` (`08-Staff-Agent.md:1443`) — a **última** fonte de
poluição de execução em `engine/`, impedindo o gate zero-poluição de fechar.

O relatório staff revisa **UM projeto específico**, logo é artefato **DO projeto** (não
um cross-projeto). O <operador> ratificou rotear para `History-[X]/08-Staff-[X]/`.

---

## Decisão

Substituir o destino hardcoded por **`phase_dir(slug, '08-staff')`**, gravando
`relatorio-staff-<slug>.md` em `History-[X]/08-Staff-[X]/`. O protocolo de
**versão-anterior** (renomear para `-v[N]-[data]`) é preservado **DENTRO** da subpasta
de fase. `validate_artifact` contra `StaffReviewSchema` mantido.

Com isto, `engine/` deixa de receber **QUALQUER** output de execução — só `memory/` e
`engine/safelog.jsonl` (ver [[ADR-041]]) permanecem cross-projeto.

---

## Alternativas

### Manter `engine/Relatórios Staff/` central
- **Rejeitada:** perpetua o único HARDCODED-REPO e impede o gate zero-poluição de
  fechar.

### Criar um cross-projeto novo (`memory/staff-reviews/`)
- **Rejeitada:** inventa um terceiro cross-projeto sem necessidade; o relatório é
  artefato-de-fase do projeto revisado, não conhecimento cross-projeto.

---

## Invariantes

- **INV-042-01** — Nenhum agente grava output de execução em `engine/`; o relatório
  staff vai para `phase_dir(slug, '08-staff')` (via [[ADR-040]]).
- **INV-042-02** — `engine/` só hospeda runtime + `safelog.jsonl` cross-projeto
  ([[ADR-041]]); `memory/` é o único outro cross-projeto.
- **INV-042-03** — O protocolo de versão-anterior (`-v[N]-[data]`) é preservado
  DENTRO da subpasta de fase; `StaffReviewSchema` continua validado pré-escrita.

---

## Consequências positivas

- `engine/` deixa de receber outputs de execução — métrica central (zero-poluição)
  alcançável e binária.
- Relatório staff fica junto dos demais artefatos do projeto que ele revisa (coerência
  de localidade).
- Protocolo de versão-anterior e `StaffReviewSchema` preservados (R-01).

---

## Consequências negativas

- Relatórios staff históricos já em `engine/Relatórios Staff/` permanecem lá (legado);
  só **NOVOS** são roteados (sem rewrite retroativo — backward-compat).

---

## Custo PD

- **Estimado:** ~0.5 PD (substituição literal do destino + preservação do protocolo de
  versão + teste).
- **Real (v5.2.0):** MB-06; substituição net-zero do call-site `:1443` (DESV-03 —
  08-Staff é agente capped 1859 ln/86 KB, fix literal). Canonização Nygard retroativa
  em v5.2.1 = custo marginal.

---

## Rollback

1. **Reverter o call-site** `08-Staff-Agent.md` para `_paths.helpers_dir().parent`
   (reintroduz o HARDCODED-REPO — desencorajado; reabre a poluição de `engine/`).
2. Decisão registrada em `CHANGELOG.md`; o gate zero-poluição passaria a falhar
   (sinal de regressão).

---

## Critério de revisão

Revisar se algum consumidor depender do caminho central `engine/Relatórios Staff/`
(hoje nenhum no runtime). Confirmação canônica pelo gate `test_zero_poluicao.py`
(0 órfãos na árvore real do repo).

---

*ADR canonizado retroativamente por: `04-Executor-Agent` em Bloco MB-01 — Pipeline A+ v5.2.1. Decisão original tomada e implementada na v5.2.0 (MB-06); fonte de precedência = `implementation-log-roteamento-outputs-higiene.md` (SSOT). Fecha parte de GAP-NEW-096.*
