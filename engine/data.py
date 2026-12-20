"""Data Service: исторические цены.
Онлайн — yfinance; офлайн — синтетика с тем же интерфейсом (для демо и тестов)."""
import numpy as np
import pandas as pd


def load_prices(tickers: list[str], start: str, end: str, online: bool = False) -> pd.DataFrame:
    """Возвращает DataFrame [date x ticker] цен закрытия."""
    if online:
        import yfinance as yf
        df = yf.download(tickers, start=start, end=end, auto_adjust=True)["Close"]
        return df.dropna(how="all")
    return _synthetic_prices(tickers, start, end)


def _synthetic_prices(tickers: list[str], start: str, end: str) -> pd.DataFrame:
    rng = np.random.default_rng(abs(hash(tuple(tickers))) % (2**32))
    dates = pd.date_range(start, end, freq="B")
    data = {}
    for i, t in enumerate(tickers):
        vol = 0.008 + 0.004 * (i % 3)
        rets = rng.normal(0.0004, vol, len(dates))
        data[t] = 100 * np.exp(np.cumsum(rets))
    return pd.DataFrame(data, index=dates)
