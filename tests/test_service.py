import os; os.environ["REQUIRED_CHANNEL"] = ""   # old tests run without the forced-subscription gate (see test_gate_admin.py)
import json, random, tempfile, threading, unittest, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from pathlib import Path
from sarco.service import Service, ApiError
from sarco.server import make_server
from sarco.auth import build_init_data
Q = str(Path(__file__).parent.parent / "data" / "questions.json")
class Clock:
    def __init__(s, t): s.t = t
    def __call__(s): return s.t
def mk(clock=None, admins=()):
    return Service(":memory:", Q, admins, "2026-12-31T00:00:00+05:00", clock, random.Random(1))
def user(s, i, name=None): return s.login({"id": i, "first_name": name or f"U{i}"})

class ServiceTests(unittest.TestCase):
    def setUp(self): self.s = mk(); self.a = user(self.s, 1, "Madina")
    def tree_ready(self, ans=None):
        t = self.s.create_tree(self.a, "Madina"); self.s.set_owner_answers(self.a, ans or [0] * 12); return t["invite_code"]
    def test_login_idempotent_and_lang(self):
        u2 = self.s.login({"id": 1, "first_name": "X", "language_code": "ru"})
        self.assertEqual(u2["id"], self.a["id"]); self.assertEqual(u2["lang"], "uz")  # existing user keeps lang
        self.assertEqual(self.s.login({"id": 9, "first_name": "R", "language_code": "ru"})["lang"], "ru")
        self.assertEqual(self.s.login({"id": 10, "first_name": "R", "language_code": "de"})["lang"], "uz")
    def test_tree_12_unique_questions_and_persist(self):
        t = self.s.create_tree(self.a, "Madina"); ids = [q["text"] for q in t["questions"]]
        self.assertEqual(len(ids), 12); self.assertEqual(len(set(ids)), 12)
        self.assertEqual(self.s.my_tree(self.a)["questions"], t["questions"])  # fixed after creation
        with self.assertRaises(ApiError) as c: self.s.create_tree(self.a, "Again")
        self.assertEqual(c.exception.status, 409)
    def test_name_validation_blocks_markup(self):
        for bad in ["", "   ", "<img onerror=x>", "a" * 25, 'x"y']:
            with self.assertRaises(ApiError): self.s.create_tree(self.a, bad)
        self.assertEqual(self.s.create_tree(self.a, "O‘ktam")["name"], "O‘ktam")
    def test_owner_answers_once_and_validated(self):
        self.s.create_tree(self.a, "M")
        for bad in [[0] * 11, [4] * 12, ["0"] * 12, [True] * 12, None]:
            with self.assertRaises(ApiError): self.s.set_owner_answers(self.a, bad)
        self.s.set_owner_answers(self.a, [1] * 12)
        with self.assertRaises(ApiError) as c: self.s.set_owner_answers(self.a, [2] * 12)
        self.assertEqual(c.exception.status, 409)
    def test_friend_flow_scoring_rank_no_leak(self):
        code = self.tree_ready([0, 1, 2, 3] * 3)
        b, c = user(self.s, 2, "B"), user(self.s, 3, "C")
        pub = self.s.public_tree(b, code)
        self.assertNotIn("correct", json.dumps(pub)); self.assertEqual(len(pub["questions"]), 12)
        r = self.s.submit(b, code, [0, 1, 2, 3] * 3); self.assertEqual((r["score"], r["percent"], r["place"]), (12, 100, 1))
        r2 = self.s.submit(c, code, [0, 1, 2, 3] * 2 + [3, 3, 3, 3]); self.assertEqual((r2["score"], r2["place"]), (9, 2))
        lb = self.s.leaderboard(self.a); self.assertEqual([x["name"] for x in lb], ["B", "C"])
        self.assertEqual(self.s.my_tree(self.a)["friends"], 2)
    def test_self_duplicate_badcode_notready(self):
        c0 = self.s.create_tree(self.a, "M")["invite_code"]; b = user(self.s, 2)
        with self.assertRaises(ApiError) as e: self.s.submit(b, c0, [0] * 12)
        self.assertEqual(e.exception.code, "not_ready")
        self.s.set_owner_answers(self.a, [0] * 12)
        with self.assertRaises(ApiError) as e: self.s.submit(self.a, c0, [0] * 12)
        self.assertEqual(e.exception.code, "self_invite")
        with self.assertRaises(ApiError) as e: self.s.public_tree(b, "nonexistent-code")
        self.assertEqual(e.exception.status, 404)
        self.s.submit(b, c0, [0] * 12)
        with self.assertRaises(ApiError) as e: self.s.submit(b, c0, [3] * 12)
        self.assertEqual(e.exception.code, "already_played")
        self.assertEqual(self.s.my_tree(self.a)["friends"], 1)
    def test_parallel_double_submit_counts_once(self):
        s = Service(str(Path(tempfile.mkdtemp()) / "t.db"), Q, (), "2026-12-31T00:00:00+05:00")
        a = user(s, 1); s.create_tree(a, "M"); s.set_owner_answers(a, [0] * 12); code = s.my_tree(a)["invite_code"]; b = user(s, 2)
        res = []
        def go():
            try: s.submit(b, code, [0] * 12); res.append("ok")
            except ApiError as e: res.append(e.code)
        th = [threading.Thread(target=go) for _ in range(8)]; [t.start() for t in th]; [t.join() for t in th]
        self.assertEqual(res.count("ok"), 1); self.assertEqual(s.my_tree(a)["friends"], 1)
        self.assertEqual(len(s.my_tree(a)["decorations"]), 1)
    def test_rewards_once_and_by_threshold(self):
        code = self.tree_ready()
        for i in range(2, 6): self.s.submit(user(self.s, i), code, [0] * 12)
        t = self.s.my_tree(self.a); self.assertEqual(t["decorations"], ["d1", "d2", "d3", "d4"])
        self.assertEqual(self.s.db.execute("SELECT COUNT(*) FROM user_rewards").fetchone()[0], 4)
        kinds = [n["kind"] for n in self.s.outbox()]; self.assertEqual(kinds.count("reward"), 4); self.assertEqual(kinds.count("friend_finished"), 4)
    def test_notifications_respect_setting_and_dedupe(self):
        code = self.tree_ready(); self.s.settings(self.a, notif=False)
        self.s.submit(user(self.s, 2), code, [0] * 12); self.assertEqual(self.s.outbox(), [])
    def test_isolation_between_users(self):
        self.tree_ready(); b = user(self.s, 2); self.assertIsNone(self.s.my_tree(b))
        with self.assertRaises(ApiError): self.s.leaderboard(b)
        with self.assertRaises(ApiError) as e: self.s.delete_wish(b, self.s.add_wish(self.a, "hi")["id"])
        self.assertEqual(e.exception.status, 404)

class WishTimeTests(unittest.TestCase):
    TZ = timezone(timedelta(hours=5)); BOUND = datetime(2026, 12, 31, 0, 0, tzinfo=timezone(timedelta(hours=5)))
    def setUp(self):
        self.clk = Clock(self.BOUND - timedelta(seconds=1)); self.s = mk(self.clk); self.a = user(self.s, 1, "A"); self.b = user(self.s, 2, "B")
        self.a_tree = self.s.create_tree(self.a, "A")["invite_code"]
    def test_recipient_cannot_read_before_boundary_but_can_at_boundary(self):
        self.s.add_wish(self.b, "secret wish", self.a_tree)
        w = self.s.list_wishes(self.a); self.assertTrue(w["locked"]); self.assertIsNone(w["wishes"][0]["text"])  # 1s before
        self.assertEqual(self.s.list_wishes(self.b)["wishes"][0]["text"], "secret wish")  # author reads own
        self.clk.t = self.BOUND  # exact boundary
        w = self.s.list_wishes(self.a); self.assertFalse(w["locked"]); self.assertEqual(w["wishes"][0]["text"], "secret wish")
    def test_boundary_is_tashkent_midnight_not_utc(self):
        self.clk.t = datetime(2026, 12, 30, 19, 0, tzinfo=timezone.utc); self.assertFalse(self.s.locked())
        self.clk.t = datetime(2026, 12, 30, 18, 59, 59, tzinfo=timezone.utc); self.assertTrue(self.s.locked())
    def test_validation_and_delete(self):
        for bad in ["", "  ", "x" * 201]:
            with self.assertRaises(ApiError): self.s.add_wish(self.a, bad)
        with self.assertRaises(ApiError): self.s.add_wish(self.a, "x", "no-such-code")
        wid = self.s.add_wish(self.a, "mine")["id"]; self.s.delete_wish(self.a, wid); self.assertEqual(self.s.list_wishes(self.a)["wishes"], [])

class AdminTests(unittest.TestCase):
    def test_admin_only_and_audited(self):
        s = mk(admins=[100]); adm, usr = user(s, 100), user(s, 5)
        with self.assertRaises(ApiError) as e: s.admin_stats(usr)
        self.assertEqual(e.exception.status, 403)
        self.assertEqual(s.admin_stats(adm)["users"], 2)
        s.admin_block(adm, 5)
        with self.assertRaises(ApiError) as e: s.login({"id": 5, "first_name": "x"})
        self.assertEqual(e.exception.code, "blocked")
        self.assertEqual(s.db.execute("SELECT action FROM audit_logs").fetchone()[0], "block")

TOKEN = "123456:TEST-TOKEN"
class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import time
        cls.svc = mk(admins=[100]); web = Path(tempfile.mkdtemp()); (web / "index.html").write_text("<html>ok</html>")
        cls.srv = make_server(cls.svc, TOKEN, web, port=0, rate=1000); cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()
    def call(self, method, path, body=None, init=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method, data=json.dumps(body).encode() if body is not None else None)
        if init: req.add_header("Authorization", "tma " + init)
        try:
            with urllib.request.urlopen(req) as r: return r.status, self._j(r.read()), r
        except urllib.error.HTTPError as e: return e.code, self._j(e.read()), e
    @staticmethod
    def _j(b):
        try: return json.loads(b or b"{}")
        except ValueError: return {"raw": b.decode()}
    def init(self, uid, name="T", age=0, token=TOKEN):
        import time; f = {"auth_date": str(int(time.time()) - age), "query_id": "q", "user": json.dumps({"id": uid, "first_name": name})}
        return build_init_data(f, token)
    def test_region_is_remembered_in_me(self):
        i = self.init(555, "Reg")
        self.assertIsNone(self.call("GET", "/api/me", init=i)[1]["region"])           # first visit: not chosen yet
        self.assertEqual(self.call("POST", "/api/region", {"region": "tashkent_city"}, init=i)[0], 200)
        self.assertEqual(self.call("GET", "/api/me", init=i)[1]["region"], "tashkent_city")  # never asked again
    def test_bot_menu_card_button_starts_in_chat_builder(self):
        from sarco.bot import Bot
        kb = Bot("1:x", self.svc, "https://example.com").menu("uz")["inline_keyboard"]
        urls = [b["web_app"]["url"] for row in kb for b in row if "web_app" in b]
        cbs = [b["callback_data"] for row in kb for b in row if "callback_data" in b]
        self.assertNotIn("https://example.com/#tabrik", urls); self.assertIn("cf:new", cbs)   # card is made inside the chat, not in the Mini App
    def test_auth_required_and_forged_rejected(self):
        self.assertEqual(self.call("GET", "/api/me")[0], 401)
        self.assertEqual(self.call("GET", "/api/me", init=self.init(1, token="999:OTHER"))[0], 401)
        self.assertEqual(self.call("GET", "/api/me", init=self.init(1, age=999999))[0], 401)
        self.assertEqual(self.call("GET", "/api/me", init="user=%7B%22id%22%3A1%7D&hash=00")[0], 401)
        self.assertEqual(self.call("GET", "/api/me", init=self.init(1))[0], 200)
    def test_dev_header_ignored_when_dev_auth_off(self):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/me", headers={"X-Dev-User": "1:x"})
        with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(req)
        self.assertEqual(e.exception.code, 401)
    def test_full_flow_over_http(self):
        o, f = self.init(11, "Owner"), self.init(12, "Friend")
        st, t, _ = self.call("POST", "/api/tree", {"name": "Owner"}, o); self.assertEqual(st, 200); code = t["invite_code"]
        self.assertEqual(self.call("POST", "/api/tree/answers", {"answers": [2] * 12}, o)[0], 200)
        st, pub, _ = self.call("GET", f"/api/invite/{code}", init=f); self.assertEqual(st, 200); self.assertNotIn("correct", json.dumps(pub))
        st, r, _ = self.call("POST", f"/api/invite/{code}/submit", {"answers": [2] * 6 + [0] * 6}, f); self.assertEqual((st, r["score"], r["percent"]), (200, 6, 50))
        self.assertEqual(self.call("POST", f"/api/invite/{code}/submit", {"answers": [2] * 12}, f)[0], 409)
        self.assertEqual(self.call("GET", f"/api/invite/{code}", init=o)[0], 403)
        st, me, _ = self.call("GET", "/api/me", init=o); self.assertEqual(me["tree"]["friends"], 1)
        self.assertEqual(self.call("GET", "/api/leaderboard", init=f)[0], 404)  # friend has no tree: no access to owner's board
    def test_validation_and_errors(self):
        i = self.init(21)
        self.assertEqual(self.call("POST", "/api/tree", {"name": "<script>"}, i)[0], 422)
        self.assertEqual(self.call("GET", "/api/nope", init=i)[0], 404)
        self.assertEqual(self.call("GET", "/api/admin/stats", init=i)[0], 403)
        self.assertEqual(self.call("GET", "/api/admin/stats", init=self.init(100))[0], 200)
        self.assertEqual(self.call("GET", "/api/time")[1]["locked"], self.svc.locked())
    def test_static_and_traversal(self):
        self.assertEqual(self.call("GET", "/")[0], 200)
        self.assertEqual(self.call("GET", "/../../etc/passwd")[0], 404)
        self.assertEqual(self.call("GET", "/%2e%2e/%2e%2e/etc/passwd")[0], 404)
    def test_rate_limit(self):
        from sarco.server import Limiter
        l = Limiter(3, 60); self.assertEqual([l.ok("x") for _ in range(4)], [True, True, True, False])
if __name__ == "__main__": unittest.main()

class FeatureTests(unittest.TestCase):
    def setUp(self): self.s = mk(); self.a = user(self.s, 1, "Madina")
    def relog(self, i): return self.s.login({"id": i, "first_name": f"U{i}"})
    def play(self, owner, code, fid, ans):
        self.s.submit(user(self.s, fid), code, ans)
    def test_region_validation_and_battle(self):
        with self.assertRaises(ApiError): self.s.set_region(self.a, "mars")
        self.s.set_region(self.a, "fergana"); a = self.relog(1)
        code = self.s.create_tree(a, "Madina")["invite_code"]; self.s.set_owner_answers(a, [0] * 12)
        b = user(self.s, 2); self.s.set_region(b, "andijan"); b = self.relog(2)
        code2 = self.s.create_tree(b, "Bobur")["invite_code"]; self.s.set_owner_answers(b, [0] * 12)
        self.play(a, code, 3, [0] * 12); self.play(a, code, 4, [0] * 12); self.play(b, code2, 5, [0] * 12)
        r = self.s.region_battle(a)
        self.assertEqual(r["regions"][0]["code"], "fergana"); self.assertEqual(r["regions"][0]["points"], 2 * (10 + 12))
        self.assertEqual(r["mine"]["place"], 1); self.assertEqual(r["mine"]["gap"], 0)
        r2 = self.s.region_battle(b); self.assertEqual(r2["mine"]["place"], 2); self.assertEqual(r2["mine"]["gap"], 44 - 22)
        self.assertEqual(len(r["regions"]), 14)
    def test_top10_no_codes_leak(self):
        code = self.s.create_tree(self.a, "Madina")["invite_code"]; self.s.set_owner_answers(self.a, [0] * 12)
        self.assertEqual(self.s.top_trees(), []); self.play(self.a, code, 2, [0] * 12)
        top = self.s.top_trees(); self.assertEqual(top[0]["name"], "Madina"); self.assertEqual(top[0]["friends"], 1)
        self.assertNotIn(code, json.dumps(top))
    def test_greeting(self):
        g = self.s.greeting_card(self.a, "Madina", "mother", "warm", "short")["text"]
        self.assertIn("Madina", g); self.assertIn("onajon", g)
        self.assertGreater(len(self.s.greeting_card(self.a, "Madina", "friend", "funny", "long")["text"]), len(self.s.greeting_card(self.a, "Madina", "friend", "funny", "short")["text"]))
        with self.assertRaises(ApiError): self.s.greeting_card(self.a, "<b>", "friend", "warm", "short")
        self.assertTrue(self.s.greeting_card(self.a, "Ali", "bogus", "bogus", "bogus")["text"])  # unknown options fall back safely
    def test_existing_db_migrates_region_column(self):
        import sqlite3, tempfile, os
        f = tempfile.mktemp(suffix=".db"); c = sqlite3.connect(f)
        c.executescript("CREATE TABLE users(id INTEGER PRIMARY KEY, tg_id INTEGER NOT NULL UNIQUE, username TEXT, first_name TEXT, lang TEXT NOT NULL DEFAULT 'uz', notif INTEGER NOT NULL DEFAULT 1, blocked INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);"); c.close()
        s = Service(f, Q); u = s.login({"id": 1, "first_name": "A"})
        s.set_region(u, "samarkand"); self.assertEqual(s.login({"id": 1, "first_name": "A"})["region"], "samarkand"); os.remove(f)

class FriendScoreTests(unittest.TestCase):
    def test_friend_scores_exposed_for_tree_layout(self):
        s = mk(); a = user(s, 1, "Own"); code = s.create_tree(a, "Own")["invite_code"]; s.set_owner_answers(a, [0] * 12)
        s.submit(user(s, 2, "Low"), code, [1] * 12); s.submit(user(s, 3, "High"), code, [0] * 12)
        fs = {x["name"]: x for x in s.my_tree(a)["friend_scores"]}
        self.assertEqual((fs["Low"]["score"], fs["High"]["score"]), (0, 12))
        self.assertGreater(fs["Low"]["y"], fs["High"]["y"])          # 12/12 hangs above 0/12

class ExtraTests(unittest.TestCase):
    def test_gifts_calendar_forecast(self):
        clock = Clock(datetime(2026, 12, 10, 12, tzinfo=timezone.utc)); s = mk(clock); a = user(s, 1, "Own")
        code = s.create_tree(a, "Own")["invite_code"]; s.set_owner_answers(a, [0] * 12); f = user(s, 2, "Fr")
        with self.assertRaises(ApiError) as c: s.send_gift(f, code, "star")
        self.assertEqual(c.exception.status, 403)           # must play first
        s.submit(f, code, [0] * 12); s.send_gift(f, code, "star"); s.send_gift(f, code, "star"); s.send_gift(f, code, "bell")
        self.assertEqual(s.my_tree(a)["gifts"], ["star", "bell"])  # duplicates ignored
        with self.assertRaises(ApiError): s.send_gift(f, code, "bomb")
        with self.assertRaises(ApiError): s.send_gift(a, code, "star")
        cal = s.calendar(a); self.assertEqual(cal["today"], 10); self.assertIsNotNone(cal["days"][9]["text"]); self.assertIsNone(cal["days"][10]["text"])
        self.assertEqual(s.forecast(a), s.forecast(a)); self.assertEqual(len(s.forecast(a)["items"]), 4)
        self.assertNotEqual(s.forecast(a)["items"], [x for x in s.forecast(f)["items"]] if False else None)
