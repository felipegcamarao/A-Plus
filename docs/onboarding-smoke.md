# Onboarding Smoke — Pacote Limpo → Suíte Verde (RS-SUP-001)

> Prova de **distribuibilidade**: a partir de uma cópia LIMPA do pacote (já 0-PII,
> sem `.env` real), instalar as deps fixadas, criar `.env` a partir de `.env.example`
> e rodar a suíte verde. Política de distribuição: `ADR-045`. Workspace auto-contido:
> `ADR-043`. Saneamento DELETE-100: `ADR-044`.

## 1. Pré-requisitos

- **Python ≥ 3.12** (validado em 3.12.10).
- O pacote é **auto-contido** (`ADR-043`): o `.workspace-marker.json` vive na RAIZ do
  pacote; `find_workspace_root()` resolve a partir dele — sem depender de pasta-pai.

## 2. Passos reprodutíveis

```bash
# (1) Ambiente virtual isolado
python -m venv .venv
# Windows:  .venv\Scripts\activate
# POSIX:    source .venv/bin/activate

# (2) Instalar deps FIXADAS (runtime + dev) — supply-chain (RS-SUP-001)
pip install -r requirements.txt -r requirements-dev.txt
#   (equivalente via pyproject:  pip install ".[dev]"  )

# (3) Criar .env a partir do exemplo (NUNCA versione .env real — R-06)
#   Windows:  copy .env.example .env
#   POSIX:    cp .env.example .env
#   Preencha TAVILY_API_KEY (degradação graciosa quando ausente).

# (4) Rodar a suíte (gate R-01) — CWD = engine
cd engine
pytest -c pytest.ini ../tests -q
#   Esperado v6.2.0: suíte VERDE (1265 passed / 21 skipped / 4 deselected, cov ~91%;
#   o gate do pytest exige >= 60%).
#   Os evals (00..12) dão SKIP sem ANTHROPIC_API_KEY/PIPELINE_EVAL_MODE — esperado.
```

## 3. Fitness-functions (validadas no mesmo gate)

A suíte já inclui as fitness-functions executáveis (rodam junto do `pytest` acima):

| Gate | O que prova | Teste/CLI |
|---|---|---|
| **G-a** | canonização de ADR (dangling = ∅) | `tests/test_adr_canonization.py` |
| **zero-poluição** | 0 órfãos / 0 leaks na árvore | `tests/.../test_zero_poluicao.py` |
| **wikilinks** | `[[ADR-NNN]]` resolvem | `python -m helpers._validate_wikilinks --scope=new` (EXIT 0) |
| **G-b (lint)** | sem `[[ADR-NNN]]` bare na prosa | `python -m helpers._validate_wikilinks --lint-bare-adr` (EXIT 0) |
| **paths** | resolvers self-contained | `tests/helpers/test_paths.py` |

CI completo: ver `docs/ci-setup.md` (wikilinks `--all`) + `.github/workflows/ci.yml`
(suíte + fitness-functions).

## 4. Extração para repo NOVO (DEFER-HUMAN)

A extração de `A+ AGENTS` para um repositório NOVO **sem reaproveitar o git history
atual** (que contém histórico de desenvolvimento) é executada pelo operador FORA deste
pacote (`ADR-045`). Sequência recomendada:

```bash
# Numa cópia LIMPA do pacote (já 0-PII), criar histórico do zero:
git init
git add .                 # .gitignore já bloqueia .env/segredos/.venv (RS-SUP-001)
git commit -m "Pipeline A+ v6.2.0 — pacote auto-contido, limpo"
# Rotação da chave Tavily = fora-de-banda (operador).
```

> O `.gitignore` do pacote mescla os padrões fortes de segredo
> (`*.key`/`*.pem`/`*.p12`/`credentials.json`/`secrets.json`/`mcp.json`/`.env`/`.venv/`):
> apenas `.env.example` é versionado.
