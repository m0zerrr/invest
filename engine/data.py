"""Data Service: исторические цены.
US — yfinance, RU — MOEX ISS через apimoex, офлайн — детерминированная синтетика.
Кэш: CSV в data_cache/, имя файла = рынок_тикер_начало_конец.csv — повторный запрос бесплатный."""
import os
import zlib

import numpy as np
import pandas as pd

CACHE_DIR = "data_cache"
BENCHMARKS = {"US": "^GSPC", "RU": "IMOEX"}
MOEX_INDEX = "IMOEX"


def get_benchmark(market: str) -> str:
    return BENCHMARKS[market]


def load_prices(tickers: list[str], start: str, end: str,
              market: str = "US", online: bool = False) -> pd.DataFrame:
  """DataFrame [date x ticker] цен закрытия. market: 'US' | 'RU'."""
  if online:
    return _load_cached(tickers, start, end, market)
  return _synthetic_prices(tickers, start, end)


def _load_cached(tickers, start, end, market):
  os.makedirs(CACHE_DIR, exist_ok=True)
  cols = {}
  for t in tickers:
    path = os.path.join(CACHE_DIR, f"{market}_{t}_{start}_{end}.csv")
    if os.path.exists(path):
      cols[t] = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
    else:
      loader = _load_us if market == "US" else _load_ru
      cols[t] = loader(t, start, end)
      cols[t].to_csv(path)
  return pd.DataFrame(cols).sort_index().dropna(how="all")


def _load_us(ticker, start, end):
  import yfinance as yf
  df = yf.download(ticker, start=start, end=end, auto_adjust=True)
  close = df["Close"]
  if isinstance(close, pd.DataFrame):
    close = close.iloc[:, 0]
  return close.dropna()


def _load_ru(ticker, start, end):
  """Мосбиржа через ISS: акции — борд TQBR, индексы — SNDX."""
  import apimoex
  import requests
  board, mkt = ("SNDX", "index") if ticker == MOEX_INDEX else ("TQBR", "shares")
  with requests.Session() as session:
    raw = apimoex.get_board_history(session, ticker, board=board, market=mkt,
                                    engine="stock", start=start, end=end)
  df = pd.DataFrame(raw)
  if df.empty:
    return pd.Series(dtype=float, name=ticker)
  return pd.Series(pd.to_numeric(df["CLOSE"]).values,
                    index=pd.to_datetime(df["TRADEDATE"]), name=ticker).sort_index()


def _synthetic_prices(tickers: list[str], start: str, end: str) -> pd.DataFrame:
  seed = zlib.crc32(",".join(sorted(tickers)).encode())
  rng = np.random.default_rng(seed)
  dates = pd.date_range(start, end, freq="B")
  data = {}
  for i, t in enumerate(tickers):
    vol = 0.008 + 0.004 * (i % 3)
    rets = rng.normal(0.0004, vol, len(dates))
    data[t] = 100 * np.exp(np.cumsum(rets))
  return pd.DataFrame(data, index=dates)