# ADR-056 — Política de versionamento SemVer com critério mínimo de conteúdo + sepultamento formal da v5.1.0

**Status:** Aceito | **Data:** 2026-07-01 | **Pipeline:** A+ v5.4.0 (REL-01.8 do roadmap-self-improving)
**Refina:** ADR-045 (distribuição/pyproject — a versão é contrato público) · **Fiscalizado por:** CHANGELOG.md (Keep-a-Changelog) + tags git (fundação REL-01.1)

> Materializado no ciclo `fundacao-v540` (Fable 5 direto, modo recomendado pelo
> 00-INDEX do roadmap). Fecha os achados **GV-08** (12 releases em 73 dias, 3 no
> mesmo dia — versionamento sem critério) e **GV-09** (v5.1.0 "fantasma").

---

## Contexto

O histórico v4.x→v5.3.0 registrou **12 releases em 73 dias, incluindo 3 no mesmo
dia** (v5.2.0/v5.2.1/v5.3.0 entre 31/05 e 02/06), sem critério explícito do que
constitui uma release. Consequências observadas:

- Versões deixaram de comunicar magnitude de mudança (um fix de encoding e uma
  reestruturação inteira receberam o mesmo "peso" de MINOR).
- A v5.1.0 foi **reservada no CHANGELOG para "memória híbrida (SQLite FTS5)"** e
  nunca lançada — um número fantasma no meio da sequência, contradizendo o próprio
  Keep-a-Changelog ("toda versão listada existe").
- Sem git (até o REL-01.1), "release" não tinha materialização técnica — era só
  uma seção de CHANGELOG; agora cada versão DEVE corresponder a uma tag.

A deep-research de 01/07/2026 (fundamento nº 1 do roadmap: **complexidade ganha,
não presumida**) refutou a premissa de que a memória do workspace precisa de um
motor de busca embutido: o caminho validado de memória é features JSON com campo
de status + progress file + commits git descritivos (REL-05), não SQLite FTS5.

## Decisão

**1. SemVer com critério mínimo de conteúdo por tag:**

| Incremento | Critério mínimo | Exemplo |
|---|---|---|
| **MAJOR** | Quebra de contrato público (schema Pydantic, formato de artefato, sequência de agentes) que exija migração | v6.0.0 (redesign REL-04) |
| **MINOR** | **Um ciclo REL completo do roadmap** (ou, pós-roadmap, um ciclo de pipeline fechado com retrospectiva) — nunca menos | v5.4.0 = REL-01 inteiro |
| **PATCH** | APENAS correção de defeito (fix), sem feature nova | fix de encoding, fix de gate |

**2. Uma tag git por versão, criada no fechamento do ciclo** (gate de regressão
verde + CHANGELOG atualizado — regra de corte do 00-INDEX). Release sem tag não é
release; tag sem CHANGELOG não é release.

**3. Fim das releases mesmo-dia por default:** múltiplas versões no mesmo dia são
EXCEÇÃO que exige justificativa registrada no CHANGELOG (ex.: PATCH emergencial
sobre release recém-tagueada). O agrupamento correto de trabalho contíguo é UM
MINOR maior, não N MINORs no mesmo dia.

**4. Sepultamento formal da v5.1.0 (fantasma):** a v5.1.0 fica **permanentemente
não-lançada** e a reserva "memória híbrida SQLite FTS5" é **cancelada por decisão**
(não por esquecimento): complexidade não ganha por padrão, e o caminho de memória
validado é o do REL-05 (loop fechado com git). Nenhuma release futura reutiliza o
número v5.1.0. O CHANGELOG registra o sepultamento na seção v5.4.0.

**5. Números de versão não são reserváveis a priori.** Reserva de número para
trabalho futuro (a causa raiz do fantasma) fica proibida; planeje por slug de
ciclo (`fundacao-v540`, `governanca-v550`...) e atribua o número só no fechamento.

## Alternativas

### CalVer (versionamento por data)
- **Rejeitada:** a Pipeline tem contratos públicos versionados (schemas, artefatos,
  pyproject/ADR-045) onde a semântica MAJOR/MINOR/PATCH carrega informação real de
  compatibilidade que CalVer perderia.

### Lançar a v5.1.0 retroativamente como "tombstone release"
- **Rejeitada:** criaria uma tag sem conteúdo (violando o critério mínimo desta
  própria política no ato de fundá-la). O registro correto do não-lançamento é
  este ADR + nota de CHANGELOG.

### Implementar a memória SQLite FTS5 para "honrar" a reserva
- **Rejeitada:** refutada pela pesquisa (complexidade não presumida; pipelines de
  produção bem-sucedidos usam padrões simples). O problema real — memória
  write-only sem loop de feedback (GV-16..GV-20) — é resolvido pelo REL-05 com
  git + features JSON + progress file, não com um motor de busca embutido.

## Invariantes

- **INV-056-01** — toda versão listada no CHANGELOG a partir da v5.4.0 tem tag git
  homônima criada no fechamento do ciclo (gate verde antes da tag).
- **INV-056-02** — MINOR ⇔ no mínimo um ciclo REL/pipeline completo; PATCH ⇔ só fix.
- **INV-056-03** — v5.1.0 permanece não-lançada para sempre; nenhuma tag/section
  futura reutiliza o número.
- **INV-056-04** — nenhum número de versão é reservado antes do fechamento do ciclo.

## Consequências positivas

- Versões voltam a comunicar magnitude e compatibilidade (fim do ruído GV-08).
- O CHANGELOG e as tags git tornam-se mutuamente verificáveis (fitness-function
  possível em CI: toda seção ⇔ tag).
- O fantasma v5.1.0 deixa de ser dívida ambígua e vira decisão registrada (GV-09).

## Consequências negativas

- Ciclos longos (ex.: REL-04) acumulam mudanças num único MINOR — mitigado pelo
  CHANGELOG detalhado por item e pelos commits git granulares do ciclo.
- Releases mesmo-dia legítimas exigem burocracia extra (justificativa) — aceito
  como fricção intencional contra a reincidência do padrão de 3-no-mesmo-dia.

## Critério de revisão

Revisar ao fechar o REL-06 (fim do roadmap): se a cadência MINOR-por-ciclo se
mostrar granular demais ou de menos para a operação pós-redesign, ajustar por ADR
novo (nunca editando este — RS-PA-010).

---

*ADR canonizado no ciclo `fundacao-v540` (v5.4.0, REL-01.8) — executado em modo
Fable 5 direto conforme recomendação do 00-INDEX do roadmap-self-improving.*
