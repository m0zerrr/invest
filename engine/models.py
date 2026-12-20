"""Контракт между движком и слоем объяснений (шаг 3: сюда придёт LLM)."""
from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class Holding(BaseModel):
    ticker: str
    weight: float = Field(gt=0, le=1)


class ScenarioResult(BaseModel):
    """Итог одного сценария. LLM получает ТОЛЬКО эту структуру — никаких свободных чисел."""
    scenario_id: str
    title: str
    window_start: date
    window_end: date

    portfolio_max_drawdown: float          # доля, напр. -0.435
    trough_date: Optional[date] = None
    recovery_days: Optional[int] = None    # None = не восстановился за окно

    benchmark_max_drawdown: float
    benchmark_recovery_days: Optional[int] = None
    worse_than_benchmark: bool


class Report(BaseModel):
    """Полный отчёт по портфелю. Валидируется до вызова LLM."""
    holdings: list[Holding]
    results: list[ScenarioResult]
    # user_level: Literal["beginner", "intermediate"] = "beginner"  # шаг 3
