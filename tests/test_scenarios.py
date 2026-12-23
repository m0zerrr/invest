"""Конфиг сценариев: грузится, валиден, контракт наружу стабилен.
Без сети, только чтение config/scenarios.yaml."""
from datetime import date

from engine.scenarios import SCENARIOS

KEYS = {"id", "title", "market", "benchmark", "start", "end"}


def test_count():
  assert len(SCENARIOS) == 8


def test_required_keys():
  for s in SCENARIOS:
    assert KEYS <= set(s), f"{s.get('id')}: не хватает ключей"


def test_unique_ids():
  ids = [s["id"] for s in SCENARIOS]
  assert len(ids) == len(set(ids))


def test_market_benchmark_pairs():
  for s in SCENARIOS:
    want = "^GSPC" if s["market"] == "US" else "IMOEX"
    assert s["benchmark"] == want, s["id"]


def test_windows_valid():
  today = date.today()
  for s in SCENARIOS:
    start = date.fromisoformat(s["start"])
    end = date.fromisoformat(s["end"])
    assert end > start, s["id"]
    assert end <= today, f"{s['id']}: end в будущем, опечатка в дате?"