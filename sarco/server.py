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

def make_server(svc: Service, bot_token, static_dir, host="127.0.0.1", port=8000, dev_auth=False, rate=60, bot_username=""):
    lim = Limiter(rate); static = Path(static_dir).resolve()
    R = []
    def route(method, pat):
        def d(f): R.append((method, re.compile("^" + pat + "$"), f)); return f
        return d
    @route("GET", "/api/time")
    def _(u, b, m): return {**svc.time_info(), "bot": bot_username, "build": "v3-2026-12-06"}
    @route("GET", "/api/me")
    def _(u, b, m): return {"id": u["tg_id"], "name": u["first_name"], "lang": u["lang"], "notif": bool(u["notif"]), "tree": svc.my_tree(u), "is_admin": u["tg_id"] in svc.admins}
    @route("POST", "/api/settings")
    def _(u, b, m): return svc.settings(u, b.get("lang"), b.get("notif"))
    @route("POST", "/api/tree")
    def _(u, b, m): return svc.create_tree(u, b.get("name"))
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
    @route("POST", "/api/greeting")
    def _(u, b, m):
        g = svc.greeting_card(u, b.get("to"), b.get("relation"), b.get("style"), b.get("length"))
        if not b.get("image"): return g
        try:
            from .cards.render import render_card, TEMPLATES, FORMATS; import io
            tpl = b.get("template") if b.get("template") in TEMPLATES else "midnight_gold"
            fmt = b.get("format") if b.get("format") in FORMATS else "portrait"
            im = render_card(tpl, fmt, b["to"].strip(), (u["first_name"] or "")[:24], g["text"][:400], svc.unlock_at.year + 1); buf = io.BytesIO(); im.save(buf, "PNG")
            return (buf.getvalue(), "image/png")
        except Exception:
            import logging; logging.getLogger("sarco").exception("card render failed"); raise ApiError(503, "render_unavailable")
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
            if not path.startswith("/api/"):
                if method != "GET": return self._send(405, {"error": "method"})
                f = (static / (path.lstrip("/") or "index.html")).resolve()
                if static not in f.parents and f != static or not f.is_file(): return self._send(404, {"error": "not_found"})
                ct = {".html": "text/html", ".json": "application/json", ".js": "text/javascript", ".css": "text/css", ".jpg": "image/jpeg", ".png": "image/png"}.get(f.suffix, "application/octet-stream")
                return self._send(200, f.read_bytes(), ct)
            try:
                if not lim.ok(self.client_address[0]): raise ApiError(429, "rate_limited")
                n = int(self.headers.get("Content-Length") or 0)
                if n > 20_000: raise ApiError(413, "too_large")
                try: body = json.loads(self.rfile.read(n) or b"{}")
                except ValueError: raise ApiError(400, "bad_json")
                if not isinstance(body, dict): raise ApiError(400, "bad_json")
                for mt, rx, fn in R:
                    m = rx.match(path)
                    if mt == method and m:
                        user = None if path == "/api/time" else self._auth()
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
    bot_user = e.get("BOT_USERNAME", "").strip().lstrip("@")
    if e.get("BOT_TOKEN"):
        from .bot import Bot
        b = Bot(e["BOT_TOKEN"], svc, e.get("WEBAPP_URL", ""), e.get("TELEGRAM_API_BASE") or "https://api.telegram.org")
        try:
            me = b.api("getMe"); bot_user = me.get("username") or bot_user; print("bot ok: @" + bot_user)  # the token's real username wins over a mistyped BOT_USERNAME
        except Exception as ex: print("BOT TOKEN CHECK FAILED:", ex)
        threading.Thread(target=b.run, daemon=True).start()
    host = e.get("HOST") or ("0.0.0.0" if e.get("PORT") else "127.0.0.1")
    s = make_server(svc, e.get("BOT_TOKEN", ""), e.get("STATIC_DIR", str(Path(__file__).parent.parent / "web")), host, int(e.get("PORT", "8000")), dev, bot_username=bot_user)
    print("SARCO listening", s.server_address); s.serve_forever()
if __name__ == "__main__": main()
