"""Yangi yil qutisi: maktublar, qulf (server vaqti), yashirinlik, rasmlar, bot oqimi, ulashish."""
import os; os.environ["REQUIRED_CHANNEL"] = ""
import io, json, pathlib, random, sys, tempfile, threading, time, unittest, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from PIL import Image
from sarco.service import Service, ApiError
from sarco.server import make_server
from sarco.bot import Bot
from sarco.auth import build_init_data
from sarco import boxart
from tests import fake_tg
Q = str(pathlib.Path(__file__).parent.parent / "data" / "questions.json"); TOKEN = "123456:TESTTOKEN"
T0 = datetime(2026, 12, 8, 6, 0, tzinfo=timezone.utc)

class Clock:
    def __init__(self, t): self.t = t
    def __call__(self): return self.t

def mk(clock=None): return Service(":memory:", Q, (), "2026-12-31T00:00:00+05:00", clock or Clock(T0), random.Random(1))
def user(s, i, name): return s.login({"id": i, "first_name": name})

class BoxRules(unittest.TestCase):
    def test_unlock_is_new_year_midnight_tashkent(self):
        s = mk(); self.assertEqual(s.box_unlock, datetime(2027, 1, 1, 0, 0, tzinfo=timezone(timedelta(hours=5))))
    def test_friend_letter_is_hidden_until_unlock_and_count_grows(self):
        c = Clock(T0); s = mk(c); a, b = user(s, 1, "Aziz"), user(s, 2, "Laylo")
        code = s.my_box(a)["code"]; self.assertTrue(code.startswith("box_") and len(code) == 16)
        s.box_send(b, code, "Maxfiy matn"); box = s.my_box(a)
        self.assertEqual(box["count"], 1); self.assertTrue(box["locked"]); self.assertNotIn("letters", box)
        self.assertNotIn("Maxfiy", json.dumps(box)); self.assertNotIn("Laylo", json.dumps(box))      # matn ham, to'liq ism ham chiqmaydi
        self.assertEqual(box["hints"][0]["initial"], "L"); self.assertFalse(box["hints"][0]["self"])
        c.t = datetime(2026, 12, 31, 18, 59, 59, tzinfo=timezone.utc); self.assertNotIn("letters", s.my_box(a))      # 1 soniya oldin hali qulfda
        c.t = datetime(2026, 12, 31, 19, 0, 0, tzinfo=timezone.utc); box = s.my_box(a)
        self.assertFalse(box["locked"]); self.assertEqual(box["letters"][0]["text"], "Maxfiy matn"); self.assertEqual(box["letters"][0]["from"], "Laylo")
    def test_self_letter_and_limits(self):
        s = mk(); a, b = user(s, 1, "Aziz"), user(s, 2, "Laylo"); s.box_send(a, None, "O‘zimga"); self.assertEqual(s.my_box(a)["self_count"], 1)
        code = s.my_box(a)["code"]
        for i in range(3): s.box_send(b, code, f"m{i}")
        with self.assertRaises(ApiError) as e: s.box_send(b, code, "yana"); self.assertEqual(e.exception.status, 429)
        with self.assertRaises(ApiError): s.box_send(b, code, "x" * 501)
        with self.assertRaises(ApiError): s.box_send(b, code, "   ")
        with self.assertRaises(ApiError) as e: s.box_send(b, "box_doesnotexist", "x"); self.assertEqual(e.exception.status, 404)
    def test_cannot_write_after_opening(self):
        c = Clock(datetime(2026, 12, 31, 19, 0, tzinfo=timezone.utc)); s = mk(c); a, b = user(s, 1, "A"), user(s, 2, "B")
        with self.assertRaises(ApiError) as e: s.box_send(b, s.my_box(a)["code"], "kech"); self.assertEqual(e.exception.code, "box_open")
    def test_public_view_and_notification(self):
        s = mk(); a, b = user(s, 1, "Aziz"), user(s, 2, "Laylo"); code = s.my_box(a)["code"]
        p = s.box_public(b, code); self.assertEqual((p["owner_name"], p["is_owner"], p["left"]), ("Aziz", False, 3)); self.assertTrue(s.box_public(a, code)["is_owner"])
        s.box_send(b, code, "salom"); n = [x for x in s.outbox() if x["kind"] == "box_letter"]; self.assertEqual(len(n), 1); self.assertEqual(n[0]["tg_id"], 1)
        self.assertEqual(s.box_public(b, code)["left"], 2)
    def test_open_notice_sent_once_only_to_owners_with_letters(self):
        c = Clock(T0); s = mk(c); a, b, d = user(s, 1, "A"), user(s, 2, "B"), user(s, 3, "D"); s.box_send(b, s.my_box(a)["code"], "x")
        self.assertEqual(s.box_open_batch(), [])                                  # hali qulfda
        c.t = datetime(2026, 12, 31, 19, 0, 1, tzinfo=timezone.utc); r = s.box_open_batch()
        self.assertEqual([x["tg_id"] for x in r], [1]); self.assertEqual(r[0]["count"], 1); self.assertEqual(s.box_open_batch(), [])   # ikkinchi marta yo'q
    def test_old_database_gets_new_columns(self):
        f = str(pathlib.Path(tempfile.mkdtemp()) / "old.db"); s = Service(f, Q); s.db.close(); s = Service(f, Q); self.assertEqual(s.box_count(1), 0)

class Images(unittest.TestCase):
    def test_share_card_is_jpeg_under_limit(self):
        b = boxart.share_card("Abdufattoyev 🎄", 3, 23 * 86400000, "uz"); im = Image.open(io.BytesIO(b)); self.assertEqual((im.format, im.size), ("JPEG", (1080, 1200))); self.assertLess(len(b), 5_000_000)
    def test_stories_are_9x16_png_in_all_languages(self):
        for lang in ("uz", "ru", "en"):
            for b in (boxart.story_box("Мадина", 2, lang, "archa.site"), boxart.story_tree("Madina", 5, 0, lang, "archa.site")):
                im = Image.open(io.BytesIO(b)); self.assertEqual((im.format, im.size), ("PNG", (1080, 1920)))
    def test_very_long_name_and_empty_name_do_not_crash(self):
        boxart.story_box("W" * 40, 0, "uz"); boxart.share_card("🎄🎄🎄", 0, 0, "en"); self.assertEqual(boxart.clean_name("🎄🎄"), "Do‘st")
    def test_mailbox_svg(self): self.assertTrue(boxart.mailbox_svg().startswith("<svg") and "2027" in boxart.mailbox_svg())

class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fake_tg.FakeTG.sent.clear(); cls.tg = fake_tg.start(); base = f"http://127.0.0.1:{cls.tg.server_address[1]}"
        cls.svc = Service(tempfile.mktemp(suffix=".db"), Q, [], "2026-12-31T00:00:00+05:00")
        cls.bot = Bot(TOKEN, cls.svc, "https://sarco.example", base)
        cls.srv = make_server(cls.svc, TOKEN, tempfile.mkdtemp(), port=0, rate=1000, bot_username="SarcoBot", bot=cls.bot, public_url="sarco.example", card_dir=tempfile.mkdtemp())
        cls.port = cls.srv.server_address[1]; threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.tg.shutdown()
    def call(self, method, path, body=None, uid=11, name="Abdufattoyev", raw=False):
        init = build_init_data({"auth_date": str(int(time.time())), "query_id": "q", "user": json.dumps({"id": uid, "first_name": name})}, TOKEN)
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method, data=json.dumps(body or {}).encode() if method == "POST" else None, headers={"Authorization": "tma " + init})
        with urllib.request.urlopen(req) as r: d = r.read(); return d if raw else json.loads(d)
    def test_share_returns_prepared_message_with_two_buttons_and_public_jpeg(self):
        fake_tg.FakeTG.sent.clear(); r = self.call("POST", "/api/box/share", {})
        self.assertEqual(r["prepared_id"], "prep123"); self.assertTrue(r["url"].startswith("https://sarco.example/card/") and r["url"].endswith(".jpg"))
        m, body = [x for x in fake_tg.FakeTG.sent if x[0] == "savePreparedInlineMessage"][-1]; res = body["result"]
        self.assertEqual(res["type"], "photo"); self.assertEqual(res["photo_url"], r["url"]); self.assertEqual(res["parse_mode"], "HTML"); self.assertIn("Abdufattoyev", res["caption"]); self.assertIn("1-yanvar 00:00", res["caption"])
        btns = [b for row in res["reply_markup"]["inline_keyboard"] for b in row]; self.assertTrue(btns[0]["url"].startswith("https://t.me/SarcoBot?start=box_")); self.assertEqual(btns[1]["url"], "https://t.me/SarcoBot?start=mybox")
        jpg = urllib.request.urlopen(f"http://127.0.0.1:{self.port}" + r["url"].split("sarco.example")[1]).read(); self.assertTrue(jpg.startswith(b"\xff\xd8"))
    def test_share_send_fallback_drops_photo_into_own_chat(self):
        fake_tg.FakeTG.sent.clear(); r = self.call("POST", "/api/box/share", {"send": True}, uid=12); self.assertTrue(r["sent"])
        m, body = [x for x in fake_tg.FakeTG.sent if x[0] == "sendPhoto"][-1]; self.assertEqual(body["chat_id"], "12"); self.assertTrue(body["_jpg"]); self.assertEqual(body["parse_mode"], "HTML")
    def test_story_endpoints_return_public_png_and_deeplink(self):
        r = self.call("POST", "/api/box/story", {}, uid=13); self.assertTrue(r["link"].startswith("https://t.me/SarcoBot?start=box_")); self.assertTrue(r["path"].startswith("/card/"))
        png = self.call("GET", r["path"], raw=True); self.assertEqual(Image.open(io.BytesIO(png)).size, (1080, 1920))
        with self.assertRaises(urllib.error.HTTPError) as e: self.call("POST", "/api/tree/story", {}, uid=14); self.assertEqual(e.exception.code, 404)       # archasiz story yo'q
        self.call("POST", "/api/tree", {"name": "Madina"}, uid=15, name="Madina"); t = self.call("POST", "/api/tree/story", {}, uid=15, name="Madina")
        self.assertIn("?start=tree_", t["link"]); self.assertEqual(Image.open(io.BytesIO(self.call("GET", t["path"], raw=True))).size, (1080, 1920))
    def test_letters_over_http_and_leak_free_owner_view(self):
        code = self.call("GET", "/api/box", uid=21, name="Owner")["code"]; self.call("POST", f"/api/box/{code}/letter", {"text": "Sirli matn"}, uid=22, name="Friend")
        raw = json.dumps(self.call("GET", "/api/box", uid=21, name="Owner")); self.assertNotIn("Sirli", raw); self.assertNotIn("Friend", raw)
        self.assertEqual(self.call("GET", f"/api/box/{code}", uid=22, name="Friend")["owner_name"], "Owner"); self.assertEqual(self.call("GET", "/api/me", uid=21, name="Owner")["box_count"], 1)
    def test_mailbox_svg_route(self): self.assertIn(b"2027", urllib.request.urlopen(f"http://127.0.0.1:{self.port}/mailbox.svg").read())

class BotFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.tg = fake_tg.start(); cls.base = f"http://127.0.0.1:{cls.tg.server_address[1]}"
    @classmethod
    def tearDownClass(cls): cls.tg.shutdown()
    def setUp(self):
        fake_tg.FakeTG.sent.clear(); self.svc = mk(); self.bot = Bot(TOKEN, self.svc, "https://sarco.example", self.base)
    def start(self, uid, name, payload=""):
        self.svc.login({"id": uid, "first_name": name}); self.svc.settings(self.svc._1("SELECT * FROM users WHERE tg_id=?", uid), lang="uz")
        self.bot.handle({"update_id": 1, "message": {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": name}, "text": "/start " + payload}})
    def sent(self, m): return [b for x, b in fake_tg.FakeTG.sent if x == m]
    def test_box_link_opens_write_button_inside_mini_app(self):
        owner = self.svc.login({"id": 1, "first_name": "Aziz"}); code = self.svc.my_box(owner)["code"]; self.start(2, "Laylo", code)
        last = self.sent("sendMessage")[-1]; self.assertIn("Aziz", last["text"]); b = last["reply_markup"]["inline_keyboard"][0][0]; self.assertEqual(b["web_app"]["url"], f"https://sarco.example/?box={code}")
    def test_own_link_and_mybox_and_garbage_payload(self):
        owner = self.svc.login({"id": 1, "first_name": "Aziz"}); code = self.svc.my_box(owner)["code"]; self.start(1, "Aziz", code); self.assertIn("o‘z qutingiz", self.sent("sendMessage")[-1]["text"])
        self.start(3, "Vali", "mybox"); self.assertEqual(self.sent("sendMessage")[-1]["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"], "https://sarco.example/?go=box")
        n = len(fake_tg.FakeTG.sent); self.start(4, "X", "box_../../etc"); self.assertGreaterEqual(len(fake_tg.FakeTG.sent), n)    # buzuq yuklama: hech narsa qulamaydi
    def test_new_letter_notification_and_open_notice(self):
        a, b = self.svc.login({"id": 1, "first_name": "Aziz"}), self.svc.login({"id": 2, "first_name": "Laylo"}); self.svc.box_send(b, self.svc.my_box(a)["code"], "salom")
        self.bot.flush_outbox(); m = self.sent("sendMessage")[-1]; self.assertEqual(m["chat_id"], 1); self.assertIn("yangi maktub", m["text"]); self.assertEqual(m["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"], "https://sarco.example/?go=box")
        self.svc.now = Clock(datetime(2026, 12, 31, 19, 0, 5, tzinfo=timezone.utc)); fake_tg.FakeTG.sent.clear()
        self.assertEqual(self.bot.box_open_tick(), 1); self.assertIn("ochildi", self.sent("sendMessage")[-1]["text"]); self.assertEqual(self.bot.box_open_tick(), 0)

if __name__ == "__main__": unittest.main()
