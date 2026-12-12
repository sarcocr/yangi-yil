"""Yangi funksiyalar: guruh qutisi, rahmat, 1-yanvar kartochkasi, 31-dekabr eslatmasi, rasmli tabrik, Instagram uchun chatga yuborish, rasmdagi @bot yozuvi."""
import os; os.environ["REQUIRED_CHANNEL"] = ""
import io, json, pathlib, random, sys, tempfile, time, unittest, urllib.request, urllib.error
from datetime import datetime, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw
from sarco.service import Service, ApiError
from sarco.server import make_server
from sarco.bot import Bot
from sarco.auth import build_init_data
from sarco import photocard
from tests import fake_tg
import threading
Q = str(pathlib.Path(__file__).parent.parent / "data" / "questions.json"); TOKEN = "123456:TESTTOKEN"
T0 = datetime(2026, 12, 8, 6, 0, tzinfo=timezone.utc); OPEN = datetime(2026, 12, 31, 19, 0, 5, tzinfo=timezone.utc)

class Clock:
    def __init__(self, t): self.t = t
    def __call__(self): return self.t
def mk(c=None): return Service(":memory:", Q, (), "2026-12-31T00:00:00+05:00", c or Clock(T0), random.Random(1))
def user(s, i, n): return s.login({"id": i, "first_name": n})
def selfie():
    im = Image.new("RGB", (900, 1200), (200, 160, 120)); ImageDraw.Draw(im).ellipse((250, 200, 650, 700), fill=(240, 200, 170))
    b = io.BytesIO(); im.save(b, "JPEG"); return b.getvalue()

class Groups(unittest.TestCase):
    def test_create_join_write_hidden_until_open(self):
        c = Clock(T0); s = mk(c); a, b = user(s, 1, "Aziz"), user(s, 2, "Laylo")
        g = s.group_create(a, "11-A sinf"); code = g["code"]; self.assertTrue(code.startswith("grp_") and len(code) == 16); self.assertTrue(g["is_owner"])
        v = s.group_view(b, code); self.assertEqual((v["name"], v["members"], v["left"]), ("11-A sinf", 2, 3))     # havolani ochgan a'zo bo'ladi
        s.group_send(b, code, "Maxfiy guruh matni"); box = s.group_view(a, code)
        self.assertNotIn("letters", box); self.assertNotIn("Maxfiy", json.dumps(box)); self.assertNotIn("Laylo", json.dumps(box)); self.assertEqual(box["hints"][0]["initial"], "L")
        self.assertEqual([x["kind"] for x in s.outbox() if x["tg_id"] == 1], ["group_letter"])
        c.t = OPEN; box = s.group_view(a, code); self.assertEqual(box["letters"][0]["text"], "Maxfiy guruh matni"); self.assertEqual(box["letters"][0]["from"], "Laylo")
    def test_limits_and_errors(self):
        s = mk(); a, b = user(s, 1, "A"), user(s, 2, "B"); code = s.group_create(a, "Jamoa")["code"]
        for i in range(3): s.group_send(b, code, f"m{i}")
        with self.assertRaises(ApiError) as e: s.group_send(b, code, "yana"); self.assertEqual(e.exception.status, 429)
        with self.assertRaises(ApiError): s.group_send(b, code, "x" * 501)
        with self.assertRaises(ApiError): s.group_create(a, "x")
        with self.assertRaises(ApiError): s.group_create(a, "<b>")
        with self.assertRaises(ApiError) as e: s.group_view(b, "grp_doesnotexist"); self.assertEqual(e.exception.status, 404)
        for i in range(4): s.group_create(a, f"Guruh {i}")
        with self.assertRaises(ApiError) as e: s.group_create(a, "Oltinchi"); self.assertEqual(e.exception.code, "group_limit")
        self.assertEqual(len(s.my_groups(a)["groups"]), 5); self.assertEqual(len(s.my_groups(b)["groups"]), 1)
    def test_cannot_write_after_open(self):
        c = Clock(T0); s = mk(c); a = user(s, 1, "A"); code = s.group_create(a, "Oila")["code"]; c.t = OPEN
        with self.assertRaises(ApiError) as e: s.group_send(a, code, "kech"); self.assertEqual(e.exception.code, "box_open")

class ThanksRecapEve(unittest.TestCase):
    def test_thanks_once_and_only_after_open(self):
        c = Clock(T0); s = mk(c); a, b = user(s, 1, "Aziz"), user(s, 2, "Laylo"); s.box_send(b, s.my_box(a)["code"], "salom")
        with self.assertRaises(ApiError) as e: s.box_thank(a, 1); self.assertEqual(e.exception.code, "box_locked")
        c.t = OPEN; lid = s.my_box(a)["letters"][0]["id"]; self.assertFalse(s.my_box(a)["letters"][0]["thanked"])
        self.assertFalse(s.box_thank(a, lid)["already"]); self.assertTrue(s.box_thank(a, lid)["already"]); self.assertTrue(s.my_box(a)["letters"][0]["thanked"])
        n = [x for x in s.outbox() if x["kind"] == "box_thanks"]; self.assertEqual(len(n), 1); self.assertEqual(n[0]["tg_id"], 2); self.assertIn("Aziz", n[0]["payload"])
        with self.assertRaises(ApiError) as e: s.box_thank(b, lid); self.assertEqual(e.exception.status, 404)    # begona maktubga rahmat bosib bo'lmaydi
    def test_recap_numbers_and_privacy(self):
        c = Clock(T0); s = mk(c); a, b, d = user(s, 1, "Aziz"), user(s, 2, "Laylo"), user(s, 3, "Vali"); code = s.my_box(a)["code"]
        with self.assertRaises(ApiError): s.box_recap(a)                      # qulfda yo'q
        s.box_send(b, code, "1"); s.box_send(b, code, "2"); s.box_send(d, code, "3"); s.box_send(a, None, "o'zimga"); c.t = OPEN
        r = s.box_recap(a); self.assertEqual((r["count"], r["friends"], r["initials"], r["year"]), (4, 2, ["L", "V"], 2027)); self.assertNotIn("Laylo", json.dumps(r))
        with self.assertRaises(ApiError) as e: s.box_recap(user(s, 9, "Bo'sh")); self.assertEqual(e.exception.status, 404)
    def test_eve_reminder_only_on_dec31_once(self):
        c = Clock(T0); s = mk(c); a, b = user(s, 1, "A"), user(s, 2, "B"); s.my_box(a); s.my_box(b); s.box_send(b, s.my_box(a)["code"], "x")
        self.assertEqual(s.box_eve_batch(), [])                                   # 8-dekabr: hali erta
        c.t = datetime(2026, 12, 31, 7, 0, tzinfo=timezone.utc); r = s.box_eve_batch(); self.assertEqual(sorted((x["tg_id"], x["count"]) for x in r), [(1, 1), (2, 0)]); self.assertEqual(s.box_eve_batch(), [])
        c.t = OPEN; self.assertEqual(s.box_eve_batch(), [])

class BotNew(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.tg = fake_tg.start(); cls.base = f"http://127.0.0.1:{cls.tg.server_address[1]}"
    @classmethod
    def tearDownClass(cls): cls.tg.shutdown()
    def setUp(self):
        fake_tg.FakeTG.sent.clear(); self.c = Clock(T0); self.svc = mk(self.c); self.bot = Bot(TOKEN, self.svc, "https://sarco.example", self.base); self.bot.download_file = lambda fid: selfie()
    def sent(self, m): return [b for x, b in fake_tg.FakeTG.sent if x == m]
    def u(self, uid, name, lang="uz"):
        u = self.svc.login({"id": uid, "first_name": name}); self.svc.settings(u, lang=lang); return self.svc._1("SELECT * FROM users WHERE tg_id=?", uid)
    def msg(self, uid, **kw): self.bot.handle({"update_id": 1, "message": {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "Ali"}, **kw}})
    def cb(self, uid, data): self.bot.handle({"update_id": 2, "callback_query": {"id": "c", "from": {"id": uid, "first_name": "Ali"}, "message": {"chat": {"id": uid}}, "data": data}})
    def test_group_link_opens_write_button(self):
        a = self.u(1, "Aziz"); code = self.svc.group_create(a, "11-A sinf")["code"]; self.u(2, "Laylo"); self.msg(2, text="/start " + code)
        m = self.sent("sendMessage")[-1]; self.assertIn("11-A sinf", m["text"]); self.assertEqual(m["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"], f"https://sarco.example/?grp={code}")
        self.assertEqual(self.svc.my_groups(self.svc._1("SELECT * FROM users WHERE tg_id=2"))["groups"][0]["name"], "11-A sinf")
    def test_thanks_and_group_notification_texts(self):
        a, b = self.u(1, "Aziz"), self.u(2, "Laylo"); self.svc.box_send(b, self.svc.my_box(a)["code"], "salom"); self.bot.flush_outbox(); self.c.t = OPEN
        lid = self.svc.my_box(a)["letters"][0]["id"]; fake_tg.FakeTG.sent.clear(); self.svc.box_thank(a, lid); self.bot.flush_outbox()
        m = self.sent("sendMessage")[-1]; self.assertEqual(m["chat_id"], 2); self.assertIn("Aziz", m["text"]); self.assertIn("rahmat", m["text"])
    def test_eve_tick_sends_once(self):
        a, b = self.u(1, "A"), self.u(2, "B"); self.svc.box_send(b, self.svc.my_box(a)["code"], "x"); self.svc.my_box(b); self.c.t = datetime(2026, 12, 31, 7, 0, tzinfo=timezone.utc)
        self.assertEqual(self.bot.box_eve_tick(), 2); texts = {m["chat_id"]: m["text"] for m in self.sent("sendMessage")}; self.assertIn("1 ta maktub", texts[1]); self.assertIn("bo‘sh", texts[2]); self.assertEqual(self.bot.box_eve_tick(), 0)
    def test_photo_flow_name_selfie_styles_buttons_file_back(self):
        self.u(5, "Ali"); self.msg(5, text="/rasm"); self.assertIn("kimga", self.sent("sendMessage")[-1]["text"].lower())          # 1) kim uchun?
        self.msg(5, text="<b>"); self.assertIn("1–24", self.sent("sendMessage")[-1]["text"])                                    # noto'g'ri ism
        self.msg(5, text="Madina"); self.assertIn("selfi", self.sent("sendMessage")[-1]["text"].lower())                         # 2) selfi
        self.msg(5, text="salom"); self.assertIn("rasm", self.sent("sendMessage")[-1]["text"].lower())                           # selfi kutilganda matn: tushuntirish
        self.msg(5, photo=[{"file_id": "small"}, {"file_id": "big"}]); kb = self.sent("sendMessage")[-1]["reply_markup"]["inline_keyboard"]   # 3) uslub
        self.assertEqual([r[0]["callback_data"] for r in kb[:5]], ["ph:s:" + s for s in photocard.STYLES])
        n = len(self.sent("sendPhoto")); self.cb(5, "ph:s:santa"); p = self.sent("sendPhoto"); self.assertEqual(len(p), n + 1); self.assertTrue(p[-1]["_png"]); self.assertIn("t.me/SarcoBot", p[-1]["caption"])
        rows = p[-1]["reply_markup"]["inline_keyboard"]; flat = [b.get("callback_data") or b.get("url") for r in rows for b in r]
        self.assertEqual(len(rows), 2); self.assertTrue(any(str(f).startswith("https://t.me/share/url") for f in flat)); self.assertIn("ph:r", flat); self.assertIn("ph:d:santa", flat); self.assertIn("ph:b", flat)
        m = len(self.sent("sendMessage")); self.cb(5, "ph:r"); self.assertEqual(len(self.sent("sendMessage")), m + 1)                                      # uslubni o'zgartirish
        self.assertEqual([r[0]["callback_data"] for r in self.sent("sendMessage")[-1]["reply_markup"]["inline_keyboard"][:5]], ["ph:s:" + s for s in photocard.STYLES])
        self.cb(5, "ph:s:gold"); self.assertEqual(len(self.sent("sendPhoto")), n + 2)
        self.cb(5, "ph:d:gold"); d = self.sent("sendDocument"); self.assertEqual(len(d), 1); self.assertTrue(d[-1]["_png"])
        k = len(self.sent("sendPhoto")); self.cb(5, "ph:b"); self.assertIsNone(self.svc.draft_get(self.svc._1("SELECT * FROM users WHERE tg_id=5")))       # bosh oynaga qaytish
        self.assertGreater(len(self.sent("sendPhoto")), k)
    def test_share_goes_with_make_your_own_button_via_inline_mode(self):
        from sarco.server import CardStore
        fake_tg.FakeTG.inline = True
        try:
            self.bot.cards = CardStore(tempfile.mkdtemp()); self.bot.username = ""; self.u(9, "Ali")
            self.msg(9, text="/rasm"); self.msg(9, text="Madina"); self.msg(9, photo=[{"file_id": "big"}]); self.cb(9, "ph:s:violet")
            btn = self.sent("sendPhoto")[-1]["reply_markup"]["inline_keyboard"][0][0]; q = btn["switch_inline_query"]; self.assertTrue(q.startswith("p_"))       # ulashish = inline
            self.bot.handle({"update_id": 3, "inline_query": {"id": "iq1", "from": {"id": 9, "first_name": "Ali"}, "query": q, "offset": ""}})
            a = self.sent("answerInlineQuery")[-1]; r = a["results"][0]; self.assertEqual(r["type"], "photo"); self.assertTrue(r["photo_url"].startswith("https://sarco.example/card/") and r["photo_url"].endswith(".jpg"))
            self.assertEqual(r["reply_markup"]["inline_keyboard"][0][0]["url"], "https://t.me/SarcoBot"); self.assertIn("rasmli", r["reply_markup"]["inline_keyboard"][0][0]["text"].lower())
            self.bot.handle({"update_id": 4, "inline_query": {"id": "iq2", "from": {"id": 9, "first_name": "Ali"}, "query": "p_yoq-token-1234567890", "offset": ""}}); self.assertEqual(self.sent("answerInlineQuery")[-1]["results"], [])   # eskirgan/noma'lum -> bo'sh
            self.bot.handle({"update_id": 5, "inline_query": {"id": "iq3", "from": {"id": 9, "first_name": "Ali"}, "query": "salom", "offset": ""}}); self.assertEqual(self.sent("answerInlineQuery")[-1]["results"], [])
        finally: fake_tg.FakeTG.inline = False
    def test_menu_web_app_buttons_open_their_own_section(self):
        urls = {b["text"]: b["web_app"]["url"] for r in self.bot.menu("uz")["inline_keyboard"] for b in r if "web_app" in b}
        self.assertEqual(sorted(u.split("go=")[1] for u in urls.values()), ["box", "game", "grp", "me", "res", "tree"])
        self.assertTrue(all(u.startswith("https://sarco.example/?go=") for u in urls.values()))                    # Telegram # qismini almashtiradi, shuning uchun ?go=
    def test_photo_cancel_clears_draft(self):
        self.u(8, "Ali"); self.msg(8, text="/rasm"); self.cb(8, "ph:x"); self.assertIsNone(self.svc.draft_get(self.svc._1("SELECT * FROM users WHERE tg_id=8")))
    def test_style_button_without_photo_is_harmless(self):
        self.u(6, "Ali"); self.cb(6, "ph:s:violet"); self.assertEqual(self.sent("sendPhoto"), []); self.cb(6, "ph:s:hack"); self.assertEqual(self.sent("sendPhoto"), [])
    def test_menu_has_photo_button_and_rasm_command(self):
        kb = self.bot.menu("uz")["inline_keyboard"]; self.assertIn("ph:new", [b.get("callback_data") for r in kb for b in r])
        self.u(7, "Ali"); self.cb(7, "ph:new"); self.assertIn("kimga", self.sent("sendMessage")[-1]["text"].lower())

class Photo(unittest.TestCase):
    def test_all_styles_are_story_size_and_bad_input_raises(self):
        for st in photocard.STYLES:
            for lang in ("uz", "ru", "en"): self.assertEqual(Image.open(io.BytesIO(photocard.render(selfie(), st, "Ali", lang, "@sarcotabrikchi_bot"))).size, (1080, 1920))
        with self.assertRaises(Exception): photocard.render(b"not an image", "violet", "Ali")
        self.assertEqual(Image.open(io.BytesIO(photocard.render(selfie(), "nope", "Ali"))).size, (1080, 1920))     # noma'lum uslub -> binafsha
        wide = io.BytesIO(); Image.new("RGB", (2000, 500), (90, 90, 200)).save(wide, "PNG"); self.assertEqual(Image.open(io.BytesIO(photocard.render(wide.getvalue(), "snow", "X"))).size, (1080, 1920))

class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tg = fake_tg.start(); base = f"http://127.0.0.1:{cls.tg.server_address[1]}"
        cls.svc = mk(); cls.bot = Bot(TOKEN, cls.svc, "https://sarco.example", base)
        cls.srv = make_server(cls.svc, TOKEN, tempfile.mkdtemp(), port=0, rate=1000, bot_username="sarcotabrikchi_bot", bot=cls.bot, public_url="sarco.example", card_dir=tempfile.mkdtemp())
        cls.port = cls.srv.server_address[1]; threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.tg.shutdown()
    def call(self, method, path, body=None, uid=11, name="Ali", raw=False):
        init = build_init_data({"auth_date": str(int(time.time())), "query_id": "q", "user": json.dumps({"id": uid, "first_name": name})}, TOKEN)
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method, data=json.dumps(body).encode() if body is not None else None, headers={"Authorization": "tma " + init, "Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r: d = r.read(); return d if raw else json.loads(d)
    def test_story_links_point_to_bot_not_site(self):
        self.call("POST", "/api/tree", {"name": "Ali"}, uid=31); self.call("POST", "/api/tree/answers", {"answers": [0] * 12}, uid=31)
        for path in ("/api/tree/story", "/api/box/story"):
            r = self.call("POST", path, uid=31); self.assertIn("https://t.me/sarcotabrikchi_bot?start=", r["link"]); self.assertEqual(Image.open(io.BytesIO(self.call("GET", r["path"], raw=True))).size, (1080, 1920))
    def test_groups_and_group_letters_over_http(self):
        g = self.call("POST", "/api/groups", {"name": "Jamoa"}, uid=41, name="Aziz"); self.assertTrue(g["link"].endswith("?start=" + g["code"]))
        self.call("POST", f"/api/group/{g['code']}/letter", {"text": "salom"}, uid=42, name="Laylo"); v = self.call("GET", f"/api/group/{g['code']}", uid=41, name="Aziz")
        self.assertEqual(v["count"], 1); self.assertNotIn("salom", json.dumps(v)); self.assertEqual(self.call("GET", "/api/groups", uid=42)["groups"][0]["name"], "Jamoa")
        with self.assertRaises(urllib.error.HTTPError) as e: self.call("GET", "/api/group/grp_aaaaaaaaaaaa", uid=42)
        self.assertEqual(e.exception.code, 404)
    def test_story_to_chat_validates_path(self):
        r = self.call("POST", "/api/box/story", uid=51); n = len([1 for m, _ in fake_tg.FakeTG.sent if m == "sendDocument"])
        self.call("POST", "/api/story/to_chat", {"path": r["path"], "link": r["link"]}, uid=51); self.assertEqual(len([1 for m, _ in fake_tg.FakeTG.sent if m == "sendDocument"]), n + 1)
        for bad in ("/etc/passwd", "/card/short.png", "../../x.png"):
            with self.assertRaises(urllib.error.HTTPError): self.call("POST", "/api/story/to_chat", {"path": bad}, uid=51)
    def test_recap_locked_returns_409(self):
        with self.assertRaises(urllib.error.HTTPError) as e: self.call("POST", "/api/box/story_recap", uid=61)
        self.assertEqual(e.exception.code, 409)

if __name__ == "__main__": unittest.main()
