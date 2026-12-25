"""Streamlit-витрина CrashTest: портфель/тикер -> стресс-тест -> объяснения.
Запуск:  streamlit run app.py"""
import threading

import matplotlib.pyplot as plt
import streamlit as st

from engine import llm_explainer
from engine.core import portfolio_series, run_report
from engine.data import get_benchmark, load_prices
from engine.explanations import explain_report
from engine.llm_explainer import warmup as llm_warmup
from engine.models import Holding
from engine.scenarios import SCENARIOS
from engine.ticker_research import research_ticker

# прогрев Ollama в фоне: первая генерация не ждёт холодной загрузки
threading.Thread(target=llm_warmup, daemon=True).start()

st.set_page_config(page_title="CrashTest", page_icon=":chart_with_downwards_trend:", layout="centered")
st.title("CrashTest: стресс-тест портфеля")
st.caption("Прогоняем портфель через исторические кризисы. Статистика и объяснения, "
           "не инвестиционные рекомендации.")

EXAMPLES = {"RU": ("SBER,LKOH", "60,40"), "US": ("AAPL,BND", "60,40")}

market = st.selectbox("Рынок", ["RU", "US"])
mode = st.radio("Что прогоняем", ["Портфель", "Тикер"], horizontal=True)
if mode == "Портфель":
  col1, col2 = st.columns(2)
  tickers_raw = col1.text_input("Тикеры через запятую", value=EXAMPLES[market][0])
  weights_raw = col2.text_input("Веса в % через запятую", value=EXAMPLES[market][1])
else:
  ticker_raw = st.text_input("Тикер", value=EXAMPLES[market][0].split(",")[0],
                             help="Одна бумага против индекса: как она вела себя "
                                  "в каждом кризисе рынка")
real = st.checkbox("Реальные данные (иначе синтетика для теста)", value=True)
use_llm = st.toggle("Объяснять нейросетью", value=True,
                    help="Если нейросеть недоступна, подставятся шаблоны")

# --- 1) ввод и расчёт: только по клику, результат живёт в session_state ---
# (любое действие с виджетом перезапускает скрипт; st.button True лишь в прогоне
# клика, поэтому рендерить из него нельзя — страница "схлопывалась")
if st.button("Прогнать стресс-тест", type="primary"):
  try:
    if mode == "Портфель":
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
    else:
      ticker = ticker_raw.strip().upper()
      if not ticker:
        st.error("Введи тикер.")
        st.stop()
      holdings = [Holding(ticker=ticker, weight=1.0)]
      with st.spinner("Считаю... первый запрос к данным может занять до минуты"):
        report, prices, bench = research_ticker(ticker, market, online=real)
    if not report.results:
      st.warning("Ни один сценарий не посчитался: проверь тикеры.")
      st.stop()
    if use_llm:
      with st.spinner("Нейросеть пишет объяснения... это займёт секунд 10"):
        blocks = llm_explainer.explain_report(report)
    else:
      blocks = explain_report(report)
    st.session_state["result"] = {"report": report, "prices": prices,
                                "bench": bench, "holdings": holdings,
                                "blocks": blocks, "mode": mode}
  except Exception as e:
    st.error(f"Ошибка: {e}")

# --- 2) рендер из session_state: переключение сценария не стирает результат ---
res = st.session_state.get("result")
if res:
  report, prices, bench = res["report"], res["prices"], res["bench"]
  holdings = res["holdings"]
  subject = "Бумага" if res.get("mode") == "Тикер" else "Портфель"

  worst = min(report.results, key=lambda r: r.portfolio_max_drawdown)
  c1, c2, c3 = st.columns(3)
  c1.metric(f"Худшая просадка: {subject.lower()}", f"{worst.portfolio_max_drawdown:.0%}",
            worst.title)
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
  ax.plot(port.index, (port / port.cummax() - 1) * 100, label=subject,
          color="#c0392b", lw=1.6)
  ax.plot(ben.index, (ben / ben.cummax() - 1) * 100, label="Индекс",
          color="#7f8c8d", lw=1.4)
  ax.axhline(0, color="black", lw=.7)
  ax.set_ylabel("Просадка, %")
  ax.set_title(s["title"])
  ax.legend(frameon=False)
  ax.grid(alpha=.25)
  ax.spines[["top", "right"]].set_visible(False)
  st.pyplot(fig)

  st.subheader("Что это значит")
  for b in res["blocks"]:
    if b["type"] == "scenario":
      with st.expander(b["headline"]):
        st.write(b["body"])
        st.info(b["educational_note"])
    else:
      st.caption(b["text"])