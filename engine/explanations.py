"""Explanation Service v1.1: шаблонные тексты из Report JSON. Без LLM, офлайн.
Текст строится из данных сценария (не повторяется шаблонно):
- educational_note выбирается по свойствам сценария, при повторах ротируется;
- фразы про восстановление зависят от соотношения recovery портфеля и индекса.
Боли под шаблоны: 3-4 (чёрный ящик), 15-16 (контекст к цифрам), 9, 19 (никаких команд)."""
from .models import Report, ScenarioResult

_NOTES = {
  "drawdown": ("Просадка — это максимальное снижение стоимости от последнего пика. "
               "Именно просадки, а не доходность заставляют людей продавать на дне."),
  "recovery": ("Время восстановления — это сколько дней нужно, чтобы вернуться "
             "к прежнему максимуму. Месяцы «в минусе» — норма; проблема — продать на дне."),
  "relative": ("Сравнение с индексом отвечает на вопрос: портфель двигался сам по себе "
               "или вместе со всем рынком. Разница там — это влияние ваших конкретных бумаг."),
}


def explain_report(report: Report) -> list[dict]:
  blocks = [{"type": "intro", "text": _intro(report)}]
  used_notes: set[str] = set()
  for r in report.results:
    note_key = _pick_note(r, used_notes)
    used_notes.add(note_key)
    blocks.append({
      "type": "scenario",
      "scenario_id": r.scenario_id,
      "headline": _headline(r),
      "body": _body(r),
      "educational_note": _NOTES[note_key],
    })
  blocks.append({"type": "disclaimer", "text": _DISCLAIMER})
  return blocks


def _intro(report: Report) -> str:
  tickers = " + ".join(h.ticker for h in report.holdings)
  n = len(report.results)
  return (f"Ваш портфель {tickers} прошёл через {n} исторических кризиса. "
          "Смотрим, что было бы с вашими деньгами, если бы кризис случился снова.")


def _headline(r: ScenarioResult) -> str:
  if r.worse_than_benchmark:
    return f"{r.title}: портфель держался хуже рынка"
  return f"{r.title}: портфель держался лучше рынка"


def _pick_note(r: ScenarioResult, used: set[str]) -> str:
  if r.recovery_days is None or r.benchmark_recovery_days is None:
    primary = "recovery"
  elif r.worse_than_benchmark:
    primary = "relative"
  else:
    primary = "drawdown"
  if primary in used:                       # ротация, чтобы текст не повторялся
    for k in ("drawdown", "recovery", "relative"):
      if k not in used:
        return k
  return primary


def _days(n: int) -> str:
  m = n % 100
  if 11 <= m <= 14:
    return f"{n} дней"
  d = n % 10
  if d == 1:
    return f"{n} день"
  if 2 <= d <= 4:
    return f"{n} дня"
  return f"{n} дней"


def _recovery_sentence(r: ScenarioResult) -> str:
  p, b = r.recovery_days, r.benchmark_recovery_days
  if p is None and b is None:
    return "Ни портфель, ни индекс за окно наблюдения не вернулись к прежним максимумам: такие периоды длятся годами."
  if p is None:
    return f"Портфель за окно не восстановился; индекс вернулся к максимуму примерно за {_days(b)}."
  if b is None:
    return f"Портфель восстановился примерно за {_days(p)}, а индекс за окно так и не вернулся к пику."
  if p < b:
    return f"Портфель восстановился быстрее индекса: примерно {_days(p)} против {_days(b)}."
  return f"Индекс восстановился быстрее: примерно {_days(b)} против {_days(p)} у портфеля."


def _body(r: ScenarioResult) -> str:
  p, b = f"{r.portfolio_max_drawdown:.0%}", f"{r.benchmark_max_drawdown:.0%}"
  win = f"{r.window_start} - {r.window_end}"
  main = f"В окне {win} максимальная просадка портфеля {p}, у индекса {b}."
  if r.worse_than_benchmark:
    reason = ("Такое бывает, когда кризис бьёт ровно по тому, что в портфеле, "
              "и ничто в нём этому не противостоит.")
  else:
    reason = "В этот период бумаги портфеля в сумме держались лучше рынка в целом."
  return f"{main} {reason} {_recovery_sentence(r)}"


_DISCLAIMER = ("Это статистический анализ прошлого, а не инвестиционная рекомендация. "
               "Прошлое не предсказывает будущее.")