# Calibração do judge (gate humano R-03 — ADR-068)

`anchors.json` guarda os **vereditos-âncora do operador**: para cada
`task_id`, `{"passed": true|false, "nota": "<opcional>"}`. O arquivo é criado
SOMENTE a partir da resposta textual do operador no gate R-03 (recomendação de
agente ≠ decisão). Com âncoras presentes, a suíte exige concordância
judge×operador ≥ 80% (`test_pass_rate_semantico_e_calibracao`).
