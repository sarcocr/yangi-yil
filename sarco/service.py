"""SARCO business rules over a SQL database. All authority (answers, scoring, rewards, unlock time) lives here."""
import json, random, re, secrets, sqlite3, threading
from datetime import datetime, timezone
from pathlib import Path
from .scoring import score as _score
from .moderation import has_bad_words

N_Q = 12
# reward code -> friends needed. One decoration per threshold, granted once (UNIQUE(user_id, code)).
REWARDS = [(1, "d1"), (2, "d2"), (3, "d3"), (4, "d4"), (5, "d5"), (6, "d6"), (7, "d7"), (8, "d8"), (10, "d9"), (12, "d10"), (15, "d11"), (20, "d12")]
GIFTS = ("star", "bell", "candy", "snow", "gift")
REGIONS = ("tashkent_city", "tashkent", "andijan", "bukhara", "fergana", "jizzakh", "khorezm", "namangan", "navoi", "kashkadarya", "karakalpakstan", "samarkand", "syrdarya", "surkhandarya")
NAME_RE = re.compile(r"^[^\x00-\x1f<>&\"'`]{1,24}$")

class ApiError(Exception):
    def __init__(self, status, code):
        super().__init__(code); self.status, self.code = status, code

def iso(dt): return dt.astimezone(timezone.utc).isoformat()

class Service:
    def __init__(self, db_path, questions_path, admin_ids=(), unlock_at="2026-12-31T00:00:00+05:00", clock=None, rng=None):
        self.db = sqlite3.connect(db_path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row; self._lock = threading.RLock()
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript((Path(__file__).parent / "schema.sql").read_text())
        if "region" not in [r["name"] for r in self.db.execute("PRAGMA table_info(users)")]:  # migrate existing databases
            self.db.execute("ALTER TABLE users ADD COLUMN region TEXT")
        if "lang_chosen" not in [r["name"] for r in self.db.execute("PRAGMA table_info(users)")]:
            self.db.execute("ALTER TABLE users ADD COLUMN lang_chosen INTEGER NOT NULL DEFAULT 0")
        if "remind" not in [r["name"] for r in self.db.execute("PRAGMA table_info(users)")]:
            self.db.execute("ALTER TABLE users ADD COLUMN remind INTEGER NOT NULL DEFAULT 1")  # daily reminders (separate from friend/reward notifications)
        if "bot_blocked" not in [r["name"] for r in self.db.execute("PRAGMA table_info(users)")]:
            self.db.execute("ALTER TABLE users ADD COLUMN bot_blocked INTEGER NOT NULL DEFAULT 0")  # user blocked the bot (set by broadcast); reset when they write again
        if "box_code" not in [r["name"] for r in self.db.execute("PRAGMA table_info(users)")]:
            self.db.execute("ALTER TABLE users ADD COLUMN box_code TEXT")                      # «Yangi yil qutisi» havolasi kodi (har kimda bitta)
            self.db.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_users_box_code ON users(box_code)")
        if "box_eve" not in [r["name"] for r in self.db.execute("PRAGMA table_info(users)")]:
            self.db.execute("ALTER TABLE users ADD COLUMN box_eve INTEGER NOT NULL DEFAULT 0")   # 31-dekabr «quti bugun tunda ochiladi» eslatmasi yuborilganmi
        if "thanked" not in [r["name"] for r in self.db.execute("PRAGMA table_info(box_letters)")]:
            self.db.execute("ALTER TABLE box_letters ADD COLUMN thanked INTEGER NOT NULL DEFAULT 0")   # egasi «rahmat» bosganmi
        if "box_opened" not in [r["name"] for r in self.db.execute("PRAGMA table_info(users)")]:
            self.db.execute("ALTER TABLE users ADD COLUMN box_opened INTEGER NOT NULL DEFAULT 0")  # quti ochilgani haqida xabar yuborilganmi
        if "hidden" not in [r["name"] for r in self.db.execute("PRAGMA table_info(box_group_letters)")]:
            self.db.execute("ALTER TABLE box_group_letters ADD COLUMN hidden INTEGER NOT NULL DEFAULT 0")   # o'chirilgan / shikoyat qilingan
        for table, col, ddl in (("box_letters", "anon", "INTEGER NOT NULL DEFAULT 0"), ("box_letters", "voice", "TEXT"), ("users", "source", "TEXT"), ("users", "ref_uid", "INTEGER")):
            if col not in [r["name"] for r in self.db.execute(f"PRAGMA table_info({table})")]:
                self.db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
        self.bank = json.load(open(questions_path, encoding="utf-8"))
        if len(self.bank) < N_Q: raise ValueError("question bank has fewer than 12 questions")
        self.admins = set(admin_ids); self.unlock_at = datetime.fromisoformat(unlock_at)
        self.now = clock or (lambda: datetime.now(timezone.utc)); self.rng = rng or random.SystemRandom()

    # ---------- helpers
    def _tx(self):
        class T:
            def __enter__(s): self._lock.acquire(); self.db.execute("BEGIN IMMEDIATE")
            def __exit__(s, et, *a):
                try: self.db.execute("ROLLBACK" if et else "COMMIT")
                finally: self._lock.release()
        return T()
    def _q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def _1(self, sql, *a): return self.db.execute(sql, a).fetchone()
    def _tree_of(self, uid): return self._1("SELECT * FROM trees WHERE owner_id=?", uid)
    def _audit(self, actor, action, detail=""): self.db.execute("INSERT INTO audit_logs(actor_tg_id,action,detail,created_at) VALUES(?,?,?,?)", (actor, action, detail, iso(self.now())))
    def _notify(self, uid, kind, payload, dedupe):
        if self._1("SELECT notif FROM users WHERE id=?", uid)["notif"]:
            self.db.execute("INSERT OR IGNORE INTO notifications(user_id,kind,payload,created_at,dedupe) VALUES(?,?,?,?,?)", (uid, kind, json.dumps(payload), iso(self.now()), dedupe))

    # ---------- users
    def login(self, tg):
        """tg = validated Telegram user dict. Returns user row id."""
        with self._tx():
            u = self._1("SELECT * FROM users WHERE tg_id=?", tg["id"])
            if u and u["blocked"]: raise ApiError(403, "blocked")
            if not u:
                lang = tg.get("language_code") if tg.get("language_code") in ("uz", "ru", "en") else "uz"
                self.db.execute("INSERT INTO users(tg_id,username,first_name,lang,created_at) VALUES(?,?,?,?,?)", (tg["id"], tg.get("username"), tg.get("first_name", "")[:64], lang, iso(self.now())))
            else:
                self.db.execute("UPDATE users SET username=?, first_name=?, bot_blocked=0 WHERE id=?", (tg.get("username"), tg.get("first_name", "")[:64], u["id"]))
        return self._1("SELECT * FROM users WHERE tg_id=?", tg["id"])

    def settings(self, user, lang=None, notif=None):
        if lang is not None:
            if lang not in ("uz", "ru", "en"): raise ApiError(422, "bad_lang")
            self.db.execute("UPDATE users SET lang=?, lang_chosen=1 WHERE id=?", (lang, user["id"]))
        if notif is not None: self.db.execute("UPDATE users SET notif=? WHERE id=?", (1 if notif else 0, user["id"]))
        return {"ok": True}

    def set_region(self, user, region):
        if region not in REGIONS: raise ApiError(422, "bad_region")
        self.db.execute("UPDATE users SET region=? WHERE id=?", (region, user["id"])); return {"ok": True}

    # ---------- trees
    def create_tree(self, user, name):
        name = (name or "").strip()
        if not NAME_RE.match(name): raise ApiError(422, "bad_name")
        with self._tx():
            if self._tree_of(user["id"]): raise ApiError(409, "tree_exists")
            code = secrets.token_urlsafe(9)
            tid = self.db.execute("INSERT INTO trees(owner_id,name,invite_code,created_at) VALUES(?,?,?,?)", (user["id"], name, code, iso(self.now()))).lastrowid
            for pos, q in enumerate(self.rng.sample(self.bank, N_Q)):
                self.db.execute("INSERT INTO tree_questions(tree_id,pos,qid) VALUES(?,?,?)", (tid, pos, q["id"]))
        return self.my_tree(user)

    def _questions(self, tid, lang):
        by = {q["id"]: q for q in self.bank}
        return [{"pos": r["pos"], "text": by[r["qid"]]["text"][lang], "options": [o[lang] for o in by[r["qid"]]["options"]]}
                for r in self._q("SELECT pos,qid FROM tree_questions WHERE tree_id=? ORDER BY pos", tid)]

    def my_tree(self, user):
        t = self._tree_of(user["id"])
        if not t: return None
        n = self._1("SELECT COUNT(*) c FROM attempts WHERE tree_id=?", t["id"])["c"]
        rewards = [r["code"] for r in self._q("SELECT code FROM user_rewards WHERE user_id=? ORDER BY id", user["id"])]
        return {"name": t["name"], "invite_code": t["invite_code"], "answers_set": bool(t["answers_set"]), "friends": n,
                "decorations": rewards, "level": len(rewards), "friend_scores": self._friend_scores(t["id"]), "gifts": [r["kind"] for r in self._q("SELECT kind FROM gifts WHERE tree_id=? ORDER BY id LIMIT 100", t["id"])], "region": user["region"], "questions": self._questions(t["id"], user["lang"])}

    def _friend_scores(self, tid):  # who sits where on the tree: low score at the bottom, full score at the top
        from .scoring import toy_layout
        rows = [{"name": r["first_name"], "score": r["score"]} for r in self._q("SELECT u.first_name, a.score FROM attempts a JOIN users u ON u.id=a.friend_id WHERE a.tree_id=? ORDER BY a.id LIMIT 60", tid)]
        return toy_layout(rows, N_Q)  # [{name,label,score,x,y,w,h,more}] ready to draw; height depends only on score

    def set_owner_answers(self, user, answers):
        self._validate_answers(answers)
        with self._tx():
            t = self._tree_of(user["id"])
            if not t: raise ApiError(404, "no_tree")
            if t["answers_set"]: raise ApiError(409, "answers_locked")
            for pos, a in enumerate(answers): self.db.execute("UPDATE tree_questions SET correct=? WHERE tree_id=? AND pos=?", (a, t["id"], pos))
            self.db.execute("UPDATE trees SET answers_set=1 WHERE id=?", (t["id"],))
        return {"ok": True}

    @staticmethod
    def _validate_answers(a):
        if not (isinstance(a, list) and len(a) == N_Q and all(type(x) is int and 0 <= x <= 3 for x in a)): raise ApiError(422, "bad_answers")

    # ---------- friend flow
    def public_tree(self, user, code):
        t = self._1("SELECT * FROM trees WHERE invite_code=?", code)
        if not t: raise ApiError(404, "bad_invite")
        if t["owner_id"] == user["id"]: raise ApiError(403, "self_invite")
        if not t["answers_set"]: raise ApiError(409, "not_ready")
        self.db.execute("INSERT OR IGNORE INTO invitations(tree_id,invitee_id,created_at) VALUES(?,?,?)", (t["id"], user["id"], iso(self.now())))
        owner = self._1("SELECT * FROM users WHERE id=?", t["owner_id"])
        done = self._1("SELECT 1 FROM attempts WHERE tree_id=? AND friend_id=?", t["id"], user["id"]) is not None
        return {"owner_name": t["name"], "already_played": done, "questions": self._questions(t["id"], user["lang"])}  # no answers

    def submit(self, user, code, answers):
        self._validate_answers(answers)
        with self._tx():
            t = self._1("SELECT * FROM trees WHERE invite_code=?", code)
            if not t: raise ApiError(404, "bad_invite")
            if t["owner_id"] == user["id"]: raise ApiError(403, "self_invite")
            if not t["answers_set"]: raise ApiError(409, "not_ready")
            if self._1("SELECT 1 FROM attempts WHERE tree_id=? AND friend_id=?", t["id"], user["id"]): raise ApiError(409, "already_played")
            correct = [r["correct"] for r in self._q("SELECT correct FROM tree_questions WHERE tree_id=? ORDER BY pos", t["id"])]
            pts = _score(correct, answers)
            aid = self.db.execute("INSERT INTO attempts(tree_id,friend_id,score,submitted_at) VALUES(?,?,?,?)", (t["id"], user["id"], pts, iso(self.now()))).lastrowid
            for pos, a in enumerate(answers): self.db.execute("INSERT INTO attempt_answers VALUES(?,?,?)", (aid, pos, a))
            n = self._1("SELECT COUNT(*) c FROM attempts WHERE tree_id=?", t["id"])["c"]
            for need, code_r in REWARDS:
                if n >= need:
                    cur = self.db.execute("INSERT OR IGNORE INTO user_rewards(user_id,code,reason,created_at) VALUES(?,?,?,?)", (t["owner_id"], code_r, f"friends>={need}", iso(self.now())))
                    if cur.rowcount: self._notify(t["owner_id"], "reward", {"code": code_r}, f"reward:{t['owner_id']}:{code_r}")
            self._notify(t["owner_id"], "friend_finished", {"friend": user["first_name"], "score": pts}, f"attempt:{aid}")
        return {"score": pts, "total": N_Q, "percent": round(pts * 100 / N_Q), "place": self._place(t["id"], aid)}

    def _place(self, tid, aid):
        rows = self._q("SELECT id FROM attempts WHERE tree_id=? ORDER BY score DESC, submitted_at, id", tid)
        return [r["id"] for r in rows].index(aid) + 1

    def leaderboard(self, user):
        t = self._tree_of(user["id"])
        if not t: raise ApiError(404, "no_tree")
        rows = self._q("SELECT a.score, u.first_name, a.submitted_at FROM attempts a JOIN users u ON u.id=a.friend_id WHERE a.tree_id=? ORDER BY a.score DESC, a.submitted_at, a.id", t["id"])
        return [{"place": i, "name": r["first_name"], "score": r["score"], "percent": round(r["score"] * 100 / N_Q)} for i, r in enumerate(rows, 1)]

    # ---------- region battle + TOP-10 (points: 10 per friend who played + their score)
    def region_battle(self, user):
        pts = {r: 0 for r in REGIONS}
        for r in self._q("SELECT u.region r, COUNT(a.id) n, COALESCE(SUM(a.score),0) s FROM attempts a JOIN trees t ON t.id=a.tree_id JOIN users u ON u.id=t.owner_id WHERE u.region IS NOT NULL GROUP BY u.region"):
            if r["r"] in pts: pts[r["r"]] = r["n"] * 10 + r["s"]
        order = sorted(REGIONS, key=lambda c: (-pts[c], REGIONS.index(c)))
        rows = [{"code": c, "points": pts[c], "place": i} for i, c in enumerate(order, 1)]
        mine = next((x for x in rows if x["code"] == user["region"]), None)
        if mine: mine = {**mine, "gap": (rows[mine["place"] - 2]["points"] - mine["points"]) if mine["place"] > 1 else 0}
        return {"regions": rows, "mine": mine, "total": sum(pts.values())}

    def top_trees(self, limit=10):
        rows = self._q("SELECT t.name, u.region, COUNT(a.id) n, COALESCE(SUM(a.score),0) s FROM trees t JOIN users u ON u.id=t.owner_id JOIN attempts a ON a.tree_id=t.id WHERE t.answers_set=1 AND u.blocked=0 GROUP BY t.id ORDER BY n DESC, s DESC, t.id LIMIT ?", limit)
        return [{"place": i, "name": r["name"], "friends": r["n"], "region": r["region"]} for i, r in enumerate(rows, 1)]  # no invite codes exposed

    def greeting_card(self, user, to, relation, style, length, lang=None):
        from .greetings import make_text
        to = (to or "").strip()
        if not NAME_RE.match(to): raise ApiError(422, "bad_name")
        return {"text": make_text(to, relation, style, length, lang or user["lang"])}

    def send_gift(self, user, code, kind):
        if kind not in GIFTS: raise ApiError(422, "bad_gift")
        t = self._1("SELECT * FROM trees WHERE invite_code=?", code or "")
        if not t: raise ApiError(404, "bad_invite")
        if t["owner_id"] == user["id"]: raise ApiError(403, "self_invite")
        if not self._1("SELECT 1 FROM attempts WHERE tree_id=? AND friend_id=?", t["id"], user["id"]): raise ApiError(403, "play_first")  # only friends who played
        self.db.execute("INSERT OR IGNORE INTO gifts(tree_id,from_id,kind,created_at) VALUES(?,?,?,?)", (t["id"], user["id"], kind, iso(self.now())))
        return {"ok": True}

    def calendar(self, user):
        from .content import CAL; from .timeutil import TASHKENT
        n = self.now().astimezone(TASHKENT); today = 0 if n.month < 12 and n.year <= self.unlock_at.year else (n.day if n.month == 12 and n.year == self.unlock_at.year else 31)
        return {"today": today, "days": [{"day": d, "open": d <= today, "text": CAL[d - 1] if d <= today else None} for d in range(1, 32)]}

    def forecast(self, user):
        from .content import forecast
        return {"year": self.unlock_at.year + 1, "items": forecast(user["tg_id"], self.unlock_at.year + 1)}

    # ---------- wishes (server decides visibility)
    def locked(self): return self.now() < self.unlock_at
    def time_info(self): return {"now": iso(self.now()), "unlock_at": iso(self.unlock_at), "locked": self.locked(), "new_year": iso(self.box_unlock)}

    def add_wish(self, user, text, recipient_code=None):
        text = (text or "").strip()
        if not (1 <= len(text) <= 200): raise ApiError(422, "bad_text")
        self._check_words(text)
        rid = None
        if recipient_code:
            t = self._1("SELECT owner_id FROM trees WHERE invite_code=?", recipient_code)
            if not t: raise ApiError(404, "bad_recipient")
            rid = t["owner_id"]
        if self._1("SELECT COUNT(*) c FROM wishes WHERE owner_id=? AND deleted=0", user["id"])["c"] >= 50: raise ApiError(429, "wish_limit")
        return {"id": self.db.execute("INSERT INTO wishes(owner_id,recipient_id,text,created_at) VALUES(?,?,?,?)", (user["id"], rid, text, iso(self.now()))).lastrowid}

    def list_wishes(self, user):
        locked = self.locked(); out = []
        for w in self._q("SELECT * FROM wishes WHERE deleted=0 AND (owner_id=? OR recipient_id=?) ORDER BY id", user["id"], user["id"]):
            mine = w["owner_id"] == user["id"]
            # recipients can read only after unlock; the author can read own text anytime
            out.append({"id": w["id"], "mine": mine, "text": w["text"] if (mine or not locked) else None, "locked": locked and not mine})
        return {"locked": locked, "unlock_at": iso(self.unlock_at), "now": iso(self.now()), "wishes": out}

    def delete_wish(self, user, wid):
        c = self.db.execute("UPDATE wishes SET deleted=1 WHERE id=? AND owner_id=?", (wid, user["id"]))
        if not c.rowcount: raise ApiError(404, "not_found")
        return {"ok": True}

    # ---------- «Yangi yil qutisi»: do'stlar yozgan maktublar 1-yanvar 00:00 (Toshkent) da ochiladi. Ochilish vaqtini faqat server hal qiladi.
    BOX_MAX_CHARS = 500; BOX_PER_SENDER = 3

    @property
    def box_unlock(self):
        from .timeutil import new_year_unlock
        return new_year_unlock(self.unlock_at.year + 1)
    def box_locked(self): return self.now() < self.box_unlock

    def _box_code(self, user):
        c = self._1("SELECT box_code FROM users WHERE id=?", user["id"])["box_code"]
        if c: return c
        with self._tx():
            c = self._1("SELECT box_code FROM users WHERE id=?", user["id"])["box_code"]
            if not c:
                c = "box_" + secrets.token_urlsafe(9)[:12]
                self.db.execute("UPDATE users SET box_code=? WHERE id=?", (c, user["id"]))
        return c

    def box_count(self, uid): return self._1("SELECT COUNT(*) c FROM box_letters WHERE owner_id=? AND reported=0", uid)["c"]

    def _box_times(self): return {"now": iso(self.now()), "unlock_at": iso(self.box_unlock), "locked": self.box_locked()}

    def my_box(self, user):
        """Egasi ko'radigan holat. Qulfda: faqat ishoralar (bosh harf + vaqt), matn va to'liq ism HECH QACHON yuborilmaydi."""
        rows = self._q("SELECT l.id, l.sender_id, l.text, l.created_at, l.thanked, l.anon, l.voice, u.first_name FROM box_letters l JOIN users u ON u.id=l.sender_id WHERE l.owner_id=? AND l.reported=0 ORDER BY l.id", user["id"])
        out = {"code": self._box_code(user), "count": len(rows), "self_count": sum(1 for r in rows if r["sender_id"] == user["id"]), "max_chars": self.BOX_MAX_CHARS, **self._box_times()}
        if self.box_locked():
            out["hints"] = [{"self": r["sender_id"] == user["id"], "initial": "?" if r["anon"] else ((r["first_name"] or "?")[:1]).upper(), "at": r["created_at"]} for r in rows]
        else:
            out["letters"] = [{"id": r["id"], "self": r["sender_id"] == user["id"], "from": "" if r["anon"] else (r["first_name"] or ""), "anon": bool(r["anon"]), "voice": bool(r["voice"]), "text": r["text"], "at": r["created_at"], "thanked": bool(r["thanked"])} for r in rows]
        return out

    def box_public(self, user, code):
        o = self._1("SELECT id, first_name FROM users WHERE box_code=? AND blocked=0", code or "")
        if not o: raise ApiError(404, "bad_box")
        mine = self._1("SELECT COUNT(*) c FROM box_letters WHERE owner_id=? AND sender_id=?", o["id"], user["id"])["c"]
        return {"owner_name": o["first_name"] or "", "is_owner": o["id"] == user["id"], "mine": mine, "left": max(0, self.BOX_PER_SENDER - mine), "max_chars": self.BOX_MAX_CHARS, **self._box_times()}

    def box_send(self, user, code, text, anon=False, voice=None):
        """code=None -> o'zimga maktub. Boshqa odamning qutisiga: kod bilan."""
        text = (text or "").strip() if isinstance(text, str) else ""
        if not (1 <= len(text) <= self.BOX_MAX_CHARS): raise ApiError(422, "bad_text")
        self._check_words(text)
        with self._tx():
            if code:
                o = self._1("SELECT * FROM users WHERE box_code=? AND blocked=0", code)
                if not o: raise ApiError(404, "bad_box")
            else: o = user
            if not self.box_locked(): raise ApiError(409, "box_open")
            if self._1("SELECT COUNT(*) c FROM box_letters WHERE owner_id=? AND sender_id=?", o["id"], user["id"])["c"] >= self.BOX_PER_SENDER: raise ApiError(429, "letter_limit")
            lid = self.db.execute("INSERT INTO box_letters(owner_id,sender_id,text,created_at,anon,voice) VALUES(?,?,?,?,?,?)", (o["id"], user["id"], text, iso(self.now()), 1 if anon and o["id"] != user["id"] else 0, voice)).lastrowid
            if o["id"] != user["id"]: self._notify(o["id"], "box_letter", {"count": self.box_count(o["id"])}, f"boxletter:{lid}")
        return {"ok": True, "id": lid, "count": self.box_count(o["id"]), "owner_name": o["first_name"] or ""}

    def box_open_batch(self, limit=100, max_age_days=7):
        """Quti ochilgandan keyin: maktubi bor har bir egasiga BIR marta xabar (belgi yuborishdan OLDIN qo'yiladi)."""
        if self.box_locked() or self.now() > self.box_unlock + __import__("datetime").timedelta(days=max_age_days): return []
        out = []
        with self._tx():
            for r in self._q("SELECT u.id,u.tg_id,u.lang FROM users u WHERE u.box_opened=0 AND u.blocked=0 AND u.notif=1 AND EXISTS (SELECT 1 FROM box_letters l WHERE l.owner_id=u.id AND l.reported=0) ORDER BY u.id LIMIT ?", limit):
                self.db.execute("UPDATE users SET box_opened=1 WHERE id=?", (r["id"],)); out.append({"tg_id": r["tg_id"], "lang": r["lang"], "count": self.box_count(r["id"])})
        return out

    # ---------- 1-yanvardan keyin: rahmat + «Mening 2027 maktublarim» kartochkasi
    def box_thank(self, user, letter_id):
        """Quti egasi ochilgan maktub uchun «rahmat» bosadi -> yozuvchiga xabar boradi (bir maktubga bir marta)."""
        if self.box_locked(): raise ApiError(409, "box_locked")
        with self._tx():
            l = self._1("SELECT * FROM box_letters WHERE id=? AND owner_id=? AND reported=0", int(letter_id), user["id"])
            if not l: raise ApiError(404, "not_found")
            if l["sender_id"] == user["id"]: raise ApiError(422, "self_letter")
            if l["thanked"]: return {"ok": True, "already": True}
            self.db.execute("UPDATE box_letters SET thanked=1 WHERE id=?", (l["id"],))
            self._notify(l["sender_id"], "box_thanks", {"from": user["first_name"] or ""}, f"thanks:{l['id']}")
        return {"ok": True, "already": False}

    def box_recap(self, user):
        """Ochilgan quti haqida kartochka uchun raqamlar. Faqat bosh harflar (ism emas) - ommaviy rasmda do'stlar ismi chiqmaydi."""
        if self.box_locked(): raise ApiError(409, "box_locked")
        rows = self._q("SELECT l.sender_id, l.anon, u.first_name FROM box_letters l JOIN users u ON u.id=l.sender_id WHERE l.owner_id=? AND l.reported=0 AND l.sender_id<>? ORDER BY l.id", user["id"], user["id"])
        seen = []
        for r in rows:
            if r["sender_id"] not in [x[0] for x in seen]: seen.append((r["sender_id"], "?" if r["anon"] else ((r["first_name"] or "?")[:1]).upper()))
        total = self.box_count(user["id"])
        if not total: raise ApiError(404, "empty_box")
        return {"year": self.unlock_at.year + 1, "count": total, "friends": len(seen), "initials": [x[1] for x in seen][:6], "code": self._box_code(user)}

    # ---------- 31-dekabr eslatmasi: «quti bugun tunda ochiladi»
    def box_eve_batch(self, limit=100):
        """31-dekabr (Toshkent) kuni bir marta: quti egasiga xabar (belgi yuborishdan OLDIN qo'yiladi). Maktubi borlarga son ham ko'rsatiladi."""
        from .timeutil import TASHKENT
        n = self.now().astimezone(TASHKENT); unlock = self.box_unlock.astimezone(TASHKENT)
        if not (n < unlock and (unlock - n).total_seconds() <= 86400): return []
        out = []
        with self._tx():
            for r in self._q("SELECT id,tg_id,lang,first_name FROM users WHERE box_eve=0 AND blocked=0 AND bot_blocked=0 AND notif=1 AND (box_code IS NOT NULL) ORDER BY id LIMIT ?", limit):
                self.db.execute("UPDATE users SET box_eve=1 WHERE id=?", (r["id"],))
                out.append({"tg_id": r["tg_id"], "lang": r["lang"], "count": self.box_count(r["id"])})
        return out

    # ---------- guruh qutisi (sinf, jamoa, oila): hamma maktub yozadi, a'zolar 1-yanvarda o'qiydi
    GROUP_MAX = 5; GROUP_PER_SENDER = 3; GROUP_NAME_RE = re.compile(r"^[^\x00-\x1f<>&\"'`]{2,40}$")

    def group_create(self, user, name):
        name = (name or "").strip() if isinstance(name, str) else ""
        if not self.GROUP_NAME_RE.match(name): raise ApiError(422, "bad_name")
        self._check_words(name)
        with self._tx():
            if self._1("SELECT COUNT(*) c FROM box_groups WHERE owner_id=?", user["id"])["c"] >= self.GROUP_MAX: raise ApiError(429, "group_limit")
            code = "grp_" + secrets.token_urlsafe(9)[:12]
            gid = self.db.execute("INSERT INTO box_groups(owner_id,name,code,created_at) VALUES(?,?,?,?)", (user["id"], name, code, iso(self.now()))).lastrowid
            self.db.execute("INSERT INTO box_group_members(group_id,user_id,joined_at) VALUES(?,?,?)", (gid, user["id"], iso(self.now())))
        return self.group_view(user, code)

    def my_groups(self, user):
        rows = self._q("SELECT g.code,g.name,g.owner_id,(SELECT COUNT(*) FROM box_group_letters l WHERE l.group_id=g.id AND l.hidden=0) n,(SELECT COUNT(*) FROM box_group_members m WHERE m.group_id=g.id) members FROM box_groups g JOIN box_group_members me ON me.group_id=g.id AND me.user_id=? ORDER BY g.id DESC", user["id"])
        return {"groups": [{"code": r["code"], "name": r["name"], "count": r["n"], "members": r["members"], "mine": r["owner_id"] == user["id"]} for r in rows]}

    def group_join(self, user, code):
        g = self._1("SELECT * FROM box_groups WHERE code=?", code or "")
        if not g: raise ApiError(404, "bad_group")
        self.db.execute("INSERT OR IGNORE INTO box_group_members(group_id,user_id,joined_at) VALUES(?,?,?)", (g["id"], user["id"], iso(self.now()))); return g

    def group_view(self, user, code):
        """Havolani ochgan odam avtomatik a'zo bo'ladi. Qulfda: faqat son va bosh harflar; ochilgach: maktublar (yozuvchi ismi bilan, faqat a'zolarga)."""
        g = self.group_join(user, code); gid = g["id"]; locked = self.box_locked()
        rows = self._q("SELECT l.id,l.sender_id,l.text,l.created_at,u.first_name FROM box_group_letters l JOIN users u ON u.id=l.sender_id WHERE l.group_id=? AND l.hidden=0 ORDER BY l.id", gid)
        mine = self._1("SELECT COUNT(*) c FROM box_group_letters WHERE group_id=? AND sender_id=?", gid, user["id"])["c"]   # o'chirilganlar ham limitga kiradi
        out = {"code": g["code"], "name": g["name"], "is_owner": g["owner_id"] == user["id"], "count": len(rows), "mine": mine, "left": max(0, self.GROUP_PER_SENDER - mine), "max_chars": self.BOX_MAX_CHARS,
               "members": self._1("SELECT COUNT(*) c FROM box_group_members WHERE group_id=?", gid)["c"], **self._box_times()}
        if locked: out["hints"] = [{"self": r["sender_id"] == user["id"], "initial": ((r["first_name"] or "?")[:1]).upper(), "at": r["created_at"]} for r in rows]
        else: out["letters"] = [{"id": r["id"], "self": r["sender_id"] == user["id"], "from": r["first_name"] or "", "text": r["text"], "at": r["created_at"]} for r in rows]
        return out

    def group_send(self, user, code, text):
        text = (text or "").strip() if isinstance(text, str) else ""
        if not (1 <= len(text) <= self.BOX_MAX_CHARS): raise ApiError(422, "bad_text")
        self._check_words(text)
        with self._tx():
            g = self.group_join(user, code)
            if not self.box_locked(): raise ApiError(409, "box_open")
            if self._1("SELECT COUNT(*) c FROM box_group_letters WHERE group_id=? AND sender_id=?", g["id"], user["id"])["c"] >= self.GROUP_PER_SENDER: raise ApiError(429, "letter_limit")
            lid = self.db.execute("INSERT INTO box_group_letters(group_id,sender_id,text,created_at) VALUES(?,?,?,?)", (g["id"], user["id"], text, iso(self.now()))).lastrowid
            if g["owner_id"] != user["id"]: self._notify(g["owner_id"], "group_letter", {"name": g["name"], "count": self._1("SELECT COUNT(*) c FROM box_group_letters WHERE group_id=? AND hidden=0", g["id"])["c"]}, f"grpletter:{lid}")
        return {"ok": True, "id": lid}

    # ---------- moderatsiya: o'chirish va shikoyat
    def _check_words(self, text):
        if has_bad_words(text): raise ApiError(422, "bad_words")

    def letter_remove(self, user, letter_id, group=False, report=False):
        """Quti egasi (guruhda: guruh egasi) maktubni o'chiradi. Shikoyat: egasi yoki guruh a'zosi; maktub yashiriladi va adminga yoziladi."""
        if self.box_locked(): raise ApiError(409, "box_locked")
        if not isinstance(letter_id, int): raise ApiError(422, "bad_id")
        with self._tx():
            if group:
                l = self._1("SELECT l.*, g.owner_id gowner FROM box_group_letters l JOIN box_groups g ON g.id=l.group_id JOIN box_group_members m ON m.group_id=g.id AND m.user_id=? WHERE l.id=? AND l.hidden=0", user["id"], letter_id)
                if not l or (not report and l["gowner"] != user["id"]): raise ApiError(404, "not_found")
                self.db.execute("UPDATE box_group_letters SET hidden=1 WHERE id=?", (letter_id,))
            else:
                l = self._1("SELECT * FROM box_letters WHERE id=? AND owner_id=? AND reported=0", letter_id, user["id"])
                if not l: raise ApiError(404, "not_found")
                self.db.execute("UPDATE box_letters SET reported=? WHERE id=?", (2 if report else 1, letter_id))
            if report:
                kind = "group" if group else "box"
                self.db.execute("INSERT INTO reports(reporter_id,target,reason,created_at) VALUES(?,?,?,?)", (user["id"], f"{kind}:{letter_id}", "letter", iso(self.now())))
        return {"ok": True}

    def recent_reports(self, limit=10):
        """Admin panel uchun (chaqiruvchi admin ekanini o'zi tekshiradi)."""
        out = []
        for r in self._q("SELECT target FROM reports ORDER BY id DESC LIMIT ?", limit):
            kind, _, lid = r["target"].partition(":"); table = "box_group_letters" if kind == "group" else "box_letters"
            l = self._1(f"SELECT l.text, {'NULL' if kind == 'group' else 'l.voice'} AS voice, u.tg_id, u.first_name, u.blocked FROM {table} l JOIN users u ON u.id=l.sender_id WHERE l.id=?", int(lid))
            if l: out.append(dict(l))
        return out

    # ---------- ovozli maktub
    VOICE_MAX_SEC = 60
    def voice_file(self, user, letter_id):
        if self.box_locked(): raise ApiError(409, "box_locked")
        if not isinstance(letter_id, int): raise ApiError(422, "bad_id")
        r = self._1("SELECT voice FROM box_letters WHERE id=? AND owner_id=? AND reported=0 AND voice IS NOT NULL", letter_id, user["id"])
        if not r: raise ApiError(404, "not_found")
        return r["voice"]

    # ---------- o'sish: foydalanuvchi qayerdan kelgan
    def set_source(self, user, code):
        """Faqat yangi foydalanuvchining birinchi /start'ida yoziladi."""
        r = self._1("SELECT source, created_at FROM users WHERE id=?", user["id"])
        if r["source"] or (self.now() - datetime.fromisoformat(r["created_at"])).total_seconds() > 120: return
        code = code[6:] if code.startswith("voice_") else code
        owner = None
        if code.startswith("box_"): src, owner = "box", self._1("SELECT id FROM users WHERE box_code=?", code)
        elif code.startswith("grp_"): src, owner = "grp", self._1("SELECT owner_id id FROM box_groups WHERE code=?", code)
        elif code and code != "mybox": src, owner = "tree", self._1("SELECT owner_id id FROM trees WHERE invite_code=?", code)
        else: src = "direct"
        ref = owner["id"] if owner and owner["id"] != user["id"] else None
        self.db.execute("UPDATE users SET source=?, ref_uid=? WHERE id=?", (src, ref, user["id"]))

    def growth(self):
        rows = self._q("""SELECT u.source s, COUNT(*) n,
            SUM(EXISTS(SELECT 1 FROM box_letters l WHERE l.sender_id=u.id AND l.owner_id<>u.id) OR EXISTS(SELECT 1 FROM box_group_letters g WHERE g.sender_id=u.id)) wrote,
            SUM(u.box_code IS NOT NULL) own FROM users u WHERE u.source IS NOT NULL GROUP BY u.source ORDER BY n DESC""")
        top = self._q("SELECT o.first_name name, COUNT(*) n FROM users u JOIN users o ON o.id=u.ref_uid GROUP BY o.id ORDER BY n DESC, o.id LIMIT 5")
        return {"sources": [dict(r) for r in rows], "top": [dict(r) for r in top]}

    # ---------- zaxira nusxa
    def backup(self, folder, keep=7):
        """Kuniga bitta nusxa (sarco-YYYY-MM-DD.db), oxirgi `keep` tasi saqlanadi. Yangi nusxa yaratilsa uning yo'lini qaytaradi."""
        folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
        dest = folder / f"sarco-{self.now().strftime('%Y-%m-%d')}.db"
        if dest.exists(): return None
        tmp = dest.with_suffix(".tmp")
        with self._lock:
            out = sqlite3.connect(tmp)
            try: self.db.backup(out)
            finally: out.close()
        tmp.replace(dest)
        for old in sorted(folder.glob("sarco-*.db"))[:-keep]: old.unlink()
        return dest

    def tree_story_info(self, user):
        t = self._tree_of(user["id"])
        if not t: raise ApiError(404, "no_tree")
        return {"name": t["name"], "level": self._1("SELECT COUNT(*) c FROM user_rewards WHERE user_id=?", user["id"])["c"], "friends": self._1("SELECT COUNT(*) c FROM attempts WHERE tree_id=?", t["id"])["c"], "code": t["invite_code"]}

    # ---------- admin
    def _admin(self, user):
        if user["tg_id"] not in self.admins: raise ApiError(403, "forbidden")
    def admin_stats(self, user):
        self._admin(user); c = lambda t: self._1(f"SELECT COUNT(*) c FROM {t}")["c"]
        return {"users": c("users"), "trees": c("trees"), "attempts": c("attempts"), "wishes": c("wishes"), "reports": c("reports"), "box_letters": c("box_letters")}
    def admin_block(self, user, tg_id, blocked=True):
        self._admin(user)
        if not self.db.execute("UPDATE users SET blocked=? WHERE tg_id=?", (1 if blocked else 0, tg_id)).rowcount: raise ApiError(404, "not_found")
        self._audit(user["tg_id"], "block" if blocked else "unblock", str(tg_id)); return {"ok": True}
    def admin_overview(self):
        """Numbers for the in-bot admin panel (caller must already be checked as admin)."""
        c = lambda sql, *a: self._1(sql, *a)["c"]; d = __import__("datetime").timedelta
        return {"users": c("SELECT COUNT(*) c FROM users"), "reachable": len(self.broadcast_audience()), "bot_blocked": c("SELECT COUNT(*) c FROM users WHERE bot_blocked=1"),
                "today": c("SELECT COUNT(*) c FROM users WHERE created_at>=?", iso(self.now() - d(days=1))), "week": c("SELECT COUNT(*) c FROM users WHERE created_at>=?", iso(self.now() - d(days=7))),
                "trees": c("SELECT COUNT(*) c FROM trees"), "attempts": c("SELECT COUNT(*) c FROM attempts"), "wishes": c("SELECT COUNT(*) c FROM wishes WHERE deleted=0")}
    def broadcast_audience(self):
        return [r["tg_id"] for r in self._q("SELECT tg_id FROM users WHERE blocked=0 AND bot_blocked=0 ORDER BY id")]
    def mark_bot_blocked(self, tg_id): self.db.execute("UPDATE users SET bot_blocked=1 WHERE tg_id=?", (tg_id,))
    # ---------- in-chat card builder drafts (one per user)
    def draft_get(self, user):
        r = self._1("SELECT step,data FROM card_drafts WHERE user_id=?", user["id"])
        return {"step": r["step"], **json.loads(r["data"])} if r else None
    def draft_set(self, user, draft):
        d = {k: v for k, v in draft.items() if k != "step"}
        self.db.execute("INSERT INTO card_drafts(user_id,step,data,updated_at) VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET step=excluded.step,data=excluded.data,updated_at=excluded.updated_at",
                        (user["id"], draft["step"], json.dumps(d, ensure_ascii=False), iso(self.now())))
    def draft_clear(self, user): self.db.execute("DELETE FROM card_drafts WHERE user_id=?", (user["id"],))

    # ---------- reminders (up to 3 a day; at most once per user/day/slot)
    def reminder_batch(self, day, slot, limit=200, min_age_hours=1):
        """Users who still have to get today's reminder `slot`. The slot is recorded BEFORE sending, so a crash/restart can never double-send."""
        cutoff = iso(self.now() - __import__("datetime").timedelta(hours=min_age_hours)); out = []
        with self._tx():
            rows = self._q("SELECT u.id,u.tg_id,u.lang,u.first_name FROM users u WHERE u.blocked=0 AND u.remind=1 AND u.created_at<=? AND NOT EXISTS (SELECT 1 FROM reminder_log r WHERE r.user_id=u.id AND r.day=? AND r.slot=?) ORDER BY u.id LIMIT ?", cutoff, day, slot, limit)
            for r in rows:
                self.db.execute("INSERT OR IGNORE INTO reminder_log(user_id,day,slot,sent_at) VALUES(?,?,?,?)", (r["id"], day, slot, iso(self.now())))
                t = self._tree_of(r["id"])
                friends = self._1("SELECT COUNT(*) c FROM attempts WHERE tree_id=?", t["id"])["c"] if t else 0
                out.append({"tg_id": r["tg_id"], "lang": r["lang"], "name": r["first_name"] or "", "friends": friends, "code": t["invite_code"] if t and t["answers_set"] else ""})
        return out
    def set_remind_by_tg(self, tg_id, on): self.db.execute("UPDATE users SET remind=? WHERE tg_id=?", (1 if on else 0, tg_id))

    def outbox(self, limit=50):
        return [dict(r) for r in self._q("SELECT n.id,n.kind,n.payload,u.tg_id FROM notifications n JOIN users u ON u.id=n.user_id WHERE n.sent_at IS NULL ORDER BY n.id LIMIT ?", limit)]
    def mark_sent(self, nid): self.db.execute("UPDATE notifications SET sent_at=? WHERE id=?", (iso(self.now()), nid))
