"""Explanation Service v1: шаблонные тексты из Report JSON. Без LLM, офлайн.
Каждый шаблон написан под конкретную боль из таблицы 20 болей:
3-4 (чёрный ящик)  -> вывод всегда с числами и причиной
15-16 (нет контекста) -> каждая цифра с educational_note
9, 19 (нет команд) -> только статистика, футер-дисклеймер всегда"""
from .models import Report, ScenarioResult


def explain_report(report: Report) -> list[dict]:
  """Разбивает отчёт на блоки: вступление, сценарии, дисклеймер."""
  blocks = [{"type": "intro", "text": _intro(report)}]
  for r in report.results:
    blocks.append({
      "type": "scenario",
      "scenario_id": r.scenario_id,
      "headline": _headline(r),
      "body": _body(r),
      "educational_note": _note(r),
    })
  blocks.append({"type": "disclaimer", "text": _DISCLAIMER})
  return blocks


def _intro(report: Report) -> str:
  tickers = " + ".join(h.ticker for h in report.holdings)
  n = len(report.results)
  return (f"Прогнал портфель {tickers} через {n} исторических кризиса. "
          "Смотрим, что было бы с вашими деньгами, если бы кризис случился снова.")


def _headline(r: ScenarioResult) -> str:
  if r.worse_than_benchmark:
    return f"{r.title}: портфель держался хуже рынка"
  return f"{r.title}: портфель держался лучше рынка"


def _body(r: ScenarioResult) -> str:
  p, b = f"{r.portfolio_max_drawdown:.0%}", f"{r.benchmark_max_drawdown:.0%}"
  win = f"{r.window_start} - {r.window_end}"
  if r.worse_than_benchmark:
    main = (f"В окне {win} максимальная просадка портфеля {p}, "
            f"у индекса {b}.")
    reason = ("Такое бывает, когда кризис бьёт ровно по тому, что в портфеле, "
              "и ничто в нём этому не противостоит.")
  else:
    main = f"В окне {win} максимальная просадка портфеля {p}, у индекса {b}."
    reason = "В этот период бумаги портфеля в сумме держались лучше рынка в целом."
  return f"{main} {reason} Портфель: {_recovery(r.recovery_days)}; индекс: {_recovery(r.benchmark_recovery_days)}."


def _recovery(days) -> str:
  if days is None:
    return "за окно наблюдения не восстановился"
  return f"восстановился примерно за {days} дней"


def _note(r: ScenarioResult) -> str:
  return ("Просадка это максимальное снижение стоимости от последнего пика. "
          "По опыту именно просадки, а не доходность заставляют людей "
          "продавать на самом дне.")


_DISCLAIMER = ("Это статистический анализ прошлого, а не инвестиционная рекомендация. "
               "Прошлое не предсказывает будущее.")