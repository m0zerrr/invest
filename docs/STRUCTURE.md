
# CrashTest: структура репозитория

Дата: 2026-12-23. Репозиторий: github.com/m0zerrr/invest.
Назначение документа: карта кода для себя и будущей команды. Обновлять при изменении архитектуры.

## Что делает продукт

Аналитика реального портфеля, где каждая метрика и сценарий объясняются простым
языком, так что человек учится принимать решения сам. Не курсы. Не сигналы.
Не робо-советник. AI объясняет, человек решает. Никогда формулировок
«покупай/продавай».

## Карта репозитория

```javascript
invest/
  app.py                  # Streamlit-витрина (запуск локально: streamlit run app.py)
  demo.py                 # CLI-демо: py demo.py --real --market US|RU|BOTH --explain --llm
  engine/
    models.py             # Pydantic-контракты: Holding, ScenarioResult, Report
    scenarios.py          # 8 сценариев кризисов (4 US + 4 RU)
    data.py               # загрузка цен: MOEX ISS, yfinance, офлайн-синтетика, CSV-кэш
    core.py               # drawdown_stats, portfolio_series, run_report (детерминировано)
    explanations.py       # шаблоны объяснений v1.1
    llm_explainer.py      # локальная LLM через Ollama + per-scenario фолбэк на шаблоны
  tests/
    test_llm_explainer.py # 5 тестов, мок на уровне transport
  data_cache/             # CSV-кэш цен
  docs/                   # STRUCTURE.md, pains.md
  .editorconfig           # отступ 2 пробела (обязательно)
  .env                    # секреты, не коммитить
```

## Поток данных

```javascript
ввод (app.py / demo.py)
  -> data.load_prices            # реальные цены или синтетика офлайн
  -> core.run_report             # детерминированная математика, без LLM
  -> llm_explainer / explanations  # объяснения: LLM, при падении - шаблоны
  -> вывод (Streamlit / stdout)
```

Математика и LLM разделены намеренно: юнит-тесты покрывают детерминированную
часть, LLM-часть мокается на transport, фолбэк на шаблоны делает продукт
живучим при падении любого компонента (подтверждено инцидентами 2026-12-21).

## Модули

### engine/models.py

Pydantic-контракты. `Holding(ticker, weight)`, `ScenarioResult` (просадка,
дата дна, дни восстановления, просадка бенчмарка, флаг хуже рынка), `Report`.

### engine/scenarios.py

8 сценариев. US против `^GSPC`: dot_com (2000-2002), gfc_2008, covid_2020,
rate_hikes_2022. RU против `IMOEX`: gfc_2008_ru, ruble_2014, covid_2020_ru,
sanctions_2022. Формат: dict с id, title, start, end, market, benchmark.

### engine/data.py

`load_prices(tickers, start, end, market, online)`.

- MOEX ISS напрямую через requests: пагинация cursor, таймауты (10, 30),
  кламп start от `ISS_FIRST_DATE = 2011-12-01`, заголовок User-Agent,
  дедуп досок по VALUE.
- yfinance для US, фикс single-ticker DataFrame: `close.iloc[:, 0]`.
- CSV-кэш в `data_cache/`.
- Офлайн-режим: синтетика с seed от списка тикеров (детерминировано).

### engine/core.py

- `drawdown_stats(series)` -> (max_dd, trough_date, recovery_days или None).
- `portfolio_series(prices, holdings)`: взвешенная динамика, нормировка на 100.
  Пустой результат: нет ни одной даты, где торгуются ВСЕ бумаги. Честный
  skip, не молчание и не падение.
- `run_report(...)`: пустые окна пропускаются, печатается `[skip] <id>`.

### engine/explanations.py

Шаблоны v1.1: headline/body/educational_note. Ротация 3 терминов, склонение
дней, нейтральные формулировки, дисклеймер в конце.

### engine/llm_explainer.py (v2.2)

- `MODEL = "qwen3.5:4b"` (с 2026-12-21; gemma4:e4b нестабильна на Turing).
- `ollama.chat`: think=False, format="json", temperature=0, keep_alive="30m".
- Ретрай: 3 попытки с паузами.
- `_content_of`: парсер-обход дерева ответа (версионезависимый, лечит смену
  формы API после автообновления Ollama).
- `_extract_json`: снимает ```json-ограды.
- `_validate`: знаконезависимое сравнение ±1 п.п. (LLM меняла знак просадки).
- Per-scenario фолбэк на шаблоны с печатью `[fallback] <id>: <ошибка>`.

### app.py

Streamlit, паттерн двухфазный session_state: расчёт только по кнопке,
результат живёт в session_state, рендер из состояния (иначе страница
«схлопывалась» при переключении виджетов). Веса вводятся в %, делятся на 100,
нормализация с предупреждением. Тоггл «Объяснять нейросетью», фоновый прогрев
Ollama через `warmup()`.

### demo.py

`py demo.py --real --market US|RU|BOTH --explain --llm`.
DEMO-портфели: US AAPL/BND 60/40, RU SBER/LKOH 60/40.

## Команды

```cmd
py demo.py --real --market RU --llm      # демо на реальных данных RU с LLM
py demo.py --real --market US --llm      # то же для US
py -m pytest tests/ -v                   # тесты (sleep замокан)
streamlit run app.py                     # витрина
```

## Переменные окружения (.env, не коммитить)

- `CRASHTEST_VERIFY_SSL`: 0 локально (антивирус подменяет TLS к iss.moex.com),
  1 в проде.
- `OLLAMA_MODELS`: путь к моделям (D:\ollama\models). User-level переменные
  фоновая служба Ollama не видит, задавать через UI приложения.

## Правила работы с кодом

1. Отступ 2 пробела, `.editorconfig` в репозитории.
2. Без длинных тире в текстах, кроме определений терминов
   («Просадка - это...» оформляется именно так, тире здесь норма).
3. Публично не упоминать уникальную механику продукта.
4. Секреты только в .env.
5. Никаких «покупай/продавай» в выводах: AI объясняет, человек решает.

## Эталонные результаты (для регрессионной проверки)

RU SBER/LKOH 60/40 vs IMOEX:

- ruble_2014: портфель -30.6%, индекс -14.5%
- covid_2020: -42.4% / -32.4%
- sanctions_2022: -49.8% / -47.6% (хуже рынка во всех трех, концентрационный риск)

US AAPL/BND 60/40 vs S&P 500:

- gfc_2008: -14.6% / -56.8% (облигации спасли)
- covid_2020: -20.3% / -33.9%
- rate_hikes_2022: -26.6% / -25.4% (провал 60/40)

dot_com пропускается для AAPL/BND: нет дат, где торгуются обе бумаги
(BND еще не существовал). Это ожидаемое поведение.

## Траблшутинг (проверенные инциденты)

1. Ошибки TLS к iss.moex.com: `CRASHTEST_VERIFY_SSL=0` локально.
2. Зависание MOEX при from=1999: кламп 2011-12-01 (ISS_FIRST_DATE).
3. yfinance отдает DataFrame даже на 1 тикер: `close.iloc[:, 0]`.
4. Streamlit «схлопывался» при переключении: двухфазный session_state.
5. LLM меняла знак просадки: валидатор сравнивает по модулю.
6. 2026-12-21, автообновление Ollama: llama-server падает на холодной
   загрузке с 0xc0000409 (fattn-mma-f16, cudaFuncSetAttribute на Turing,
   «монетка» при каждой загрузке), плюс смена формы ответа API
   (KeyError 'messages'). Лечение: `pip install -U ollama`, keep_alive="30m",
   парсер `_content_of`, ретрай с паузами. Диагностика: `ollama serve` в
   форграунде показывает точную строку падения. Вывод: gemma4 на Turing
   нестабильна, модель сменена на qwen3.5:4b.
