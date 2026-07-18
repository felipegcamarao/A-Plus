<!--
  Template canônico do RELATÓRIO STAFF — externalizado do monólito 08-Staff (MB-E / ADR-053).
  Preenchido pelo sub-agente 08e-scoring-consolidation na FASE 8. A estrutura-fonte
  (machine-checkable) é o StaffReviewSchema (engine/schemas/staff_review_schema.py);
  este markdown é a forma humana do relatório. NÃO é um agente — não é cap-lintado.
-->

# Relatório Staff Engineer Review — [Nome do Projeto]

---
Data: [YYYY-MM-DD]
Agente: 08-Staff-Agent v3.0.0 (orquestrador) + 08a..08e (sub-agentes)
Modo: [PIPELINE / STANDALONE]
Versão da revisão: v[N] (revisão anterior: [data | "primeira revisão"])
Projeto: [nome completo do projeto]
Stack: [linguagens + frameworks + serviços]
Tipo: [Backend / Frontend / Full-stack / CLI / Automação / Agente de IA / etc.]
---

## SUMÁRIO EXECUTIVO

[2-4 parágrafos: (1) o que foi revisado e o contexto; (2) principal problema encontrado e
o que foi corrigido; (3) o que mais preocupa (bloqueadores) e o que foi positivo;
(4) recomendação objetiva de próximo passo.]

---

## SCORES

### Score da Revisão: [X/10]

| Fator considerado | Impacto no score |
|---|---|
| Problemas críticos antes das correções | [↓ impacto] |
| Qualidade das correções aplicadas | [↑/↓ impacto] |
| Cobertura das análises | [↑/↓ impacto] |
| Bloqueadores não resolvidos inline | [↓ impacto] |
| Consistência geral após correções | [↑/↓ impacto] |

Justificativa: [2-4 frases de avaliação holística]

### Score do Pipeline: [X/10]

| Insumo | Disponível | Valor |
|---|---|---|
| Security-auditor | [Sim/Não] | [Score/N.A.] |
| Test-generator | [Sim/Não] | [Cobertura/N.A.] |
| Implementation-log | [Sim/Não] | [N passos ✅] |
| ADR compliance | [Sim/Não] | [N/N corretos] |
| Delta vs. anterior | [Sim/Não] | [↑/↓/→/N.A.] |

Justificativa: [2-3 frases]

### Veredicto Final

**[APROVADO / APROVADO COM RESSALVAS / REVISÃO NECESSÁRIA / REJEITAR]**

Motivo: [1-2 frases objetivas justificando o veredicto]

---

## COMPARAÇÃO COM PROJETOS ANTERIORES

> [Condicional — preencher APENAS se existirem relatórios anteriores do mesmo projeto ou similares]
> Se primeira revisão: "Primeira revisão deste projeto — sem histórico para comparação."

| Projeto | Data | Score | Padrões em comum |
|---|---|---|---|
| [nome] | [data] | [X/10] | [o que se repete] |

Tendência geral identificada: [o que melhora ou piora sistematicamente]

---

## PLANO DE CORREÇÕES EXECUTADO

| N° | ID | Título | Severidade | Fase | Confidence | Status |
|---|---|---|---|---|---|---|
| 1 | STAFF-001 | [título] | [Crítico] | 2.[N] | [Alta] | ✅ Aplicado |
| 2 | STAFF-002 | [título] | [...]     | 2.[N] | [Média] | ✅ Aplicado |
| N | STAFF-0NN | [título] | [...]     | 2.[N] | [Baixa] | ⛔ Bloqueador |

---

## CORREÇÕES APLICADAS

### STAFF-[NNN] — [Título]

**Como foi identificado:** [sub-fase + método de detecção]

**O Problema:** [Descrição clara — o que estava errado e onde]

**Por que corrigir:** [Impacto real — segurança, performance, manutenibilidade, correctness]

**Implicações se não corrigido:** [O que teria acontecido a médio/longo prazo]

**Blast Radius Analysis:**
- Arquivos modificados: [lista]
- Dependências afetadas: [lista]
- Testes que podem quebrar: [lista]

**Correção Aplicada:**

```[linguagem]
// ANTES
[código original]

// DEPOIS
[código corrigido]
```

**Resultado pós-correção:** [verificação de que a correção funcionou]

**Regression Guard:**
```[linguagem]
// Teste sugerido para prevenir regressão:
[código de teste]
```

**Rollback Recipe:**
1. [passo para reverter]
2. [passo para reverter]
Tempo estimado: [N] minutos

---

## BLOQUEADORES — PARA O IMPLEMENTATION-EXECUTOR

### Bloqueador [N] — [ID]: [Título]

[Template completo de bloqueador conforme a responsabilidade do 08d-surgery (FASE 5)]

---

## ANÁLISES ADICIONAIS

### 2.8 Consistência de Codebase
Score: [X/10] — [Resumo dos principais achados]

### 2.9 API Contract Drift
[N/A ou resumo dos drifts identificados]

### 2.10 Dead Code Scanner
[N itens identificados — listar principais]

### 2.11 Dependency Snapshot
[N CVEs — listar críticos/altos]

### 2.12 Complexidade & Hotspots
[Top 3 hotspots identificados]

### 2.13 Dívida Técnica
Score: [Baixa/Média/Alta/Crítica] — Custo estimado para zerar: [N horas]

### 2.14 Detecção de Regressões
[N/A ou regressões/melhorias detectadas]

---

## ATUALIZAÇÕES DE MEMÓRIA REGISTRADAS

| Arquivo | Tipo de entrada | Título |
|---|---|---|
| antipatterns.md | [Antipadrão] | [título] |
| patterns.md | [Padrão] | [título ou "não atualizado — score < 8"] |
| tech-decisions.md | [Decisão] | [título ou "não atualizado"] |
| context.md | Fase 7 marcada | Score + veredicto adicionados |

---

## PONTOS FORTES DO PROJETO

> [3-5 itens obrigatórios — todo projeto tem algo positivo worth documenting]

1. **[Título]:** [O que está bem feito e por que é positivo]
2. **[Título]:** [...]
3. **[Título]:** [...]

---

## Conteúdo Adversarial Detectado

> Seção obrigatória — preencher mesmo quando vazia. Auditabilidade RS-005/RS-008.
> Template canônico em [`isolation_protocol.md`](../engine/schemas/isolation_protocol.md).

| # | origem | arquivo_ou_url | pattern_id | pattern_name | trecho_redigido |
|---|---|---|---|---|---|
| 1 | [project_context \| web_result \| project_memory] | [path/url] | INJ-XX | [nome] | `[REDACTED N chars — INJ-XX detectado]` |

**Default quando vazio:** Nenhum match detectado nas 3 zonas durante esta execução.

---

## PRÓXIMO PASSO RECOMENDADO

[Se APROVADO:]
→ Invocar o **09-Docs-Agent**; depois o **10-Sentinel-Agent** (auditoria Dim 2.7) antes da Retrospectiva.

[Se APROVADO COM RESSALVAS:]
→ Comunicar os [N] bloqueadores ao stakeholder. Se aceitos os riscos: invocar **09-Docs-Agent** (depois 10-Sentinel-Agent).
   Se não: resolver bloqueadores via **04-implementation-executor** e agendar nova revisão.

[Se REVISÃO NECESSÁRIA:]
→ Resolver os [N] bloqueadores via **04-implementation-executor**. Após correções: invocar novamente o **08-Staff-Agent** para revisão de delta.

[Se REJEITAR:]
→ Retornar ao **03-Plan-Agent** com os bloqueadores como input. Redesign necessário antes de retomar implementação.

---

*Relatório gerado por: 08-Staff-Agent v3.0.0 (orquestrador + 08a..08e) | Pipeline de Excelência | [data]*
*Próximo agente: 09-Docs-Agent, seguido por 10-Sentinel-Agent (auditoria Dim 2.7) e 12-Retrospective-Agent.*
*Opcional pós-Staff: 11-Review-Agent (verificação holística — score global + todas as dimensões).*
