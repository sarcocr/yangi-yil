"""Bot ichida rasmli tabrik: /rasm -> selfi -> uslub tugmalari -> 9:16 rasm (+ fayl sifatida). Holat card_drafts jadvalida (restartda yo'qolmaydi)."""
import logging, threading
from . import photocard as PC
from .extratext import ex
log = logging.getLogger("sarco.photo")
MAX_BYTES = 12_000_000
_busy = set(); _lk = threading.Lock()

class PhotoFlow:
    def __init__(self, bot): self.bot, self.svc = bot, bot.svc
    def _link(self): un = self.bot.get_username(); return f"https://t.me/{un}" if un else ""
    def _site(self): un = self.bot.get_username(); return f"@{un}" if un else ""
    def _styles_kb(self, lang, extra=None):
        L = PC.LABELS.get(lang) or PC.LABELS["uz"]; rows = [[{"text": L[s], "callback_data": "ph:s:" + s}] for s in PC.STYLES]
        if extra: rows.append(extra)
        rows.append([{"text": ex(lang)["ph_cancel"], "callback_data": "ph:x"}]); return {"inline_keyboard": rows}

    def start(self, chat, u):
        self.svc.draft_set(u, {"step": "ph_wait"})
        self.bot.api("sendMessage", chat_id=chat, text=ex(u["lang"])["ph_ask"], reply_markup={"inline_keyboard": [[{"text": ex(u["lang"])["ph_cancel"], "callback_data": "ph:x"}]]})

    def waiting(self, u):
        d = self.svc.draft_get(u); return bool(d) and d["step"] in ("ph_wait", "ph_have")

    def on_photo(self, chat, u, m):
        """Selfi keldi (faqat /rasm dan keyin). Eng katta o'lchamdagi nusxa olinadi."""
        d = self.svc.draft_get(u); x = ex(u["lang"])
        if not d or d["step"] not in ("ph_wait", "ph_have"): return False
        ph = m.get("photo") or []; doc = m.get("document") or {}
        fid = ph[-1]["file_id"] if ph else (doc["file_id"] if str(doc.get("mime_type", "")).startswith("image/") else None)
        if not fid: self.bot.api("sendMessage", chat_id=chat, text=x["ph_bad"]); return True
        self.svc.draft_set(u, {"step": "ph_have", "file_id": fid})
        self.bot.api("sendMessage", chat_id=chat, text=x["ph_pick"], reply_markup=self._styles_kb(u["lang"])); return True

    def on_text(self, chat, u, text):
        if not self.waiting(u): return False
        self.bot.api("sendMessage", chat_id=chat, text=ex(u["lang"])["ph_bad"]); return True

    def _render(self, u, d, style):
        data = self.bot.download_file(d["file_id"])
        if len(data) > MAX_BYTES: raise ValueError("too_large")
        return PC.render(data, style, u["first_name"] or "", u["lang"], self._site(), self.svc.unlock_at.year + 1)

    def on_callback(self, c, u):
        chat = c["message"]["chat"]["id"]; lang = u["lang"]; x = ex(lang); parts = c.get("data", "").split(":"); act = parts[1] if len(parts) > 1 else ""
        def ans(text=None):
            try: self.bot.api("answerCallbackQuery", callback_query_id=c["id"], **({"text": text} if text else {}))
            except Exception: pass
        if act == "x":
            self.svc.draft_clear(u); ans(); self.bot.api("sendMessage", chat_id=chat, text=x["ph_cancelled"]); return
        d = self.svc.draft_get(u)
        if act not in ("s", "d") or not d or d["step"] != "ph_have" or len(parts) < 3 or parts[2] not in PC.STYLES: ans(x["ph_none"]); return
        style = parts[2]
        with _lk:                              # bir foydalanuvchiga bir vaqtda bitta render
            if u["tg_id"] in _busy: ans(x["ph_wait"]); return
            _busy.add(u["tg_id"])
        try:
            ans(x["ph_wait"])
            try: png = self._render(u, d, style)
            except Exception: log.exception("photo render failed"); self.bot.api("sendMessage", chat_id=chat, text=x["ph_fail"]); return
            more = [{"text": x["ph_doc"], "callback_data": "ph:d:" + style}]
            if act == "d": self.bot.send_media("sendDocument", "document", chat, png, "yangi-yil-tabrigi.png", "image/png", x["ph_done"].format(link=self._link()), None)
            else: self.bot.send_media("sendPhoto", "photo", chat, png, "yangi-yil-tabrigi.png", "image/png", x["ph_done"].format(link=self._link()), self._styles_kb(lang, more))
        finally:
            with _lk: _busy.discard(u["tg_id"])
