# -*- coding: utf-8 -*-
"""SQLite connection helper.

SQLite leaves foreign-key checks off by default. A connection that forgets
`PRAGMA foreign_keys = ON` will silently accept rows the schema meant to
reject. Every connection opened through this helper turns the pragma on.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from paths import DB


def connect(
    path: Path | str | None = None,
    *,
    check_same_thread: bool = True,
) -> sqlite3.Connection:
    """Open the knowledge-base database with foreign keys enforced."""
    target = Path(path) if path is not None else Path(DB)
    con = sqlite3.connect(str(target), check_same_thread=check_same_thread)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def temp_path(dest: Path | str | None = None) -> Path:
    """Sibling temp file used for an atomic rebuild of dest."""
    target = Path(dest) if dest is not None else Path(DB)
    return target.with_name(target.name + ".tmp")


def replace_atomic(tmp: Path | str, dest: Path | str | None = None) -> Path:
    """Swap a finished temp database into place. Same-directory replace is atomic."""
    target = Path(dest) if dest is not None else Path(DB)
    os.replace(str(tmp), str(target))
    return target
