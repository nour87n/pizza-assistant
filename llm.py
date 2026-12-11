"""LLM client (OpenAI-compatible).

Default provider is Groq's free tier. If FREELLMAPI_KEY is present, the same
client points at the local FreeLLMAPI router instead, which handles provider
fallback. The project code never depends on which provider is behind the URL.

Retry policy:
  - 429 (free-tier rate limit): wait as long as the provider asks, up to 90 s;
  - 5xx / connection / timeout: retry briefly, then raise a readable error;
  - anything else: raise immediately (bad request, auth, unknown model...).
"""
import os
import re
import time

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    InternalServerError,
    OpenAI,
    RateLimitError,
)

load_dotenv()

BASE = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
API_KEY = os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY", "none")

# Optional FreeLLMAPI router. Remove FREELLMAPI_KEY from .env to switch back.
if os.getenv("FREELLMAPI_KEY"):
    BASE = os.getenv("FREELLMAPI_BASE_URL", "http://127.0.0.1:31415/v1")
    API_KEY = os.getenv("FREELLMAPI_KEY")
    MODEL = os.getenv("FREELLMAPI_MODEL", "auto")

TIMEOUT = float(os.getenv("LLM_TIMEOUT", "90"))
MAX_TRANSIENT_RETRIES = 3

_c = OpenAI(base_url=BASE, api_key=API_KEY, max_retries=0, timeout=TIMEOUT)

# Usage of the last successful call (prompt/completion/total tokens).
# evaluate.py reads this to report real token counts instead of estimates.
last_usage = {}


def current_model():
    return MODEL


def set_model(model):
    """Pin a model for a reproducible evaluation run (e.g. --model)."""
    global MODEL
    MODEL = model


def _wait_seconds(msg):
    m = re.search(r"try again in ([0-9hms.]+)", msg)
    if not m:
        return 10
    s = m.group(1)
    get = lambda p: float(re.search(p, s).group(1)) if re.search(p, s) else 0
    return (
        get(r"(\d+)h") * 3600
        + get(r"(\d+)m(?!s)") * 60
        + get(r"([\d.]+)s")
        + get(r"([\d.]+)ms") / 1000
    )


def chat(messages, retries=6):
    transient = 0

    for _ in range(retries):
        try:
            r = _c.chat.completions.create(
                model=MODEL,
                messages=messages,
                temperature=0,
                response_format={"type": "json_object"},
                timeout=TIMEOUT,
            )
            usage = getattr(r, "usage", None)
            if usage is not None:
                last_usage.clear()
                last_usage.update(
                    prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
                    completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
                    total_tokens=getattr(usage, "total_tokens", 0) or 0,
                )
            return r.choices[0].message.content

        except RateLimitError as e:
            wait = _wait_seconds(str(e))
            print(f"\nLLM 429 ({MODEL}): {str(e)[:350]}")
            if wait > 90:
                raise RuntimeError(
                    f"Limit reached: provider says retry in about "
                    f"{int(wait // 60)} min. Switch model or wait."
                ) from e
            time.sleep(wait + 1)

        except (InternalServerError, APIConnectionError) as e:
            transient += 1
            print(f"\nLLM transient error {transient}/{MAX_TRANSIENT_RETRIES} ({MODEL}): {str(e)[:200]}")
            if transient >= MAX_TRANSIENT_RETRIES:
                raise RuntimeError(
                    f"LLM provider unavailable after {transient} attempts: {str(e)[:200]}"
                ) from e
            time.sleep(2 * transient)

    raise RuntimeError("Still rate limited after retries.")
