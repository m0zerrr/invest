"""Сквозной прогон: движок -> Report JSON -> (опц.) объяснения.
Офлайн:   python demo.py                      (синтетика, без сети)
Онлайн:   python demo.py --real --market RU  (реальные данные: yfinance / MOEX ISS)
Объяснения: добавь флаг --explain"""
import argparse
import json

from engine.core import run_report
from engine.data import get_benchmark, load_prices
from engine.explanations import explain_report
from engine.models import Holding
from engine.scenarios import SCENARIOS

DEMO = {
  "US": (["AAPL", "BND"], [0.6, 0.4]),       # акции + облигации
  "RU": (["SBER", "LKOH"], [0.6, 0.4]),     # банковский + нефтяной сектор
}

parser = argparse.ArgumentParser()
parser.add_argument("--real", action="store_true", help="реальные данные (нужен интернет)")
parser.add_argument("--market", choices=["US", "RU", "BOTH"], default="BOTH")
parser.add_argument("--explain", action="store_true", help="текстовые объяснения вместо JSON")
parser.add_argument("--llm", action="store_true", help="объяснения локальной LLM (Ollama), fallback: шаблоны")
args = parser.parse_args()

for market in (["US", "RU"] if args.market == "BOTH" else [args.market]):
  tickers, weights = DEMO[market]
  holdings = [Holding(ticker=t, weight=w) for t, w in zip(tickers, weights)]
  bench_ticker = get_benchmark(market)
  prices = load_prices(tickers + [bench_ticker], "1999-01-01", "2024-12-31",
            market=market, online=args.real)
  benchmarks = {bench_ticker: prices[bench_ticker]}
  scenarios = [s for s in SCENARIOS if s["market"] == market]
  report = run_report(holdings, prices, benchmarks, scenarios)
  if args.llm:
    from engine.llm_explainer import explain_report as llm_explain
    blocks = llm_explain(report)
  elif args.explain:
    blocks = explain_report(report)
  if args.explain or args.llm:
    for block in blocks:
      if block["type"] == "scenario":
        print(block["headline"])
        print(block["body"])
        print("*", block["educational_note"])
      else:
        print(block["text"])
      print()
  else:
    print(json.dumps(report.model_dump(), indent=2, default=str))
    print()
print("OK: движок работает. Шаг 3 — LLM поверх этого JSON.")