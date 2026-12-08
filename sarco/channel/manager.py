"""AI Media Manager: kanalga har kuni 3–4 ta post tayyorlaydi va joylaydi.
Zanjir: reja (oldindan) -> g'oya/matn -> rasm/GIF/video -> avtomatik tekshiruv -> admin tasdig'i -> kanalga joylash -> statistika -> strategiya.
Hamma vaqt Asia/Tashkent. Holat SQLite'da (mm_* jadvallari), shuning uchun qayta ishga tushirishdan keyin ham reja saqlanadi.
Admin buyruqlari: /pause /resume /stats /preview /plan /auto. Bot kanalda ADMIN va «Xabar yuborish» huquqiga ega bo'lishi shart."""
import html, json, logging, os, random, tempfile, threading, time, urllib.error
from datetime import date, datetime, timedelta, timezone
from ..timeutil import TASHKENT, new_year_unlock
from ..gate import parse_channel, DEFAULT_CHANNEL
from . import checks, designs, spell, texts
from .designs import HANDLE
log = logging.getLogger("sarco.channel")

SCHEMA = """
CREATE TABLE IF NOT EXISTS mm_posts(id INTEGER PRIMARY KEY, for_date TEXT NOT NULL, slot INTEGER NOT NULL, slot_at TEXT NOT NULL, kind TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'planned', text TEXT, params TEXT, media_kind TEXT, design TEXT, errors TEXT NOT NULL DEFAULT '[]', warns TEXT NOT NULL DEFAULT '[]',
  tries INTEGER NOT NULL DEFAULT 0, pub_tries INTEGER NOT NULL DEFAULT 0, channel_msg_id INTEGER, poll_id TEXT, likes INTEGER NOT NULL DEFAULT 0, votes INTEGER NOT NULL DEFAULT 0,
  posted_at TEXT, created_at TEXT NOT NULL, UNIQUE(for_date, slot));
CREATE TABLE IF NOT EXISTS mm_likes(post_id INTEGER NOT NULL, tg_id INTEGER NOT NULL, PRIMARY KEY(post_id, tg_id));
CREATE TABLE IF NOT EXISTS mm_kv(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS mm_members(day TEXT PRIMARY KEY, n INTEGER NOT NULL);
"""
KIND_UZ = {"countdown": "Sanoq", "wish": "Tabrik", "fact": "Qiziqarli fakt", "quote": "Ibora", "tip": "Maslahat", "gif": "GIF", "video": "Video", "quiz": "Viktorina", "newyear": "Yangi yil"}
STATUS_UZ = {"planned": "🗓 rejalashtirilgan", "pending": "📨 tasdiq kutmoqda", "approved": "✅ tasdiqlangan", "posted": "📣 joylangan", "rejected": "❌ bekor qilingan", "error": "⚠️ xato", "expired": "⌛ o‘tkazib yuborilgan"}
OPEN = ("planned", "pending", "approved", "error")
CTA = ["🎁 Do‘stlaringizga ham tabrik yuboring — pastdagi tugma orqali!", "💌 O‘zingizning tabrik kartangizni yarating — botimizga o‘ting!", "🎄 Yaqinlaringizga tabrik yuborishni unutmang — bot yordam beradi!"]
LEAD = {"fact": "💡 Bilasizmi?\n", "tip": "🎁 Maslahat: ", "quote": "✨ ", "wish": "🎄 ", "gif": "❄️ ", "video": "🎬 "}
SLOT_POOLS = {1: ["fact", "quiz", "tip", "quote"], 2: ["wish"]}          # 0-slot: sanoq; 3+: «media» slotlari
EXTRA_POOL = ["gif", "video", "quote", "tip", "quiz", "wish"]

def parse_times(v):
    out = []
    for x in (v or "").replace(";", ",").split(","):
        try: h, m = x.strip().split(":"); h, m = int(h), int(m)
        except ValueError: continue
        if 0 <= h <= 23 and 0 <= m <= 59 and (h, m) not in out: out.append((h, m))
    return sorted(out)[:6] or [(9, 0), (13, 0), (18, 0), (21, 0)]

class Manager:
    def __init__(self, bot):
        e = os.environ; self.bot, self.svc, self.db = bot, bot.svc, bot.svc.db; self.lock = threading.RLock()
        self.db.executescript(SCHEMA)
        self.channel = parse_channel(e.get("POST_CHANNEL", DEFAULT_CHANNEL)); self.enabled = e.get("MM_ENABLED", "1") != "0" and bool(self.channel)
        self.times = parse_times(e.get("POST_TIMES", "09:00,13:00,18:00,21:00"))
        self.prep = int(e.get("MM_PREP_MIN", "120") or 120)        # tasdiq uchun post slotdan necha daqiqa oldin tayyorlanadi
        self.late = int(e.get("MM_LATE_MIN", "180") or 180)        # slotdan shuncha vaqt o'tsa post «o'tkazib yuborilgan» bo'ladi
        self.plan_days = int(e.get("MM_PLAN_DAYS", "3") or 3)
        self.end = date.fromisoformat(e.get("MM_END_DATE", "") or "2027-01-08")
        self.media_dir = e.get("MM_MEDIA_DIR") or os.path.join(tempfile.gettempdir(), "sarco_channel")
        self.video_on = e.get("MM_VIDEO", "1") != "0" and designs.has_ffmpeg()
        self.auto_default = e.get("MM_AUTO", "0") == "1"
        self.ny = new_year_unlock(self.svc.unlock_at.year + 1).date()
        self.dirty, self.like_ts = set(), {}

    # ------------------------------------------------------------ yordamchilar
    def _q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def _1(self, sql, *a): return self.db.execute(sql, a).fetchone()
    def _post(self, pid): return self._1("SELECT * FROM mm_posts WHERE id=?", pid)
    def kv(self, k, default=""):
        r = self._1("SELECT v FROM mm_kv WHERE k=?", k); return r["v"] if r else default
    def set_kv(self, k, v): self.db.execute("INSERT INTO mm_kv(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))
    @property
    def paused(self): return self.kv("paused") == "1"
    @property
    def auto(self): return self.kv("auto", "1" if self.auto_default else "0") == "1"
    def now(self): return self.bot.clock()
    def days_left(self, d):
        """Sanoq Yangi yil KECHASIGACHA (31-dekabr) hisoblanadi: 8-dekabr -> 23, 30-dekabr -> 1, 31-dekabr -> 0."""
        return (self.ny - timedelta(days=1) - d).days
    def _dt(self, s): return datetime.fromisoformat(s)
    def _iso(self, dt): return dt.astimezone(timezone.utc).isoformat()
    def when(self, row):
        t = self._dt(row["slot_at"]).astimezone(TASHKENT); today = self.now().astimezone(TASHKENT).date(); diff = (t.date() - today).days
        return f"{'bugun' if diff == 0 else 'ertaga' if diff == 1 else t.strftime('%d.%m')} {t:%H:%M}"
    def _admins(self): return sorted(self.svc.admins)

    # ------------------------------------------------------------ reja
    def weights(self):
        """Oddiy o'rganish: tur bo'yicha o'rtacha faollik (yoqtirishlar + viktorina ovozlari) umumiy o'rtachaga nisbatan. Kamida 3 ta post bo'lsa ishlaydi."""
        rows = self._q("SELECT kind, COUNT(*) n, AVG(likes+votes) a FROM mm_posts WHERE status='posted' GROUP BY kind"); tot = self._1("SELECT AVG(likes+votes) a FROM mm_posts WHERE status='posted'")["a"] or 0
        return {r["kind"]: (min(1.8, max(.6, r["a"] / tot)) if r["n"] >= 3 and tot > 0 else 1.0) for r in rows}

    def choose_kind(self, d, i):
        dl = self.days_left(d); rnd = random.Random(f"{d}:{i}")
        if i == 0: return "countdown" if dl >= 1 else "newyear" if dl >= -1 else "quote"   # 31-dekabr va 1-yanvar: tabrik
        pool = [k for k in SLOT_POOLS.get(i, EXTRA_POOL) if k != "video" or self.video_on]
        today = {r["kind"] for r in self._q("SELECT kind FROM mm_posts WHERE for_date=?", str(d))}
        prev = self._1("SELECT kind FROM mm_posts WHERE for_date=? AND slot=?", str(d - timedelta(days=1)), i)
        cands = [k for k in pool if k not in today and not (prev and prev["kind"] == k)] or pool; w = self.weights()
        return rnd.choices(cands, [w.get(k, 1.0) for k in cands])[0]

    def plan(self, now=None):
        """Keyingi MM_PLAN_DAYS kunlik slotlarni yaratadi (mavjudlariga tegmaydi). Qaytaradi: yangi slotlar soni."""
        now = now or self.now(); today = now.astimezone(TASHKENT).date(); n = 0
        for off in range(self.plan_days):
            d = today + timedelta(days=off)
            if d > self.end: break
            for i, (h, m) in enumerate(self.times):
                at = datetime(d.year, d.month, d.day, h, m, tzinfo=TASHKENT)
                if at + timedelta(minutes=self.late) < now or self._1("SELECT 1 FROM mm_posts WHERE for_date=? AND slot=?", str(d), i): continue
                self.db.execute("INSERT INTO mm_posts(for_date,slot,slot_at,kind,created_at) VALUES(?,?,?,?,?)", (str(d), i, self._iso(at), self.choose_kind(d, i), self._iso(now))); n += 1
        return n

    # ------------------------------------------------------------ tayyorlash (matn + media + tekshiruv)
    def _history(self, pid): return [r["text"] for r in self._q("SELECT text FROM mm_posts WHERE id!=? AND text IS NOT NULL AND status IN('pending','approved','posted') ORDER BY id DESC LIMIT 40", pid)]
    def _recent_designs(self): return [r["design"] for r in self._q("SELECT design FROM mm_posts WHERE design IS NOT NULL AND design NOT IN('countdown','quiz') AND status IN('pending','approved','posted') ORDER BY id DESC LIMIT 10")]

    def _candidate(self, kind, rnd, days, hist, recent):
        if kind == "countdown":
            tpl = texts.COUNTDOWN_SPECIAL.get(days) or rnd.choice(texts.COUNTDOWN); body = tpl.replace("{n}", str(days))
            return dict(text=body, params={"days": days, "seed": rnd.randrange(1, 999)}, design="countdown")
        if kind == "quiz":
            pool = [q for q in texts.QUIZ if checks.most_similar(q["q"], hist) < .45] or texts.QUIZ; q = rnd.choice(pool)
            if len(q["q"]) > 290 or any(len(o) > 95 for o in q["o"]) or len(q["e"]) > 195: raise ValueError("viktorina matni Telegram chegarasidan uzun")
            return dict(text=q["q"] + "\n" + q["e"], params={"i": texts.QUIZ.index(q)}, design="quiz")
        pool_all = texts.NEWYEAR if kind == "newyear" else texts.POOLS[kind]; pool = [t for t in pool_all if checks.most_similar(t, hist) < .45] or pool_all
        body = rnd.choice(pool); head, titles = texts.HEAD[kind]; tpl, style, fmt = designs.pick_design(rnd, recent)
        hook, rest = body.split("\n", 1) if kind in ("fact", "tip") and "\n" in body else ("", body)
        p = dict(kind=kind, template=tpl, style=style, fmt="portrait" if kind in ("gif", "video") else fmt, head=head, title=rnd.choice(titles), hook=hook, body=rest, seed=rnd.randrange(1, 999))
        return dict(text=body, params=p, design=f"{p['template']}/{p['style']}/{p['fmt']}")

    def _render(self, pid, tries, kind, cand):
        """-> (path|None, media_kind|None). Matn kartaga sig'masa kartani portretga o'tkazadi; video ishlamasa GIFga qaytadi."""
        if kind == "quiz": return None, None
        os.makedirs(self.media_dir, exist_ok=True); base = os.path.join(self.media_dir, f"p{pid}_{tries}"); p = cand["params"]
        try: return designs.render_media(kind, p, base)
        except ValueError:
            if p.get("fmt") == "portrait" or kind in ("gif", "video"): raise
            p["fmt"] = "portrait"; cand["design"] = f"{p['template']}/{p['style']}/portrait"; return designs.render_media(kind, p, base)
        except RuntimeError as e:
            if kind != "video": raise
            log.warning("video tayyorlanmadi (%s) -> GIF", e); return designs.render_media("gif", p, base)

    def generate(self, pid):
        """Post uchun yangi variant: 14 martagacha urinadi, tekshiruvdan o'tgan birinchisini saqlaydi. Qaytaradi (errors, warns)."""
        with self.lock:
            row = self._post(pid); kind = row["kind"]; d = date.fromisoformat(row["for_date"]); days = self.days_left(d); hist = self._history(pid); recent = self._recent_designs(); errs, warns = ["tayyorlab bo‘lmadi"], []
            for attempt in range(14):
                tries = row["tries"] + attempt + 1; rnd = random.Random(f"{pid}:{tries}")
                try:
                    cand = self._candidate(kind, rnd, days, hist, recent); path, mk = self._render(pid, tries, kind, cand)
                except ValueError as e: errs = [str(e)]; continue
                except Exception as e: log.exception("render failed"); errs = [f"render: {e}"]; continue
                errs, warns = checks.run(dict(kind=kind, text=cand["text"], design=None if kind in ("countdown", "quiz") else cand["design"], for_date=row["for_date"]), days, hist, path, mk or "photo", recent)
                if not errs:
                    self.db.execute("UPDATE mm_posts SET text=?, params=?, media_kind=?, design=?, errors='[]', warns=?, tries=? WHERE id=?", (cand["text"], json.dumps(cand["params"], ensure_ascii=False), mk, cand["design"], json.dumps(warns, ensure_ascii=False), tries, pid)); return [], warns
                if path and os.path.exists(path): os.remove(path)
            self.db.execute("UPDATE mm_posts SET errors=?, tries=? WHERE id=?", (json.dumps(errs, ensure_ascii=False), row["tries"] + 14, pid)); return errs, warns

    def prepare(self, pid, to=None):
        """Generatsiya + holat: tekshiruvdan o'tmasa 'error', avtomatik rejimda 'approved', aks holda 'pending' (adminlarga ko'rsatiladi)."""
        with self.lock:
            errs, warns = self.generate(pid)
            status = "error" if errs else "approved" if self.auto else "pending"; self.db.execute("UPDATE mm_posts SET status=? WHERE id=?", (status, pid))
            if status != "approved": self.notify(pid, to)
            return status

    # ------------------------------------------------------------ yuborish
    def caption(self, row):
        """Kanal sarlavhasi (Telegram HTML): chiroyli tuzilma — sarlavha qalin, asosiy matn iqtibos ichida, pastda tugma matni va teglar."""
        kind, body = row["kind"], row["text"]; rnd = random.Random(row["id"]); tags = texts.TAGS.get(kind, "#yangiyil2027"); e = lambda t: html.escape(t, quote=False)
        if kind in ("countdown", "newyear"):
            first, _, rest = body.partition("\n"); main = f"<b>{e(first)}</b>" + (f"\n{e(rest)}" if rest else "")
        elif kind in ("fact", "tip"):
            hook, _, rest = body.partition("\n"); main = f"{'💡' if kind == 'fact' else '🎁'} <b>{e(texts.HEAD[kind][0]).capitalize() if kind == 'fact' else 'Maslahat'}</b>\n\n<b>{e(hook)}</b>" + (f"\n<blockquote>{e(rest)}</blockquote>" if rest else "")
        elif kind == "quote": main = f"✨ <i>«{e(body)}»</i>"
        else: main = f"{LEAD.get(kind, '🎄 ')}<blockquote>{e(body)}</blockquote>"
        return f"{main}\n\n<i>{e(rnd.choice(CTA))}</i>\n\n{tags}"

    def markup(self, row):
        likes = row["likes"]; kb = [[{"text": f"🎄 Yoqdi · {likes}" if likes else "🎄 Yoqdi", "callback_data": f"mm:l:{row['id']}"}]]
        if self.bot.username: kb.append([{"text": "🎁 Tabrik yaratish", "url": f"https://t.me/{self.bot.username}?start=ch"}])
        return {"inline_keyboard": kb}

    def _ensure_media(self, row):
        p = json.loads(row["params"]); base = os.path.join(self.media_dir, f"p{row['id']}_{row['tries']}"); ext = {"photo": ".jpg", "animation": ".gif", "video": ".mp4"}[row["media_kind"]]
        if not os.path.exists(base + ext):           # fayl o'chib ketgan bo'lsa parametrlardan qayta chiziladi
            os.makedirs(self.media_dir, exist_ok=True); designs.render_media("countdown" if row["kind"] == "countdown" else {"animation": "gif", "video": "video"}.get(row["media_kind"], "card"), p, base)
        return base + ext

    def _send(self, chat, row, channel):
        """Postni chatga yuboradi (channel=True: tugmalar bilan, False: admin ko'rib chiqishi uchun). Qaytaradi Telegram xabari."""
        if row["kind"] == "quiz":
            q = texts.QUIZ[json.loads(row["params"])["i"]]
            return self.bot.api("sendPoll", chat_id=chat, question=q["q"], options=[{"text": o} for o in q["o"]], type="quiz", correct_option_id=q["a"], explanation=q["e"])
        path = self._ensure_media(row); mk = row["media_kind"]; method, field, ctype, fn = {"photo": ("sendPhoto", "photo", "image/jpeg", "post.jpg"), "animation": ("sendAnimation", "animation", "image/gif", "post.gif"), "video": ("sendVideo", "video", "video/mp4", "post.mp4")}[mk]
        with open(path, "rb") as f: data = f.read()
        return self.bot.send_media(method, field, chat, data, fn, ctype, self.caption(row), self.markup(row) if channel else None, parse_mode="HTML")

    def publish(self, pid):
        with self.lock:
            row = self._post(pid)
            if not row or row["status"] not in ("pending", "approved", "error"): return False
            try: r = self._send(self.channel, row, True)
            except Exception as e:
                code = e.code if isinstance(e, urllib.error.HTTPError) else "tarmoq"; n = row["pub_tries"] + 1; self.db.execute("UPDATE mm_posts SET pub_tries=? WHERE id=?", (n, pid))
                if n >= 3 or code in (400, 403):
                    self.db.execute("UPDATE mm_posts SET status='error', errors=? WHERE id=?", (json.dumps([f"joylash: HTTP {code}"]), pid))
                    self._tell(f"⚠️ Post #{pid} kanalga joylanmadi (HTTP {code}). Botni {self.channel} kanaliga admin qiling va «Xabar yuborish» huquqini bering, so‘ng «🚀 Qayta joylash» tugmasini bosing.", self.ctrl_kb(self._post(pid)), pid)
                return False
            self.db.execute("UPDATE mm_posts SET status='posted', channel_msg_id=?, poll_id=?, posted_at=?, errors='[]' WHERE id=?", (r.get("message_id"), (r.get("poll") or {}).get("id"), self._iso(self.now()), pid))
            if self.auto: self._tell(f"✅ #{pid} ({KIND_UZ[row['kind']]}) joylandi.")
            return True

    # ------------------------------------------------------------ adminlar bilan muloqot
    def _tell(self, text, kb=None, pid=None, to=None):
        for a in ([to] if to else self._admins()):
            try: self.bot.api("sendMessage", chat_id=a, text=text, **({"reply_markup": kb} if kb else {}))
            except Exception: log.exception("admin xabari yuborilmadi")

    def ctrl_kb(self, row):
        pid, st = row["id"], row["status"]; pub_err = any(x.startswith("joylash:") for x in json.loads(row["errors"])); t = self._dt(row["slot_at"]).astimezone(TASHKENT)
        r1 = []
        if st == "pending": r1.append({"text": f"✅ Tasdiqlash ({t:%H:%M})", "callback_data": f"mm:ok:{pid}"})
        if st in ("pending", "approved") or pub_err: r1.append({"text": "🚀 Qayta joylash" if pub_err else "🚀 Hozir joylash", "callback_data": f"mm:now:{pid}"})
        return {"inline_keyboard": ([r1] if r1 else []) + [[{"text": "🔄 Qayta yaratish", "callback_data": f"mm:re:{pid}"}, {"text": "❌ Bekor qilish", "callback_data": f"mm:no:{pid}"}]]}

    def ctrl_text(self, row):
        errs, warns = json.loads(row["errors"]), json.loads(row["warns"]); s = f"📝 Post #{row['id']} · {KIND_UZ[row['kind']]} · {self.when(row)}\n{STATUS_UZ.get(row['status'], row['status'])}"
        s += "\n🔎 Avtomatik tekshiruv: " + ("toza ✅" if not errs and not warns else "") + "".join(f"\n  ⚠️ {w}" for w in warns) + "".join(f"\n  ❌ {e}" for e in errs)
        return s

    def notify(self, pid, to=None):
        """Adminlarga postning o'zini (xuddi kanaldagidek) va boshqaruv tugmalarini yuboradi."""
        row = self._post(pid)
        for a in ([to] if to else self._admins()):
            try:
                if row["text"] and row["status"] != "error": self._send(a, row, False)
                self.bot.api("sendMessage", chat_id=a, text=self.ctrl_text(row), reply_markup=self.ctrl_kb(row))
            except Exception: log.exception("tasdiq xabari yuborilmadi")

    def _answer(self, c, text=None, alert=False): self.bot.api("answerCallbackQuery", callback_query_id=c["id"], **({"text": text, "show_alert": alert} if text else {}))
    def _close(self, c, text):
        try: self.bot.api("editMessageText", chat_id=c["message"]["chat"]["id"], message_id=c["message"]["message_id"], text=text)
        except Exception: pass

    def on_callback(self, c):
        """mm:<amal>:<post_id>. 'l' (yoqdi) — hamma uchun; qolganlari faqat adminlar uchun."""
        try: _, act, spid = c.get("data", "").split(":"); pid = int(spid)
        except ValueError: self._answer(c); return
        if act == "l": self._like(c, pid); return
        if c["from"]["id"] not in self.svc.admins: self._answer(c, "⛔"); return
        with self.lock:
            row = self._post(pid)
            if not row: self._answer(c, "Post topilmadi", True); return
            st = row["status"]; ok_states = {"ok": ("pending",), "now": ("pending", "approved", "error"), "re": OPEN, "no": OPEN}.get(act, ())
            if st not in ok_states: self._answer(c, f"Bu post allaqachon hal qilingan: {STATUS_UZ.get(st, st)}", True); self._close(c, self.ctrl_text(row)); return
            if act == "ok":
                self.db.execute("UPDATE mm_posts SET status='approved' WHERE id=?", (pid,)); self._answer(c, "Tasdiqlandi"); self._close(c, f"✅ Post #{pid} tasdiqlandi — {self.when(row)} da joylanadi.")
            elif act == "no":
                self.db.execute("UPDATE mm_posts SET status='rejected' WHERE id=?", (pid,)); self._answer(c, "Bekor qilindi"); self._close(c, f"❌ Post #{pid} bekor qilindi.")
            elif act == "re":
                self._answer(c, "Qayta yaratilmoqda…"); self._close(c, f"🔄 Post #{pid} qayta yaratilmoqda…"); self.prepare(pid, to=c["message"]["chat"]["id"])
            elif act == "now":
                if st == "error" and not any(x.startswith("joylash:") for x in json.loads(row["errors"])): self._answer(c, "Avval postni qayta yarating", True); return
                self._answer(c, "Joylanmoqda…")
                if self.publish(pid): self._close(c, f"🚀 Post #{pid} kanalga joylandi.")
                else: self._close(c, f"⚠️ Post #{pid} joylanmadi — pastdagi xabarga qarang.")

    def _like(self, c, pid):
        row = self._post(pid)
        if not row or row["status"] != "posted": self._answer(c); return
        new = self.db.execute("INSERT OR IGNORE INTO mm_likes(post_id,tg_id) VALUES(?,?)", (pid, c["from"]["id"])).rowcount == 1
        if new: self.db.execute("UPDATE mm_posts SET likes=likes+1 WHERE id=?", (pid,)); self.dirty.add(pid)
        self._answer(c, "🎄 Rahmat!" if new else "Siz allaqachon bosgansiz 😊"); self.flush_markup()

    def flush_markup(self):
        """Yoqdi hisoblagichini kanaldagi tugmada yangilaydi (Telegram chegarasi uchun har post uchun 5 soniyada bir martadan ko'p emas)."""
        for pid in list(self.dirty):
            if time.time() - self.like_ts.get(pid, 0) < 5: continue
            row = self._post(pid); self.dirty.discard(pid); self.like_ts[pid] = time.time()
            try: self.bot.api("editMessageReplyMarkup", chat_id=self.channel, message_id=row["channel_msg_id"], reply_markup=self.markup(row))
            except urllib.error.HTTPError: pass            # «message is not modified» va h.k.
            except Exception: log.exception("tugma yangilanmadi")

    def on_poll(self, poll):
        if poll.get("id"): self.db.execute("UPDATE mm_posts SET votes=? WHERE poll_id=?", (poll.get("total_voter_count", 0), poll["id"]))

    # ------------------------------------------------------------ buyruqlar
    def on_message(self, m, u):
        """Admin buyruqlari. True — xabar shu yerda ishlatildi."""
        text = (m.get("text") or "").strip()
        if not text.startswith("/") or u["tg_id"] not in self.svc.admins: return False
        parts = text.split(); cmd = parts[0].split("@")[0].lower(); chat = m["chat"]["id"]; say = lambda t: self._tell(t, to=chat)
        if cmd == "/pause": self.set_kv("paused", 1); say("⏸ Avtomatik joylash to‘xtatildi. Davom ettirish: /resume"); return True
        if cmd == "/resume": self.set_kv("paused", 0); say("▶️ Avtomatik joylash davom etmoqda."); return True
        if cmd == "/auto":
            arg = parts[1].lower() if len(parts) > 1 else ""
            if arg in ("on", "off"): self.set_kv("auto", 1 if arg == "on" else 0)
            say(f"🤖 Rejim: {'AVTOMATIK (tekshiruvdan o‘tgan postlar o‘zi joylanadi)' if self.auto else 'TASDIQLASH (har bir postni siz tasdiqlaysiz)'}\nO‘zgartirish: /auto on yoki /auto off"); return True
        if cmd == "/plan": say(self.plan_text()); return True
        if cmd == "/stats": say(self.stats_text()); return True
        if cmd == "/preview": self.preview(chat); return True
        return False

    def preview(self, chat):
        now = self.now(); row = self._1("SELECT * FROM mm_posts WHERE status IN('planned','pending','approved','error') AND slot_at>=? ORDER BY slot_at LIMIT 1", self._iso(now - timedelta(minutes=self.late)))
        if not row and self.plan(now): row = self._1("SELECT * FROM mm_posts WHERE status='planned' ORDER BY slot_at LIMIT 1")
        if not row: self._tell("Navbatda post yo‘q.", to=chat); return
        if row["status"] == "planned": self._tell(f"⏳ Navbatdagi post tayyorlanmoqda ({KIND_UZ[row['kind']]}, {self.when(row)})…", to=chat); self.prepare(row["id"], to=chat)
        else: self.notify(row["id"], chat)

    def plan_text(self):
        today = self.now().astimezone(TASHKENT).date(); self.plan(); rows = self._q("SELECT * FROM mm_posts WHERE for_date>=? ORDER BY slot_at LIMIT 16", str(today))
        if not rows: return "Reja bo‘sh."
        return "🗓 Kontent rejasi\n" + "\n".join(f"• {self.when(r)} — {KIND_UZ[r['kind']]} — {STATUS_UZ.get(r['status'], r['status'])}" for r in rows)

    def snapshot_members(self):
        day = self.now().astimezone(TASHKENT).strftime("%Y-%m-%d")
        if self._1("SELECT 1 FROM mm_members WHERE day=?", day): return
        try: n = self.bot.api("getChatMemberCount", chat_id=self.channel)
        except Exception: return
        if isinstance(n, int): self.db.execute("INSERT OR IGNORE INTO mm_members(day,n) VALUES(?,?)", (day, n))

    def stats_text(self):
        self.snapshot_members(); today = self.now().astimezone(TASHKENT).date(); cnt = {r["status"]: r["n"] for r in self._q("SELECT status, COUNT(*) n FROM mm_posts GROUP BY status")}
        s = "📊 Kanal statistikasi\n"; cur = None
        try: cur = self.bot.api("getChatMemberCount", chat_id=self.channel)
        except Exception: pass
        if not isinstance(cur, int): r = self._1("SELECT n FROM mm_members ORDER BY day DESC LIMIT 1"); cur = r["n"] if r else None
        if cur is not None:
            def diff(days):
                r = self._1("SELECT n FROM mm_members WHERE day<=? ORDER BY day DESC LIMIT 1", str(today - timedelta(days=days))); return f"{cur - r['n']:+d}" if r else "—"
            s += f"👥 A’zolar: {cur} (24 soat: {diff(1)}, 7 kun: {diff(7)})\n"
        s += f"📣 Joylangan: {cnt.get('posted', 0)} · ⏳ kutilmoqda: {cnt.get('pending', 0) + cnt.get('approved', 0)} · ❌ bekor: {cnt.get('rejected', 0)} · ⌛ o‘tkazib yuborilgan: {cnt.get('expired', 0)} · ⚠️ xato: {cnt.get('error', 0)}\n"
        kinds = self._q("SELECT kind, COUNT(*) n, AVG(likes+votes) a FROM mm_posts WHERE status='posted' GROUP BY kind ORDER BY a DESC")
        if kinds: s += "🎯 Tur bo‘yicha o‘rtacha faollik (yoqdi + viktorina ovozlari):\n" + "\n".join(f"  {KIND_UZ[k['kind']]}: {k['a']:.1f} ({k['n']} ta post)" for k in kinds) + "\n"
        hours = {}
        for r in self._q("SELECT slot_at, likes+votes e FROM mm_posts WHERE status='posted'"): h = self._dt(r["slot_at"]).astimezone(TASHKENT).hour; hours.setdefault(h, []).append(r["e"])
        if hours: best = max(hours, key=lambda h: sum(hours[h]) / len(hours[h])); s += f"⏰ Eng faol soat: {best:02d}:00\n"
        w = self.weights()
        if any(abs(v - 1) > .01 for v in w.values()): s += "🧠 Strategiya (kelgusi rejada tur ulushi): " + ", ".join(f"{KIND_UZ[k]} ×{v:.1f}" for k, v in sorted(w.items(), key=lambda x: -x[1])) + "\n"
        s += f"⚙️ Holat: {'⏸ to‘xtatilgan' if self.paused else '▶️ ishlayapti'} · rejim: {'avtomatik' if self.auto else 'tasdiqlash'} · video: {'yoqilgan' if self.video_on else 'o‘chiq'}\n"
        return s + "ℹ️ Ko‘rishlar sonini Telegram bot API bermaydi, shuning uchun faollik yoqtirishlar va viktorina ovozlari bo‘yicha o‘lchanadi."

    # ------------------------------------------------------------ doimiy ish
    def expire(self, now):
        for r in self._q("SELECT * FROM mm_posts WHERE status IN('planned','pending','approved','error')"):
            if self._dt(r["slot_at"]) + timedelta(minutes=self.late) < now:
                self.db.execute("UPDATE mm_posts SET status='expired' WHERE id=?", (r["id"],))
                if r["status"] in ("pending", "error"): self._tell(f"⌛ Post #{r['id']} ({KIND_UZ[r['kind']]}, {self.when(r)}) vaqtida tasdiqlanmadi — o‘tkazib yuborildi.")

    def tick(self, now=None):
        if not self.enabled: return
        now = now or self.now()
        with self.lock:
            self.expire(now)
            if self.paused: return
            self.snapshot_members(); self.fix_stale_countdowns(); self.plan(now); self.flush_markup()
            for r in self._q("SELECT * FROM mm_posts WHERE status='planned' ORDER BY slot_at"):
                if self._dt(r["slot_at"]) - timedelta(minutes=self.prep) <= now and (self._admins() or self.auto): self.prepare(r["id"])
            for r in self._q("SELECT * FROM mm_posts WHERE status='approved' ORDER BY slot_at"):
                if self._dt(r["slot_at"]) <= now: self.publish(r["id"])
            for r in self._q("SELECT id FROM mm_posts WHERE status='posted' AND posted_at<?", self._iso(now - timedelta(days=3))): self._cleanup(r["id"])

    def fix_stale_countdowns(self):
        """Joylanmagan sanoq postida kun soni noto'g'ri bo'lsa (masalan, eski hisob bilan tayyorlangan) — qayta tayyorlashga qaytaradi."""
        for r in self._q("SELECT id, for_date, params FROM mm_posts WHERE kind='countdown' AND status IN('pending','approved','error') AND params IS NOT NULL"):
            try: bad = json.loads(r["params"]).get("days") != self.days_left(date.fromisoformat(r["for_date"]))
            except (ValueError, TypeError): bad = True
            if bad: self.db.execute("UPDATE mm_posts SET status='planned', text=NULL, params=NULL, media_kind=NULL, design=NULL WHERE id=?", (r["id"],))

    def _cleanup(self, pid):
        try:
            for f in os.listdir(self.media_dir):
                if f.startswith(f"p{pid}_"): os.remove(os.path.join(self.media_dir, f))
        except OSError: pass

    def loop(self):
        while not self.bot.stop.is_set():
            try: self.tick()
            except Exception: log.exception("media manager tick failed")
            self.bot.stop.wait(30)
