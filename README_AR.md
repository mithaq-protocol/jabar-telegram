# جبّار على تيليجرام 🤖

بوت تيليجرام عربي: اسأل العقل، سرب وكلاء، فحص ميثاق، شخصيات ولهجات، نقاط وإحالات.

## الأوامر
- `/start` ترحيب ونقاط — `/ask سؤالك` — أو أي رسالة مباشرة
- `/swarm مهمة` سرب: مخطط/باحث/مبرمج/ناقد/مراجع
- `/mithaq 250 500 data 70` فحص مخاطر صفقة (مبلغ، حد تفويض، فئة، ثقة الطرف)
- `/personas` ثم `/persona_libyan` إلخ — `/points` نقاط وإحالة — `/vip` — `/help`

## التشغيل (BotFather + Render مجاني)
1. في تيليجرام افتح **@BotFather** ← `/newbot` ← اسم وعنوان ينتهي بـ bot.
2. BotFather يعطيك **توكن** — ما تبعثهش في أي محادثة أبداً.
3. انشر هذا الكود على Render (خدمة Web مجانية، `render.yaml` جاهز).
4. في Render ← Environment أضف:
   - `TELEGRAM_BOT_TOKEN` = التوكن (عندك أنت فقط)
   - `TELEGRAM_BOT_USERNAME` = عنوان البوت بلا @
   - عقل واحد على الأقل: `DATABRICKS_HOST` + `DATABRICKS_TOKEN` أو `GEMINI_API_KEY` أو `JABAR_BRAIN_URL`
5. فعّل الويبهوك (استبدل القيم، من متصفحك أنت):
   `https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://<خدمتك>.onrender.com/webhook`
6. افتح البوت وابعت `/start`.

## صدق
- بلا عقل موصول يرد البوت برسالة صريحة، لا إجابات وهمية.
- VIP بالنجوم غير مفعّل بعد — مكان محجوز بلا دفع.
- نقاط/إحالات SQLite؛ على Render المجاني القرص مؤقت، قد تُصفّر النقاط عند إعادة النشر.
- الخدمة المجانية تنام بعد خمول؛ أول رسالة بعدها قد تتأخر ~دقيقة.

## محلي / Termux
```bash
python3 -m bot.app   # http://localhost:8092/health
python3 -m unittest discover tests
```

## عقل مجاني فوري بلا مفتاح (pollinations-free)
بلا أي مفتاح يجيب البوت الآن عبر Pollinations المجاني كبديل أخير قبل رسالة
"غير موصول"، موسوماً `pollinations-free` تحت الرد. حدّ المجهول: **طلب واحد
كل 45 ثانية** — ما زاد يتلقى رسالة انتظار عربية بعدّاد. أي عقل خاص/مفتاح
يتقدم عليه. إيقافه: `JABAR_POLLINATIONS=off`.
