"""Streamlit-витрина CrashTest: портфель -> стресс-тест по кризисам -> объяснения.
Запуск:  streamlit run app.py"""
import matplotlib.pyplot as plt
import streamlit as st

from engine.core import portfolio_series, run_report
from engine.data import get_benchmark, load_prices
from engine.explanations import explain_report
from engine.models import Holding
from engine.scenarios import SCENARIOS

st.set_page_config(page_title="CrashTest", page_icon=":chart_with_downwards_trend:", layout="centered")
st.title("CrashTest: стресс-тест портфеля")
st.caption("Прогоняем портфель через исторические кризисы. Статистика и объяснения, "
           "не инвестиционные рекомендации.")

EXAMPLES = {"RU": ("SBER,LKOH", "60,40"), "US": ("AAPL,BND", "60,40")}

market = st.selectbox("Рынок", ["RU", "US"])
col1, col2 = st.columns(2)
tickers_raw = col1.text_input("Тикеры через запятую", value=EXAMPLES[market][0])
weights_raw = col2.text_input("Веса в % через запятую", value=EXAMPLES[market][1])
real = st.checkbox("Реальные данные (иначе синтетика для теста)", value=True)

# --- 1) ввод и расчёт: только по клику, результат живёт в session_state ---
# (любое действие с виджетом перезапускает скрипт; st.button True лишь в прогоне
# клика, поэтому рендерить из него нельзя — страница "схлопывалась")
if st.button("Прогнать стресс-тест", type="primary"):
  try:
    tickers = [t.strip().upper() for t in tickers_raw.split(",") if t.strip()]
    weights = [float(w) / 100 for w in weights_raw.split(",")]  # % -> доли
    if len(tickers) != len(weights):
      st.error("Количество тикеров и весов должно совпадать.")
      st.stop()
    total = sum(weights)
    if abs(total - 1) > 0.005:
      st.warning(f"Сумма весов {total * 100:.0f}%. Привожу пропорционально к 100%.")
      weights = [w / total for w in weights]
    holdings = [Holding(ticker=t, weight=w) for t, w in zip(tickers, weights)]
    bench = get_benchmark(market)
    with st.spinner("Считаю... первый запрос к данным может занять до минуты"):
      prices = load_prices(tickers + [bench], "1999-01-01", "2024-12-31",
                           market=market, online=real)
    report = run_report(holdings, prices, {bench: prices[bench]},
                        [s for s in SCENARIOS if s["market"] == market])
    if not report.results:
      st.warning("Ни один сценарий не посчитался: проверь тикеры.")
      st.stop()
    st.session_state["result"] = {"report": report, "prices": prices,
                                "bench": bench, "holdings": holdings}
  except Exception as e:
    st.error(f"Ошибка: {e}")

# --- 2) рендер из session_state: переключение сценария не стирает результат ---
res = st.session_state.get("result")
if res:
  report, prices, bench = res["report"], res["prices"], res["bench"]
  holdings = res["holdings"]

  worst = min(report.results, key=lambda r: r.portfolio_max_drawdown)
  c1, c2, c3 = st.columns(3)
  c1.metric("Худшая просадка портфеля", f"{worst.portfolio_max_drawdown:.0%}", worst.title)
  c2.metric("Просадка индекса там же", f"{worst.benchmark_max_drawdown:.0%}")
  c3.metric("Восстановление",
            "не было" if worst.recovery_days is None else f"{worst.recovery_days} дн.")

  sel = st.selectbox("Сценарий на графике",
                     [r.scenario_id for r in report.results],
                     format_func=lambda i: next(r.title for r in report.results
                                                if r.scenario_id == i))
  s = next(x for x in SCENARIOS if x["id"] == sel)
  win = prices.loc[s["start"]:s["end"]]
  port = portfolio_series(win, holdings)
  ben = prices[bench].loc[s["start"]:s["end"]].dropna()
  ben = ben / ben.iloc[0] * 100
  fig, ax = plt.subplots(figsize=(9, 4.2))
  ax.plot(port.index, (port / port.cummax() - 1) * 100, label="Портфель", color="#c0392b", lw=1.6)
  ax.plot(ben.index, (ben / ben.cummax() - 1) * 100, label="Индекс", color="#7f8c8d", lw=1.4)
  ax.axhline(0, color="black", lw=.7)
  ax.set_ylabel("Просадка, %")
  ax.set_title(s["title"])
  ax.legend(frameon=False)
  ax.grid(alpha=.25)
  ax.spines[["top", "right"]].set_visible(False)
  st.pyplot(fig)

  st.subheader("Что это значит")
  for b in explain_report(report):
    if b["type"] == "scenario":
      with st.expander(b["headline"]):
        st.write(b["body"])
        st.info(b["educational_note"])
    else:
      st.caption(b["text"])