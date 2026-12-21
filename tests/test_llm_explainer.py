"""Guardrails-тесты: находки отладки от 21.12.2026 как регрессионные проверки."""
import sys
import types
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.modules.setdefault("ollama", types.ModuleType("ollama"))  # ollama может отсутствовать

import pytest

from engine.models import Holding, Report, ScenarioResult
from engine.llm_explainer import _validate, _extract_json
import engine.llm_explainer as le


def _r():
  return ScenarioResult(
    scenario_id="t", title="Тест", window_start=date(2020, 1, 1),
    window_end=date(2020, 12, 31), portfolio_max_drawdown=-0.3055,
    trough_date=None, recovery_days=None, benchmark_max_drawdown=-0.1451,
    benchmark_recovery_days=None, worse_than_benchmark=True)


def test_validate_accepts_russian_decimal_comma():
  parsed = {"headline": "x", "body": "просадка -30,6% против -14,5%",
            "educational_note": "n"}
  _validate(parsed, _r())  # не должно поднять


def test_validate_ignores_sign_of_drawdown():
  # «просадка 30.6%» — естественный русский без минуса (наш баг 21.12)
  parsed = {"headline": "x", "body": "просадка 30.6%, индекс 14.5%",
            "educational_note": "n"}
  _validate(parsed, _r())


def test_validate_rejects_wrong_number():
  parsed = {"headline": "x", "body": "просадка -45%, это много",
            "educational_note": "n"}
  with pytest.raises(ValueError):
    _validate(parsed, _r())


def test_extract_json_from_messy_output():
  messy = """Thinking...
```json
{"headline": "тест", "body": "просадка -31%", "educational_note": "n"}
```
done."""
  assert _extract_json(messy)["headline"] == "тест"


def test_fallback_per_scenario_and_note_rotation():
  r = _r()
  rep = Report(holdings=[Holding(ticker="SBER", weight=0.6)], results=[r, r])
  calls = {"n": 0}

  def fake_ask(ollama, model, rr, term):
    calls["n"] += 1
    if calls["n"] == 1:
      raise RuntimeError("сбой модели")
    return '{"headline": "LLM ок", "body": "просадка -31%", "educational_note": "n"}'

  le._ask = fake_ask
  blocks = le.explain_report(rep)
  scen = [b for b in blocks if b["type"] == "scenario"]
  assert scen[0].get("headline") != "LLM ок"          # первый из шаблонов
  assert scen[1].get("headline") == "LLM ок"          # второй от LLM
  assert scen[0]["educational_note"] != scen[1]["educational_note"]  # ротация