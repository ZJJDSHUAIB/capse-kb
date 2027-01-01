# -*- coding: utf-8 -*-
"""Runtime configuration: .env loading and LLM settings.

Secrets stay out of source. Values already present in the process
environment win over .env (setdefault), so CI and containers can inject
keys without editing files.
"""
from __future__ import annotations

import os
from pathlib import Path

from paths import ROOT

ENV_PATH = ROOT / ".env"
DEFAULT_LLM_BASE = "https://api.deepseek.com"
DEFAULT_LLM_MODEL = "deepseek-chat"
LLM_TIMEOUT_SECONDS = 60


def load_env(path: Path | str | None = None) -> None:
    """Load KEY=VALUE lines from .env into os.environ without overriding."""
    env_path = Path(path) if path is not None else ENV_PATH
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def llm_key() -> str | None:
    load_env()
    return os.environ.get("CAPSE_LLM_KEY")


def llm_base() -> str:
    load_env()
    return os.environ.get("CAPSE_LLM_BASE", DEFAULT_LLM_BASE)


def llm_model() -> str:
    load_env()
    return os.environ.get("CAPSE_LLM_MODEL", DEFAULT_LLM_MODEL)
