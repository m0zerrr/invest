"""Explanation Service v2: локальная LLM (Ollama) поверх Report JSON.
Тот же контракт, что у шаблонов: explain_report(report) -> list[dict].
Защиты (guardrails):
- thinking отключён (детерминированность и скорость),
- температура 0, формат JSON принудительно на уровне API,
- JSON извлекается из ответа даже если модель обернула его в markdown,
- валидатор сверяет ЧИСЛО просадки (с допуском, запятая/точка не важны),
- сбой ЛЮБОГО шага по сценарию: этот сценарий заменяется шаблоном,
  остальные остаются LLM-ными (fallback по частям, не всё-или-ничего)."""
import json
import re
import sys

from .explanations import explain_report as template_explain
from .models import Report, ScenarioResult

MODEL = "gemma4:e4b"

_PROMPT = """Ты объясняешь начинающему инвестору результат стресс-теста портфеля.
Пиши просто и коротко: без канцелярита, без слов "бета", "систематический риск",
"волатильность". Никаких советов "покупай/продавай": только статистика прошлого.

Метрики одного кризиса (JSON):
{metrics}

Ответь СТРОГО одним JSON-объектом без текста до и после:
{{"headline": "короткий заголовок итога",
  "body": "2-3 предложения: что показали цифры и почему так могло произойти",
  "educational_note": "одно простое объяснение ключевого термина"}}"""


def explain_report(report: Report, model: str = MODEL) -> list[dict]:
  """LLM-объяснения с построчным fallback на шаблоны."""
  try:
    import ollama
  except ImportError:
    return template_explain(report)

  template_by_id = {b.get("scenario_id"): b
                    for b in template_explain(report) if b["type"] == "scenario"}
  blocks = [{"type": "intro", "text": _intro(report)}]
  for r in report.results:
    try:
      parsed = _extract_json(_ask(ollama, model, r))
      _validate(parsed, r)
      blocks.append({"type": "scenario", "scenario_id": r.scenario_id, **parsed})
    except Exception as e:
      print(f"[fallback] {r.scenario_id}: {type(e).__name__}: {e}", file=sys.stderr)
      blocks.append(template_by_id[r.scenario_id])
  blocks.append({"type": "disclaimer", "text": _DISCLAIMER})
  return blocks


def _ask(ollama, model: str, r: ScenarioResult) -> str:
  metrics = json.dumps({
    "кризис": r.title, "окно": f"{r.window_start} - {r.window_end}",
    "просадка_портфеля": r.portfolio_max_drawdown,
    "просадка_индекса": r.benchmark_max_drawdown,
    "восстановление_портфеля_дней": r.recovery_days,
    "восстановление_индекса_дней": r.benchmark_recovery_days,
    "хуже_индекса": r.worse_than_benchmark,
  }, ensure_ascii=False)
  resp = ollama.chat(
    model=model,
    messages=[{"role": "user", "content": _PROMPT.format(metrics=metrics)}],
    format="json",            # принудительный JSON на уровне API
    options={"temperature": 0},
    think=False,              # без режима размышлений (быстрее и детерминированнее)
  )
  return resp["message"]["content"]


def _extract_json(text: str) -> dict:
  """Достаёт JSON даже из ответа с размышлениями и markdown-оградой."""
  text = re.sub(r"^```(json)?\s*|\s*```$", "", text.strip(), flags=re.M)
  start, end = text.find("{"), text.rfind("}")
  if start == -1 or end == -1:
    raise ValueError(f"нет JSON в ответе модели: {text[:120]}...")
  return json.loads(text[start:end + 1])


def _percents(text: str) -> list[float]:
  """Все проценты из текста как числа (запятая и точка равноправны)."""
  out = []
  for m in re.findall(r"-?\d+(?:[.,]\d+)?\s*%", text):
    out.append(float(m.replace("%", "").replace(",", ".").strip()))
  return out


def _validate(parsed: dict, r: ScenarioResult) -> None:
  """Guardrail: число просадки в тексте модели должно совпадать с метрикой."""
  for key in ("headline", "body", "educational_note"):
    if key not in parsed or not isinstance(parsed[key], str) or not parsed[key].strip():
      raise ValueError(f"в ответе модели нет поля '{key}'")
  expected = abs(round(r.portfolio_max_drawdown * 100))   # знак не важен:
  # «просадка 30.6%» и «-30.6%» одно и то же
  found = _percents(parsed["body"])
  if not any(abs(abs(f) - expected) <= 1.0 for f in found):
    raise ValueError(f"в тексте проценты {found}, ожидалась просадка около {expected}%")


def _intro(report: Report) -> str:
  tickers = " + ".join(h.ticker for h in report.holdings)
  return (f"Прогнал портфель {tickers} через {len(report.results)} исторических "
          "кризиса. Смотрим, что было бы с деньгами, если бы кризис случился снова.")


_DISCLAIMER = ("Это статистический анализ прошлого, а не инвестиционная рекомендация. "
               "Прошлое не предсказывает будущее.")