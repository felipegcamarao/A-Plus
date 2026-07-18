# ADR-044 — DELETE 100% de PII/projeto-antigo no pacote distribuível (não archive-no-pacote)

**Status:** Aceito | **Data:** 2026-06-02 | **Pipeline:** A+ v5.3.0 | **Canonizado em:** v5.3.0 (Bloco MB-10 — fonte = `implementation-log` do #04-Executor v5.3.0, MB-05/MB-06)
**Refina / Replica:** [[ADR-039]] (DELETE-vs-ARCHIVE item-a-item — este ADR o **refina** para o caso específico do pacote DISTRIBUÍVEL, onde ARCHIVE-no-pacote deixa de ser admissível) · relaciona-se a `ADR-006` (anti-leak do SafeLog — logical legado, sem arquivo físico)

---

## Contexto

A meta v5.3.0 é um pacote **DISTRIBUÍVEL**. Dados pessoais e de cliente (e-mail,
nome do `<operador>`, identificadores de organização, paths pessoais; 127+
ocorrências catalogadas) e artefatos de projeto-antigo (pastas `History/projects`
de clientes + pastas de dogfooding) sobreviviam DENTRO do pacote. A política
[[ADR-039]] admite **ARCHIVE** para `History/` — mas `History/` é um diretório
**top-level DENTRO de `A+ AGENTS`**: arquivar ali deixaria a PII **distribuída**
junto do pacote (AT-04 do threat-model; DREAD-3=9; headline do passe). O
`<operador>` revisou a decisão (Q3) e autorizou o saneamento profundo do passado.

---

## Decisão

Para **este pacote distribuível**, a regra é **DELETE 100%** (não archive-no-pacote):

- A varredura final exaustiva sobre **TODA** a `A+ AGENTS` (incl. `History/`,
  `safelog.jsonl`, handoffs, `memory/`, `ADRs/`, prompts, fixtures de teste) =
  **0 PII** e **0 pasta de projeto-antigo/dogfooding** sobrevivente na superfície
  distribuível de produto.
- Proveniência que o `<operador>` queira guardar vive **FORA** do pacote
  (decisão R-02 / DEFER-HUMAN — não em `A+ AGENTS`).
- Cada deleção é **R-DEL-provada** (suíte verde + grep de não-consumidores) ANTES
  de executar; saneamento ≠ quebra (R-DEL).
- A **inteligência GENÉRICA** do harness (`memory/` curada) é **PRESERVADA** (R-SEQ):
  deleta-se PII/nome-de-cliente, **nunca** a lição genérica.
- Refs em **registros de decisão legítimos** (ex.: rodapés de ratificação Nygard) e
  **fixtures acopladas a testes** são genericizadas/renomeadas para sintético **no
  mesmo passo** que atualiza os consumidores (não deletadas cruamente — R-01 verde).

---

## Alternativas

### Archive para `History/` (padrão [[ADR-039]])
- **Rejeitada:** `History/` é top-level do pacote ⇒ a PII permaneceria distribuída
  (AT-04). Q3 foi revisada pelo `<operador>` para DELETE.

### Reset total da `memory/`
- **Rejeitada:** Q2 ratificou **CURADORIA** — a inteligência genérica **É** o produto;
  reset destruiria a excelência (R-SEQ). Cura-se PII, preserva-se a lição.

### Edição em massa de TODO o histórico de uma vez
- **Rejeitada para os registros fora do inventário nomeado:** mass-edit de registros
  históricos irreversíveis foi tratado como BOUNDARY-STOP item-a-item sob R-DEL, não
  como reescrita cega.

---

## Invariantes

- **INV-044-01** — A superfície distribuível de produto (prompts `agents/**`,
  README/CHANGELOG/MANUAL/docs) é **0-PII**: 0 e-mail pessoal, 0 nome do `<operador>`,
  0 identificador de organização/cliente.
- **INV-044-02** — 0 pasta de projeto-antigo/dogfooding sobrevivente no pacote;
  proveniência opcional vive FORA de `A+ AGENTS`.
- **INV-044-03** — Cada deleção é R-DEL-provada (suíte verde + grep) antes de
  executar; a lição GENÉRICA da `memory/` é preservada (R-SEQ), nunca a PII.
- **INV-044-04** — Segredos (`.env`/`*.key`/`*.pem`/…) **nunca** são lidos para
  sanear (R-06); o anti-leak do SafeLog (`ADR-006`) permanece.

---

## Consequências positivas

- Pacote distribuível 0-PII (privacidade do `<operador>` e de clientes preservada).
- Inteligência genérica do harness preservada (curadoria, não reset).
- O gate de release passa a poder assertar "0-PII na superfície de produto".

---

## Consequências negativas

- A proveniência de desenvolvimento sai do pacote (decisão consciente do `<operador>`,
  fora de `A+ AGENTS`).
- A varredura final exaustiva (toda a árvore, incl. `History/`) é cara.
- Deleções de itens UNTRACKED no git são PERMANENTES (sem rollback git) — feitas só
  após R-DEL.

---

## Custo PD

- **Estimado:** ~1.5 sessão (varredura exaustiva + genericização net-zero em prompts
  capped + R-DEL por alvo).
- **Real (v5.3.0):** MB-05/MB-06 (+ EXT autorizado) — genericização `<operador>`/
  cliente net-zero em prompts capped (line-count preservado — DESV-03/[[ADR-027]]),
  DELETE R-DEL-provado de `History/projects`/dogfooding/`History/` top-level, fixtures
  renomeadas com consumidores atualizados no mesmo passo. Suíte 1011/28 → 1008/31
  verde (3 ex-asserts viraram skip deliberado; cov não-caindo). Canonização Nygard em
  MB-10 = custo marginal.

---

## Rollback

1. Restaurar artefatos deletados que eram TRACKED via git (deixados UNSTAGED para o
   `<operador>` ratificar). Itens UNTRACKED não têm rollback (deleção consciente).
2. Decisão registrada em `CHANGELOG.md`; reverter reintroduziria PII no pacote
   (desencorajado — reabre AT-04).

---

## Critério de revisão

Revisar se uma futura política de proveniência exigir manter histórico assinado FORA
do pacote, ou se a distribuição virar open-source com contribuintes externos
(re-avaliar AT-06/AT-10). Confirmação canônica pela varredura final de PII no
#06-Security/#10-Sentinel.

---

*ADR canonizado por: `04-Executor-Agent` em Bloco MB-10 — Pipeline A+ v5.3.0. Decisão tomada e implementada na v5.3.0 (MB-05/MB-06, AUTORIZACOES-#04 B + #04-EXT); fonte de precedência = `implementation-log-higiene-distribuicao-self-contained.md` (SSOT). Refina [[ADR-039]] para o pacote distribuível.*
