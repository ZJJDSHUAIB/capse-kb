"""Paths, config loading, and SQLite connection defaults."""
from __future__ import annotations

import os
from pathlib import Path

import config
import db
from paths import DATA, DB, DOCS, PROCESSED, ROOT


def test_root_is_repository_root():
    assert (ROOT / "tools" / "paths.py").is_file()
    assert DATA == (ROOT / "data").resolve() or DATA.name == "data"
    assert PROCESSED == DATA / "processed"
    assert DOCS == ROOT / "docs"
    assert DB == PROCESSED / "capse.db"


def test_load_env_does_not_override_existing(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("CAPSE_LLM_MODEL=from-file\n", encoding="utf-8")
    monkeypatch.setenv("CAPSE_LLM_MODEL", "from-process")
    config.load_env(env_file)
    assert os.environ["CAPSE_LLM_MODEL"] == "from-process"


def test_load_env_sets_missing_keys(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("CAPSE_TEST_ONLY=hello\n# comment\n\n", encoding="utf-8")
    monkeypatch.delenv("CAPSE_TEST_ONLY", raising=False)
    config.load_env(env_file)
    assert os.environ["CAPSE_TEST_ONLY"] == "hello"


def test_connect_enables_foreign_keys(con):
    enabled = con.execute("PRAGMA foreign_keys").fetchone()[0]
    assert enabled == 1


def test_connect_rejects_orphan_score(con):
    import sqlite3

    try:
        con.execute(
            "INSERT INTO 综合得分(期次,机场,得分) VALUES ('2099Q1','某机场',4.0)"
        )
        con.rollback()
        raise AssertionError("foreign key should have rejected the insert")
    except sqlite3.IntegrityError:
        con.rollback()
