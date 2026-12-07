"""Majburiy obuna: foydalanuvchi kanalga a'zo bo'lmaguncha bot ishlamaydi.
Bot kanalda ADMIN bo'lishi shart (Telegram faqat shunda getChatMember'ga javob beradi).
Adminlar (ADMIN_TELEGRAM_IDS) tekshiruvdan ozod. Tekshirib bo'lmasa (bot kanalda admin emas / tarmoq xatosi) bot to'xtab qolmasin deb ruxsat beriladi va adminlarga ogohlantirish yuboriladi."""
import logging, re, time, urllib.error
log = logging.getLogger("sarco.gate")
DEFAULT_CHANNEL = "@yangiyil_tabrigi2027"
G = {
 "uz": {"ask": "📢 Botdan foydalanish uchun avval kanalimizga obuna bo‘ling:\n\n{ch}\n\nObuna bo‘lgach, «✅ Obuna bo‘ldim» tugmasini bosing.", "join": "📢 Kanalga o‘tish", "done": "✅ Obuna bo‘ldim", "no": "❌ Siz hali kanalga obuna bo‘lmagansiz", "ok": "✅ Rahmat! Obuna tasdiqlandi"},
 "ru": {"ask": "📢 Чтобы пользоваться ботом, сначала подпишитесь на наш канал:\n\n{ch}\n\nПосле подписки нажмите «✅ Я подписался».", "join": "📢 Перейти в канал", "done": "✅ Я подписался", "no": "❌ Вы ещё не подписались на канал", "ok": "✅ Спасибо! Подписка подтверждена"},
 "en": {"ask": "📢 To use the bot, please subscribe to our channel first:\n\n{ch}\n\nThen tap “✅ I subscribed”.", "join": "📢 Open channel", "done": "✅ I subscribed", "no": "❌ You have not subscribed yet", "ok": "✅ Thanks! Subscription confirmed"},
}

def parse_channel(v):
    v = (v or "").strip()
    m = re.search(r"(?:t\.me/|^@?)([A-Za-z0-9_]{4,})/?$", v)
    return "@" + m.group(1) if m else ""

class Gate:
    def __init__(self, bot, channel=DEFAULT_CHANNEL, ttl=600):
        self.bot, self.channel, self.ttl = bot, parse_channel(channel), ttl
        self.cache = {}; self.warned = False          # tg_id -> time of last positive check
    @property
    def url(self): return f"https://t.me/{self.channel[1:]}"
    @property
    def on(self): return bool(self.channel)

    def _warn_admins(self, why):
        if self.warned: return
        self.warned = True; log.error("OBUNA TEKSHIRUVI ISHLAMAYAPTI (%s). Botni %s kanaliga ADMIN qiling!", why, self.channel)
        for a in self.bot.svc.admins:
            try: self.bot.api("sendMessage", chat_id=a, text=f"⚠️ Majburiy obuna ishlamayapti: bot {self.channel} kanalida admin emas ({why}). Botni kanalga admin qilib qo‘shing — shundan keyin obuna tekshiruvi yoqiladi. Hozircha hamma o‘ta oladi.")
            except Exception: pass

    def is_member(self, tg_id, fresh=False):
        if not self.on or tg_id in self.bot.svc.admins: return True
        if not fresh and time.time() - self.cache.get(tg_id, 0) < self.ttl: return True
        try: r = self.bot.api("getChatMember", chat_id=self.channel, user_id=tg_id)
        except urllib.error.HTTPError as e: self._warn_admins(f"HTTP {e.code}"); return True
        except Exception: log.exception("getChatMember failed"); return True
        st = r.get("status") if isinstance(r, dict) else None
        if st is None: return True                    # javob tushunarsiz: foydalanuvchini to'smaymiz
        ok = st in ("creator", "administrator", "member") or (st == "restricted" and bool(r.get("is_member")))
        if ok: self.cache[tg_id] = time.time()
        else: self.cache.pop(tg_id, None)
        return ok

    def ask(self, chat, lang, code=""):
        g = G.get(lang, G["uz"]); cb = ("sub:" + code)[:60]
        self.bot.api("sendMessage", chat_id=chat, text=g["ask"].format(ch=self.channel), disable_web_page_preview=True,
                     reply_markup={"inline_keyboard": [[{"text": g["join"], "url": self.url}], [{"text": g["done"], "callback_data": cb}]]})
