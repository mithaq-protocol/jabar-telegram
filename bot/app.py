"""JABAR Telegram bot — stdlib webhook service for Render free.
Env: TELEGRAM_BOT_TOKEN (Render env only, never chat/code), PORT,
     brain env (see brain.py), JABAR_DB, WEBHOOK_SECRET optional.
Endpoints: GET / health, POST /webhook/<secret?> Telegram updates.
"""
import json, os, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import brain, mithaq, store

PERSONAS={
 "default":"جبّار العام","libyan":"🇱🇾 ليبي","egyptian":"🇪🇬 مصري","gulf":"🇸🇦 خليجي",
 "levantine":"🇱🇧 شامي","maghrebi":"🇲🇦 مغاربي","coder":"💻 مبرمج","teacher":"🎓 معلم","business":"💼 أعمال"}
PERSONA_PROMPT={k:f"تحدث بشخصية {v} وبلهجتها بطبيعية." for k,v in PERSONAS.items()}

HELP=("🤖 *جبّار JABAR — أوامر*\n"
 "/ask سؤالك — اسأل العقل\n"
 "/swarm مهمة — سرب وكلاء: مخطط/باحث/مبرمج/ناقد/مراجع\n"
 "/mithaq 250 500 data 70 — فحص مخاطر صفقة: مبلغ حد فئة ثقة\n"
 "/personas — الشخصيات واللهجات\n"
 "/points — نقاطك ورابط إحالتك\n"
 "/vip — VIP بنجوم تيليجرام\n"
 "/help — هذه المساعدة\n"
 "أو ابعث أي رسالة وسأرد عليك مباشرة.")

def tg(method, payload, token=None, opener=None):
    token=token or os.environ.get("TELEGRAM_BOT_TOKEN","")
    url=f"https://api.telegram.org/bot{token}/{method}"
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),
        headers={"Content-Type":"application/json"},method="POST")
    open_fn=opener or urllib.request.urlopen
    with open_fn(req,timeout=30) as r:
        return json.loads(r.read().decode())

def send(chat_id, text, token=None, opener=None):
    return tg("sendMessage",{"chat_id":chat_id,"text":text[:4000]},token,opener)

def handle_update(update, conn=None, token=None, opener=None, env=None):
    msg=update.get("message") or update.get("edited_message") or {}
    chat=(msg.get("chat") or {}).get("id"); user=msg.get("from") or {}
    text=(msg.get("text") or "").strip()
    if not chat or not text: return {"ok":True,"ignored":True}
    conn=conn or store.db()
    ref=None
    if text.startswith("/start"):
        parts=text.split()
        if len(parts)>1 and parts[1].isdigit(): ref=int(parts[1])
    u,is_new=store.ensure_user(conn,user.get("id",chat),user.get("username"),ref)
    def reply(t): return send(chat,t,token,opener)
    cmd=text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
    arg=text[len(text.split()[0]):].strip() if cmd else text
    if cmd=="/start":
        reply("🔥 أهلاً بك في *جبّار JABAR*\nذكاء عربي قوي بثقة ميثاق.\n"
              f"🎁 نقاط ترحيب: {u['points']}\n\n"+HELP)
    elif cmd=="/help": reply(HELP)
    elif cmd=="/personas":
        reply("🎭 الشخصيات:\n"+"\n".join(f"/persona_{k} — {v}" for k,v in PERSONAS.items()))
    elif cmd.startswith("/persona_"):
        key=cmd.replace("/persona_","")
        if key in PERSONAS:
            store.set_persona(conn,u["id"],key); reply(f"✅ شخصيتك الآن: {PERSONAS[key]}")
        else: reply("شخصية غير معروفة. /personas")
    elif cmd=="/points":
        bot=os.environ.get("TELEGRAM_BOT_USERNAME","JabarBot")
        reply(f"⭐ نقاطك: {u['points']}\n🔗 رابط إحالتك: https://t.me/{bot}?start={u['id']}\n"
              "كل صديق ينضم: +50 لك و+20 له.")
    elif cmd=="/vip":
        reply("👑 *VIP بنجوم تيليجرام*\n"
              "قريباً: أولوية سرعة، سرب كامل، ذاكرة موسعة.\n"
              "بصدق: الدفع بالنجوم غير مفعّل بعد في هذه النسخة — لا تدفع لأحد يدّعي غير ذلك.")
    elif cmd=="/mithaq":
        try:
            amount,cap,cat,trust=mithaq.parse_mithaq_args(arg)
            r=mithaq.risk_check(amount,cap,cat,trust=trust,floor=55)
            reply(f"🛡️ *فحص ميثاق*\n{r['label']} — درجة المخاطر {r['risk_score']}/100\n"
                  +"\n".join("• "+x for x in r["reasons"]))
            store.add_points(conn,u["id"],2)
        except Exception:
            reply("الاستخدام: /mithaq 250 500 data 70\n(المبلغ، حد التفويض، الفئة، ثقة الطرف)")
    elif cmd=="/swarm":
        if not arg: reply("الاستخدام: /swarm اكتب خطة إطلاق منتج")
        else:
            roles=["مخطط","باحث","مبرمج","ناقد","مراجع"]
            out=[]
            for role in roles:
                r=brain.ask(f"أنت {role} في سرب جبّار. مهمة: {arg}\nقدّم مساهمتك باختصار قوي.",
                            env=env, system=brain.SYSTEM+f" دورك: {role}.")
                out.append(f"🔹 *{role}:*\n{r['text'][:600]}")
                if r["mode"] in ("mock","queued"): break
            reply("🐝 *سرب جبّار*\n\n"+"\n\n".join(out))
            store.add_points(conn,u["id"],5)
    elif cmd=="/ask" or not cmd:
        q=arg if cmd=="/ask" else text
        if not q: reply("اسألني: /ask ما هي عاصمة ليبيا؟")
        else:
            persona=u.get("persona") or "default"
            r=brain.ask(q,env=env,system=brain.SYSTEM+" "+PERSONA_PROMPT.get(persona,""))
            badge=f"\n\n— {r['provider']}" if r["provider"] else ""
            reply(r["text"]+badge); store.add_points(conn,u["id"],1)
    else:
        reply("أمر غير معروف.\n"+HELP)
    return {"ok":True}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _json(self,obj,code=200):
        body=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path in ("/","/health"):
            self._json({"status":"ok","name":"JABAR Telegram","brain":brain.configured() or "mock",
                        "commands":["/start","/ask","/swarm","/mithaq","/personas","/points","/vip","/help"]})
        else: self._json({"error":"not found"},404)
    def do_POST(self):
        secret=os.environ.get("WEBHOOK_SECRET","")
        if self.path!="/webhook" and not (secret and self.path==f"/webhook/{secret}"):
            return self._json({"error":"not found"},404)
        length=int(self.headers.get("Content-Length") or 0)
        try:
            update=json.loads(self.rfile.read(length) or b"{}")
            self._json(handle_update(update))
        except Exception as e:
            self._json({"ok":False,"error":type(e).__name__},200)  # ack to Telegram

def main():
    port=int(os.environ.get("PORT","8092"))
    print(f"JABAR Telegram on :{port} brain={brain.configured() or 'mock'}")
    ThreadingHTTPServer(("0.0.0.0",port),Handler).serve_forever()
if __name__=="__main__": main()
