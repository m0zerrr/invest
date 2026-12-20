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
