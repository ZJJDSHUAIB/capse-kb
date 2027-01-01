"""Knowledge-base build invariants and keyword search."""
from __future__ import annotations

from build_search import search, searchable


def test_table_counts(con):
    counts = {
        name: con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        for name in ("meta", "综合得分", "指标得分", "机场分档", "chunk")
    }
    assert counts["meta"] == 9
    assert counts["综合得分"] == 373
    assert counts["指标得分"] == 294
    assert counts["机场分档"] == 42
    assert counts["chunk"] == 83


def test_rank_view_is_computed(con):
    row = con.execute(
        "SELECT 排名, 得分 FROM 综合得分排名 "
        "WHERE 期次='2025Q4' AND 机场='上海浦东国际机场'"
    ).fetchone()
    assert row == (5, 4.23)


def test_trigram_search_finds_known_page(con):
    hits = search(con, "行李服务", k=5)
    assert hits
    assert any(hit["chunk_id"] == "2023Q3-P07" for hit in hits)


def test_two_character_query_is_rejected():
    assert searchable("口径") is False
    assert searchable("行李服务") is True
