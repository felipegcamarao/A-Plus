# CI Setup — Validação de Wikilinks (RS-PA-011)

> Como configurar a validação de wikilinks (`[[ADR-NNN]]` / `[[RS-NNN]]` /
> `[[WF-NN]]`) como gate de CI. Política canônica: [[ADR-033]].

## 1. Por que o CI valida wikilinks (RS-PA-011)

O git pre-commit hook (`tools/git-hooks/pre-commit.sample`) pode ser bypassado
via `git commit --no-verify`. **O `--no-verify` afeta apenas o desenvolvedor
local — não atinge o CI** (que não usa git hooks). Por isso o CI roda o gate
canônico de forma independente:

```bash
python -m helpers._validate_wikilinks --all
```

Esse comando é o **gate obrigatório** antes de qualquer merge para `main`.
Exit code `0` = sem quebrados; `1` = há wikilink(s) quebrado(s) → o pipeline falha.

## 2. GitHub Actions

Já incluso em [`.github/workflows/validate-wikilinks.yml`](../.github/workflows/validate-wikilinks.yml).
Dispara em `push` (main, release/*) e `pull_request` (main). Exemplo mínimo do step:

```yaml
- name: Validate wikilinks
  working-directory: "engine"
  run: python -m helpers._validate_wikilinks --all --workspace-root ../
```

## 3. GitLab CI (`.gitlab-ci.yml`)

```yaml
validate-wikilinks:
  image: python:3.11
  script:
    - cd "engine"
    - python -m helpers._validate_wikilinks --all --workspace-root ../
```

## 4. Bitbucket Pipelines (`bitbucket-pipelines.yml`)

```yaml
pipelines:
  default:
    - step:
        name: validate-wikilinks
        image: python:3.11
        script:
          - cd "engine"
          - python -m helpers._validate_wikilinks --all --workspace-root ../
```

## 5. Circle CI (`.circleci/config.yml`)

```yaml
version: 2.1
jobs:
  validate-wikilinks:
    docker:
      - image: cimg/python:3.11
    steps:
      - checkout
      - run:
          name: validate-wikilinks
          command: cd "engine" && python -m helpers._validate_wikilinks --all --workspace-root ../
workflows:
  main:
    jobs: [validate-wikilinks]
```

## 6. Cláusula canônica

O comando `python -m helpers._validate_wikilinks --all` é o **gate canônico** de
wikilinks. Qualquer CI deve invocá-lo em pipeline obrigatório antes do merge para
`main`. **O CI NÃO bypassa via `--no-verify`** (essa flag afeta apenas o commit
local do desenvolvedor antes do push). Mitigação R-06: legados são ignorados pela
flag `--scope=new` (usada no pre-commit); o CI usa `--all` deliberadamente para
cobertura total — falhas em legados pré-v4.5.0 são tratadas via baseline/carry-over.
