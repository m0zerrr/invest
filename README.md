# CrashTest — ядро стресс-теста портфеля

AI-наставник для начинающих инвесторов. Этот репозиторий — вычислительное ядро (шаг 1 дорожной карты, без LLM).

## Структура

- `engine/models.py`   — Pydantic-схемы: контракт "движок -> текст/LLM"
- `engine/scenarios.py` — библиотека исторических сценариев (конфиг = данные)
- `engine/data.py`     — Data Service: yfinance (онлайн) / синтетика (офлайн-демо)
- `engine/core.py`     — математика: просадка, дно, время восстановления, бенчмарк
- `demo.py`            — сквозной прогон на синтетике, печатает Report JSON

## Запуск

    pip install -r requirements.txt
    python demo.py            # офлайн, без сети
    python demo.py --real     # реальные данные через yfinance

## Дорожная карта

1. Это: движок + Report JSON + шаблонные тексты     [вы здесь]
2. Data Service на реальных данных + кэш в Postgres
3. Explanation Service (LLM поверх Report JSON) + guardrails
4. Streamlit-витрина -> Next.js, лендинг, email-воронка

### 2026-12-21 — Real market data

- MOEX ISS provider (pagination, board dedup by turnover) + yfinance fix.
- RU portfolio SBER/LKOH vs IMOEX: worse than index in all three crises
  (2014, 2020, 2022) — concentration risk demonstrated live.
- US 60/40 AAPL/BND: three scenarios, three lessons, incl. the 2022
  bond-stock double crash. Sanity check passed (S&P -56.8% in GFC matches history).
- Honest [skip] when holdings lack data (BND didn't exist during dot-com).

### 2026-12-21 (вечер) — Local LLM layer v2

- gemma4:e4b via Ollama: thinking off, temp 0, forced JSON, tolerant number
  validation, per-scenario fallback to templates. First real LLM explanations
  on live RU data (SBER/LKOH through 2014/2020/2022), numbers machine-verified.
- tests/ guardrail suite: 5/5 green.



- поздно вечером: смена модели на qwen3.5:4b (gemma4:e4b давала нестабильную
  инициализацию flash-attn на Turing). Root cause найден по форграунд-логам:
  краш в fattn-mma-f16 при cudaFuncSetAttribute. Урок вечера: диагностика
  через `ollama serve` в форграунде даёт точную строку падения.
