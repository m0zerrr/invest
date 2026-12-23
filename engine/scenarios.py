"""Сценарии = данные, а не код (Принцип 2). Новое событие = строчка в
config/scenarios.yaml. Каждый сценарий знает свой рынок и свой бенчмарк,
так рынки добавляются без переписывания кода.

Наружный контракт прежний: SCENARIOS это список dict с ключами
id/title/start/end/market/benchmark. core.py и app.py не менялись.
"""
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "scenarios.yaml"
ALLOWED_MARKETS = ("US", "RU")
_DATE_FMT = "%Y-%m-%d"


class Scenario(BaseModel):
  """Один кризисный сценарий. Даты строго ISO, наружу уходят строками."""

  id: str = Field(min_length=1)
  title: str = Field(min_length=1)
  market: str
  benchmark: str = Field(min_length=1)
  start: str
  end: str

  @field_validator("start", "end", mode="before")
  @classmethod
  def _iso_date(cls, v) -> str:
    # yaml парсит незакавыченные ISO-даты в date: нормализуем к строке
    if isinstance(v, date) and not isinstance(v, datetime):
      return v.isoformat()
    datetime.strptime(v, _DATE_FMT)   # ValueError с понятным сообщением
    return v

  @model_validator(mode="after")
  def _window_and_market_ok(self):
    start = datetime.strptime(self.start, _DATE_FMT)
    end = datetime.strptime(self.end, _DATE_FMT)
    if end <= start:
      raise ValueError(f"{self.id}: end должно быть позже start")
    if self.market not in ALLOWED_MARKETS:
      raise ValueError(f"{self.id}: market '{self.market}' не из {ALLOWED_MARKETS}")
    return self


@lru_cache(maxsize=1)
def _load() -> tuple[Scenario, ...]:
  """Читаем и валидируем конфиг один раз за процесс (Streamlit перезапускает
  скрипт на каждый клик, читать файл каждый раз не нужно)."""
  if not CONFIG_PATH.exists():
    raise FileNotFoundError(f"Конфиг сценариев не найден: {CONFIG_PATH}")
  raw = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
  if not isinstance(raw, list):
    raise ValueError(f"{CONFIG_PATH.name} должен содержать список сценариев")
  items = tuple(Scenario.model_validate(x) for x in raw)
  ids = [s.id for s in items]
  dup = sorted({i for i in ids if ids.count(i) > 1})
  if dup:
    raise ValueError(f"Дублирующиеся id сценариев: {dup}")
  return items


# Импорт модуля сразу валидирует конфиг: битый yaml ломается на старте
# с понятным сообщением, а не молчаливо пропускает сценарий в середине расчёта.
SCENARIOS = [s.model_dump() for s in _load()]