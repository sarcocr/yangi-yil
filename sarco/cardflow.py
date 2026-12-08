"""In-chat greeting card builder. Everything happens inside the bot chat (no Mini App):
name -> who is it for -> design (numbered grid) -> wish (5 ready texts / own text / signature) -> text style (3 previews) -> card.
State lives in the DB (card_drafts), so a restart never loses a half-made card. Every button checks the step it belongs to."""
import html, io, json, logging, re, time
from collections import OrderedDict
from urllib.parse import quote
from . import wishes as W
from .cards.render import render_card, contact_sheet, font_preview, TEMPLATE_ORDER, STYLE_ORDER

log = logging.getLogger("sarco.cardflow")
NAME_OK = re.compile(r"^[^\x00-\x1f<>&\"`]{1,24}$")
PROMPT_STEPS = ("name", "rel", "design", "wish", "font", "wown", "sig", "edit")
REL_ROWS = (("friend", "mother", "father"), ("teacher", "colleague"), ("love", "family"), ("skip",))
esc = html.escape

CF = {
 "uz": {
  "ask_name": "✍️ <b>Tabriknoma kimga?</b>\nTabriklamoqchi bo‘lgan odamingning ismini yoz, masalan: <i>Madina</i>",
  "bad_name": "Ism 1–24 belgidan oshmasin va maxsus belgilarsiz bo‘lsin. Qayta yozing 👇",
  "cancel": "❌ Bekor qilish", "back": "⬅️ Orqaga", "cancelled": "Bekor qilindi. Yangi tabrik yaratish: /tabrik",
  "ask_rel": "👤 <b>{n}</b> senga kim bo‘ladi?\nTilaklarni shunga moslab tanlayman.",
  "rels": {"friend": "🤝 Do‘stimga", "mother": "💐 Onamga", "father": "🎩 Otamga", "teacher": "📖 Ustozimga", "colleague": "👔 Hamkasbimga", "love": "💗 Sevgilimga", "family": "🏠 Oilamga", "skip": "⏭ O‘tkazib yuborish"},
  "rels_short": {"friend": "Do‘stimga", "mother": "Onamga", "father": "Otamga", "teacher": "Ustozimga", "colleague": "Hamkasbimga", "love": "Sevgilimga", "family": "Oilamga", "skip": "Hamma"},
  "ask_design": "🖼️ <b>{n}</b> uchun dizaynni tanla 👇\n\n🎁 Hammasi bepul. Kartochka tayyor bo‘lgach, istalgan joyini o‘zgartira olasan.",
  "ask_wish": "💬 <b>{n}</b> uchun tilakni tanla:", "wish_foot": "👇 Raqamni bos yoki o‘z tilagingni yoz.",
  "own": "✍️ O‘z tilagim", "more": "🔄 Boshqa tilaklar", "who": "👥 Kimga: {r}", "sig": "📝 Imzo qo‘shish", "sig_set": "📝 Imzo: {s}",
  "ask_own": "✍️ Tilagingni yoz (200 belgigacha):", "bad_wish": "Tilak 1–200 belgidan iborat bo‘lsin. Qayta yozing 👇",
  "ask_sig": "📝 Imzoni yoz (masalan, ismingiz, 24 belgigacha). O‘chirish uchun «-» yubor:", "bad_sig": "Imzo 24 belgidan oshmasin. Qayta yozing 👇",
  "ask_font": "🔤 Yozuv shriftini tanla 👇", "fonts": ["1 · Klassik", "2 · Qo‘lyozma", "3 · Bayram"],
  "final": "🎄 Yangi yil tabrigi", "final_link": "🎁 Sen ham tabriknoma yasa: {link}",
  "share": "📤 Yuborish", "again": "🔄 Boshqa tilak", "edit": "✏️ O‘zgartirish", "new": "🎁 Yangi tabrik", "file": "📥 Rasmni yuklash",
  "edit_q": "Nimani o‘zgartiramiz?", "e_name": "👤 Ism", "e_design": "🖼 Dizayn", "e_wish": "💬 Tilak", "e_font": "🔤 Shrift", "e_sig": "📝 Imzo",
  "stale": "Bu tugma eskirgan. Yangi tabrik: /tabrik", "wait": "Biroz kuting…", "headline": "Yangi yil muborak",
  "share_text": "🎄 Yangi yil tabrigi! Sen ham tabriknoma yasa", "doc_cap": "📥 Rasm to‘liq sifatda", "fail": "Rasm yaratib bo‘lmadi. Qayta urinib ko‘ring: /tabrik"},
 "ru": {
  "ask_name": "✍️ <b>Для кого поздравление?</b>\nНапиши имя того, кого хочешь поздравить, например: <i>Мадина</i>",
  "bad_name": "Имя до 24 символов, без спецсимволов. Напиши ещё раз 👇",
  "cancel": "❌ Отмена", "back": "⬅️ Назад", "cancelled": "Отменено. Новое поздравление: /tabrik",
  "ask_rel": "👤 Кто тебе <b>{n}</b>?\nПодберу пожелания под это.",
  "rels": {"friend": "🤝 Другу", "mother": "💐 Маме", "father": "🎩 Папе", "teacher": "📖 Учителю", "colleague": "👔 Коллеге", "love": "💗 Любимому(ой)", "family": "🏠 Семье", "skip": "⏭ Пропустить"},
  "rels_short": {"friend": "Другу", "mother": "Маме", "father": "Папе", "teacher": "Учителю", "colleague": "Коллеге", "love": "Любимому(ой)", "family": "Семье", "skip": "Всем"},
  "ask_design": "🖼️ Выбери дизайн для <b>{n}</b> 👇\n\n🎁 Всё бесплатно. После создания можно изменить что угодно.",
  "ask_wish": "💬 Выбери пожелание для <b>{n}</b>:", "wish_foot": "👇 Нажми номер или напиши своё пожелание.",
  "own": "✍️ Своё пожелание", "more": "🔄 Другие пожелания", "who": "👥 Кому: {r}", "sig": "📝 Добавить подпись", "sig_set": "📝 Подпись: {s}",
  "ask_own": "✍️ Напиши пожелание (до 200 символов):", "bad_wish": "Пожелание: 1–200 символов. Напиши ещё раз 👇",
  "ask_sig": "📝 Напиши подпись (например, своё имя, до 24 символов). Чтобы убрать — отправь «-»:", "bad_sig": "Подпись до 24 символов. Напиши ещё раз 👇",
  "ask_font": "🔤 Выбери шрифт 👇", "fonts": ["1 · Классика", "2 · Рукопись", "3 · Праздник"],
  "final": "🎄 Новогоднее поздравление", "final_link": "🎁 Сделай и ты открытку: {link}",
  "share": "📤 Отправить", "again": "🔄 Другое пожелание", "edit": "✏️ Изменить", "new": "🎁 Новая открытка", "file": "📥 Скачать картинку",
  "edit_q": "Что изменить?", "e_name": "👤 Имя", "e_design": "🖼 Дизайн", "e_wish": "💬 Пожелание", "e_font": "🔤 Шрифт", "e_sig": "📝 Подпись",
  "stale": "Кнопка устарела. Новая открытка: /tabrik", "wait": "Подожди немного…", "headline": "С Новым годом",
  "share_text": "🎄 Новогоднее поздравление! Сделай и ты открытку", "doc_cap": "📥 Картинка в полном качестве", "fail": "Не удалось создать картинку. Попробуй ещё раз: /tabrik"},
 "en": {
  "ask_name": "✍️ <b>Who is the card for?</b>\nType the name of the person you want to greet, e.g. <i>Madina</i>",
  "bad_name": "Name up to 24 characters, no special symbols. Try again 👇",
  "cancel": "❌ Cancel", "back": "⬅️ Back", "cancelled": "Cancelled. New card: /tabrik",
  "ask_rel": "👤 Who is <b>{n}</b> to you?\nI’ll pick wishes to match.",
  "rels": {"friend": "🤝 Friend", "mother": "💐 Mother", "father": "🎩 Father", "teacher": "📖 Teacher", "colleague": "👔 Colleague", "love": "💗 Partner", "family": "🏠 Family", "skip": "⏭ Skip"},
  "rels_short": {"friend": "Friend", "mother": "Mother", "father": "Father", "teacher": "Teacher", "colleague": "Colleague", "love": "Partner", "family": "Family", "skip": "Anyone"},
  "ask_design": "🖼️ Pick a design for <b>{n}</b> 👇\n\n🎁 Everything is free. You can change anything after it’s made.",
  "ask_wish": "💬 Pick a wish for <b>{n}</b>:", "wish_foot": "👇 Tap a number or write your own wish.",
  "own": "✍️ My own wish", "more": "🔄 More wishes", "who": "👥 For: {r}", "sig": "📝 Add signature", "sig_set": "📝 Signature: {s}",
  "ask_own": "✍️ Write your wish (up to 200 characters):", "bad_wish": "Wish must be 1–200 characters. Try again 👇",
  "ask_sig": "📝 Write a signature (e.g. your name, up to 24 characters). Send “-” to remove it:", "bad_sig": "Signature up to 24 characters. Try again 👇",
  "ask_font": "🔤 Pick the text style 👇", "fonts": ["1 · Classic", "2 · Script", "3 · Festive"],
  "final": "🎄 New Year card", "final_link": "🎁 Make your own card: {link}",
  "share": "📤 Send", "again": "🔄 Another wish", "edit": "✏️ Edit", "new": "🎁 New card", "file": "📥 Download image",
  "edit_q": "What would you like to change?", "e_name": "👤 Name", "e_design": "🖼 Design", "e_wish": "💬 Wish", "e_font": "🔤 Font", "e_sig": "📝 Signature",
  "stale": "This button has expired. New card: /tabrik", "wait": "One moment…", "headline": "Happy New Year",
  "share_text": "🎄 A New Year card for you! Make your own", "doc_cap": "📥 Full-quality image", "fail": "Couldn’t create the image. Try again: /tabrik"},
}

def _b(text, data): return {"text": text, "callback_data": data}
def _kb(rows): return {"inline_keyboard": rows}
def _mid(r): return r.get("message_id") if isinstance(r, dict) else None

class CardFlow:
    def __init__(self, bot):
        self.bot, self.svc = bot, bot.svc
        self._sheets = OrderedDict(); self._last = {}; self.min_gap = 1.0   # heavy renders: at most one per second per user

    # ---------- plumbing
    def L(self, u): return CF.get(u["lang"], CF["uz"])
    def api(self, method, **p): return self.bot.api(method, **p)
    def _save(self, u, d): self.svc.draft_set(u, d)
    def _busy(self, tg):
        now = time.monotonic()
        if len(self._last) > 5000: self._last.clear()
        if now - self._last.get(tg, -99) < self.min_gap: return True
        self._last[tg] = now; return False
    def _drop(self, chat, d, key="msg"):
        mid = d.pop(key, None)
        if mid:
            try: self.api("deleteMessage", chat_id=chat, message_id=mid)
            except Exception: pass
    def _typing(self, chat):
        try: self.api("sendChatAction", chat_id=chat, action="upload_photo")
        except Exception: pass
    @staticmethod
    def _jpeg(im, q=88):
        b = io.BytesIO(); im.save(b, "JPEG", quality=q); return b.getvalue()
    def _text(self, chat, u, d, text, rows):
        self._drop(chat, d)
        d["msg"] = _mid(self.api("sendMessage", chat_id=chat, text=text, parse_mode="HTML", reply_markup=_kb(rows))); self._save(u, d)
    def _photo(self, chat, u, d, im, caption, rows):
        self._drop(chat, d)
        d["msg"] = _mid(self.bot.send_media("sendPhoto", "photo", chat, self._jpeg(im), "tabrik.jpg", "image/jpeg", caption, _kb(rows), "HTML")); self._save(u, d)
    def _sample(self, u, d): return W.wishes_for(u["lang"], d.get("rel", "skip"), 0)[0][0]
    def _render(self, u, d, fmt="story"):
        un = self.bot.get_username()
        return render_card(d["design"], fmt, d["name"], ("— " + d["sig"]) if d.get("sig") else "", d["wish"], 0,
                           style=d.get("style", "classic"), headline=self.L(u)["headline"], footer=f"t.me/{un}" if un else "SARCO")

    # ---------- steps
    def start(self, chat, u):
        old = self.svc.draft_get(u)
        if old: self._drop(chat, old); self._strip_final(chat, u, old)
        self._ask_name(chat, u, {"step": "name", "style": "classic", "page": 0})

    def _ask_name(self, chat, u, d):
        d["step"] = "name"; self._text(chat, u, d, self.L(u)["ask_name"], [[_b(self.L(u)["cancel"], "cf:cancel")]])

    def _ask_rel(self, chat, u, d):
        L = self.L(u); d["step"] = "rel"
        rows = [[_b(L["rels"][k], "cf:r:" + k) for k in row] for row in REL_ROWS] + [[_b(L["back"], "cf:back"), _b(L["cancel"], "cf:cancel")]]
        self._text(chat, u, d, L["ask_rel"].format(n=esc(d["name"])), rows)

    def _sheet(self, u, d):
        key = (d["name"], u["lang"], d.get("rel", "skip"))
        if key not in self._sheets:
            self._sheets[key] = self._jpeg(contact_sheet(d["name"], self.L(u)["headline"], self._sample(u, d)), 86)
            while len(self._sheets) > 64: self._sheets.popitem(last=False)
        return self._sheets[key]

    def _ask_design(self, chat, u, d):
        L = self.L(u); d["step"] = "design"; self._typing(chat); self._drop(chat, d)
        n = len(TEMPLATE_ORDER); rows = [[_b(str(i), f"cf:d:{i}") for i in range(s, min(s + 4, n + 1))] for s in range(1, n + 1, 4)]
        rows.append([_b(L["back"], "cf:back"), _b(L["cancel"], "cf:cancel")])
        d["msg"] = _mid(self.bot.send_media("sendPhoto", "photo", chat, self._sheet(u, d), "designs.jpg", "image/jpeg", L["ask_design"].format(n=esc(d["name"])), _kb(rows), "HTML")); self._save(u, d)

    def _ask_wish(self, chat, u, d):
        L = self.L(u); d["step"] = "wish"; items, d["page"] = W.wishes_for(u["lang"], d.get("rel", "skip"), d.get("page", 0))
        body = "\n".join(f"<b>{i}.</b> {esc(t)}" for i, t in enumerate(items, 1))
        rows = [[_b(str(i), f"cf:w:{i}") for i in range(1, len(items) + 1)], [_b(L["own"], "cf:wown")],
                [_b(L["more"], "cf:wmore"), _b(L["who"].format(r=L["rels_short"][d.get("rel", "skip")]), "cf:wrel")],
                [_b(L["sig_set"].format(s=d["sig"]) if d.get("sig") else L["sig"], "cf:sig")], [_b(L["back"], "cf:back")]]
        self._text(chat, u, d, f"{L['ask_wish'].format(n=esc(d['name']))}\n\n{body}\n\n{L['wish_foot']}", rows)

    def _ask_font(self, chat, u, d):
        L = self.L(u); d["step"] = "font"; self._typing(chat); un = self.bot.get_username()
        im = font_preview(d["design"], d["name"], L["headline"], d["wish"], L["fonts"], f"t.me/{un}" if un else "")
        self._photo(chat, u, d, im, L["ask_font"], [[_b(t, f"cf:f:{i}") for i, t in enumerate(L["fonts"], 1)], [_b(L["back"], "cf:back")]])

    def _strip_final(self, chat, u, d):
        """An older card keeps only its 'send' button (so it can still be shared); the editing buttons would act on a different card."""
        mid, btn = d.get("fmsg"), d.get("fshare")
        if isinstance(btn, str) and btn: btn = {"text": self.L(u)["share"], "url": btn}     # eski qoralamalar: faqat havola saqlangan
        if mid and btn:
            try: self.api("editMessageReplyMarkup", chat_id=chat, message_id=mid, reply_markup=_kb([[btn]]))
            except Exception: pass

    def _share_url(self, d, img_png):
        un = self.bot.get_username(); L_text = self.L({"lang": d.get("lang", "uz")})["share_text"]
        link = f"https://t.me/{un}" if un else ""
        if self.bot.cards is not None and self.bot.web.startswith("https://"):
            link = f"{self.bot.web}/card/{self.bot.cards.put(img_png)}.png"   # public, auto-expiring copy so Telegram can show the card in the share dialog
        if not link: return ""
        return f"https://t.me/share/url?url={quote(link, safe='')}&text={quote(L_text[:200], safe='')}"

    def _share_btn(self, u, d, im, png):
        """«Yuborish» tugmasi: inline rejim yoqilgan bo'lsa tabrik + pastida «Siz ham yasang» tugmasi bilan ketadi; bo'lmasa oddiy havola."""
        tok = self.bot.share_token(self._jpeg(im, 90), "c"); L = self.L(u)
        if tok: return {"text": L["share"], "switch_inline_query": tok}
        url = self._share_url(d, png); return {"text": L["share"], "url": url} if url else None

    def _final(self, chat, u, d):
        L = self.L(u); d["lang"] = u["lang"]; self._typing(chat); self._drop(chat, d); self._strip_final(chat, u, d)
        try:
            im = self._render(u, d); png = io.BytesIO(); im.save(png, "PNG")
        except Exception:
            log.exception("card render failed"); self.api("sendMessage", chat_id=chat, text=L["fail"]); return
        btn = self._share_btn(u, d, im, png.getvalue()); un = self.bot.get_username()
        cap = L["final"] + ("\n\n" + L["final_link"].format(link=f"t.me/{un}") if un else "")
        rows = ([[btn]] if btn else []) + [[_b(L["again"], "cf:again"), _b(L["edit"], "cf:edit")], [_b(L["new"], "cf:new"), _b(L["file"], "cf:file")]]
        r = self.bot.send_media("sendPhoto", "photo", chat, self._jpeg(im, 90), "tabrik.jpg", "image/jpeg", cap, _kb(rows))
        d.update(step="final", final=True, fmsg=_mid(r), fshare=btn); self._save(u, d)

    def _next(self, chat, u, d, cur):
        if d.get("final"): return self._final(chat, u, d)
        {"name": self._ask_rel, "rel": self._ask_design, "design": self._ask_wish, "wish": self._ask_font, "font": self._final}[cur](chat, u, d)

    # ---------- user text
    def waiting(self, u):
        d = self.svc.draft_get(u); return bool(d) and d["step"] in ("name", "wown", "sig")

    def reset_waiting(self, chat, u):
        """A slash-command arrived while we were waiting for typed text: stop waiting, keep a finished card."""
        d = self.svc.draft_get(u)
        if not d or d["step"] not in PROMPT_STEPS: return
        self._drop(chat, d)
        if d.get("final"): d["step"] = "final"; self._save(u, d)
        else: self.svc.draft_clear(u)

    def on_text(self, chat, u, text):
        d = self.svc.draft_get(u)
        if not d or d["step"] not in ("name", "wown", "sig"): return False
        L = self.L(u); text = " ".join((text or "").split()); step = d["step"]
        if step == "name":
            name = text.replace("'", "‘")
            if not NAME_OK.match(name): self.api("sendMessage", chat_id=chat, text=L["bad_name"]); return True
            d["name"] = name; self._drop(chat, d); self._next(chat, u, d, "name")
        elif step == "wown":
            if not (1 <= len(text) <= 200): self.api("sendMessage", chat_id=chat, text=L["bad_wish"]); return True
            d["wish"] = text; self._drop(chat, d); self._next(chat, u, d, "wish")
        else:
            sig = "" if text == "-" else text.replace("'", "‘")
            if len(sig) > 24 or re.search(r"[\x00-\x1f<>&\"`]", sig): self.api("sendMessage", chat_id=chat, text=L["bad_sig"]); return True
            d["sig"] = sig; self._drop(chat, d)
            self._final(chat, u, d) if d.get("final") else self._ask_wish(chat, u, d)
        return True

    # ---------- buttons
    def on_callback(self, c, u):
        chat = c["message"]["chat"]["id"]; parts = (c.get("data") or "").split(":"); act = parts[1] if len(parts) > 1 else ""; arg = parts[2] if len(parts) > 2 else ""
        L = self.L(u)
        def ans(text=None):
            try: self.api("answerCallbackQuery", callback_query_id=c["id"], **({"text": text} if text else {}))
            except Exception: pass
        d = self.svc.draft_get(u); step = d["step"] if d else None
        if act == "new":
            if self._busy(u["tg_id"]): return ans(L["wait"])
            ans(); return self.start(chat, u)
        need = {"r": ("rel",), "d": ("design",), "w": ("wish",), "wown": ("wish",), "wmore": ("wish",), "wrel": ("wish",), "sig": ("wish",), "f": ("font",),
                "back": PROMPT_STEPS, "cancel": PROMPT_STEPS, "e": ("edit",)}.get(act)
        ok = (step in need) if need else bool(d and d.get("final") and act in ("edit", "again", "file"))
        if not d or not ok:
            ans(L["stale"])
            try: self.api("editMessageReplyMarkup", chat_id=chat, message_id=c["message"].get("message_id"), reply_markup=_kb([]))
            except Exception: pass
            return
        if act in ("r", "d", "w", "f", "e", "again", "back", "file") and self._busy(u["tg_id"]): return ans(L["wait"])   # renders are CPU work: one per second per user
        ans()
        if act in ("cancel", "back"):
            if d.get("final"):
                self._drop(chat, d); d["step"] = "final"; self._save(u, d); return
            prev = {"rel": self._ask_name, "design": self._ask_rel, "wish": self._ask_design, "font": self._ask_wish, "wown": self._ask_wish, "sig": self._ask_wish}.get(step) if act == "back" else None
            if prev: return prev(chat, u, d)
            self._drop(chat, d); self.svc.draft_clear(u); self.api("sendMessage", chat_id=chat, text=L["cancelled"]); return
        if act == "r":
            if arg not in W.RELATIONS: return
            d["rel"] = arg; d["page"] = 0
            if d.pop("wrel", False) or d.get("final"): return self._ask_wish(chat, u, d)
            return self._ask_design(chat, u, d)
        if act == "d":
            if not (arg.isdigit() and 1 <= int(arg) <= len(TEMPLATE_ORDER)): return
            d["design"] = TEMPLATE_ORDER[int(arg) - 1]; return self._next(chat, u, d, "design")
        if act == "w":
            items, _ = W.wishes_for(u["lang"], d.get("rel", "skip"), d.get("page", 0))
            if not (arg.isdigit() and 1 <= int(arg) <= len(items)): return
            d["wish"] = items[int(arg) - 1]; return self._next(chat, u, d, "wish")
        if act == "wmore": d["page"] = d.get("page", 0) + 1; return self._ask_wish(chat, u, d)
        if act == "wrel": d["wrel"] = True; return self._ask_rel(chat, u, d)
        if act == "wown": d["step"] = "wown"; return self._text(chat, u, d, L["ask_own"], [[_b(L["back"], "cf:back"), _b(L["cancel"], "cf:cancel")]])
        if act == "sig": d["step"] = "sig"; return self._text(chat, u, d, L["ask_sig"], [[_b(L["back"], "cf:back")]])
        if act == "f":
            if not (arg.isdigit() and 1 <= int(arg) <= len(STYLE_ORDER)): return
            d["style"] = STYLE_ORDER[int(arg) - 1]; return self._final(chat, u, d)
        if act == "again": d["page"] = d.get("page", 0) + 1; return self._ask_wish(chat, u, d)
        if act == "edit":
            d["step"] = "edit"
            rows = [[_b(L["e_name"], "cf:e:name"), _b(L["e_design"], "cf:e:design")], [_b(L["e_wish"], "cf:e:wish"), _b(L["e_font"], "cf:e:font")], [_b(L["e_sig"], "cf:e:sig")], [_b(L["back"], "cf:back")]]
            return self._text(chat, u, d, L["edit_q"], rows)
        if act == "e":
            return {"name": self._ask_name, "design": self._ask_design, "font": self._ask_font,
                    "wish": lambda *a: (d.__setitem__("page", 0), self._ask_wish(*a)),
                    "sig": lambda *a: (d.__setitem__("step", "sig"), self._text(chat, u, d, L["ask_sig"], [[_b(L["back"], "cf:back")]]))}.get(arg, lambda *a: None)(chat, u, d)
        if act == "file":
            self._typing(chat)
            try:
                b = io.BytesIO(); self._render(u, d).save(b, "PNG")
                self.bot.send_media("sendDocument", "document", chat, b.getvalue(), "tabrik.png", "image/png", L["doc_cap"])
            except Exception: log.exception("send document failed"); self.api("sendMessage", chat_id=chat, text=L["fail"])
