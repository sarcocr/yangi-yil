"""Telegram bot (long polling, stdlib only). Talks to the same Service/DB as the Mini App."""
import json, logging, threading, time, urllib.request, urllib.error
log = logging.getLogger("sarco.bot")

T = {
 "uz": {"hello": "🎄 SARCO’ga xush kelibsiz, {n}!\nArchangizni yarating, do‘stlaringizni o‘yinga taklif qiling va Yangi yil mo‘jizasini kuting.", "pick": "Tilni tanlang:",
        "tree": "🎄 Mening archam", "game": "🎮 Do‘stlar bilan o‘yin", "card": "🎁 Tabrik yaratish", "wish": "💌 Tilaklar qutisi", "res": "📊 Natijalarim", "me": "👤 Profilim",
        "lang": "🌐 Til", "help": "ℹ️ Yordam", "open": "🎄 Archani ochish", "share": "📤 Do‘stga ulashish", "invited": "🎁 Do‘stingiz sizni o‘yinga taklif qildi! Tugmani bosib 12 ta savolga javob bering.",
        "helptxt": "SARCO: archa yarating, havolani do‘stlarga yuboring, ular sizni qanchalik bilishini ko‘ring. Menyu tugmalari Mini App’ni ochadi.",
        "n_friend": "✅ {f} o‘yinni tugatdi: {s}/12", "n_reward": "🎁 Archangiz yangi bezak oldi!", "soon": "Tez orada", "saved": "Til saqlandi ✅", "blocked": "Hisobingiz bloklangan."},
 "ru": {"hello": "🎄 Добро пожаловать в SARCO, {n}!\nСоздайте ёлку, пригласите друзей в игру и ждите новогоднее чудо.", "pick": "Выберите язык:",
        "tree": "🎄 Моя ёлка", "game": "🎮 Игра с друзьями", "card": "🎁 Создать открытку", "wish": "💌 Ящик желаний", "res": "📊 Мои результаты", "me": "👤 Профиль",
        "lang": "🌐 Язык", "help": "ℹ️ Помощь", "open": "🎄 Открыть ёлку", "share": "📤 Поделиться с другом", "invited": "🎁 Друг приглашает вас в игру! Нажмите кнопку и ответьте на 12 вопросов.",
        "helptxt": "SARCO: создайте ёлку, отправьте ссылку друзьям и узнайте, как хорошо они вас знают. Кнопки меню открывают Mini App.",
        "n_friend": "✅ {f} завершил(а) игру: {s}/12", "n_reward": "🎁 Ваша ёлка получила новое украшение!", "soon": "Скоро", "saved": "Язык сохранён ✅", "blocked": "Ваш аккаунт заблокирован."},
 "en": {"hello": "🎄 Welcome to SARCO, {n}!\nGrow your tree, invite friends to play and wait for the New Year magic.", "pick": "Choose your language:",
        "tree": "🎄 My tree", "game": "🎮 Play with friends", "card": "🎁 Make a card", "wish": "💌 Wish box", "res": "📊 My results", "me": "👤 Profile",
        "lang": "🌐 Language", "help": "ℹ️ Help", "open": "🎄 Open tree", "share": "📤 Share with a friend", "invited": "🎁 A friend invited you to play! Tap the button and answer 12 questions.",
        "helptxt": "SARCO: grow a tree, send the link to friends and see how well they know you. Menu buttons open the Mini App.",
        "n_friend": "✅ {f} finished the game: {s}/12", "n_reward": "🎁 Your tree got a new ornament!", "soon": "Coming soon", "saved": "Language saved ✅", "blocked": "Your account is blocked."}}

PICK_ALL = "🌐 Tilni tanlang · Выберите язык · Choose your language"

class Bot:
    def __init__(self, token, svc, webapp_url, base="https://api.telegram.org"):
        self.token, self.svc, self.base = token, svc, base.rstrip("/")
        w = (webapp_url or "").strip().rstrip("/")
        self.web = w if w.startswith("https://") or w.startswith("http://") else ("https://" + w if w else "")
        self.stop = threading.Event(); self.photo_id = None

    def api(self, method, **p):
        data = json.dumps(p).encode(); last = None
        for attempt in range(3):  # transient network resets (Errno 104) are retried; HTTP errors are not
            req = urllib.request.Request(f"{self.base}/bot{self.token}/{method}", data=data, headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=40) as r: return json.loads(r.read())["result"]
            except urllib.error.HTTPError as e:
                log.error("telegram %s -> HTTP %s %s", method, e.code, e.read()[:200]); raise
            except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
                last = e; log.warning("telegram %s network error (try %s/3): %s", method, attempt + 1, e); time.sleep(1 + attempt)
        raise last
    def send_photo(self, chat_id, png: bytes, caption="", reply_markup=None):
        """Upload a PNG to a chat (multipart/form-data, stdlib only)."""
        import uuid; bd = uuid.uuid4().hex; parts = []
        for k, v in (("chat_id", str(chat_id)), ("caption", caption[:1000]), ("reply_markup", json.dumps(reply_markup) if reply_markup else "")):
            if v: parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="photo"; filename="tabrik.png"\r\nContent-Type: image/png\r\n\r\n'.encode() + png + b"\r\n")
        parts.append(f"--{bd}--\r\n".encode())
        req = urllib.request.Request(f"{self.base}/bot{self.token}/sendPhoto", data=b"".join(parts), headers={"Content-Type": f"multipart/form-data; boundary={bd}"})
        with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())["result"]

    def share_markup(self, lang, image_url, text=""):
        from urllib.parse import quote
        return {"inline_keyboard": [[{"text": T[lang]["share"], "url": f"https://t.me/share/url?url={quote(image_url, safe='')}&text={quote(text[:300], safe='')}"}]]}

    # ---------- keyboards
    def menu(self, lang, code=None):
        t = T[lang]; w = lambda text, path: {"text": text, "web_app": {"url": f"{self.web}/{path}"}}
        if not self.web.startswith("https://"): w = lambda text, path: {"text": text, "callback_data": "soon"}  # Telegram requires https for web_app
        return {"inline_keyboard": [[w(t["tree"], "#tree")], [w(t["game"], "#game"), w(t["card"], "#tabrik")], [w(t["wish"], "#wish"), w(t["res"], "#res")],
                [w(t["me"], "#me"), {"text": t["lang"], "callback_data": "lang"}], [{"text": t["help"], "callback_data": "help"}]]}
    @property
    def LANGS(self): return self.langs()

    def langs(self, code=""):
        suf = ":" + code if code else ""
        return {"inline_keyboard": [[{"text": "🇺🇿 O‘zbekcha", "callback_data": "L:uz" + suf}, {"text": "🇷🇺 Русский", "callback_data": "L:ru" + suf}, {"text": "🇬🇧 English", "callback_data": "L:en" + suf}]]}

    def welcome(self, chat, u, lang, code=""):
        """Banner photo + greeting + menu; then, for a friend's link, the button that opens that tree."""
        t = T[lang]; text = t["hello"].format(n=u["first_name"] or ""); kb = self.menu(lang); sent = False
        if self.web.startswith("https://"):
            try:
                r = self.api("sendPhoto", chat_id=chat, photo=self.photo_id or f"{self.web}/welcome.jpg", caption=text, reply_markup=kb)
                if isinstance(r, dict) and r.get("photo"): self.photo_id = r["photo"][-1]["file_id"]
                sent = True
            except Exception: log.exception("sendPhoto failed; falling back to text")
        if not sent: self.api("sendMessage", chat_id=chat, text=text, reply_markup=kb)
        if code and self.web.startswith("https://"):
            self.api("sendMessage", chat_id=chat, text=t["invited"], reply_markup={"inline_keyboard": [[{"text": t["open"], "web_app": {"url": f"{self.web}/?code={code}"}}]]})

    # ---------- updates
    def handle(self, upd):
        if "message" in upd: self.on_message(upd["message"])
        elif "callback_query" in upd: self.on_callback(upd["callback_query"])

    def _user(self, frm):
        return self.svc.login({"id": frm["id"], "first_name": frm.get("first_name", ""), "username": frm.get("username"), "language_code": frm.get("language_code")})

    def on_message(self, m):
        if m.get("chat", {}).get("type") != "private" or "from" not in m: return
        text = (m.get("text") or "").strip(); chat = m["chat"]["id"]
        try: u = self._user(m["from"])
        except Exception as e:
            if getattr(e, "code", "") == "blocked": self.api("sendMessage", chat_id=chat, text=T["uz"]["blocked"])
            return
        lang = u["lang"]; t = T[lang]
        if text.startswith("/start"):
            payload = text[6:].strip(); code = payload[5:45] if payload.startswith("tree_") else ""
            if not u["lang_chosen"]:  # step 1: language first, then the welcome screen (invite code travels in the button)
                self.api("sendMessage", chat_id=chat, text=PICK_ALL, reply_markup=self.langs(code)); return
            self.welcome(chat, u, lang, code)
        elif text.startswith("/help"): self.api("sendMessage", chat_id=chat, text=t["helptxt"], reply_markup=self.menu(lang))
        elif text.startswith("/lang"): self.api("sendMessage", chat_id=chat, text=t["pick"], reply_markup=self.LANGS)
        elif text.startswith("/menu"): self.api("sendMessage", chat_id=chat, text=t["hello"].format(n=u["first_name"] or ""), reply_markup=self.menu(lang))

    def on_callback(self, c):
        u = self._user(c["from"]); chat = c["message"]["chat"]["id"]; d = c.get("data", ""); lang = u["lang"]
        if d.startswith("L:") and d[2:4] in T:
            self.svc.settings(u, lang=d[2:4]); lang = d[2:4]; code = d[5:45] if d[4:5] == ":" else ""
            self.api("answerCallbackQuery", callback_query_id=c["id"], text=T[lang]["saved"])
            self.welcome(chat, self._user(c["from"]), lang, code); return
        self.api("answerCallbackQuery", callback_query_id=c["id"], text=T[lang]["soon"] if d == "soon" else None)
        if d == "lang": self.api("sendMessage", chat_id=chat, text=T[lang]["pick"], reply_markup=self.LANGS)
        elif d == "help": self.api("sendMessage", chat_id=chat, text=T[lang]["helptxt"])

    # ---------- notifications (outbox -> Telegram), retry on failure, blocked-bot safe
    def flush_outbox(self):
        for n in self.svc.outbox():
            u = self.svc._1("SELECT lang FROM users WHERE tg_id=?", n["tg_id"]); lang = u["lang"] if u else "uz"; p = json.loads(n["payload"])
            text = T[lang]["n_friend"].format(f=p.get("friend", ""), s=p.get("score", 0)) if n["kind"] == "friend_finished" else T[lang]["n_reward"]
            try: self.api("sendMessage", chat_id=n["tg_id"], text=text); self.svc.mark_sent(n["id"])
            except urllib.error.HTTPError as e:
                if e.code in (400, 403): self.svc.mark_sent(n["id"])  # user blocked the bot / chat gone: do not retry forever
            except Exception: log.exception("outbox send failed; will retry")

    def run(self):
        try: self.api("deleteWebhook")
        except Exception: log.exception("deleteWebhook failed")
        off = 0
        while not self.stop.is_set():
            try:
                for upd in self.api("getUpdates", offset=off, timeout=25, allowed_updates=["message", "callback_query"]):
                    off = upd["update_id"] + 1
                    try: self.handle(upd)
                    except Exception: log.exception("update failed")
                self.flush_outbox(); self.fails = 0
            except urllib.error.HTTPError as e:
                log.error("getUpdates HTTP %s (409 = another instance uses this token)", e.code); time.sleep(5)
            except Exception as e:  # network problems (e.g. connection reset): one short line, growing pause, never crash
                fails = getattr(self, "fails", 0) + 1; self.fails = fails
                log.error("cannot reach Telegram (%s): %s", type(e).__name__, e) if fails < 4 or fails % 20 == 0 else None
                time.sleep(min(30, 2 * fails))
