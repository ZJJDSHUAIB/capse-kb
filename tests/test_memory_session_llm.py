"""Session memory, archive round-trip, and LLM key guards."""
from __future__ import annotations

import os

import pytest

from agent_memory import 会话
from llm import LLMError, chat
from 会话存档 import 存盘


def test_session_export_round_trip():
    original = 会话(None)
    original.期次 = ["2025Q4"]
    original.机场 = "上海浦东国际机场"
    original.指标 = "综合得分"
    original.上一轮动作 = ["查表"]
    original.轮次 = 3
    original.上一轮有实体 = True
    restored = 会话.从(original.导出(), None)
    assert restored.期次 == original.期次
    assert restored.机场 == original.机场
    assert restored is not original


def test_archive_isolates_sessions(tmp_path):
    store = 存盘(tmp_path / "sessions.db")
    try:
        assert store.取("missing") is None
        first = 会话(None)
        first.期次 = ["2025Q4"]
        store.存("a", first.导出())
        second = 会话(None)
        second.期次 = ["2023Q3"]
        store.存("b", second.导出())
        assert store.取("a")["期次"] == ["2025Q4"]
        assert store.取("b")["期次"] == ["2023Q3"]
    finally:
        store.con.close()


def test_llm_rejects_missing_key(monkeypatch):
    monkeypatch.delenv("CAPSE_LLM_KEY", raising=False)
    monkeypatch.setattr("llm.llm_key", lambda: None)
    with pytest.raises(LLMError, match="CAPSE_LLM_KEY"):
        chat("只回一个字")


def test_llm_rejects_non_ascii_placeholder(monkeypatch):
    secret = "密钥LEAKTEST值XYZ987"
    monkeypatch.setattr("llm.llm_key", lambda: secret)
    with pytest.raises(LLMError, match="非 ASCII") as caught:
        chat("只回一个字")
    message = str(caught.value)
    assert secret not in message
    for size in range(4, len(secret) + 1):
        for start in range(0, len(secret) - size + 1):
            assert secret[start:start + size] not in message


def test_placeholder_in_example_env_is_ascii():
    from paths import ROOT

    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("CAPSE_LLM_KEY="):
            assert line.split("=", 1)[1].isascii()
            return
    raise AssertionError(".env.example is missing CAPSE_LLM_KEY")
