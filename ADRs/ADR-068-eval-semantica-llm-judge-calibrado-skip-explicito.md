# ADR-068 — Eval semântica com LLM-judge calibrado por âncora humana e skip sempre explícito

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v5.6.0 (REL-03.7 do roadmap-self-improving, ciclo `testes-evals-v560`)
**Relaciona:** [[ADR-052]] (harness de regressão adversarial — camada 1 preservada), [[ADR-060]] (recomendação de agente ≠ decisão — base do gate R-03), [[ADR-067]] (suíte dinâmica)

> Fecha **TS-06** (evals por keyword medem presença, não qualidade), **TS-07**
> (skip silencioso sem chave) e **TS-08** (nenhuma medição de qualidade
> semântica real). Implementa **DR-08** (deep-research 01/07/2026, verificação
> adversarial): rules-based primeiro; judge calibrado como 2ª camada; chamada
> única score 0.0–1.0 + pass/fail; ~20 tarefas reais > benchmarks grandes;
> revisão humana permanece.

---

## Contexto

As evals mediam presença de keywords (`contains_all` case-insensitive) —
mascaravam typos e não mediam profundidade; sem `ANTHROPIC_API_KEY`, 21 testes
de eval (16 diretórios; o REL-03 citava "48", número pré-REL-01) sumiam em skip
silencioso: um ciclo podia fechar "verde" sem NENHUMA avaliação de qualidade.

## Decisão

1. **Camada semântica versionada:** ≥ 20 tarefas REAIS extraídas dos
   `History-*` de projetos encerrados (Slides, Videos Agent, safetrip, Repo
   Sanitizer, LinkedIn Agent — Rede Conecta ausente do disco, substituição
   registrada), sanitizadas (anti-PII, RS-TE-003), em
   `tests/agents/_semantic/tasks/`.
2. **Judge de chamada única:** veredito JSON `{score 0.0–1.0, passed,
   justificativa ≤ 2 frases}`; rubrica por dimensão da fase que REFERENCIA
   `docs/scoring-engine.md` (nunca redefine — RS-TE-005/lockstep); conteúdo
   real entra DELIMITADO como DADO (RS-SEG-001) e ≥ 1 tarefa adversarial
   exercita injection no próprio judge (RS-TE-006).
3. **Offline-first:** vereditos são artefatos versionados em `.runs/` —
   o gate default computa o pass-rate SEM LLM; runtime (claude-code-local $0
   ou SDK) só é preciso para gerar vereditos novos.
4. **Skip nunca silencioso (RS-TE-004):** ausência de runtime produz
   relatório explícito (`semantic-skip-report.md`) + seção no sumário do
   pytest (`pytest_terminal_summary`) listando cada eval não executada.
5. **Calibração humana bloqueante (gate R-03):** a rubrica/threshold só são
   FIXADOS após vereditos-âncora do operador (`calibration/anchors.json`),
   exigindo concordância ≥ 80%; até lá o pass-rate é INFORMATIVO com piso
   provisório 0.7. O pass-rate semântico baseline v5.x é insumo do REL-04.8.

## Alternativas rejeitadas

- **Benchmark sintético grande** — DR-08: ~20 tarefas reais superam
  benchmarks grandes em sinal/custo/manutenção.
- **Judge multi-chamada com debate** — DR-08: chamada única foi o formato
  mais alinhado com humanos; custo menor e determinismo maior.
- **Manter apenas keyword-matching** — mede presença, não qualidade (TS-06);
  mantido somente como camada 1 (rules-based barato continua rodando primeiro).

## Consequências

**Positivas:** gate de release passa a citar pass-rate semântico (não
keyword-rate); baseline comparável entre v5.x e v6; skip auditável.
**Negativas:** vereditos versionados podem envelhecer se os artefatos-fonte
mudarem (mitigado: tarefas apontam `source_project`/`source` e o passe de
sunset revisa); calibração exige 1 passe humano por recalibração.

## Critério de revisão

Após o primeiro ciclo v6 (REL-05): novo passe de calibração; concordância
< 80% ⇒ recalibrar rubrica ou reverter para rules-based puro.

---

*ADR canonizado no ciclo `testes-evals-v560` (v5.6.0, REL-03.7 — MB-8).*
