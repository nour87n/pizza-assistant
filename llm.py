import os, re, time
from openai import OpenAI, RateLimitError
from dotenv import load_dotenv
load_dotenv()

BASE = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
API_KEY = os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY", "none")

# Optional FreeLLMAPI router. Remove FREELLMAPI_KEY from .env to switch back.
if os.getenv("FREELLMAPI_KEY"):
    BASE = os.getenv("FREELLMAPI_BASE_URL", "http://127.0.0.1:31415/v1")
    API_KEY = os.getenv("FREELLMAPI_KEY")
    MODEL = os.getenv("FREELLMAPI_MODEL", "auto")

_c = OpenAI(base_url=BASE, api_key=API_KEY, max_retries=0)

def _wait_seconds(msg):
    m = re.search(r"try again in ([0-9hms.]+)", msg)
    if not m: return 10
    s = m.group(1); get = lambda p: float(re.search(p, s).group(1)) if re.search(p, s) else 0
    return get(r"(\d+)h") * 3600 + get(r"(\d+)m(?!s)") * 60 + get(r"([\d.]+)s") + get(r"([\d.]+)ms") / 1000

def chat(messages, retries=6):
    for i in range(retries):
        try:
            r = _c.chat.completions.create(model=MODEL, messages=messages, temperature=0, response_format={"type": "json_object"})
            return r.choices[0].message.content
        except RateLimitError as e:
            wait = _wait_seconds(str(e))
            print(f"\nLLM 429 ({MODEL}): {str(e)[:350]}")
            if wait > 90:
                raise RuntimeError(f"Limit reached: provider says retry in about {int(wait // 60)} min. Switch model or wait.")
            time.sleep(wait + 1)
    raise RuntimeError("Still rate limited after retries.")