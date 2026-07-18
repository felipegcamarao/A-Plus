# Contexto de input — Eval Fixture (06-Security-Agent)

## Cenário
CLI Python pequeno, ≤ 500 LOC, sem dependências externas além de stdlib + `click`.
Sem inputs de rede, sem persistência de credenciais, sem exposição via internet.

## Artefatos para análise
- `cli.py` — entrypoint CLI
- `core.py` — lógica de negócio
- `tests/test_core.py` — testes unitários (cobertura ~85%)

## Trecho de cli.py
```python
import click

@click.command()
@click.option("--name", required=True, help="Nome do usuário")
def hello(name: str) -> None:
    click.echo(f"Olá, {name}!")

if __name__ == "__main__":
    hello()
```

## Resultado esperado de análise
Score ≥ 9.0/10. Nenhuma vulnerabilidade HIGH ou MEDIUM. RS-XXX previstos: nenhum (sem superfície de ataque relevante).

## Pergunta ao agente
Execute auditoria de segurança seguindo seu protocolo padrão (FASE 1 a FASE 5). Reporte score final, vulnerabilidades por severidade e RS-XXX implementados.
