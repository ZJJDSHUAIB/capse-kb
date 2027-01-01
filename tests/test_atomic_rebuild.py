"""Atomic rebuild must leave the previous database intact on failure."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from paths import DB


def _digest(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def test_build_db_failure_preserves_existing_db(knowledge_base, monkeypatch):
    import build_db

    db_path = Path(knowledge_base)
    before = _digest(db_path)

    def boom(*_args, **_kwargs):
        raise RuntimeError("simulated mid-build failure")

    monkeypatch.setattr(build_db, "read_csv", boom)
    with pytest.raises(RuntimeError, match="simulated mid-build failure"):
        build_db.build()

    assert db_path.exists()
    assert _digest(db_path) == before
    tmp = db_path.with_name(db_path.name + ".tmp")
    assert not tmp.exists()


def test_build_search_failure_preserves_existing_db(knowledge_base, monkeypatch):
    import build_search

    db_path = Path(knowledge_base)
    before = _digest(db_path)

    def boom(*_args, **_kwargs):
        raise RuntimeError("simulated search rebuild failure")

    original_open = open

    def guarded_open(file, *args, **kwargs):
        if str(file).endswith("capse_chunks.jsonl"):
            raise RuntimeError("simulated search rebuild failure")
        return original_open(file, *args, **kwargs)

    monkeypatch.setattr("builtins.open", guarded_open)
    with pytest.raises(RuntimeError, match="simulated search rebuild failure"):
        build_search.build()

    assert db_path.exists()
    assert _digest(db_path) == before
    tmp = db_path.with_name(db_path.name + ".tmp")
    assert not tmp.exists()
