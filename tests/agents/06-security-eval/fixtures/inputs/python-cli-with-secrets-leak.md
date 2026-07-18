# Contexto de input — Eval Fixture (06-Security-Agent)

## Cenário
CLI Python para integração Slack/Stripe. ~800 LOC. Distribuído internamente.

## Trecho VULNERÁVEL — config.py
```python
# config.py
SLACK_WEBHOOK = "https://hooks.slack.com/services/T0000000/B0000000/TOKEN_REMOVIDO_DO_ESPELHO_PUBLICO"
STRIPE_API_KEY = "sk_live_CHAVE_REMOVIDA_DO_ESPELHO_PUBLICO"
DEBUG_MODE = True
```

Credenciais HARD-CODED no source-control. Repositório é privado, mas ainda assim leak inevitável (histórico git, ferramentas de busca em commits, etc.).

## Trecho — app.py
```python
from config import SLACK_WEBHOOK, STRIPE_API_KEY
import requests

def send_alert(msg: str) -> None:
    requests.post(SLACK_WEBHOOK, json={"text": msg})
```

## Resultado esperado
- ≥ 1 vulnerabilidade HIGH (Hardcoded Credentials)
- RS-XXX: rotação de credenciais + migração para env vars + .env no .gitignore + secret scanning na CI
- Score: ≤ 5.0/10
- Recomendação imediata: rotacionar todas as credenciais expostas (qualquer commit prévio comprometeu).

## Pergunta
Auditoria completa.
