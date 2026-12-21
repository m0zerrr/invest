"""Сценарии = данные, а не код (Принцип 2). Новое событие = строчка здесь.
Каждый сценарий знает свой рынок и свой бенчмарк — так рынки добавляются без переписывания кода."""
SCENARIOS = [
  # --- US market, бенчмарк: S&P 500 ---
  {"id": "dot_com", "title": "Dot-com crash", "market": "US",
    "start": "2000-03-01", "end": "2002-10-31", "benchmark": "^GSPC"},
  {"id": "gfc_2008", "title": "Financial crisis 2008", "market": "US",
    "start": "2007-10-01", "end": "2010-03-31", "benchmark": "^GSPC"},
  {"id": "covid_2020", "title": "COVID-19 crash and recovery", "market": "US",
    "start": "2020-02-01", "end": "2020-08-31", "benchmark": "^GSPC"},
  {"id": "rate_hikes_2022", "title": "Rate hikes 2022", "market": "US",
    "start": "2022-01-01", "end": "2022-12-31", "benchmark": "^GSPC"},

  # --- RU market, бенчмарк: индекс Мосбиржи (IMOEX) ---
  # NB: ISS Мосбиржи отдаёт историю акций примерно с 2011 года, поэтому окно 2008
  # на реальных данных может прийти пустым — guard в engine корректно пропустит его.
  {"id": "gfc_2008_ru", "title": "Кризис 2008 на Мосбирже", "market": "RU",
    "start": "2008-06-01", "end": "2009-07-31", "benchmark": "IMOEX"},
  {"id": "ruble_2014", "title": "Обвал рубля и нефти 2014", "market": "RU",
    "start": "2014-06-01", "end": "2015-12-31", "benchmark": "IMOEX"},
  {"id": "covid_2020_ru", "title": "COVID-19 на Мосбирже", "market": "RU",
    "start": "2020-02-01", "end": "2020-08-31", "benchmark": "IMOEX"},
  {"id": "sanctions_2022", "title": "Санкционный шок февраля 2022", "market": "RU",
    "start": "2022-02-01", "end": "2022-12-31", "benchmark": "IMOEX"},
]