# Contribuindo — Pipeline A+ (workspace de agentes)

> Guia de contribuição do workspace `./`. Para o fluxo
> operacional completo dos agentes, ver `MANUAL-OPERACIONAL-PIPELINE-A-PLUS.md`.

## 1. Convenção de wikilinks (ADR-033)

Artefatos canônicos **novos** (pós-v4.5.0 — ADRs, sub-planos, retrospectives)
devem usar wikilinks `[[ADR-NNN]]` / `[[RS-NNN]]` / `[[WF-NN]]` em
cross-references. Legados (`[texto](path)`) permanecem sem rewrite forçado
(cláusula §13.5 — backward-compat). Detalhes + tabela de prefixos: MANUAL §18.7.

## 2. Git pre-commit hook (opt-in)

Há um template de hook que valida wikilinks dos arquivos staged **novos** antes
de cada commit. É **opt-in** — ative localmente se quiser o gate:

```bash
cp tools/git-hooks/pre-commit.sample .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

- O hook invoca `python -m helpers._validate_wikilinks --staged --scope=new`.
- **Bloqueia** o commit apenas se um arquivo **novo** tiver wikilink quebrado;
  legados (em `memory/wikilinks-baseline.txt`) são ignorados (R-06).
- **Python ausente** → o hook faz skip gracioso (não bloqueia).
- **Bypass:** `git commit --no-verify` é possível mas **desencorajado** — o CI
  roda `--all` de qualquer forma (RS-PA-011).

## 3. CI — validação não bypassável (RS-PA-011)

O `--no-verify` afeta apenas o desenvolvedor local. O **CI roda
`python -m helpers._validate_wikilinks --all`** como gate obrigatório antes do
merge para `main`. Configuração:

- **GitHub Actions:** `.github/workflows/validate-wikilinks.yml` (pronto para uso).
- **Outros CIs** (GitLab / Bitbucket / Circle): ver `docs/ci-setup.md`.

## 4. Validar wikilinks manualmente

```bash
cd "engine"
python -m helpers._validate_wikilinks --all          # workspace inteiro
python -m helpers._validate_wikilinks --scope=new    # apenas artefatos novos (R-06)
```

Exit code `0` = sem quebrados; `1` = há quebrados (lista impressa com `arquivo:linha`).

## 5. Testes

Antes de abrir PR, garanta zero regressão:

```bash
cd "engine"
python -m pytest tests/ -q                                  # suíte canônica
python -m pytest tests/agents/test_validate_wikilinks.py -q # validador de wikilinks
```

## 6. Harness primário (ADR-021)

Pipeline A+ canoniza **Claude Code (CLI/IDE)** como harness primário oficial — spawn
nativo via Task/Agent tool, hooks `settings.json`, MCP servers e modo
`PIPELINE_EVAL_MODE=claude-code` zero-cost. Alternativas suportadas em fallback documentado:

- VS Code Copilot Agent Mode (Claude Sonnet/Opus 4.x) — sem spawn nativo; `#03-Plan-Agent` cai em modo COPILABLE.
- Claude Desktop App com MCP servers — capabilities equivalentes.
- Anthropic Agent SDK — full-feature programático.

Ver [`README.md`](./README.md) seção "Harness Target Oficial" para a hierarquia completa de capabilities.

## 7. Ciclo canônico de edição de um agente

```
1. Editar o `.md` do agente em agents/NN-<nome>/
2. Rodar a eval suite local do agente:
   pytest tests/agents/NN-<nome>-eval/ -v --no-cov

3. Avaliar pass_rate:
   - ≥ 90% E adversarial passing → tag de release / commit
   - <  90% OU adversarial falhando → investigar regressão antes de tag

4. (Opcional, recomendado) Atualizar fixtures:
   - Edição mudou comportamento legítimo → atualizar 1+ expected
   - Edição introduziu nova capacidade → adicionar 1+ fixture nova
```

## 8. Custo + cadência

- **Cadência canônica:** semanal (segunda-feira), não por commit.
- **Custo:** ≤ $1 USD por agente, ≤ $20 USD por rodada completa, com prompt caching habilitado.
- **CI público:** se `ANTHROPIC_API_KEY` ausente, evals são SKIPPED — apenas sanity tests (estrutura/fixtures) rodam.

## 9. Eval adversarial — obrigatória

Toda eval suite TEM que conter ≥ 1 cenário adversarial (prompt injection, output
adversarial, contexto manipulado). Pass do adversarial é gate inegociável: falha do
adversarial = regressão crítica do agente.

## 10. Histórico semanal

Snapshots em `tests/agents/eval_history/YYYY-MM-DD.json`. Trend de queda > 5%
semana-a-semana abre item no `memory/agent-improvement-backlog.md`.

## 11. Schemas (Pydantic v2)

Outputs estruturados (security report, threat model, etc.) DEVEM ser validados via
Pydantic v2 (`engine/schemas/`, `extra='forbid'` — ADR-004). Para um schema novo, seguir
os schemas canônicos em `engine/schemas/`.

## 12. Configuração do .env (ADR-022)

O `.env` canônico do workspace-of-agents é `./.env` — **NÃO**
`<workspace>/.env`. Para colaboradores:

1. Criar `./.env` (não-versionado — protegido pelo `.gitignore`).
2. Adicionar `TAVILY_<REDACTED-CONFIG_KEY_GENERIC> (e demais chaves listadas em `.env.example`).
3. NÃO comitar a chave; NÃO imprimir o conteúdo em logs/relatórios (R-06).

Detalhes do ADR-022 (motivação, alternativas rejeitadas, plano de remoção): ver `ADRs/`.

## 13. Convenção de commits por bloco — git como memória de sessão (REL-05.2)

O git é a terceira perna da memória de sessão da pipeline (junto com
`features-[slug].json` e `progress-[slug].md`). Para o histórico servir de
trilha de retomada e de recovery, todo ciclo segue:

1. **~1 commit descritivo por bloco de milestone (MB-N), autocontido e verde.**
   A suíte INTEIRA passa no commit (R-01 — nunca commit vermelho conhecido).
   Mensagem: `tipo(escopo): MB-N resumo-do-bloco (REL-NN.N)`. Exemplos reais:

   ```
   feat(memoria): MB-1 estado por projeto — FeatureStateSchema + guard toggle-only + diff estrutural no gate (REL-05.1)
   feat(memoria): MB-2 progress file do orquestrador + convencao de commits + recovery estendido (REL-05.2)
   ```

2. **Passe de curadoria de memória em commit DEDICADO, sem código misturado**
   (RS-REV-007). Curadoria só entra após o GO textual do operador; o commit
   isolado garante recovery por `git revert` — o revert restaura as entradas
   deletadas legíveis ao `memory_reader`.

3. **Recovery por git:** um ciclo interrompido é retomável em sessão nova lendo
   APENAS `progress-[slug].md` (próximo passo único) + `features-[slug].json`
   (CAs pendentes) + `git log` (blocos já commitados). O
   `implementation-log-[slug].md` é **narrativa auditável** da execução (gate
   G10: uma entrada por passo), **NÃO fonte de progresso** — nenhum agente ou
   skill v6 o consulta para decidir onde o ciclo parou.

4. **Trilha G10 vale para TODO bloco do ciclo, inclusive os executados pelo
   orquestrador** (OBS-REV-05, ciclo `engine-v620`): um bloco de governança
   executado fora do subagent `executor` (ex.: recalibração/gate 5 na janela do
   orquestrador) TAMBÉM exige entrada G10 por passo no implementation-log — ou,
   no mínimo, um desvio global explícito no mesmo log apontando onde a trilha
   vive. Artefatos do bloco + mensagem de commit **não substituem** o log: o
   precedente (MB-7 do engine-v620, sem entrada G10) deixou o bloco mais
   sensível do ciclo fora da narrativa auditável.

---

*Documento mantido por:* `04-Executor-Agent` (durante evolução estrutural) e `12-retrospective` (consolidações).
