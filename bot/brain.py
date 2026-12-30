"""JABAR brain via env only: Databricks / Gemini / Groq / OpenRouter / own brain.
No keys in code. Honest mock when nothing configured."""
import json, os, urllib.request, urllib.error

SYSTEM = ("أنت جبّار JABAR على تيليجرام، مساعد عربي أولاً قوي ومباشر. "
          "أجب بلغة المستخدم وبلهجته، بصدق ودقة، واختصر دون إخلال.")

def _post(url, payload, headers=None, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
        headers={"Content-Type":"application/json", **(headers or {})}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def _openai(url, key, model, prompt, system=SYSTEM):
    d = _post(url, {"model":model,"messages":[{"role":"system","content":system},
        {"role":"user","content":prompt}]}, {"Authorization":f"Bearer {key}"})
    return d["choices"][0]["message"]["content"]

def configured(env=None):
    env = os.environ if env is None else env
    out=[]
    if env.get("DATABRICKS_HOST") and env.get("DATABRICKS_TOKEN"): out.append("databricks")
    if env.get("GEMINI_API_KEY"): out.append("gemini")
    if env.get("GROQ_API_KEY"): out.append("groq")
    if env.get("OPENROUTER_API_KEY"): out.append("openrouter")
    if env.get("JABAR_BRAIN_URL"): out.append("own")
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
        except Exception as e:
            tried.append(f"{name}: {type(e).__name__}")
    return {"text":("⚠️ عقل جبّار غير موصول بعد على هذا السيرفر.\n"
                    "فعّل DATABRICKS_HOST+DATABRICKS_TOKEN أو GEMINI_API_KEY "
                    "في إعدادات Render ثم أعد النشر، وسأجيب فعلياً."),
            "provider":None,"mode":"mock","tried":tried}
