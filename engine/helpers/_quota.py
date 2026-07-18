#!/usr/bin/env python3
"""_quota.py — telemetria atômica de quota Tavily/DDG (RS-021).

`quota.json` é a fonte de verdade. Todas as escritas usam tempfile +
`os.replace` para garantir atomicidade no NTFS (Windows).

Reset mensal automático: ao detectar mudança no campo `month`, zera
`tavily_calls` e `duckduckgo_calls`, atualiza `last_reset`.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_QUOTA_PATH = Path(__file__).parent / "sentinel-memory" / "quota.json"
TAVILY_THRESHOLD_DEFAULT = 800
TAVILY_MAX = 1000
DDG_DAILY_CAP = 50


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _today_key(dt: datetime | None = None) -> str:
    return (dt or _now_utc()).strftime("%Y-%m-%d")


def _load(path: Path) -> dict:
    if not path.exists():
        return {
            "month": _now_utc().strftime("%Y-%m"),
            "tavily_calls": 0,
            "duckduckgo_calls": 0,
            "last_reset": _now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tavily_threshold_alert": TAVILY_THRESHOLD_DEFAULT,
        }
    return json.loads(path.read_text(encoding="utf-8"))


def _save_atomic(path: Path, data: dict) -> None:
    """Atomic write: tempfile + os.replace (NTFS-safe)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        prefix=path.stem + "_", suffix=".tmp", dir=path.parent
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
        raise


def _ensure_month_reset(data: dict, now: datetime | None = None) -> dict:
    now = now or _now_utc()
    current = now.strftime("%Y-%m")
    if data.get("month") != current:
        data["month"] = current
        data["tavily_calls"] = 0
        data["duckduckgo_calls"] = 0
        data["last_reset"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        # Daily counter zera com o mês — para DDG day cap usamos campo separado
    return data


def _ensure_day_counter(data: dict, now: datetime | None = None) -> dict:
    """Mantém contador diário separado para DDG (cap de 50/dia)."""
    now = now or _now_utc()
    today = _today_key(now)
    if data.get("ddg_today_date") != today:
        data["ddg_today_date"] = today
        data["ddg_today_calls"] = 0
    return data


def increment_quota(engine: str, path: Path | None = None) -> dict:
    """RS-021: incrementa o contador atomicamente."""
    if engine not in {"tavily", "duckduckgo"}:
        raise ValueError(f"_quota: engine invalido: {engine!r}")
    p = path or DEFAULT_QUOTA_PATH
    data = _load(p)
    data = _ensure_month_reset(data)
    data = _ensure_day_counter(data)
    if engine == "tavily":
        data["tavily_calls"] = int(data.get("tavily_calls", 0)) + 1
    else:
        data["duckduckgo_calls"] = int(data.get("duckduckgo_calls", 0)) + 1
        data["ddg_today_calls"] = int(data.get("ddg_today_calls", 0)) + 1
    _save_atomic(p, data)
    return data


def get_quota(
    engine: str, today: bool = False, path: Path | None = None
) -> int:
    p = path or DEFAULT_QUOTA_PATH
    data = _load(p)
    data = _ensure_month_reset(data)
    data = _ensure_day_counter(data)
    if engine == "tavily":
        return int(data.get("tavily_calls", 0))
    if engine == "duckduckgo":
        if today:
            return int(data.get("ddg_today_calls", 0))
        return int(data.get("duckduckgo_calls", 0))
    raise ValueError(f"_quota: engine invalido: {engine!r}")


def quota_warning_message(data: dict) -> str | None:
    """Retorna msg amigável quando tavily_calls >= threshold (default 800)."""
    threshold = int(data.get("tavily_threshold_alert", TAVILY_THRESHOLD_DEFAULT))
    calls = int(data.get("tavily_calls", 0))
    if calls < threshold:
        return None
    pct = int((calls / TAVILY_MAX) * 100)
    return (
        f"⚠️ {pct}% da quota Tavily mensal usada "
        f"({calls}/{TAVILY_MAX})"
    )
