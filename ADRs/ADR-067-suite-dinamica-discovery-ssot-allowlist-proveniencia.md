# ADR-067 — Suíte dinâmica: contagens derivadas da SSOT e allowlists com proveniência por item

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v5.6.0 (REL-03.2 do roadmap-self-improving, ciclo `testes-evals-v560`)
**Relaciona:** [[ADR-058]] (catálogo/sunset — allowlists são dívida com morte programada), [[ADR-043]] (self-contained via marker — mesma filosofia aplicada a números)

> Fecha **TS-02** (contagens hardcoded), **TS-03** (freeze manual de ADRs lógicos)
> e **TS-13** (acoplamento a literais de formato). Pré-requisito do REL-04:
> sem isto, o redesign 13→7 fases quebraria ~30% da suíte sem indicar bug real.

---

## Contexto

Testes estruturais afirmavam números literais: `len(files) == 13`
(test_prompt_lint.py, test_anti_injection.py), `len(caps) == 13`
(test_context_budget.py), piso de profundidade por `str.count("Sugestão")`
(test_decomp_brainstorm.py) e `LEGACY_LOGICAL_ADRS` como frozenset manual sem
justificativa por item (test_adr_canonization.py). Qualquer mudança de layout
(agente novo, fusão de fases, rótulo renomeado) quebrava testes não-relacionados —
ruído que treina o operador a ignorar vermelho.

## Decisão

1. **Números estruturais derivam da SSOT** (`PHASE_LABELS` em
   `engine/helpers/_paths.py`), nunca de literais: a suíte asserta
   `len(files) == len(PHASE_LABELS)` + invariantes (1 prompt top-level por fase,
   numeração casada com a SSOT, diretórios fora da SSOT ignorados).
2. **Parsing estrutural no lugar de contagem de rótulo:** o gate de profundidade
   do banco de perguntas conta blockquotes com o marcador de formato
   `(A)`/`(B)` (`> *<rótulo> (A|B):*`) — renomear o rótulo cosmético não quebra;
   esvaziar o banco quebra.
3. **Allowlists frozen ganham proveniência por item:** `LEGACY_LOGICAL_ADRS`
   passa a ser DERIVADO de `LEGACY_LOGICAL_ADR_PROVENANCE` (dict id → origem +
   medição de citações + destino de burn-down). É impossível baselinar um ID sem
   justificá-lo; teste dedicado valida substância da justificativa e expulsa do
   freeze qualquer ID que ganhe arquivo físico. Baselines só DIMINUEM (burn-down;
   consoante `DEBT.md` §3).

## Alternativas rejeitadas

- **Manter contagens fixas e atualizá-las a cada mudança de layout** — é
  exatamente o modo de falha que o REL-04 detonaria (13→7); rejeitada.
- **Remover completamente os asserts estruturais** — perderia a detecção de
  fase sem prompt/duplicada; o valor está no invariante, não no número.

## Consequências

**Positivas:** 14º agente fictício em fixture não quebra testes não-relacionados
(teste-aceite `test_extra_agent_dir_does_not_break_discovery`); rótulo cosmético
renomeável; freeze de ADRs lógicos auditável item a item.
**Negativas:** invariantes mal calibradas podem mascarar remoção acidental — 
mitigado por piso mínimo + numeração contígua + controles negativos existentes.

## Critério de revisão

REL-04 (redesign 13→7): se a migração exigir editar mais de 2 testes
estruturais, a regra falhou e volta ao design.

---

*ADR canonizado no ciclo `testes-evals-v560` (v5.6.0, REL-03.2 — MB-3).*
