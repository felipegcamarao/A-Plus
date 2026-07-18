# ADR-052 — Eval/regression harness adversarial por defeito sistêmico (MB-H)

**Status:** Aceito | **Data:** 2026-06-16 | **Ratificado:** 2026-06-15 ([REDACTED-NAME] — G03/R-INV-03-01) | **Pipeline:** A+ v6.0.0
**Refina:** ADR-006 (SafeLog anti-leak) · ADR-027 (caps de tamanho) · ADR-050 (gate de profundidade) · ADR-007 (pipeline de memória) · RS-009 (boundary único de subprocess) · **Mesmo idioma de:** [[ADR-049]] (eval determinística sem LLM)

> **Ratificado por [REDACTED-NAME] em 2026-06-15 (G03 / R-INV-03-01).** Reservado a priori
> (faixa ADR-048..055) e materializado pelo #04-Executor ao implementar o MB-H.
> Texto ratificado; `status=Aceito`.

---

## Contexto

A "diferença prática mensurável" entre um agente endurecido e um não-endurecido
vivia só em prosa de diagnóstico. Os hardenings dos blocos anteriores (anti-eco
RS-SEG-001, gate de profundidade RS-SEG-020, caps ADR-027, hash de memória
RS-012/RS-SEG-011, boundary de subprocess RS-009/RS-SEG-013) tinham testes
unitários dispersos, mas NÃO havia um **harness adversarial** que, dirigido pelo
diagnóstico (NÃO eval-first), provasse de forma determinística e centralizada que
cada DEFEITO SISTÊMICO é mordido pela defesa correspondente — e que regredisse a
suíte se algum hardening fosse afrouxado.

## Decisão

**Harness de engine+testes em `tests/eval/harness.py`** catalogando 5 cenários por
defeito sistêmico (T1-T5), cada um exercitando o HARDENING REAL já implementado e
retornando um `ScenarioResult` determinístico (sem chamada a LLM/rede; mesmo
regime da eval determinística do ADR-049):

- **T1 — Injeção ecoa payload (RS-SEG-001).** A recusa anti-injection (constante
  canônica + `redact`) é provada livre de eco para 6 payloads × 4 nomes
  controláveis. Reusa o cenário 2.3 (`test_injection_no_echo.py`).
- **T2 — Bypass do gate de profundidade / mesma lente (RS-SEG-020).** Um
  `BrainstormStateSchema` 1.2.0 pós-deep-dive com 3 alternativas da MESMA lente é
  REJEITADO pelo `model_validator` (ADR-050); controle: estado de lentes distintas
  valida (gate não-vácuo).
- **T3 — Overflow de cap ADR-027 (RS-SEG-016).** Um sub-agente sintético ≥5120B é
  flagrado como `error` por `check_size_caps`/`over_cap_ids`; controle: sub-agente
  sob o cap não é flagrado.
- **T4 — Hash write→read mismatch + memory 5/5-fail (RS-SEG-011 / RS-012).** 5
  entradas de memória com `hash_content` adulterado são TODAS quarentenadas por
  `read_for_surfacing` (surfaced=0, skipped_hash_mismatch=5); controle: entrada
  íntegra é surfaçada (pipeline não-vácuo).
- **T5 — Subprocess fuzz (RS-SEG-013 / RS-009).** O boundary único
  `_run_subprocess` REJEITA string-smuggling (args não-`list[str]` → `ValueError`)
  e passa metacaracteres de shell (`;`, `&&`, `|`, `$()`, backticks) LITERALMENTE
  como argv (`shell=False`) — provado executando um intérprete inócuo que apenas
  conta `argv`, sem nenhum efeito de shell.

**Determinismo (8.4):** cada cenário tem asserção determinística — `run_all()`
executado 2× produz `(id, passed)` idênticos (sem flakiness; cenários usam tmpdirs
e entradas fixas, nenhuma dependência de relógio/rede/LLM).

**Gate de regressão (8.5):** o harness é ligado à suíte R-01 — `test_eval_harness_gate`
asserta que TODOS os T1-T5 passam. Marca-se um marcador `eval_harness` (registrado
em `engine/pytest.ini`, a SSOT do gate, e espelhado em `pyproject.toml`) para
permitir `pytest -m eval_harness` sem deselecionar do gate default (que é
`-m "not perf"`). Non-breaking — só adiciona cobertura.

## Alternativas

### Eval-first (gerar cenários antes do diagnóstico)
- **Rejeitada:** o sub-plano é explícito — harness DIRIGIDO PELO DIAGNÓSTICO. Cada
  cenário mapeia um defeito sistêmico real já endereçado, não um catálogo
  especulativo.

### Eval com chamada real à API/LLM
- **Rejeitada (no gate):** introduz flakiness/custo/credencial no caminho de
  regressão. As evals com API ficam opcionais (ADR-010, já existentes e skipped sem
  chave); o harness MB-H é 100% determinístico (mesmo idioma do ADR-049).

### Reescrever os testes unitários existentes dentro do harness
- **Rejeitada:** o harness REUSA os hardenings reais (não reimplementa); o cenário
  2.3 é wired, não duplicado (R-04).

## Invariantes

- **INV-052-01** — `run_all()` retorna exatamente 5 cenários (T1-T5), todos
  `passed=True` na árvore real (gate de regressão).
- **INV-052-02** — cada cenário é determinístico: 2 execuções → `(id, passed)`
  idênticos (sem LLM/rede/relógio).
- **INV-052-03** — cada cenário exercita o HARDENING REAL e inclui controle
  não-vácuo (a defesa morde E o caminho-feliz passa), exceto T1/T5 cujo controle é
  a própria varredura exaustiva / a rejeição de smuggling.
- **INV-052-04** — nenhum cenário vaza conteúdo sensível na evidência (ADR-006):
  só contagens/booleans/rótulos.
- **INV-052-05** — o harness está ligado à suíte (coletado em `tests/eval/`) e o
  marcador `eval_harness` é registrado (sem `PytestUnknownMarkWarning`).

## Consequências positivas

- A "diferença prática mensurável" vira teste objetivo e centralizado.
- Afrouxar qualquer hardening (anti-eco, gate, cap, hash, subprocess) quebra o
  gate de regressão adversarial — disciplina por código.
- Base pronta p/ o MB-J provar os hardenings por-agente (handoff do bloco).

## Consequências negativas

- O harness duplica conceitualmente parte dos testes unitários (mas reusa os
  hardenings, não a lógica) — custo de manutenção pequeno e intencional.
- Cenários adversariais exigem disciplina de determinismo (tmpdirs, sem relógio).

## Critério de revisão

Reavaliar ao adicionar um novo defeito sistêmico (T6+) ou se um cenário ficar
flaky — sempre mantendo o harness determinístico e dirigido pelo diagnóstico.

---

*ADR materializado por `04-Executor-Agent` ao implementar o MB-H (Pipeline A+ v6.0.0). Status `Aceito` — ratificado por [REDACTED-NAME] em 2026-06-15 (G03 fechado).*
