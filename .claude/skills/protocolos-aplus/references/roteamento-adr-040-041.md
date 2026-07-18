# ROTEAMENTO DE OUTPUTS POR FASE (ADR-040) + SAFELOG CROSS-PROJETO (ADR-041)

> SSOT de roteamento (R-07 / ADR-040). Texto normativo vive somente aqui
> (REL-04.1); subagents citam este arquivo.

## Artefatos-de-fase (ADR-040 — INVIOLÁVEL)

TODO artefato-de-fase e o handoff JSON da transição são gravados em
`_paths.phase_dir(slug, "<fase-id>")` — ou seja,
`<slug>/History-<slug>/<NN-Nome>-<slug>/` — **NUNCA** na raiz plana
`<projeto>/`.

```python
from helpers._paths import phase_dir, safelog_dir
this_dir = phase_dir(slug, "<fase-id>")  # destino do artefato + handoff desta fase
```

- O `slug` é validado (regex `^[a-z0-9-]+$`, ADR-008) ANTES de compor o path —
  anti path-traversal (RS-RT-001).
- `phase_dir` é resolver PURO (não cria diretório); o scaffold é criado uma
  única vez por `ensure_project_scaffold(slug)`.
- Artefatos de fases v5 (projetos pré-v6) são lidos via resolver LEGADO
  só-leitura (ADR-069) — nunca renumere nem reescreva pastas históricas.

## O que NÃO roteia por fase

- **CROSS-PROJETO** (destino fixo no workspace): `memory/` (via helpers de
  memória) e o SafeLog (abaixo).
- **Código-fonte/entregável de produto** (vive no repo do produto): `tests/`,
  `pytest.ini`, `conftest.py`, código-fonte.

## SafeLog (ADR-006 + ADR-041)

Telemetria de execução SEMPRE em `_paths.safelog_dir()/safelog.jsonl`
(engine/ — cross-projeto), NUNCA na pasta do projeto:

```python
from helpers.safelog import log_execution
from helpers import _paths
log_execution(run_id=<run_id do context-[slug].md>,
              agent_name="<fase-id>",
              phase="F0X", step="<descritor curto, sem newline>",
              status="start",  # e "success"/"failure"/"skip" no fim da fase
              project_path=_paths.safelog_dir())  # CROSS-PROJETO (ADR-041)
```

Regras:
- `run_id` vem do passaporte `context-[slug].md`; se ausente, gere UUID4 e
  atualize o passaporte.
- SafeLog é best-effort (R-01): falha do helper emite `RuntimeWarning` e NUNCA
  bloqueia a pipeline.
- **NUNCA passe** `prompt_content`, `output_text`, `api_key`, `secret`,
  `password`, `*_token` ou `credential` como kwarg — `SafeLogEntry` rejeita
  (anti-leak ADR-006).
- Em falha de gate, use `error_code` canônico de `helpers._error_codes.ErrorCode`.
