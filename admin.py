"""Bot ichidagi admin panel (faqat ADMIN_TELEGRAM_IDS): statistika va hammaga xabar yuborish (broadcast).
Broadcast copyMessage bilan ishlaydi: matn, rasm, video, formatlash — admin nima yuborsa, aynan shu odamlarga boradi ("forwarded" yozuvisiz)."""
import json, logging, threading, time, urllib.error
log = logging.getLogger("sarco.admin")
RATE_SLEEP = 0.05      # ~20 xabar/s (Telegram chegarasi 30/s)

class Admin:
    def __init__(self, bot):
        self.bot = bot; self.wait = set(); self.staged = {}; self.job = None; self.lock = threading.Lock()

    def _send(self, chat, text, kb=None, **kw):
        p = dict(chat_id=chat, text=text, **kw)
        if kb: p["reply_markup"] = {"inline_keyboard": kb}
        return self.bot.api("sendMessage", **p)

    def panel(self, chat):
        self._send(chat, "🛠 <b>Admin panel</b>\n\nKanal avtoposti: /preview · /plan · /stats · /pause · /resume · /auto", parse_mode="HTML", kb=[[{"text": "📊 Statistika", "callback_data": "adm:stats"}], [{"text": "📣 Hammaga xabar yuborish", "callback_data": "adm:bc"}], [{"text": "⚠️ Shikoyatlar", "callback_data": "adm:rep"}], [{"text": "📈 O‘sish", "callback_data": "adm:grow"}]])

    def stats_text(self):
        s = self.bot.svc.admin_overview()
        return (f"📊 <b>Statistika</b>\n👥 Foydalanuvchilar: <b>{s['users']}</b>\n✅ Xabar yetadigan: <b>{s['reachable']}</b>\n🚫 Botni bloklagan: {s['bot_blocked']}\n"
                f"🆕 Bugun: {s['today']} · 7 kun: {s['week']}\n🎄 Archalar: {s['trees']} · 🎮 O‘yinlar: {s['attempts']} · 💌 Tilaklar: {s['wishes']}")

    # ---- admin yuborgan xabar: /admin yoki broadcast matni
    def on_message(self, m, u):
        """True qaytarsa — xabar shu yerda ishlatildi."""
        if u["tg_id"] not in self.bot.svc.admins: return False
        chat = m["chat"]["id"]; text = (m.get("text") or "").strip(); tg = u["tg_id"]
        if text.startswith("/admin"): self.wait.discard(tg); self.panel(chat); return True
        if tg in self.wait:
            if text.startswith("/"):
                self.wait.discard(tg)
                if text.startswith("/bekor"): self._send(chat, "Bekor qilindi."); return True
                return False                      # boshqa buyruq: kutishni bekor qilib, odatdagidek ishlaydi
            self.wait.discard(tg); self.staged[tg] = (chat, m["message_id"])
            n = len(self.bot.svc.broadcast_audience())
            try: self.bot.api("copyMessage", chat_id=chat, from_chat_id=chat, message_id=m["message_id"])    # ko'rib chiqish (preview)
            except Exception: log.exception("preview failed"); self._send(chat, "Bu turdagi xabarni yuborib bo‘lmaydi. Boshqasini yozing."); self.wait.add(tg); return True
            self._send(chat, f"⬆️ Mana shu xabar <b>{n}</b> ta foydalanuvchiga yuboriladi. Tasdiqlaysizmi?", parse_mode="HTML",
                       kb=[[{"text": f"✅ Yuborish ({n})", "callback_data": "adm:go"}], [{"text": "❌ Bekor qilish", "callback_data": "adm:x"}]])
            return True
        return False

    def on_callback(self, c, u):
        tg = u["tg_id"]; chat = c["message"]["chat"]["id"]; d = c.get("data", "")
        ack = lambda text=None, alert=False: self.bot.api("answerCallbackQuery", callback_query_id=c["id"], **({"text": text, "show_alert": alert} if text else {}))
        if tg not in self.bot.svc.admins: ack("⛔"); return
        if d == "adm:stats": ack(); self._send(chat, self.stats_text(), parse_mode="HTML")
        elif d == "adm:grow":
            ack(); g = self.bot.svc.growth(); names = {"box": "📬 Quti havolasi", "grp": "👥 Guruh havolasi", "tree": "🎄 Archa havolasi", "direct": "➡️ To‘g‘ridan-to‘g‘ri"}
            lines = [f"{names.get(r['s'], r['s'])}: {r['n']} kishi · maktub yozdi {r['wrote']} · o‘z qutisini ochdi {r['own']}" for r in g["sources"]]
            top = [f"{i}. {r['name']}: {r['n']}" for i, r in enumerate(g["top"], 1)]
            self._send(chat, "📈 O‘sish (yangi foydalanuvchilar)\n\n" + ("\n".join(lines) or "Hali ma’lumot yo‘q.") + ("\n\nEng ko‘p olib kelganlar:\n" + "\n".join(top) if top else ""))
        elif d == "adm:rep":
            ack(); rows = self.bot.svc.recent_reports()
            if not rows: self._send(chat, "Shikoyat yo‘q.")
            for r in rows:
                kb = None if r["blocked"] else [[{"text": "🚫 Yuboruvchini bloklash", "callback_data": f"adm:block:{r['tg_id']}"}]]
                if r["voice"]:
                    try: self.bot.api("sendVoice", chat_id=chat, voice=r["voice"])
                    except Exception: log.exception("report voice failed")
                self._send(chat, f"⚠️ {r['first_name']} (id {r['tg_id']}){' — bloklangan' if r['blocked'] else ''}\n\n{r['text']}", kb=kb)
        elif d.startswith("adm:block:"):
            target = int(d.rsplit(":", 1)[1])
            if target in self.bot.svc.admins: ack("Adminni bloklab bo‘lmaydi", True); return
            self.bot.svc.admin_block(u, target); ack("Bloklandi", True)
        elif d == "adm:bc":
            ack(); self.wait.add(tg); self._send(chat, "✍️ Yuboriladigan xabarni shu yerga yozing (matn, rasm, video — istalgani; bitta xabar).\nBekor qilish: /bekor", kb=[[{"text": "❌ Bekor qilish", "callback_data": "adm:x"}]])
        elif d == "adm:x": ack("Bekor qilindi"); self.wait.discard(tg); self.staged.pop(tg, None)
        elif d == "adm:stop":
            with self.lock:
                if self.job: self.job["stop"].set()
            ack("To‘xtatilmoqda…")
        elif d == "adm:go":
            src = self.staged.pop(tg, None)
            if not src: ack("Xabar topilmadi. Qaytadan boshlang: /admin", True); return
            with self.lock:
                if self.job and self.job["th"].is_alive(): ack("Boshqa yuborish hali tugamagan", True); return
                ack("Yuborish boshlandi")
                self.job = {"stop": threading.Event(), "th": None}
                self.job["th"] = threading.Thread(target=self._broadcast, args=(chat, tg, src, self.job["stop"]), daemon=True); self.job["th"].start()

    # ---- yuborish (alohida oqimda; botning boshqa ishlariga xalaqit bermaydi)
    def _copy(self, to, src):
        for attempt in range(3):
            try: self.bot.api("copyMessage", chat_id=to, from_chat_id=src[0], message_id=src[1]); return "ok"
            except urllib.error.HTTPError as e:
                if e.code == 429: time.sleep(min(int(e.headers.get("Retry-After", 3) or 3), 30) + 1); continue
                return "blocked" if e.code in (400, 403) else "fail"
            except Exception: time.sleep(1 + attempt)
        return "fail"

    def _broadcast(self, chat, admin_tg, src, stop):
        svc = self.bot.svc; ids = svc.broadcast_audience(); total = len(ids); ok = blocked = failed = 0; t0 = time.time()
        stop_kb = [[{"text": "⏹ To‘xtatish", "callback_data": "adm:stop"}]]
        try: prog = self._send(chat, f"📣 Yuborilmoqda… 0/{total}", kb=stop_kb)["message_id"]
        except Exception: prog = None
        done = 0
        for tg in ids:
            if stop.is_set() or self.bot.stop.is_set(): break
            r = self._copy(tg, src); done += 1
            if r == "ok": ok += 1
            elif r == "blocked": blocked += 1; svc.mark_bot_blocked(tg)
            else: failed += 1
            if prog and done % 100 == 0:
                try: self.bot.api("editMessageText", chat_id=chat, message_id=prog, text=f"📣 Yuborilmoqda… {done}/{total}", reply_markup={"inline_keyboard": stop_kb})
                except Exception: pass
            time.sleep(RATE_SLEEP)
        svc._audit(admin_tg, "broadcast", json.dumps({"total": total, "ok": ok, "blocked": blocked, "failed": failed, "stopped": stop.is_set()}))
        res = f"{'⏹ To‘xtatildi' if stop.is_set() else '✅ Yuborish tugadi'}\n📨 Yetkazildi: <b>{ok}</b>\n🚫 Botni bloklagan: {blocked}\n⚠️ Xato: {failed}\n⏱ {int(time.time() - t0)} soniya"
        if prog:
            try: self.bot.api("editMessageText", chat_id=chat, message_id=prog, text=res, parse_mode="HTML")
            except Exception: self._send(chat, res, parse_mode="HTML")
        else: self._send(chat, res, parse_mode="HTML")
