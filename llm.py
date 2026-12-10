"""One OpenAI-compatible client. Default = Groq (free API). Switch provider by changing 3 env variables only.
Includes retry with back-off because Groq's free tier limits requests AND tokens per minute (HTTP 429)."""
import os, re, time
from openai import OpenAI, RateLimitError
from dotenv import load_dotenv
load_dotenv()
BASE = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")   # Ollama: http://localhost:11434/v1
MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")            # smaller/faster: llama-3.1-8b-instant
_c = OpenAI(base_url=BASE, api_key=os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY", "none"), max_retries=0)
def chat(messages, retries=6):
    for i in range(retries):
        try:
            r = _c.chat.completions.create(model=MODEL, messages=messages, temperature=0, response_format={"type": "json_object"})
            return r.choices[0].message.content
        except RateLimitError as e:                                   # wait the time Groq asks for ("try again in 7.2s"), else back-off
            m = re.search(r"try again in ([\d.]+)s", str(e)); time.sleep(float(m.group(1)) + 1 if m else 5 * (i + 1))
    raise RuntimeError("Groq rate limit: wait a minute or use --sleep / a smaller model")
