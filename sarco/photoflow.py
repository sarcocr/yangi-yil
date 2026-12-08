"""Bot ichida rasmli tabrik: tugma yoki /rasm -> «Tabrik kimga?» (ism) -> selfi -> uslub tugmalari -> 9:16 rasm.
Rasm tagida: Dostga ulashish, Uslubni o'zgartirish, Fayl sifatida yuklash, Oldingi sahifaga qaytish (bosh menyu).
Holat card_drafts jadvalida (restartda yo'qolmaydi): ph_name -> ph_wait -> ph_have."""
import io, logging, threading
from urllib.parse import quote
from . import photocard as PC
from .cardflow import NAME_OK
from .extratext import ex
log = logging.getLogger("sarco.photo")
MAX_BYTES = 12_000_000
_busy = set(); _lk = threading.Lock()

class PhotoFlow:
    def __init__(self, bot): self.bot, self.svc = bot, bot.svc
    def _link(self): un = self.bot.get_username(); return f"https://t.me/{un}" if un else ""
    def _site(self): un = self.bot.get_username(); return f"@{un}" if un else ""
    def _cancel_kb(self, lang): return {"inline_keyboard": [[{"text": ex(lang)["ph_cancel"], "callback_data": "ph:x"}]]}
    def _styles_kb(self, lang, close=False):
        """Uslublar tugmalari. close=True: «uslubni o'zgartirish» menyusi, bekor qilish faqat shu xabarni yopadi (tayyor rasm va ma'lumot saqlanadi)."""
        L = PC.LABELS.get(lang) or PC.LABELS["uz"]; rows = [[{"text": L[s], "callback_data": "ph:s:" + s}] for s in PC.STYLES]
        rows.append([{"text": ex(lang)["ph_cancel"], "callback_data": "ph:c" if close else "ph:x"}]); return {"inline_keyboard": rows}
    def _share_url(self, png, lang):
        """Telegram ulashish oynasi uchun havola: rasmning vaqtinchalik ochiq nusxasi (bo'lmasa — bot havolasi)."""
        link = self._link()
        if self.bot.cards is not None and self.bot.web.startswith("https://"): link = f"{self.bot.web}/card/{self.bot.cards.put(png)}.png"
        return f"https://t.me/share/url?url={quote(link, safe='')}&text={quote(ex(lang)['ph_share_text'][:200], safe='')}" if link else ""
    def _share_btn(self, lang, png):
        """Ulashish: inline rejim yoqilgan bo'lsa — rasm + pastida «Siz ham rasmli tabrik yasang» tugmasi bilan; bo'lmasa oddiy havola."""
        from PIL import Image
        x = ex(lang); b = io.BytesIO(); Image.open(io.BytesIO(png)).convert("RGB").save(b, "JPEG", quality=90, optimize=True)
        tok = self.bot.share_token(b.getvalue(), "p")
        if tok: return {"text": x["ph_share"], "switch_inline_query": tok}
        url = self._share_url(png, lang); return {"text": x["ph_share"], "url": url} if url else None
    def _result_kb(self, lang, style, png):
        x = ex(lang); sb = self._share_btn(lang, png); first = ([sb] if sb else []) + [{"text": x["ph_restyle"], "callback_data": "ph:r"}]
        return {"inline_keyboard": [first, [{"text": x["ph_doc"], "callback_data": "ph:d:" + style}, {"text": x["ph_back"], "callback_data": "ph:b"}]]}

    def start(self, chat, u):
        self.svc.draft_set(u, {"step": "ph_name"})
        self.bot.api("sendMessage", chat_id=chat, text=ex(u["lang"])["ph_who"], reply_markup=self._cancel_kb(u["lang"]))

    def waiting(self, u):
        d = self.svc.draft_get(u); return bool(d) and d["step"] in ("ph_name", "ph_wait", "ph_have")

    def on_photo(self, chat, u, m):
        """Selfi keldi (ism yozilgandan keyin). Eng katta o'lchamdagi nusxa olinadi."""
        d = self.svc.draft_get(u); x = ex(u["lang"])
        if not d or d["step"] not in ("ph_wait", "ph_have"): return False
        ph = m.get("photo") or []; doc = m.get("document") or {}
        fid = ph[-1]["file_id"] if ph else (doc["file_id"] if str(doc.get("mime_type", "")).startswith("image/") else None)
        if not fid: self.bot.api("sendMessage", chat_id=chat, text=x["ph_bad"]); return True
        self.svc.draft_set(u, {"step": "ph_have", "name": d.get("name", ""), "file_id": fid})
        self.bot.api("sendMessage", chat_id=chat, text=x["ph_pick"], reply_markup=self._styles_kb(u["lang"])); return True

    def on_text(self, chat, u, text):
        d = self.svc.draft_get(u); x = ex(u["lang"])
        if not d or d["step"] not in ("ph_name", "ph_wait", "ph_have"): return False
        if d["step"] == "ph_name":
            name = " ".join((text or "").split()).replace("'", "‘")
            if not NAME_OK.match(name): self.bot.api("sendMessage", chat_id=chat, text=x["ph_bad_name"]); return True
            self.svc.draft_set(u, {"step": "ph_wait", "name": name})
            self.bot.api("sendMessage", chat_id=chat, text=x["ph_ask"], reply_markup=self._cancel_kb(u["lang"])); return True
        if d["step"] == "ph_wait": self.bot.api("sendMessage", chat_id=chat, text=x["ph_bad"]); return True
        return False                                   # rasm tayyor bo'lgach oddiy matnga javob bermaymiz

    def _render(self, u, d, style):
        data = self.bot.download_file(d["file_id"])
        if len(data) > MAX_BYTES: raise ValueError("too_large")
        return PC.render(data, style, d.get("name") or u["first_name"] or "", u["lang"], self._site(), self.svc.unlock_at.year + 1)

    def on_callback(self, c, u):
        chat = c["message"]["chat"]["id"]; mid = c["message"].get("message_id"); lang = u["lang"]; x = ex(lang); parts = c.get("data", "").split(":"); act = parts[1] if len(parts) > 1 else ""
        def ans(text=None):
            try: self.bot.api("answerCallbackQuery", callback_query_id=c["id"], **({"text": text} if text else {}))
            except Exception: pass
        def drop():
            try: self.bot.api("deleteMessage", chat_id=chat, message_id=mid)
            except Exception: pass
        if act == "x":
            self.svc.draft_clear(u); ans(); self.bot.api("sendMessage", chat_id=chat, text=x["ph_cancelled"]); return
        if act == "b":                                  # oldingi sahifa = /start dagi bosh oyna
            self.svc.draft_clear(u); ans(); self.bot.welcome(chat, u, lang); return
        d = self.svc.draft_get(u); have = bool(d) and d["step"] == "ph_have"
        if act == "c": ans(); drop(); return            # faqat uslublar menyusini yopish
        if act == "r":
            if not have: ans(x["ph_none"]); return
            ans(); self.bot.api("sendMessage", chat_id=chat, text=x["ph_restyle_q"], reply_markup=self._styles_kb(lang, close=True)); return
        if act not in ("s", "d") or not have or len(parts) < 3 or parts[2] not in PC.STYLES: ans(x["ph_none"]); return
        style = parts[2]
        with _lk:                              # bir foydalanuvchiga bir vaqtda bitta render
            if u["tg_id"] in _busy: ans(x["ph_wait"]); return
            _busy.add(u["tg_id"])
        try:
            ans(x["ph_wait"])
            try: png = self._render(u, d, style)
            except Exception: log.exception("photo render failed"); self.bot.api("sendMessage", chat_id=chat, text=x["ph_fail"]); return
            cap = x["ph_done"].format(link=self._link())
            if act == "d": self.bot.send_media("sendDocument", "document", chat, png, "yangi-yil-tabrigi.png", "image/png", cap, None)
            else:
                self.bot.send_media("sendPhoto", "photo", chat, png, "yangi-yil-tabrigi.png", "image/png", cap, self._result_kb(lang, style, png)); drop()   # uslub tanlash xabari endi kerak emas
        finally:
            with _lk: _busy.discard(u["tg_id"])
