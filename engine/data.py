"""Data Service: исторические цены.
US — yfinance. RU — MOEX ISS напрямую через requests (подход перенят из рабочего
университетского кода: /candles.json, пагинация, выбор основной доски по обороту VALUE).
Офлайн — детерминированная синтетика. Кэш: CSV в data_cache/."""
import os
import time
import warnings
import zlib

import numpy as np
import pandas as pd
import requests

CACHE_DIR = "data_cache"
BENCHMARKS = {"US": "^GSPC", "RU": "IMOEX"}

# На машинах, где AV/прокси подменяет TLS-сертификаты, локально приходится отключать
# проверку (иначе SSLCertVerificationError). В проде: CRASHTEST_VERIFY_SSL=1.
VERIFY_SSL = os.getenv("CRASHTEST_VERIFY_SSL", "0") == "1"
if not VERIFY_SSL:
  requests.packages.urllib3.disable_warnings()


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
      time.sleep(0.3)  # вежливая пауза между тикерами
  return pd.DataFrame(cols).sort_index().dropna(how="all")


def _load_us(ticker, start, end):
  import yfinance as yf
  df = yf.download(ticker, start=start, end=end, auto_adjust=True)
  close = df["Close"]
  if isinstance(close, pd.DataFrame):   # новый yfinance: даже 1 тикер -> DataFrame
    close = close.iloc[:, 0]
  return close.dropna()


ISS_FIRST_DATE = "2011-12-01"  # раньше этой даты ISS данных не отдаёт


def _load_ru(secid, start, end):
  """MOEX ISS: дневные свечи (interval=24) с пагинацией. Если бумага торгуется
  на нескольких досках — берём основную по обороту (VALUE). Глубина ISS — с ~2011."""
  start = max(start, ISS_FIRST_DATE)  # не просим у ISS то, чего у него нет
  market = "index" if secid == "IMOEX" else "shares"
  url = (f"https://iss.moex.com/iss/history/engines/stock/markets/"
     f"{market}/securities/{secid}/candles.json")
  rows, cursor = [], 0
  while True:
    r = requests.get(url, params={"from": start, "till": end,
                   "interval": 24, "start": cursor},
            verify=VERIFY_SSL, timeout=(10, 30),  # (connect, read)
            headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    j = r.json()
    cols, data = j["history"]["columns"], j["history"]["data"]
    if not data:
      break
    rows.extend(data)
    cursor += len(data)
    if len(data) < 100:
      break
    time.sleep(0.25)
  df = pd.DataFrame(rows, columns=cols)
  if df.empty:
    return pd.Series(dtype=float, name=secid)
  df["TRADEDATE"] = pd.to_datetime(df["TRADEDATE"])
  if "VALUE" in df.columns:
    df = df.sort_values("VALUE").groupby("TRADEDATE").last().reset_index()
  else:
    df = df.groupby("TRADEDATE").last().reset_index()
  return pd.Series(pd.to_numeric(df["CLOSE"]).values,
          index=pd.to_datetime(df["TRADEDATE"]), name=secid).sort_index()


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