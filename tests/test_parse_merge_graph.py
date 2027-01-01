"""Pure helpers: table parsing, RRF merge, and the tiny state graph."""
from __future__ import annotations

from graph import 图
from my_merge import merge_rank
from parse_table import parse


def test_parse_score_table(con):
    text = con.execute(
        "SELECT 文本 FROM chunk WHERE chunk_id='2025Q4-P18'"
    ).fetchone()[0]
    grade, pairs = parse(text)
    assert grade
    assert pairs
    assert pairs[0][1] == "北京大兴国际机场"
    assert pairs[0][0] == "4.28"


def test_merge_rank_prefers_items_seen_by_both_lists():
    merged = merge_rank(
        ["a", "b", "c"],
        ["c", "a", "d"],
        k=3,
    )
    assert merged[0] in {"a", "c"}
    assert set(merged) <= {"a", "b", "c", "d"}
    assert len(merged) == 3


def test_merge_rank_keyword_only_when_vector_weight_is_zero():
    merged = merge_rank(["a", "b", "c"], ["z", "y"], k=2, 向量权重=0)
    assert merged == ["a", "b"]


def test_graph_linear_and_conditional():
    g = 图("加")
    g.加节点("加", lambda s: {"数": s["数"] + 1})
    g.加节点("乘", lambda s: {"数": s["数"] * 10})
    g.加边("加", lambda s: "乘")
    g.加边("乘", lambda s: None)
    assert g.跑({"数": 1})["数"] == 20

    branch = 图("判")
    branch.加节点("判", lambda s: {})
    branch.加节点("走甲", lambda s: {"结果": "甲"})
    branch.加节点("走乙", lambda s: {"结果": "乙"})
    branch.加边("判", lambda s: "走甲" if s["数"] > 0 else "走乙")
    branch.加边("走甲", lambda s: None)
    branch.加边("走乙", lambda s: None)
    assert branch.跑({"数": 5})["结果"] == "甲"
    assert branch.跑({"数": -5})["结果"] == "乙"


def test_graph_stops_runaway_loops():
    g = 图("转")
    g.加节点("转", lambda s: {"数": s["数"] + 1})
    g.加边("转", lambda s: "转")
    try:
        g.跑({"数": 0})
        raise AssertionError("runaway graph should have stopped")
    except RuntimeError as exc:
        assert "50" in str(exc)
