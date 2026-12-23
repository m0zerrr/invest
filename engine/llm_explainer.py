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

# MODEL = "gemma4:e4b"
MODEL = "qwen3.5:4b"

_PROMPT = """Ты объясняешь начинающему инвестору результат стресс-теста портфеля.
Пиши просто и коротко: без канцелярита, без слов "бета", "систематический риск",
"волатильность". Никаких советов "покупай/продавай": только статистика прошлого.
Округляй проценты до целых чисел, без слова "около".

Метрики одного кризиса (JSON):
{metrics}

В поле educational_note объясни простыми словами термин: {term}.

Ответь СТРОГО одним JSON-объектом без текста до и после:
{{"headline": "короткий заголовок итога",
  "body": "2-3 предложения: что показали цифры и почему так могло произойти",
  "educational_note": "одно простое объяснение термина"}}"""

# термины ротируются: за один отчёт пользователь узнаёт три разных понятия
_TERMS = ["просадку портфеля", "время восстановления", "индекс-бенчмарк и зачем с ним сравниваться"]


def explain_report(report: Report, model: str = MODEL) -> list[dict]:
  """LLM-объяснения с построчным fallback на шаблоны."""
  try:
    import ollama
  except ImportError:
    return template_explain(report)

  template_by_id = {b.get("scenario_id"): b
                    for b in template_explain(report) if b["type"] == "scenario"}
  blocks = [{"type": "intro", "text": _intro(report)}]
  for i, r in enumerate(report.results):
    try:
      parsed = _extract_json(_ask(ollama, model, r, _TERMS[i % len(_TERMS)]))
      _validate(parsed, r)
      blocks.append({"type": "scenario", "scenario_id": r.scenario_id, **parsed})
    except Exception as e:
      print(f"[fallback] {r.scenario_id}: {type(e).__name__}: {e}", file=sys.stderr)
      blocks.append(template_by_id[r.scenario_id])
  blocks.append({"type": "disclaimer", "text": _DISCLAIMER})
  return blocks


def _ask(ollama, model: str, r: ScenarioResult, term: str) -> str:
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
    messages=[{"role": "user", "content": _PROMPT.format(metrics=metrics, term=term)}],
    format="json",            # принудительный JSON на уровне API
    options={"temperature": 0},  # узкий контекст: на 6 ГБ VRAM дефолтный 4096 не влезает
    think=False,              # без режима размышлений (быстрее и детерминированнее),
    keep_alive="30m",
  )
  # print("RAW>>", repr(resp)[:600])
  return _content_of(resp)


def _content_of(resp) -> str:
  """Текст ответа модели: полный обход атрибутов и dict-дерева."""
  for name in dir(resp):
    if name.startswith("_"):
      continue
    try:
      v = getattr(resp, name)
    except Exception:
      continue
    c = getattr(v, "content", None)
    if isinstance(c, str) and c.strip():
      return c
    if isinstance(v, (list, tuple)) and v:
      c = getattr(v[-1], "content", None)
      if isinstance(c, str) and c.strip():
        return c
  data = resp.model_dump() if hasattr(resp, "model_dump") else {}
  found = []

  def walk(node):
    if isinstance(node, dict):
      c = node.get("content")
      if isinstance(c, str) and c.strip():
        found.append(c)
      for x in node.values():
        walk(x)
    elif isinstance(node, (list, tuple)):
      for x in node:
        walk(x)

  walk(data)
  if found:
    return found[-1]
  raise ValueError(f"форма ответа не распознана: {type(resp).__name__}")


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
    val = parsed.get(key)
    if not isinstance(val, str) or not val.strip():
      raise ValueError(f"в ответе модели нет поля '{key}'")
  expected = abs(round(r.portfolio_max_drawdown * 100))   # знак не важен:
  # «просадка 30.6%» и «-30.6%» одно и то же
  found = _percents(parsed["body"])
  if not any(abs(abs(f) - expected) <= 1.0 for f in found):
    raise ValueError(f"в тексте проценты {found}, ожидалась просадка около {expected}%")


def _intro(report: Report) -> str:
  tickers = " + ".join(h.ticker for h in report.holdings)
  return (f"Ваш портфель {tickers} прошёл через {len(report.results)} исторических "
          "кризиса. Смотрим, что было бы с вашими деньгами, если бы кризис случился снова.")


def warmup() -> None:
  """Фоновый прогрев модели: keep_alive держит её в памяти,
  первая генерация не ждёт холодной загрузки."""
  try:
    ollama.chat(model=MODEL, keep_alive=KEEP_ALIVE,
                messages=[{"role": "user", "content": "ping"}])
  except Exception:
    pass   # прогрев опционален: per-scenario фолбэк на шаблоны всё равно спасёт

_DISCLAIMER = ("Это статистический анализ прошлого, а не инвестиционная рекомендация. "
               "Прошлое не предсказывает будущее.")