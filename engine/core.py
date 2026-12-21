"""Математическое ядро. Детерминировано, юнит-тестируемо, без LLM."""
from typing import Optional

import pandas as pd

from .models import Holding, Report, ScenarioResult
from .scenarios import SCENARIOS


def drawdown_stats(series: pd.Series) -> tuple[float, Optional[pd.Timestamp], Optional[int]]:
  """Макс. просадка, дата дна, дней до восстановления (None = не восстановился)."""
  peak = series.cummax()
  dd = series / peak - 1
  trough_i = dd.idxmin()
  peak_before = series.loc[:trough_i].max()
  after = series.loc[trough_i:]
  recovered = after[after >= peak_before]
  days = (recovered.index[0] - trough_i).days if len(recovered) else None
  return float(dd.min()), trough_i, days


def portfolio_series(prices: pd.DataFrame, holdings: list[Holding]) -> pd.Series:
  """Взвешенная динамика портфеля (нормировка на старт = 100)."""
  total = sum(h.weight for h in holdings)
  series = sum(prices[h.ticker] * (h.weight / total) for h in holdings)
  series = series.dropna()
  if series.empty:
    return series   # нет ни одной даты, где торговались ВСЕ бумаги портфеля
  return series / series.iloc[0] * 100


def run_report(holdings: list[Holding], prices: pd.DataFrame,
       benchmarks: dict[str, pd.Series],
       scenarios: list[dict] = SCENARIOS) -> Report:
  """benchmarks: {тикер_бенчмарка: Series цен}. Пустые окна пропускаются."""
  results = []
  for s in scenarios:
    win = prices.loc[s["start"]:s["end"]]
    if win.empty:
      continue
    port = portfolio_series(win, holdings)
    if port.empty:
      # одна из бумаг не торговалась в этом окне (напр., ETF ещё не существовал) —
      # честно пропускаем, а не молчим или не падаем
      print(f"[skip] {s['id']}: нет данных по портфелю в окне "
            f"({s['start']}..{s['end']})")
      continue
    bench = benchmarks[s["benchmark"]].loc[s["start"]:s["end"]].dropna()
    if bench.empty:
      continue
    bench = bench / bench.iloc[0] * 100
    p_dd, p_trough, p_rec = drawdown_stats(port)
    b_dd, _, b_rec = drawdown_stats(bench)
    results.append(ScenarioResult(
      scenario_id=s["id"], title=s["title"],
      window_start=s["start"], window_end=s["end"],
      portfolio_max_drawdown=p_dd,
      trough_date=p_trough.date() if p_trough is not None else None,
      recovery_days=p_rec,
      benchmark_max_drawdown=b_dd,
      benchmark_recovery_days=b_rec,
      worse_than_benchmark=p_dd < b_dd,
    ))
  return Report(holdings=holdings, results=results)