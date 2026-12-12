"""Telegram bot (long polling, stdlib only). Talks to the same Service/DB as the Mini App."""
import json, logging, os, re, threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from urllib.parse import quote
from .timeutil import TASHKENT, new_year_unlock, now_utc
from .cardflow import CardFlow
from .remind import REM
from .gate import Gate, G as GATE_T, DEFAULT_CHANNEL
from .admin import Admin
from .boxtext import bx
from .extratext import ex
from .photoflow import PhotoFlow
from .channel.manager import Manager
log = logging.getLogger("sarco.bot")

T = {
 "uz": {"hello": "🎄 SARCO’ga xush kelibsiz, {n}!\nArchangizni yarating, do‘stlaringizni o‘yinga taklif qiling va Yangi yil mo‘jizasini kuting.", "pick": "Tilni tanlang:",
        "tree": "🎄 Mening archam", "game": "🎮 Do‘stlar bilan o‘yin", "card": "🎁 Tabrik yaratish", "wish": "📬 Yangi yil qutisi", "res": "📊 Natijalarim", "me": "👤 Profilim",
        "lang": "🌐 Til", "help": "ℹ️ Yordam", "open": "🎄 Archani ochish", "share": "📤 Do‘stga ulashish", "invited": "🎁 Do‘stingiz sizni o‘yinga taklif qildi! Tugmani bosib 12 ta savolga javob bering.",
        "helptxt": "SARCO: archa yarating, havolani do‘stlarga yuboring, ular sizni qanchalik bilishini ko‘ring. Tabrik yaratish — shu chatning o‘zida (/tabrik). Qolgan menyu tugmalari Mini App’ni ochadi.",
        "n_friend": "✅ {f} o‘yinni tugatdi: {s}/12", "n_reward": "🎁 Archangiz yangi bezak oldi!", "soon": "Tez orada", "saved": "Til saqlandi ✅", "blocked": "Hisobingiz bloklangan."},
 "ru": {"hello": "🎄 Добро пожаловать в SARCO, {n}!\nСоздайте ёлку, пригласите друзей в игру и ждите новогоднее чудо.", "pick": "Выберите язык:",
        "tree": "🎄 Моя ёлка", "game": "🎮 Игра с друзьями", "card": "🎁 Создать открытку", "wish": "📬 Новогодний ящик", "res": "📊 Мои результаты", "me": "👤 Профиль",
        "lang": "🌐 Язык", "help": "ℹ️ Помощь", "open": "🎄 Открыть ёлку", "share": "📤 Поделиться с другом", "invited": "🎁 Друг приглашает вас в игру! Нажмите кнопку и ответьте на 12 вопросов.",
        "helptxt": "SARCO: создайте ёлку, отправьте ссылку друзьям и узнайте, как хорошо они вас знают. Кнопки меню открывают Mini App.",
        "n_friend": "✅ {f} завершил(а) игру: {s}/12", "n_reward": "🎁 Ваша ёлка получила новое украшение!", "soon": "Скоро", "saved": "Язык сохранён ✅", "blocked": "Ваш аккаунт заблокирован."},
 "en": {"hello": "🎄 Welcome to SARCO, {n}!\nGrow your tree, invite friends to play and wait for the New Year magic.", "pick": "Choose your language:",
        "tree": "🎄 My tree", "game": "🎮 Play with friends", "card": "🎁 Make a card", "wish": "📬 New Year box", "res": "📊 My results", "me": "👤 Profile",
        "lang": "🌐 Language", "help": "ℹ️ Help", "open": "🎄 Open tree", "share": "📤 Share with a friend", "invited": "🎁 A friend invited you to play! Tap the button and answer 12 questions.",
        "helptxt": "SARCO: grow a tree, send the link to friends and see how well they know you. Menu buttons open the Mini App.",
        "n_friend": "✅ {f} finished the game: {s}/12", "n_reward": "🎁 Your tree got a new ornament!", "soon": "Coming soon", "saved": "Language saved ✅", "blocked": "Your account is blocked."}}

GRP_BTN = {"uz": "👥 Sinf / jamoa qutisi", "ru": "👥 Ящик класса / команды", "en": "👥 Class / team box"}

VOICE = {
 "uz": {"ask": "🎤 {n} uchun ovozli maktub yozing: mikrofonni bosib turing (60 soniyagacha). 1-yanvarda eshitadi.\nBekor qilish: /menu", "only": "🎤 Ovozli xabar yuboring yoki /menu bilan bekor qiling.", "long": "Xabar 60 soniyadan uzun. Qisqaroq qilib yuboring.", "done": "🔒 Ovozli maktub muhrlandi! 1-yanvar 00:00 da ochiladi.\nEndi o‘z qutingizni oching 👇", "limit": "Bu qutiga 3 tadan ko‘p maktub yozib bo‘lmaydi.", "fail": "Yuborib bo‘lmadi. Havoladan qayta kiring.", "label": "🎤 Ovozli maktub"},
 "ru": {"ask": "🎤 Запишите голосовое письмо для {n} (до 60 секунд). Услышит 1 января.\nОтмена: /menu", "only": "🎤 Отправьте голосовое или отмените через /menu.", "long": "Дольше 60 секунд. Запишите покороче.", "done": "🔒 Голосовое письмо запечатано! Откроется 1 января в 00:00.\nТеперь откройте свой ящик 👇", "limit": "В этот ящик не больше 3 писем.", "fail": "Не удалось. Откройте ссылку ещё раз.", "label": "🎤 Голосовое письмо"},
 "en": {"ask": "🎤 Record a voice letter for {n} (up to 60 seconds). They will hear it on 1 January.\nCancel: /menu", "only": "🎤 Send a voice message, or cancel with /menu.", "long": "Longer than 60 seconds. Please record a shorter one.", "done": "🔒 Voice letter sealed! It opens on 1 January at 00:00.\nNow open your own box 👇", "limit": "No more than 3 letters to this box.", "fail": "Could not send. Open the link again.", "label": "🎤 Voice letter"}}

PICK_ALL = "🌐 Tilni tanlang · Выберите язык · Choose your language"

class Bot:
    def __init__(self, token, svc, webapp_url, base="https://api.telegram.org"):
        self.token, self.svc, self.base = token, svc, base.rstrip("/")
        w = (webapp_url or "").strip().rstrip("/")
        self.web = w if w.startswith("https://") or w.startswith("http://") else ("https://" + w if w else "")
        self.stop = threading.Event(); self.photo_id = None
        self.cards = None            # CardStore (set by the HTTP server): public, expiring copies of cards for Telegram's share dialog
        self.username = ""; self._inline = False; self.clock = now_utc
        hours = [int(x) for x in os.environ.get("REMIND_HOURS", "11,16,20").replace(";", ",").split(",") if x.strip().isdigit() and 0 <= int(x) <= 23][:3]
        self.remind_hours = hours or [19]                             # Asia/Tashkent local hours; default: one a day
        self.remind_until = new_year_unlock(svc.unlock_at.year + 1) + timedelta(days=1)   # stop after New Year's day
        self.guest_first = os.environ.get("GUEST_FIRST", "1") != "0"
        self.flow = CardFlow(self); self.photo = PhotoFlow(self)
        self.gate = Gate(self, os.environ.get("REQUIRED_CHANNEL", DEFAULT_CHANNEL))   # REQUIRED_CHANNEL= (empty) turns the forced subscription off
        self.admin = Admin(self)
        self.mm = Manager(self)        # kanal avtoposti (AI Media Manager); MM_ENABLED=0 bilan o'chadi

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
    def send_media(self, method, field, chat_id, data: bytes, filename, ctype, caption="", reply_markup=None, parse_mode=""):
        """Upload a photo/document to a chat (multipart/form-data, stdlib only)."""
        import uuid; bd = uuid.uuid4().hex; parts = []
        for k, v in (("chat_id", str(chat_id)), ("caption", caption[:1000]), ("parse_mode", parse_mode), ("reply_markup", json.dumps(reply_markup) if reply_markup else "")):
            if v: parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\nContent-Type: {ctype}\r\n\r\n'.encode() + data + b"\r\n")
        parts.append(f"--{bd}--\r\n".encode())
        req = urllib.request.Request(f"{self.base}/bot{self.token}/{method}", data=b"".join(parts), headers={"Content-Type": f"multipart/form-data; boundary={bd}"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())["result"]
        except urllib.error.HTTPError as e:
            log.error("telegram %s -> HTTP %s %s", method, e.code, e.read()[:200]); raise

    def send_photo(self, chat_id, png: bytes, caption="", reply_markup=None):
        return self.send_media("sendPhoto", "photo", chat_id, png, "tabrik.png", "image/png", caption, reply_markup)

    def prepare_inline_photo(self, tg_id, photo_url, caption, markup):
        """Mini App'dagi WebApp.shareMessage(id) uchun tayyor xabar: odam istagan chatni tanlaydi, xabar «orqali @bot» belgisi bilan boradi."""
        import secrets
        r = self.api("savePreparedInlineMessage", user_id=tg_id, allow_user_chats=True, allow_bot_chats=True, allow_group_chats=True, allow_channel_chats=True,
                     result={"type": "photo", "id": secrets.token_hex(8), "photo_url": photo_url, "thumbnail_url": photo_url, "photo_width": 1080, "photo_height": 1200, "title": "Yangi yil qutisi", "caption": caption, "parse_mode": "HTML", "reply_markup": markup})
        return r.get("id") if isinstance(r, dict) else None

    def download_file(self, file_id):
        """Telegram fayli baytlari (getFile -> /file/bot<token>/<path>)."""
        info = self.api("getFile", file_id=file_id); path = info["file_path"]
        with urllib.request.urlopen(urllib.request.Request(f"{self.base}/file/bot{self.token}/{path}"), timeout=60) as r: return r.read()

    def get_username(self):
        """Bot's @username (cached); '' when it cannot be determined."""
        if not self.username:
            try:
                me = self.api("getMe"); self.username = me.get("username", "") if isinstance(me, dict) else ""
                self._inline = bool(isinstance(me, dict) and me.get("supports_inline_queries"))
            except Exception: pass
        return self.username

    def inline_enabled(self):
        """@BotFather'da /setinline yoqilgan bo'lsa True (getMe -> supports_inline_queries). Yoqilmagan bo'lsa «ulashish» eski usulda (havola) ishlaydi."""
        self.get_username(); return bool(self._inline)

    def share_token(self, jpg: bytes, kind):
        """Tabrikning 24 soatlik ochiq JPEG nusxasi + «switch_inline_query» uchun matn (kind: p = rasmli tabrik, c = boshqa tabriklar). Imkon bo'lmasa None."""
        if self.cards is None or not self.web.startswith("https://") or not self.inline_enabled(): return None
        return f"{kind}_{self.cards.put(jpg, 'jpg')}"

    def on_inline(self, q):
        """Do'st chatini tanlagach tabrik rasmi + pastida «Siz ham yasang» tugmasi (bosilsa — botga olib boradi) yuboriladi."""
        m = re.fullmatch(r"([pc])_([A-Za-z0-9_-]{16,40})", (q.get("query") or "").strip()); res = []
        if m and self.cards is not None and self.web.startswith("https://") and self.cards.get(m[2], "jpg"):
            try: lang = self._user(q["from"])["lang"]
            except Exception: lang = "uz"
            x = ex(lang); un = self.get_username(); url = f"{self.web}/card/{m[2]}.jpg"
            if un: res = [{"type": "photo", "id": m[2], "photo_url": url, "thumbnail_url": url, "photo_width": 1080, "photo_height": 1920, "caption": x["inl_cap"],
                           "reply_markup": {"inline_keyboard": [[{"text": x["ph_make" if m[1] == "p" else "cf_make"], "url": f"https://t.me/{un}"}]]}}]
        self.api("answerInlineQuery", inline_query_id=q["id"], results=res, cache_time=0, is_personal=True)

    def share_markup(self, lang, image_url, text=""):
        from urllib.parse import quote
        return {"inline_keyboard": [[{"text": T[lang]["share"], "url": f"https://t.me/share/url?url={quote(image_url, safe='')}&text={quote(text[:300], safe='')}"}]]}

    # ---------- keyboards
    def menu(self, lang, code=None):
        t = T[lang]; w = lambda text, path: {"text": text, "web_app": {"url": f"{self.web}/{path}"}}
        if not self.web.startswith("https://"): w = lambda text, path: {"text": text, "callback_data": "soon"}  # Telegram requires https for web_app
        return {"inline_keyboard": [[w(t["tree"], "?go=tree")], [w(t["game"], "?go=game"), {"text": t["card"], "callback_data": "cf:new"}], [w(t["wish"], "?go=box"), w(t["res"], "?go=res")], [{"text": ex(lang)["ph_btn"], "callback_data": "ph:new"}],
                [w(GRP_BTN[lang], "?go=grp")],
                [w(t["me"], "?go=me"), {"text": t["lang"], "callback_data": "lang"}], [{"text": t["help"], "callback_data": "help"}]]}
    @property
    def LANGS(self): return self.langs()

    def langs(self, code=""):
        suf = ":" + code if code else ""
        return {"inline_keyboard": [[{"text": "🇺🇿 O‘zbekcha", "callback_data": "L:uz" + suf}, {"text": "🇷🇺 Русский", "callback_data": "L:ru" + suf}, {"text": "🇬🇧 English", "callback_data": "L:en" + suf}]]}

    @staticmethod
    def pcode(payload):
        """/start yuklamasi -> havola kodi: archa kodi (oddiy), quti kodi («box_…») yoki «mybox»."""
        p = (payload or "").strip()
        if p.startswith("tree_") and re.fullmatch(r"[\w-]{1,40}", p[5:45]): return p[5:45]
        if p.startswith("box_") and re.fullmatch(r"box_[\w-]{12}", p[:16]): return p[:16]
        if p.startswith("grp_") and re.fullmatch(r"grp_[\w-]{12}", p[:16]): return p[:16]
        if p.startswith("voice_box_") and re.fullmatch(r"voice_box_[\w-]{12}", p[:22]): return p[:22]
        return "mybox" if p == "mybox" else ""

    def box_intro(self, chat, u, lang, code):
        """Quti havolasi bilan kirgan odamga: kimning qutisi ekani va «Maktub yozish» tugmasi (Mini App ichida)."""
        t = bx(lang)
        if code.startswith("grp_"): return self.group_intro(chat, u, lang, code)
        if code == "mybox":
            self.api("sendMessage", chat_id=chat, text=t["m_intro"], reply_markup={"inline_keyboard": [[self._web_btn(t["m_btn"], "?go=box")]]}); return
        o = self.svc._1("SELECT id, first_name FROM users WHERE box_code=? AND blocked=0", code)
        if not o: return
        if o["id"] == u["id"]: self.api("sendMessage", chat_id=chat, text=t["w_self"], reply_markup={"inline_keyboard": [[self._web_btn(t["m_btn"], "?go=box")]]}); return
        if not self.svc.box_locked(): self.api("sendMessage", chat_id=chat, text=t["w_open"]); return
        self.api("sendMessage", chat_id=chat, text=t["w_intro"].format(n=o["first_name"] or ""), reply_markup={"inline_keyboard": [[self._web_btn(t["w_btn"], f"?box={code}")]]})

    def voice_start(self, chat, u, lang, code):
        """«🎤 Ovozli maktub»: keyingi ovozli xabar shu qutiga tushadi."""
        o = self.svc._1("SELECT id, first_name FROM users WHERE box_code=? AND blocked=0", code[6:])
        if not o or o["id"] == u["id"]: return
        if not self.svc.box_locked(): self.api("sendMessage", chat_id=chat, text=bx(lang)["w_open"]); return
        self.svc.draft_set(u, {"step": "vc_wait", "code": code[6:]})
        self.api("sendMessage", chat_id=chat, text=VOICE[lang]["ask"].format(n=o["first_name"] or ""))

    def on_voice(self, chat, u, m):
        """True: xabar ovozli maktub kutish holatida ishlatildi."""
        d = self.svc.draft_get(u)
        if not d or d["step"] != "vc_wait": return False
        x = VOICE[u["lang"]]; v = m.get("voice"); text = (m.get("text") or "")
        if text.startswith("/"): self.svc.draft_clear(u); return False
        if not v: self.api("sendMessage", chat_id=chat, text=x["only"]); return True
        if v.get("duration", 0) > self.svc.VOICE_MAX_SEC: self.api("sendMessage", chat_id=chat, text=x["long"]); return True
        try: self.svc.box_send(u, d["code"], x["label"], voice=v["file_id"])
        except Exception as e:
            self.svc.draft_clear(u); self.api("sendMessage", chat_id=chat, text=x["limit"] if getattr(e, "code", "") == "letter_limit" else x["fail"]); return True
        self.svc.draft_clear(u)
        self.api("sendMessage", chat_id=chat, text=x["done"], reply_markup={"inline_keyboard": [[self._web_btn(bx(u["lang"])["m_btn"], "?go=box")]]}); return True

    def group_intro(self, chat, u, lang, code):
        x = ex(lang); g = self.svc._1("SELECT name FROM box_groups WHERE code=?", code)
        if not g: return
        if not self.svc.box_locked(): self.api("sendMessage", chat_id=chat, text=x["grp_open"]); return
        self.svc.group_join(u, code)
        self.api("sendMessage", chat_id=chat, text=x["grp_intro"].format(g=g["name"]), reply_markup={"inline_keyboard": [[self._web_btn(x["grp_write"], f"?grp={code}")]]})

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
        if code == "mybox" or code.startswith("box_") or code.startswith("grp_"):
            if self.web.startswith("https://"): self.box_intro(chat, u, lang, code)
        elif code and self.web.startswith("https://"):
            self.api("sendMessage", chat_id=chat, text=t["invited"], reply_markup={"inline_keyboard": [[{"text": t["open"], "web_app": {"url": f"{self.web}/?code={code}"}}]]})

    # ---------- updates
    def handle(self, upd):
        if "message" in upd: self.on_message(upd["message"])
        elif "callback_query" in upd: self.on_callback(upd["callback_query"])
        elif "inline_query" in upd: self.on_inline(upd["inline_query"])
        elif "poll" in upd: self.mm.on_poll(upd["poll"])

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
        if self.admin.on_message(m, u): return
        if self.mm.on_message(m, u): return
        if text.startswith("/start"):
            code = self.pcode(text[6:]); self.svc.set_source(u, code)
            if code.startswith("voice_"): self.voice_start(chat, u, lang, code); return
            # Do'st havolasi bilan kelgan mehmon: til va obuna so'ramasdan to'g'ri maktub yozishga (GUEST_FIRST=0 eski tartib)
            if self.guest_first and code.startswith(("box_", "grp_")) and self.web.startswith("https://") and (not u["lang_chosen"] or not self.gate.is_member(u["tg_id"])):
                self.box_intro(chat, u, lang, code); return
        elif self.on_voice(chat, u, m): return
        if text.startswith("/start") and not u["lang_chosen"]:     # 1-qadam: til tanlash (obunadan oldin)
            code = self.pcode(text[6:])
            self.api("sendMessage", chat_id=chat, text=PICK_ALL, reply_markup=self.langs(code)); return
        if not self.gate.is_member(u["tg_id"]):      # 2-qadam: majburiy obuna: kanalga a'zo bo'lmaguncha hech narsa ishlamaydi
            code = self.pcode(text[6:]) if text.startswith("/start") else ""
            self.gate.ask(chat, lang, code); return
        if (m.get("photo") or m.get("document")) and self.photo.on_photo(chat, u, m): return
        if not text.startswith("/"):
            if self.photo.on_text(chat, u, text): return
            self.flow.on_text(chat, u, text); return     # typed answers of the card builder (name / own wish / signature)
        if not text.startswith("/tabrik"): self.flow.reset_waiting(chat, u)
        if not text.startswith("/rasm") and self.photo.waiting(u): self.svc.draft_clear(u)
        if text.startswith("/rasm"): self.photo.start(chat, u)
        elif text.startswith("/tabrik"): self.flow.start(chat, u)
        elif text.startswith("/admin") or text.startswith("/bekor"): pass
        elif text.startswith("/eslatma"):
            r = REM[lang]; on = not self.svc._1("SELECT remind FROM users WHERE id=?", u["id"])["remind"]
            self.svc.set_remind_by_tg(u["tg_id"], on); self.api("sendMessage", chat_id=chat, text=r["on_done"] if on else r["off_done"])
        elif text.startswith("/remtest") and u["tg_id"] in self.svc.admins:   # admin only: preview all 3 reminders in your own chat
            tr = self.svc._tree_of(u["id"]); n = self.svc._1("SELECT COUNT(*) c FROM attempts WHERE tree_id=?", tr["id"])["c"] if tr else 0
            for slot in range(3): self._send_reminder({"tg_id": u["tg_id"], "lang": lang, "friends": (0 if slot != 1 else n), "code": tr["invite_code"] if tr and tr["answers_set"] else ""}, slot)
        elif text.startswith("/start"):
            code = self.pcode(text[6:])
            if not u["lang_chosen"]:  # step 1: language first, then the welcome screen (invite code travels in the button)
                self.api("sendMessage", chat_id=chat, text=PICK_ALL, reply_markup=self.langs(code)); return
            self.welcome(chat, u, lang, code)
        elif text.startswith("/help"): self.api("sendMessage", chat_id=chat, text=t["helptxt"], reply_markup=self.menu(lang))
        elif text.startswith("/lang"): self.api("sendMessage", chat_id=chat, text=t["pick"], reply_markup=self.LANGS)
        elif text.startswith("/menu"): self.api("sendMessage", chat_id=chat, text=t["hello"].format(n=u["first_name"] or ""), reply_markup=self.menu(lang))

    def on_callback(self, c):
        if c.get("data", "").startswith("mm:"): self.mm.on_callback(c); return    # kanal postidagi tugmalar: bosganni foydalanuvchi sifatida ro'yxatga olmaymiz
        u = self._user(c["from"]); chat = c["message"]["chat"]["id"]; d = c.get("data", ""); lang = u["lang"]
        if d.startswith("adm:"): self.admin.on_callback(c, u); return
        if d.startswith("sub:"): self.on_sub_check(c, u, chat, d[4:]); return
        if d.startswith("L:") and d[2:4] in T:
            self.svc.settings(u, lang=d[2:4]); lang = d[2:4]; code = d[5:45] if d[4:5] == ":" else ""
            self.api("answerCallbackQuery", callback_query_id=c["id"], text=T[lang]["saved"])
            if not self.gate.is_member(u["tg_id"]): self.gate.ask(chat, lang, code); return    # til tanlandi -> endi majburiy obuna
            self.welcome(chat, self._user(c["from"]), lang, code); return
        if not self.gate.is_member(u["tg_id"]):
            self.api("answerCallbackQuery", callback_query_id=c["id"], text=GATE_T.get(lang, GATE_T["uz"])["no"], show_alert=True); self.gate.ask(chat, lang); return
        if d.startswith("cf:"): self.flow.on_callback(c, u); return
        if d == "ph:new": self.api("answerCallbackQuery", callback_query_id=c["id"]); self.photo.start(chat, u); return
        if d.startswith("ph:"): self.photo.on_callback(c, u); return
        if d == "rem:off":
            self.svc.set_remind_by_tg(u["tg_id"], False); self.api("answerCallbackQuery", callback_query_id=c["id"], text=REM[lang]["off_done"]); return
        self.api("answerCallbackQuery", callback_query_id=c["id"], text=T[lang]["soon"] if d == "soon" else None)
        if d == "lang": self.api("sendMessage", chat_id=chat, text=T[lang]["pick"], reply_markup=self.LANGS)
        elif d == "help": self.api("sendMessage", chat_id=chat, text=T[lang]["helptxt"])

    def on_sub_check(self, c, u, chat, code):
        """«✅ Obuna bo'ldim» tugmasi: haqiqatan a'zo bo'lsa — /start davom etadi (til tanlash yoki bosh menyu)."""
        g = GATE_T.get(u["lang"], GATE_T["uz"])
        if not self.gate.is_member(u["tg_id"], fresh=True):
            self.api("answerCallbackQuery", callback_query_id=c["id"], text=g["no"], show_alert=True); return
        self.api("answerCallbackQuery", callback_query_id=c["id"], text=g["ok"])
        try: self.api("deleteMessage", chat_id=chat, message_id=c["message"]["message_id"])
        except Exception: pass
        code = code if code and len(code) <= 40 else ""
        if not u["lang_chosen"]: self.api("sendMessage", chat_id=chat, text=PICK_ALL, reply_markup=self.langs(code))
        else: self.welcome(chat, u, u["lang"], code)

    # ---------- notifications (outbox -> Telegram), retry on failure, blocked-bot safe
    def flush_outbox(self):
        for n in self.svc.outbox():
            u = self.svc._1("SELECT lang FROM users WHERE tg_id=?", n["tg_id"]); lang = u["lang"] if u else "uz"; p = json.loads(n["payload"])
            kw = {}
            if n["kind"] == "box_letter": text = bx(lang)["new"].format(n=p.get("count", 1)); kw["reply_markup"] = {"inline_keyboard": [[self._web_btn(bx(lang)["new_btn"], "?go=box")]]}
            elif n["kind"] == "box_thanks": text = ex(lang)["thanks"].format(n=p.get("from", "") or "…")
            elif n["kind"] == "group_letter": text = ex(lang)["grp_new"].format(g=p.get("name", ""), n=p.get("count", 1)); kw["reply_markup"] = {"inline_keyboard": [[self._web_btn(ex(lang)["grp_btn"], "?go=box")]]}
            else: text = T[lang]["n_friend"].format(f=p.get("friend", ""), s=p.get("score", 0)) if n["kind"] == "friend_finished" else T[lang]["n_reward"]
            try: self.api("sendMessage", chat_id=n["tg_id"], text=text, **kw); self.svc.mark_sent(n["id"])
            except urllib.error.HTTPError as e:
                if e.code in (400, 403): self.svc.mark_sent(n["id"])  # user blocked the bot / chat gone: do not retry forever
            except Exception: log.exception("outbox send failed; will retry")

    # ---------- reminders: up to 3 a day, each user at most once per slot (recorded before sending)
    def _web_btn(self, text, path):
        return {"text": text, "web_app": {"url": f"{self.web}/{path}"}} if self.web.startswith("https://") else {"text": text, "callback_data": "soon"}

    def _send_reminder(self, r, slot):
        lang = r["lang"] if r["lang"] in REM else "uz"; x = REM[lang]; un = self.get_username(); code = r.get("code") or ""
        share = f"https://t.me/share/url?url={quote(f'https://t.me/{un}?start=tree_{code}', safe='')}&text={quote(x['invite'], safe='')}" if (un and code) else ""
        off = [{"text": x["off"], "callback_data": "rem:off"}]
        if slot == 0: text, rows = x["r1"], [[self._web_btn(x["r1_btn"], "?go=tree")]]
        elif slot == 1:
            text = x["r2"] if not r.get("friends") else x["r2b"].format(n=r["friends"])
            rows = [[{"text": x["r2_btn"], "url": share}] if share else [self._web_btn(x["r2_btn"], "?go=tree")]]
        else: text, rows = x["r3"], [[{"text": x["r3_btn"], "callback_data": "cf:new"}]]
        try: self.api("sendMessage", chat_id=r["tg_id"], text=text, reply_markup={"inline_keyboard": rows + [off]})
        except urllib.error.HTTPError as e:
            if e.code in (400, 403): self.svc.set_remind_by_tg(r["tg_id"], False)   # blocked the bot / chat gone: stop for good
        except Exception: log.exception("reminder send failed")

    def reminder_tick(self):
        """Sends the current slot's reminder to everyone who has not got it today. Returns the number sent."""
        now = self.clock().astimezone(TASHKENT)
        if now >= self.remind_until: return 0
        day = now.strftime("%Y-%m-%d"); sent = 0
        for slot, hour in enumerate(self.remind_hours):
            if hour <= now.hour < hour + 3:      # 3-hour window: a late restart never wakes people up at night
                while not self.stop.is_set():
                    batch = self.svc.reminder_batch(day, slot, limit=100)
                    if not batch: break
                    kind = slot if len(self.remind_hours) > 1 else now.date().toordinal() % 3   # kuniga bitta bo'lsa matn har kuni almashadi
                    for r in batch: self._send_reminder(r, kind); sent += 1; time.sleep(0.04)   # ~25 msg/s, under Telegram's 30/s limit
                break
        return sent

    def box_open_tick(self):
        """1-yanvar 00:00 dan keyin: maktubi bor har bir egasiga «Qutingiz ochildi» xabari (bir martadan)."""
        sent = 0
        for r in self.svc.box_open_batch(limit=100):
            t = bx(r["lang"])
            try: self.api("sendMessage", chat_id=r["tg_id"], text=t["opened"].format(n=r["count"]), reply_markup={"inline_keyboard": [[self._web_btn(t["opened_btn"], "?go=box")]]}); sent += 1
            except urllib.error.HTTPError: pass       # botni bloklagan: qayta urinmaymiz
            except Exception: log.exception("box open notice failed")
            time.sleep(0.04)
        return sent

    def box_eve_tick(self):
        """31-dekabr: «quti bugun tunda ochiladi» (bir martadan)."""
        sent = 0
        for r in self.svc.box_eve_batch(limit=100):
            x = ex(r["lang"])
            try: self.api("sendMessage", chat_id=r["tg_id"], text=(x["eve"].format(n=r["count"]) if r["count"] else x["eve0"]), reply_markup={"inline_keyboard": [[self._web_btn(x["eve_btn"], "?go=box")]]}); sent += 1
            except urllib.error.HTTPError: pass
            except Exception: log.exception("box eve notice failed")
            time.sleep(0.04)
        return sent

    def reminder_loop(self):
        while not self.stop.is_set():
            try: self.box_eve_tick()
            except Exception: log.exception("box eve tick failed")
            try: self.box_open_tick()
            except Exception: log.exception("box open tick failed")
            try: self.reminder_tick()
            except Exception: log.exception("reminder tick failed")
            self.stop.wait(30)

    def _dispatch(self, upd):
        try: self.handle(upd)
        except Exception: log.exception("update failed")

    def run(self):
        try: self.api("deleteWebhook")
        except Exception: log.exception("deleteWebhook failed")
        try:
            for lc, cmds in (("", [("start", "Boshlash"), ("tabrik", "Tabrik yaratish"), ("rasm", "Rasmli tabrik"), ("menu", "Menyu"), ("eslatma", "Eslatmalarni yoqish/o‘chirish"), ("help", "Yordam")]),):
                self.api("setMyCommands", commands=[{"command": a, "description": b} for a, b in cmds])
        except Exception: log.exception("setMyCommands failed")
        for a in self.svc.admins:    # /admin faqat adminlarning menyusida ko'rinadi
            try: self.api("setMyCommands", commands=[{"command": "admin", "description": "Admin panel"}, {"command": "preview", "description": "Navbatdagi post"}, {"command": "plan", "description": "Kontent rejasi"}, {"command": "stats", "description": "Kanal statistikasi"}, {"command": "pause", "description": "Avtopostni to‘xtatish"}, {"command": "resume", "description": "Avtopostni davom ettirish"}, {"command": "auto", "description": "Avtomatik/tasdiqlash rejimi"}, {"command": "start", "description": "Boshlash"}, {"command": "tabrik", "description": "Tabrik yaratish"}, {"command": "menu", "description": "Menyu"}], scope={"type": "chat", "chat_id": a})
            except Exception: pass
        threading.Thread(target=self.reminder_loop, daemon=True).start()
        threading.Thread(target=self.mm.loop, daemon=True).start()
        shards = [ThreadPoolExecutor(1) for _ in range(4)]   # same user -> same worker (order kept); different users run in parallel, so one slow card render never blocks others
        off = 0
        while not self.stop.is_set():
            try:
                for upd in self.api("getUpdates", offset=off, timeout=25, allowed_updates=["message", "callback_query", "inline_query", "poll"]):
                    off = upd["update_id"] + 1
                    frm = (upd.get("message") or upd.get("callback_query") or upd.get("inline_query") or {}).get("from") or {}
                    shards[int(frm.get("id", 0)) % len(shards)].submit(self._dispatch, upd)
                self.flush_outbox(); self.fails = 0
            except urllib.error.HTTPError as e:
                log.error("getUpdates HTTP %s (409 = another instance uses this token)", e.code); time.sleep(5)
            except Exception as e:  # network problems (e.g. connection reset): one short line, growing pause, never crash
                fails = getattr(self, "fails", 0) + 1; self.fails = fails
                log.error("cannot reach Telegram (%s): %s", type(e).__name__, e) if fails < 4 or fails % 20 == 0 else None
                time.sleep(min(30, 2 * fails))
