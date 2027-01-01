"""Rule routing and the ask chain on questions that do not need an LLM."""
from __future__ import annotations

from ask import ask
from route import find_airport, find_periods, load_airports, load_indicators, route, 单值


def test_find_periods_reads_explicit_quarter(con):
    found = find_periods(con, "2025Q4 上海浦东综合得分")
    assert "2025Q4" in found["值"]


def test_find_airport_resolves_full_name(con):
    airports = load_airports(con)
    name = 单值(find_airport(con, "上海浦东国际机场综合得分", airports))
    assert name == "上海浦东国际机场"


def test_route_sends_score_question_to_sql(con):
    airports = load_airports(con)
    indicators = load_indicators(con)
    where, _flag, _why = route(
        con, "2025Q4上海浦东国际机场综合得分是多少", airports, indicators
    )
    assert where == "SQL"


def test_ask_sql_score_has_source(con):
    airports = load_airports(con)
    indicators = load_indicators(con)
    result = ask(con, "2025Q4上海浦东国际机场综合得分是多少", airports, indicators)
    assert result["去向"] == "SQL"
    assert any("4.23" in str(line) for line in result["答案"])
    assert result["来源"]
    assert any("PDF" in str(src) for src in result["来源"])


def test_ask_refuses_unknown_metric(con):
    airports = load_airports(con)
    indicators = load_indicators(con)
    result = ask(con, "2025Q4上海浦东国际机场的靠桥率排名第几", airports, indicators)
    assert result["去向"] == "拒答"
    assert any("靠桥率" in str(line) for line in result["答案"])


def test_ask_refuses_unknown_airport(con):
    airports = load_airports(con)
    indicators = load_indicators(con)
    result = ask(con, "2025Q4合肥骆岗机场综合得分是多少", airports, indicators)
    assert result["去向"] == "拒答"
    assert any("合肥骆岗" in str(line) for line in result["答案"])


def test_ask_sample_size(con):
    airports = load_airports(con)
    indicators = load_indicators(con)
    result = ask(con, "2025Q4 的样本量是多少", airports, indicators)
    assert result["去向"] == "SQL"
    joined = " ".join(str(line) for line in result["答案"])
    assert "889,332" in joined or "889332" in joined
