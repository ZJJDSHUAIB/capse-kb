"""Shared fixtures: tools/ on sys.path, and a built knowledge base."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from paths import DB  # noqa: E402


def _build_kb() -> None:
    subprocess.check_call([sys.executable, str(TOOLS / "build_db.py")], cwd=ROOT)
    subprocess.check_call([sys.executable, str(TOOLS / "build_search.py")], cwd=ROOT)


@pytest.fixture(scope="session", autouse=True)
def knowledge_base():
    """Build capse.db once per test session if the derived file is missing."""
    if not Path(DB).exists():
        _build_kb()
    return Path(DB)


@pytest.fixture
def con(knowledge_base):
    from db import connect

    connection = connect(knowledge_base)
    try:
        yield connection
    finally:
        connection.close()
