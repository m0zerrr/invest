import time
import requests

requests.packages.urllib3.disable_warnings()
URL = ("https://iss.moex.com/iss/history/engines/stock/markets/"
       "shares/securities/SBER/candles.json")
t = time.time()
try:
    r = requests.get(URL, params={"from": "2020-01-01", "till": "2020-01-31",
                                  "interval": 24},
                     verify=False, timeout=15,
                     headers={"User-Agent": "Mozilla/5.0"})
    print(f"{time.time()-t:.1f}s | HTTP {r.status_code} | {r.text[:150]}")
except Exception as e:
    print(f"{time.time()-t:.1f}s | {type(e).__name__}: {e}")