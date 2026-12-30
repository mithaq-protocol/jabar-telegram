"""JABAR brain via env only: Databricks / Gemini / Groq / OpenRouter / own brain.
No keys in code. Last fallback before mock: Pollinations free text API
(POST https://text.pollinations.ai/openai?referrer=jabar, OpenAI-compatible,
no key, honest label pollinations-free, anonymous limit 1 request / 45s
enforced in-process with an Arabic queue/retry message).
Disable the free fallback with JABAR_POLLINATIONS=off.
"""
import json, math, os, threading, time, urllib.request, urllib.error

SYSTEM = ("أنت جبّار JABAR على تيليجرام، مساعد عربي أولاً قوي ومباشر. "
          "أجب بلغة المستخدم وبلهجته، بصدق ودقة، واختصر دون إخلال.")

POLLINATIONS_URL = "https://text.pollinations.ai/openai?referrer=jabar"
POLLINATIONS_LABEL = "pollinations-free"
POLLINATIONS_INTERVAL = 45.0  # anonymous: 1 request / 45s
_poll_lock = threading.Lock()
_poll_last = 0.0


class PollinationsRateLimited(Exception):
    def __init__(self, retry_after):
        self.retry_after = max(1, int(math.ceil(retry_after)))
        super().__init__(f"pollinations rate limited, retry in {self.retry_after}s")


def pollinations_enabled(env=None):
    env = os.environ if env is None else env
    raw = (env.get("JABAR_POLLINATIONS")
           or env.get("POLLINATIONS_ENABLED") or "").strip().lower()
    return raw not in ("0", "off", "false", "no", "disabled")


def _wait_ar(retry_after):
    s = max(1, int(math.ceil(retry_after)))
    if s < 120:
        return f"{s} ثانية"
    if s < 7200:
        return f"{math.ceil(s / 60)} دقيقة"
    return f"{math.ceil(s / 3600)} ساعة"


def queue_message(retry_after):
    quota = (" وقد تكون حصة اليوم المجانية لهذا السيرفر انتهت"
             if retry_after > 3600 else "")
    return (f"⏳ جبّار في الانتظار: العقل المجاني (pollinations-free) "
            f"بلا مفتاح محدود (طلب واحد كل 45 ثانية وحصة يومية){quota}. "
            f"أعد المحاولة بعد {_wait_ar(retry_after)}، "
            f"أو وصّل عقلاً خاصاً/مفتاحاً لسرعة بلا انتظار.")


def _post(url, payload, headers=None, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
        headers={"Content-Type":"application/json", **(headers or {})}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def _openai(url, key, model, prompt, system=SYSTEM):
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    d = _post(url, {"model":model,"messages":[{"role":"system","content":system},
        {"role":"user","content":prompt}]}, headers)
    content = d["choices"][0]["message"]["content"]
    if isinstance(content, list):
        content = "".join(p.get("text","") if isinstance(p,dict) else str(p)
                          for p in content)
    return str(content).strip()

def _pollinations(prompt, env, system):
    """Free no-key call; raises PollinationsRateLimited on 1/45s guard/429."""
    global _poll_last
    with _poll_lock:
        wait = POLLINATIONS_INTERVAL - (time.monotonic() - _poll_last)
        if wait > 0:
            raise PollinationsRateLimited(wait)
        _poll_last = time.monotonic()
    model = env.get("POLLINATIONS_MODEL") or "openai"
    prompt = prompt[-12000:]  # anonymous classic API 16,000-char cap
    try:
        d = _post(POLLINATIONS_URL,
                  {"model": model,
                   "messages": [{"role":"system","content":system},
                                {"role":"user","content":prompt}],
                   "referrer": "jabar"},
                  {"User-Agent": "JABAR-Telegram/1.0 (+pollinations-free)"})
    except urllib.error.HTTPError as e:
        # Beyond the free limit upstream answers 402 (or 429) + Retry-After.
        if e.code in (402, 429):
            retry = POLLINATIONS_INTERVAL
            try:
                retry = float(e.headers.get("Retry-After") or retry)
            except (TypeError, ValueError, AttributeError):
                pass
            raise PollinationsRateLimited(retry) from e
        raise
    content = d["choices"][0]["message"]["content"]
    if isinstance(content, list):
        content = "".join(p.get("text","") if isinstance(p,dict) else str(p)
                          for p in content)
    text = str(content).strip()
    if not text:
        raise ValueError("pollinations returned empty response")
    return text

def configured(env=None):
    env = os.environ if env is None else env
    out=[]
    if env.get("DATABRICKS_HOST") and env.get("DATABRICKS_TOKEN"): out.append("databricks")
    if env.get("GEMINI_API_KEY"): out.append("gemini")
    if env.get("GROQ_API_KEY"): out.append("groq")
    if env.get("OPENROUTER_API_KEY"): out.append("openrouter")
    if env.get("JABAR_BRAIN_URL"): out.append("own")
    if pollinations_enabled(env): out.append(POLLINATIONS_LABEL)
    return out

def ask(prompt, env=None, system=SYSTEM):
    env = os.environ if env is None else env
    tried=[]
    for name in configured(env):
        try:
            if name=="databricks":
                host=env["DATABRICKS_HOST"].rstrip("/")
                if not host.startswith("http"): host="https://"+host
                return {"text":_openai(f"{host}/ai-gateway/mlflow/v1/chat/completions",
                    env["DATABRICKS_TOKEN"], env.get("DATABRICKS_MODEL","databricks-qwen3-next-80b-a3b-instruct"), prompt, system),
                    "provider":name,"mode":"live"}
            if name=="gemini":
                model=env.get("GEMINI_MODEL","gemini-3.5-flash")
                d=_post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    {"systemInstruction":{"parts":[{"text":system}]},
                     "contents":[{"parts":[{"text":prompt}]}]},
                    {"x-goog-api-key":env["GEMINI_API_KEY"]})
                return {"text":d["candidates"][0]["content"]["parts"][0]["text"],"provider":name,"mode":"live"}
            if name=="groq":
                return {"text":_openai("https://api.groq.com/openai/v1/chat/completions",
                    env["GROQ_API_KEY"], env.get("GROQ_MODEL","llama-3.3-70b-versatile"), prompt, system),
                    "provider":name,"mode":"live"}
            if name=="openrouter":
                return {"text":_openai("https://openrouter.ai/api/v1/chat/completions",
                    env["OPENROUTER_API_KEY"], env.get("OPENROUTER_MODEL","meta-llama/llama-3.3-70b-instruct:free"), prompt, system),
                    "provider":name,"mode":"live"}
            if name=="own":
                return {"text":_openai(env["JABAR_BRAIN_URL"].rstrip("/")+"/v1/chat/completions",
                    env.get("JABAR_BRAIN_KEY","none"), env.get("JABAR_BRAIN_MODEL","qwen3:14b"), prompt, system),
                    "provider":name,"mode":"live"}
            if name==POLLINATIONS_LABEL:
                return {"text":_pollinations(prompt, env, system),
                        "provider":POLLINATIONS_LABEL,"mode":"live","free":True,
                        "rate_limit":"1 request / 45s (anonymous, no key)",
                        "tried":tried}
        except PollinationsRateLimited as e:
            return {"text":queue_message(e.retry_after),
                    "provider":POLLINATIONS_LABEL,"mode":"queued","free":True,
                    "retry_after_seconds":e.retry_after,"tried":tried}
        except Exception as e:
            tried.append(f"{name}: {type(e).__name__}")
    return {"text":("⚠️ عقل جبّار غير موصول بعد على هذا السيرفر، "
                    "والعقل المجاني (pollinations-free) غير متاح حالياً.\n"
                    "فعّل DATABRICKS_HOST+DATABRICKS_TOKEN أو GEMINI_API_KEY "
                    "في إعدادات Render ثم أعد النشر، وسأجيب فعلياً."),
            "provider":None,"mode":"mock","tried":tried}
