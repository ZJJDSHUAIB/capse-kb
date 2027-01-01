# -*- coding: utf-8 -*-
"""SQLite connection helper.

SQLite leaves foreign-key checks off by default. A connection that forgets
`PRAGMA foreign_keys = ON` will silently accept rows the schema meant to
reject. Every connection opened through this helper turns the pragma on.
"""
from __future__ import annotations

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
