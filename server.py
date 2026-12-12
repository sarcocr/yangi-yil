"""Dependency-free HTTP adapter (stdlib) so the whole stack runs and is testable without network installs.
Routes are thin: auth -> Service call. A FastAPI router can wrap the same Service unchanged."""
import json, os, re, time, threading
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .auth import validate_init_data, AuthError
from .service import Service, ApiError

class Limiter:
    def __init__(self, n=60, per=60): self.n, self.per, self.h, self.l = n, per, defaultdict(deque), threading.Lock()
    def ok(self, key):
        with self.l:
            q, t = self.h[key], time.monotonic()
            while q and t - q[0] > self.per: q.popleft()
            if len(q) >= self.n: return False
            q.append(t); return True

class CardStore:
    """Short-lived public PNGs (unguessable 128-bit names) so Telegram's share dialog can show the card. Auto-deleted after TTL."""
    def __init__(self, root=None, ttl=86400, cap=500):
        import tempfile
        self.root = Path(root or os.environ.get("SARCO_CARD_DIR") or Path(tempfile.gettempdir()) / "sarco_cards"); self.root.mkdir(parents=True, exist_ok=True)
        self.ttl, self.cap = ttl, cap
    def put(self, data: bytes, ext="png") -> str:
        import secrets
        self._clean(); tok = secrets.token_urlsafe(16); (self.root / f"{tok}.{ext if ext in ('png', 'jpg') else 'png'}").write_bytes(data); return tok
    def get(self, tok, ext="png"):
        f = self.root / f"{tok}.{ext}"
        return f.read_bytes() if ext in ("png", "jpg") and re.fullmatch(r"[A-Za-z0-9_-]{16,40}", tok) and f.is_file() and time.time() - f.stat().st_mtime < self.ttl else None
    def _clean(self):
        files = sorted([*self.root.glob("*.png"), *self.root.glob("*.jpg")], key=lambda f: f.stat().st_mtime)
        for f in files:
            if time.time() - f.stat().st_mtime > self.ttl: f.unlink(missing_ok=True)
        files = sorted([*self.root.glob("*.png"), *self.root.glob("*.jpg")], key=lambda f: f.stat().st_mtime)
        for f in files[:max(0, len(files) - self.cap + 1)]: f.unlink(missing_ok=True)

def make_server(svc: Service, bot_token, static_dir, host="127.0.0.1", port=8000, dev_auth=False, rate=60, bot_username="", bot=None, public_url="", card_dir=None):
    lim = Limiter(rate); static = Path(static_dir).resolve(); cards = CardStore(card_dir); public_url = (public_url or "").strip(); public_url = public_url if (not public_url or public_url.startswith("http")) else "https://" + public_url
    if bot is not None: bot.cards = cards
    R = []
    def route(method, pat):
        def d(f): R.append((method, re.compile("^" + pat + "$"), f)); return f
        return d
    @route("GET", "/api/time")
    def _(u, b, m): return {**svc.time_info(), "bot": bot_username, "channel": bot.gate.channel if bot else "", "build": "v3-2026-12-06"}
    def need_sub(u):
        """Mehmon (do'st havolasi orqali kirgan) o'z qutisi/archasi/guruhini ochishdan oldin kanalga obuna bo'ladi."""
        if bot and not bot.gate.is_member(u["tg_id"]): raise ApiError(403, "need_sub")
    @route("GET", "/api/me")
    def _(u, b, m): return {"id": u["tg_id"], "name": u["first_name"], "lang": u["lang"], "notif": bool(u["notif"]), "region": u["region"], "tree": svc.my_tree(u), "box_count": svc.box_count(u["id"]), "is_admin": u["tg_id"] in svc.admins}
    @route("POST", "/api/settings")
    def _(u, b, m): return svc.settings(u, b.get("lang"), b.get("notif"))
    @route("POST", "/api/tree")
    def _(u, b, m): need_sub(u); return svc.create_tree(u, b.get("name"))
    @route("POST", "/api/tree/answers")
    def _(u, b, m): return svc.set_owner_answers(u, b.get("answers"))
    @route("GET", "/api/leaderboard")
    def _(u, b, m): return svc.leaderboard(u)
    @route("GET", "/api/invite/([\\w-]{6,40})")
    def _(u, b, m): return svc.public_tree(u, m[1])
    @route("POST", "/api/invite/([\\w-]{6,40})/submit")
    def _(u, b, m): return svc.submit(u, m[1], b.get("answers"))
    @route("POST", "/api/region")
    def _(u, b, m): return svc.set_region(u, b.get("region"))
    @route("GET", "/api/regions")
    def _(u, b, m): return svc.region_battle(u)
    @route("GET", "/api/top")
    def _(u, b, m): return svc.top_trees()
    @route("GET", "/api/card_templates")
    def _(u, b, m):
        from .cards.render import TEMPLATES, TEMPLATE_ORDER
        return {"templates": [{"key": k, "label": TEMPLATES[k]["label"]} for k in TEMPLATE_ORDER]}
    def card_png(u, b, g):
        try:
            from .cards.render import render_card, TEMPLATES, FORMATS; import io
            tpl = b.get("template") if b.get("template") in TEMPLATES else "midnight_gold"
            fmt = b.get("format") if b.get("format") in FORMATS else "portrait"
            im = render_card(tpl, fmt, b["to"].strip(), (u["first_name"] or "")[:24], g["text"][:400], svc.unlock_at.year + 1); buf = io.BytesIO(); im.save(buf, "PNG")
            return buf.getvalue()
        except Exception:
            import logging; logging.getLogger("sarco").exception("card render failed"); raise ApiError(503, "render_unavailable")
    @route("POST", "/api/greeting")
    def _(u, b, m):
        g = svc.greeting_card(u, b.get("to"), b.get("relation"), b.get("style"), b.get("length"))
        if not b.get("image"): return g
        return (card_png(u, b, g), "image/png")
    @route("POST", "/api/greeting/share")
    def _(u, b, m):
        """Render the card, optionally drop it into the user's own Telegram chat (with a 'share with a friend' button),
        and return a public image URL for Telegram's share dialog (user then picks the recipient)."""
        g = svc.greeting_card(u, b.get("to"), b.get("relation"), b.get("style"), b.get("length")); png = card_png(u, b, g)
        base = (public_url or "").rstrip("/") or ("https://" + (b.get("_host") or ""))
        url = f"{base}/card/{cards.put(png)}.png"; sent = False
        if b.get("send"):
            if not bot: raise ApiError(503, "bot_unavailable")
            try: bot.send_photo(u["tg_id"], png, g["text"], bot.share_markup(u["lang"], url, g["text"])); sent = True
            except Exception:
                import logging; logging.getLogger("sarco").exception("sendPhoto to user failed"); raise ApiError(502, "send_failed")
        return {"url": url, "text": g["text"], "sent": sent}
    # ---------- «Yangi yil qutisi» + story
    def base_url(b):
        if public_url: return public_url.rstrip("/")
        host = b.get("_host") or ""; local = host.startswith(("127.", "localhost", "[::1]"))
        return f"{b.get('_proto') or ('http' if local else 'https')}://{host}"
    def stored(b, data, ext):
        tok = cards.put(data, ext); return {"url": f"{base_url(b)}/card/{tok}.{ext}", "path": f"/card/{tok}.{ext}"}
    def site_label(b):
        """Rasm tagidagi yozuv: bu sayt emas, bot — @sarcotabrikchi_bot. BRAND_SITE faqat qo'lda berilsa ishlatiladi."""
        return (os.environ.get("BRAND_SITE") or (f"@{bot_username}" if bot_username else "")).strip()[:40]
    def bot_link(code): return f"https://t.me/{bot_username}?start={code}" if bot_username else code
    def bot_link_g(b): return ""
    @route("GET", "/api/box")
    def _(u, b, m): need_sub(u); return svc.my_box(u)
    @route("GET", "/api/box/([\\w-]{6,40})")
    def _(u, b, m): return svc.box_public(u, m[1])
    @route("POST", "/api/box/self")
    def _(u, b, m): return svc.box_send(u, None, b.get("text"))
    @route("POST", "/api/box/([\\w-]{6,40})/letter")
    def _(u, b, m): return svc.box_send(u, m[1], b.get("text"), anon=b.get("anon") is True)
    def render_safe(fn, *a):
        try: return fn(*a)
        except Exception:
            import logging; logging.getLogger("sarco").exception("box image render failed"); raise ApiError(503, "render_unavailable")
    @route("POST", "/api/box/share")
    def _(u, b, m):
        """Quti kartochkasi (JPEG) -> Telegram'ning «ulashish» oynasi uchun tayyor xabar (savePreparedInlineMessage). Eski mijozlar uchun: send=true — kartochka o'z chatiga tushadi."""
        from . import boxart, boxtext
        box = svc.my_box(u); left = (svc.box_unlock - svc.now()).total_seconds() * 1000
        jpg = render_safe(boxart.share_card, u["first_name"], box["count"], left, u["lang"]); url = stored(b, jpg, "jpg")["url"]
        link = bot_link(box["code"]); cap = boxtext.caption(u["lang"], (u["first_name"] or ""), box["count"]); out = {"url": url, "link": link, "prepared_id": None, "sent": False}
        if not bot or not bot_username: return out
        mk = boxtext.share_markup(u["lang"], u["first_name"], bot_username, box["code"])
        if b.get("send"):
            try: bot.send_media("sendPhoto", "photo", u["tg_id"], jpg, "quti.jpg", "image/jpeg", cap, {"inline_keyboard": mk["inline_keyboard"] + [[{"text": boxtext.bx(u["lang"])["share"], "url": "https://t.me/share/url?url=" + __import__("urllib.parse").parse.quote(link, safe="")}]]}, "HTML"); out["sent"] = True
            except Exception:
                import logging; logging.getLogger("sarco").exception("box sendPhoto failed"); raise ApiError(502, "send_failed")
        else:
            try: out["prepared_id"] = bot.prepare_inline_photo(u["tg_id"], url, cap, mk)
            except Exception: import logging; logging.getLogger("sarco").exception("savePreparedInlineMessage failed")   # mijoz zaxira yo'lga o'tadi
        return out
    @route("POST", "/api/box/story")
    def _(u, b, m):
        from . import boxart
        box = svc.my_box(u); png = render_safe(boxart.story_box, u["first_name"], box["count"], u["lang"], site_label(b)); link = bot_link(box["code"])
        return {**stored(b, png, "png"), "link": link, "count": box["count"]}
    @route("POST", "/api/tree/story")
    def _(u, b, m):
        from . import boxart
        i = svc.tree_story_info(u); png = render_safe(boxart.story_tree, i["name"], i["level"], i["friends"], u["lang"], site_label(b)); link = f"https://t.me/{bot_username}?start=tree_{i['code']}" if bot_username else i["code"]
        return {**stored(b, png, "png"), "link": link, "friends": i["friends"]}
    @route("POST", "/api/box/story_recap")
    def _(u, b, m):
        from . import boxart
        r = svc.box_recap(u); png = render_safe(boxart.story_recap, r["year"], r["count"], r["friends"], r["initials"], u["first_name"], u["lang"], site_label(b))
        return {**stored(b, png, "png"), "link": f"https://t.me/{bot_username}?start=mybox" if bot_username else r["code"], "count": r["count"]}
    @route("POST", "/api/box/thank")
    def _(u, b, m): return svc.box_thank(u, b.get("id"))
    def notify_report():
        for a in (svc.admins if bot else []):
            try: bot.api("sendMessage", chat_id=a, text="⚠️ Yangi shikoyat keldi. /admin → Shikoyatlar")
            except Exception: pass
    @route("POST", "/api/(box|group)/letter/(delete|report)")
    def _(u, b, m):
        r = svc.letter_remove(u, b.get("id"), group=m[1] == "group", report=m[2] == "report")
        if m[2] == "report": notify_report()
        return r
    @route("POST", "/api/box/letter/voice")
    def _(u, b, m):
        fid = svc.voice_file(u, b.get("id"))
        if not bot: raise ApiError(503, "bot_unavailable")
        try: bot.api("sendVoice", chat_id=u["tg_id"], voice=fid)
        except Exception: raise ApiError(502, "send_failed")
        return {"ok": True}
    @route("POST", "/api/poster")
    def _(u, b, m):
        if not bot or not bot_username: raise ApiError(503, "bot_unavailable")
        code = b.get("code")
        if code:
            g = svc.group_view(u, str(code)); title, code = g["name"], g["code"]
        else:
            need_sub(u); title, code = u["first_name"] or "", svc.my_box(u)["code"]
        from .poster import poster
        png = render_safe(poster, title, bot_link(code), u["lang"], f"@{bot_username}")
        try: bot.send_media("sendDocument", "document", u["tg_id"], png, "qr-poster.png", "image/png", bot_link(code), None)
        except Exception: raise ApiError(502, "send_failed")
        return {"ok": True}
    # ---------- guruh qutisi
    @route("GET", "/api/groups")
    def _(u, b, m): return svc.my_groups(u)
    @route("POST", "/api/groups")
    def _(u, b, m): need_sub(u); return (lambda g: {**g, "link": bot_link(g["code"])})(svc.group_create(u, b.get("name")))
    @route("GET", "/api/group/(grp_[\\w-]{12})")
    def _(u, b, m): return {**svc.group_view(u, m[1]), "link": bot_link(m[1])}
    @route("POST", "/api/group/(grp_[\\w-]{12})/letter")
    def _(u, b, m): return svc.group_send(u, m[1], b.get("text"))
    # ---------- story rasmini o'z chatiga yuborish (Instagram/Telegram story uchun: «Ulashish» -> Instagram)
    @route("POST", "/api/story/to_chat")
    def _(u, b, m):
        if not bot: raise ApiError(503, "bot_unavailable")
        tok = (b.get("path") or "").rsplit("/", 1)[-1]; mt = re.fullmatch(r"([A-Za-z0-9_-]{16,40})\.png", tok)
        img = cards.get(mt[1], "png") if mt else None
        if not img: raise ApiError(404, "not_found")
        link = str(b.get("link") or "")[:200]
        if not link.startswith("https://t.me/"): link = ""
        try: bot.send_media("sendDocument", "document", u["tg_id"], img, "yangi-yil-story.png", "image/png", link, None)
        except Exception:
            import logging; logging.getLogger("sarco").exception("story to chat failed"); raise ApiError(502, "send_failed")
        return {"ok": True}
    @route("GET", "/api/calendar")
    def _(u, b, m): return svc.calendar(u)
    @route("GET", "/api/forecast")
    def _(u, b, m): return svc.forecast(u)
    @route("POST", "/api/invite/([\\w-]{6,40})/gift")
    def _(u, b, m): return svc.send_gift(u, m[1], b.get("kind"))
    @route("GET", "/api/wishes")
    def _(u, b, m): return svc.list_wishes(u)
    @route("POST", "/api/wishes")
    def _(u, b, m): return svc.add_wish(u, b.get("text"), b.get("to"))
    @route("DELETE", "/api/wishes/(\\d+)")
    def _(u, b, m): return svc.delete_wish(u, int(m[1]))
    @route("GET", "/api/admin/stats")
    def _(u, b, m): return svc.admin_stats(u)
    @route("POST", "/api/admin/block")
    def _(u, b, m): return svc.admin_block(u, int(b["tg_id"]), bool(b.get("blocked", True)))

    class H(BaseHTTPRequestHandler):
        server_version = "SARCO"
        def log_message(self, *a): pass
        def _send(self, code, obj, ctype="application/json"):
            body = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code); self.send_header("Content-Type", ctype + ("; charset=utf-8" if "json" in ctype or "text" in ctype else ""))
            self.send_header("Content-Length", str(len(body))); self.send_header("X-Content-Type-Options", "nosniff"); self.end_headers(); self.wfile.write(body)
        def _auth(self):
            h = self.headers.get("Authorization", "")
            if h.startswith("tma "):
                return svc.login(validate_init_data(h[4:], bot_token))
            dev = self.headers.get("X-Dev-User", "")
            if dev_auth and dev:
                i, _, n = dev.partition(":"); return svc.login({"id": int(i), "first_name": n or "Dev"})
            raise AuthError("unauthorized")
        def _handle(self, method):
            path = self.path.split("?")[0]
            mc = re.fullmatch(r"/card/([A-Za-z0-9_-]{16,40})\.(png|jpg)", path)
            if mc and method == "GET":
                img = cards.get(mc[1], mc[2])
                return self._send(200, img, "image/png" if mc[2] == "png" else "image/jpeg") if img else self._send(404, {"error": "not_found"})
            if path == "/mailbox.svg" and method == "GET":
                from .boxart import mailbox_svg
                return self._send(200, mailbox_svg().encode(), "image/svg+xml")
            if not path.startswith("/api/"):
                if method != "GET": return self._send(405, {"error": "method"})
                f = (static / (path.lstrip("/") or "index.html")).resolve()
                if static not in f.parents and f != static or not f.is_file(): return self._send(404, {"error": "not_found"})
                ct = {".html": "text/html", ".json": "application/json", ".js": "text/javascript", ".css": "text/css", ".jpg": "image/jpeg", ".png": "image/png"}.get(f.suffix, "application/octet-stream")
                return self._send(200, f.read_bytes(), ct)
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 20_000: raise ApiError(413, "too_large")
                try: body = json.loads(self.rfile.read(n) or b"{}")
                except ValueError: raise ApiError(400, "bad_json")
                if not isinstance(body, dict): raise ApiError(400, "bad_json")
                body["_host"] = (self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or "").split(",")[0].strip()
                body["_proto"] = (self.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower() if (self.headers.get("X-Forwarded-Proto") or "").strip().lower().startswith(("http", "https")) else ""
                for mt, rx, fn in R:
                    m = rx.match(path)
                    if mt == method and m:
                        # Cheklov foydalanuvchi ID bo'yicha: proksi ortida hamma bitta IP bo'lib ko'rinadi.
                        try: user = None if path == "/api/time" else self._auth()
                        except AuthError:
                            ip = (self.headers.get("X-Forwarded-For") or "").split(",")[-1].strip() or self.client_address[0]
                            if not lim.ok("bad:" + ip): raise ApiError(429, "rate_limited")
                            raise
                        if user is not None and not lim.ok(f"u:{user['tg_id']}"): raise ApiError(429, "rate_limited")
                        r = fn(user, body, m)
                        return self._send(200, *r) if isinstance(r, tuple) else self._send(200, r)
                raise ApiError(404, "not_found")
            except AuthError: self._send(401, {"error": "unauthorized"})
            except ApiError as e: self._send(e.status, {"error": e.code})
            except Exception: self.log_error("unhandled"); self._send(500, {"error": "server_error"})
        do_GET = lambda s: s._handle("GET"); do_POST = lambda s: s._handle("POST"); do_DELETE = lambda s: s._handle("DELETE")
    return ThreadingHTTPServer((host, port), H)

def main():
    import logging; logging.basicConfig(level=logging.INFO)
    e = os.environ
    ids = e.get("ADMIN_TELEGRAM_IDS") or e.get("ADMIN_IDS", "")
    svc = Service(e.get("DB_PATH", "sarco.db"), e.get("QUESTIONS_PATH", str(Path(__file__).parent.parent / "data" / "questions.json")),
                  [int(x) for x in ids.replace(";", ",").split(",") if x.strip().isdigit()], e.get("UNLOCK_AT", "2026-12-31T00:00:00+05:00"))
    dev = e.get("SARCO_DEV_AUTH") == "1"
    if not e.get("BOT_TOKEN") and not dev: raise SystemExit("BOT_TOKEN required (or SARCO_DEV_AUTH=1 for local dev only)")
    if e.get("DATABASE_URL"): print("NOTE: DATABASE_URL is ignored; this build uses SQLite at DB_PATH (PostgreSQL adapter not implemented). Mount a volume for DB_PATH.")
    db_path = e.get("DB_PATH", "sarco.db")
    if not os.path.isabs(db_path): print(f"WARNING: DB_PATH={db_path} is relative. Put it on a persistent disk, otherwise a redeploy can erase all letters.")
    backup_dir = e.get("BACKUP_DIR") or str(Path(db_path).resolve().parent / "backups")
    def backup_loop():
        while True:
            try: svc.backup(backup_dir)
            except Exception: logging.getLogger("sarco").exception("backup failed")
            time.sleep(3600)
    threading.Thread(target=backup_loop, daemon=True).start()
    bot_user = e.get("BOT_USERNAME", "").strip().lstrip("@"); bot_obj = None
    if e.get("BOT_TOKEN"):
        from .bot import Bot
        b = Bot(e["BOT_TOKEN"], svc, e.get("WEBAPP_URL", ""), e.get("TELEGRAM_API_BASE") or "https://api.telegram.org")
        try:
            me = b.api("getMe"); bot_user = me.get("username") or bot_user; print("bot ok: @" + bot_user)  # the token's real username wins over a mistyped BOT_USERNAME
        except Exception as ex: print("BOT TOKEN CHECK FAILED:", ex)
        threading.Thread(target=b.run, daemon=True).start(); bot_obj = b
    host = e.get("HOST") or ("0.0.0.0" if e.get("PORT") else "127.0.0.1")
    s = make_server(svc, e.get("BOT_TOKEN", ""), e.get("STATIC_DIR", str(Path(__file__).parent.parent / "web")), host, int(e.get("PORT", "8000")), dev, bot_username=bot_user, bot=bot_obj, public_url=e.get("WEBAPP_URL", ""))
    print("SARCO listening", s.server_address); s.serve_forever()
if __name__ == "__main__": main()
