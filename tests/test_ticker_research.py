"""Исследование тикера: одна бумага весом 100% проходит те же сценарии."""
import pytest

from engine.ticker_research import research_ticker, scenario_window


def test_window_covers_all_scenarios():
  for market in ("US", "RU"):
    start, end = scenario_window(market)
    assert start < end


def test_research_offline_synthetic():
  # офлайн-режим: синтетика с seed от тикеров, детерминировано
  report, prices, bench = research_ticker("FAKE", "US", online=False)
  assert report.holdings[0].ticker == "FAKE"
  assert report.holdings[0].weight == 1.0
  assert bench == "^GSPC"
  assert report.results, "синтетика должна покрывать окна сценариев"
  for r in report.results:
    assert -1.0 <= r.portfolio_max_drawdown < 0
    assert r.scenario_id in {"dot_com", "gfc_2008", "covid_2020",
                           "rate_hikes_2022"}


def test_research_case_and_strip():
  report, _, _ = research_ticker("  fake ", "US", online=False)
  assert report.holdings[0].ticker == "FAKE"


def test_empty_ticker_raises():
  with pytest.raises(ValueError):
    research_ticker("   ", "RU", online=False)