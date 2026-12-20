"""Сквозной прогон: движок -> Report JSON. Этот JSON шаг 3 отдадим LLM."""
import json
import sys

from engine.core import run_report
from engine.data import load_prices
from engine.models import Holding

REAL = "--real" in sys.argv

HOLDINGS = [Holding(ticker="TECH", weight=0.6), Holding(ticker="BOND", weight=0.4)]

prices = load_prices(["TECH", "BOND", "INDEX"], "2006-01-01", "2011-12-31", online=REAL)
report = run_report(HOLDINGS, prices[["TECH", "BOND"]], prices["INDEX"])

print(json.dumps(report.model_dump(), indent=2, default=str))
print("\nOK: движок работает. Шаг 2 — реальные данные + Postgres-кэш. Шаг 3 — LLM поверх этого JSON.")
