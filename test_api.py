import time
import ollama

def t(name, **kw):
    try:
        t0 = time.time()
        ollama.chat(model="gemma4:e4b",
                    messages=[{"role": "user", "content": "Скажи одно слово: готово."}],
                    **kw)
        print(f"{name}: OK за {time.time()-t0:.1f}s")
    except Exception as e:
        print(f"{name}: ПАДЕНИЕ ({type(e).__name__})")

t("1) голый вызов")
t("2) + think=False", think=False)
t("3) + format=json", format="json")
t("4) + num_ctx=2048", options={"num_ctx": 2048})
t("5) полный набор", think=False, format="json",
  options={"temperature": 0, "num_ctx": 2048})