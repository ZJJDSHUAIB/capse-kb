# -*- coding: utf-8 -*-
"""Shared startup helpers for scripts under tools/.

Every CLI used to repeat two chores:
  1. put tools/ on sys.path so sibling imports work
  2. wrap stdout as UTF-8

This module is the single place for those chores. Existing scripts keep
working without it; new code and tests should call setup().
"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def ensure_tools_path() -> Path:
    """Put tools/ at the front of sys.path if it is not already there."""
    path = str(TOOLS)
    if path not in sys.path:
        sys.path.insert(0, path)
    return TOOLS


def utf8_stdout() -> None:
    """Make stdout UTF-8 when the interpreter still uses a legacy wrapper."""
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        try:
            reconfigure(encoding="utf-8")
        except Exception:
            pass


def setup() -> Path:
    """Prepare imports and console encoding. Returns the tools directory."""
    ensure_tools_path()
    utf8_stdout()
    return TOOLS
