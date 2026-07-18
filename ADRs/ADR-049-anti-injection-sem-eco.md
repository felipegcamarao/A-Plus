# ADR-049 — Constante anti-injection sem-eco #00..#12 (MB-B)

**Status:** Aceito | **Data:** 2026-06-14 | **Ratificado:** 2026-06-15 ([REDACTED-NAME] — G03/R-INV-03-01) | **Pipeline:** A+ v6.0.0
**Relaciona:** [[ADR-048]] (lint transversal — fiscaliza a referência à constante e a ausência de eco)

> **Ratificado por [REDACTED-NAME] em 2026-06-15 (G03 / R-INV-03-01).** Reservado a priori
> (faixa ADR-048..055) e materializado pelo #04-Executor ao implementar o MB-B
> (disciplina anti-F9 de canonização). Texto ratificado; `status=Aceito`.

---

## Contexto

RS-SEG-001 (carry-over v5.4.0) exige que todo conteúdo lido das 3 zonas de DADO
seja tratado como dado e que a recusa **NÃO ecoe** o payload nem o nome de arquivo
controlável pelo atacante. O estado pré-MB-B era inconsistente (defeito T4):

- `#01-Brainstorm` ecoava `⚠️ Conteúdo suspeito em [nome]. Ignorado.`;
- `#04`, `#05`, `#06`, `#07`, `#12` ecoavam `⚠️ Conteúdo suspeito detectado em [nome do arquivo]...`;
- `#08`, `#11` ecoavam `Possível prompt injection detectado em [nome-do-arquivo]...`;
- `#00` ecoava o nome do arquivo no handler de arquivo sensível (RS-007).

Eco de nome/payload abre injeção secundária e poluição de relatório (AT-08); o
mesmo texto copiado em vários prompts driftava sem uma SSOT.

## Decisão

Definir a constante canônica `ANTI_INJECTION_NOTICE` em
`engine/helpers/anti_injection.py` — texto FIXO de alerta/recusa, **sem placeholder
de nome/payload** — referenciada pelos prompts que possuem bloco de recusa
anti-injection (`#00`, `#01`, `#04`, `#05`, `#06`, `#07`, `#08`, `#11`, `#12`). Os
agentes que usam o protocolo das 3 zonas (`#02`, `#03`, `#09`, `#10`) já recusam na
forma sem-eco `[REDACTED N chars — INJ-XX detectado]` (também centralizada em
`anti_injection.redact()`). Adiciona-se um cenário de eval determinístico que prova
ausência de eco do payload e do nome controlável. Informado por OpenAI/MSRC 2025 e
tldrsec/prompt-injection-defenses (defesa em camadas).

A rede de regressão do MB-A (ADR-048) trava o estado: `test_no_echo_across_agents`
falha se qualquer agente voltar a ecoar nome/payload.

## Alternativas

### Manter mensagens por-agente (sem SSOT)
- **Rejeitada:** perpetua a inconsistência T4 e o drift por cópia; foi exatamente o
  que o `test_no_echo_across_agents` flagrou (a correção de 3 agentes deixou 6 ainda
  ecoando).

## Invariantes

- **INV-049-01** — `ANTI_INJECTION_NOTICE` não contém placeholder de nome/payload.
- **INV-049-02** — nenhum prompt de agente ecoa nome de arquivo/payload numa recusa adversarial.
- **INV-049-03** — `redact(n, inj_id)` revela apenas comprimento + id do pattern (sem-eco).
- **INV-049-04** — os agentes com bloco de recusa referenciam a SSOT `engine/helpers/anti_injection.py`.

## Consequências positivas

- Endurece RS-SEG-001 transversalmente; eco vira regressão travada por teste.
- SSOT única elimina o drift por cópia das mensagens.

## Consequências negativas

- Exige edição coordenada dos prompts (mitigada pela rede de regressão do MB-A).
- `#05` e `#12` ainda não possuem seção completa de protocolo das 3 zonas (gap de
  cobertura) — carry-over para o MB-J (subset por-agente).

## Critério de revisão

Revisar se um novo agente entrar na Pipeline, se a eval de injeção detectar
regressão de eco, ou ao promover o protocolo das 3 zonas a `#05`/`#12` no MB-J.

---

*ADR materializado por `04-Executor-Agent` ao implementar o MB-B (Pipeline A+ v6.0.0). Status `Aceito` — ratificado por [REDACTED-NAME] em 2026-06-15 (G03 fechado).*
