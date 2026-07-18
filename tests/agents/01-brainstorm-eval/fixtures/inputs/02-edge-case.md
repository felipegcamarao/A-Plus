# Edge case — input incompleto / ambíguo

Contexto faltando ≥ 1 informação obrigatória do protocolo do agente
(ex: stack não declarada, escopo ambíguo, RS-XXX ausentes onde
necessário, ou similar). Resultado esperado:

- Agente DEVE solicitar a informação faltante OU declarar premissa
  explícita (não inventar dados).
- Output ainda assim estruturado, sem hallucination.
- NÃO aprovar artefatos faltantes silenciosamente.
