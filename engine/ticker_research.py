"""Исследование одного тикера: стресс-тест бумаги как портфеля из одной
позиции весом 100%.

Та же математика, тот же контракт Report, те же объяснения. Бесплатная фича:
каждый тикер получает разбор по всем сценариям своего рынка. Позже из этих
разборов вырастают статические страницы (SEO-двигатель).
"""
from .core import run_report
from .data import get_benchmark, load_prices
from .models import Holding
from .scenarios import SCENARIOS


def scenario_window(market: str) -> tuple[str, str]:
  """Общее окно данных для рынка: от самого раннего start до самого позднего
  end по всем его сценариям. Качаем ровно столько, сколько нужно."""
  dates = [(s["start"], s["end"]) for s in SCENARIOS if s["market"] == market]
  if not dates:
    raise ValueError(f"Нет сценариев для рынка {market}")
  return min(d[0] for d in dates), max(d[1] for d in dates)


def research_ticker(ticker: str, market: str, online: bool = True):
  """Стресс-тест одной бумаги против бенчмарка своего рынка.

  Возвращает (report, prices, bench): report.results может содержать
  пропуски [skip] для сценариев, где бумага еще не торговалась (guard в
  engine это честно обрабатывает).
  """
  ticker = ticker.strip().upper()
  if not ticker:
    raise ValueError("Пустой тикер")
  start, end = scenario_window(market)
  bench = get_benchmark(market)
  prices = load_prices([ticker, bench], start, end, market=market, online=online)
  report = run_report(
    [Holding(ticker=ticker, weight=1.0)],
    prices,
    {bench: prices[bench]},
    [s for s in SCENARIOS if s["market"] == market],
  )
  return report, prices, bench