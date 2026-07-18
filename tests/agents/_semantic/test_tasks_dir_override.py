"""REL-04.8 C13 — ponto de extensão do diretório de tarefas (paridade v6).

Prova que o harness semântico pode apontar para as tarefas v6 sem alterar o
baseline v5 (o gate de baseline continua idêntico). Habilita a comparação
pass-rate v6 ≥ baseline v5 (condição de release) usando a MESMA rubrica/judge.
"""
from __future__ import annotations

import json

from . import judge_runner as jr


def test_default_tasks_dir_is_v5_baseline(monkeypatch):
    monkeypatch.delenv("PIPELINE_SEMANTIC_TASKS_DIR", raising=False)
    assert jr.tasks_dir() == jr.TASKS_DIR
    # baseline v5 carrega as 24 tarefas versionadas
    assert len(jr.load_tasks()) == 24


def test_env_override_points_at_alternate_dir(tmp_path, monkeypatch):
    alt = tmp_path / "tasks-v6"
    alt.mkdir()
    (alt / "piloto.json").write_text(json.dumps([{
        "task_id": "v6-spec-001",
        "phase": "spec",
        "dimensao": "produto",
        "source_project": "piloto-c3",
        "input_source": "context",
        "output_source": "escopo",
        "input_excerpt": "x" * 250,
        "output_excerpt": "y" * 250,
        "expectativa": "escopo por versão",
        "pipeline_version": "v6.0.0",
    }]), encoding="utf-8")
    monkeypatch.setenv("PIPELINE_SEMANTIC_TASKS_DIR", str(alt))
    assert jr.tasks_dir() == alt
    tasks = jr.load_tasks()
    assert len(tasks) == 1 and tasks[0]["task_id"] == "v6-spec-001"


def test_explicit_directory_arg_overrides_env(tmp_path, monkeypatch):
    monkeypatch.setenv("PIPELINE_SEMANTIC_TASKS_DIR", str(tmp_path / "ignorado"))
    other = tmp_path / "explicito"
    other.mkdir()
    (other / "t.json").write_text(json.dumps({
        "task_id": "explicito-1", "phase": "verify", "dimensao": "qualidade",
        "source_project": "p", "input_source": "a", "output_source": "b",
        "input_excerpt": "i" * 250, "output_excerpt": "o" * 250,
        "expectativa": "e", "pipeline_version": "v6.0.0",
    }), encoding="utf-8")
    tasks = jr.load_tasks(directory=other)
    assert [t["task_id"] for t in tasks] == ["explicito-1"]
