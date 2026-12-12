import pathlib, random, sys, tempfile, threading, unittest, json, urllib.request, urllib.error
from datetime import datetime, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fake_tg import FakeTG, start
from sarco.service import Service, ApiError
from sarco.server import make_server
from sarco.bot import Bot
from sarco.qr import matrix
from sarco.poster import poster

Q = str(pathlib.Path(__file__).resolve().parent.parent / "data" / "questions.json")
BEFORE = datetime(2026, 12, 12, tzinfo=timezone.utc); AFTER = datetime(2027, 1, 2, tzinfo=timezone.utc)
def msg(uid, **kw): return {"message": {"message_id": 1, "chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": f"U{uid}", "language_code": "uz"}, **kw}}

class GrowthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.srv = start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()
    def setUp(self):
        FakeTG.sent.clear(); self.t = BEFORE
        self.s = Service(":memory:", Q, (), "2026-12-31T00:00:00+05:00", lambda: self.t, random.Random(1))
        self.bot = Bot("T", self.s, "my-app.example", f"http://127.0.0.1:{self.srv.server_address[1]}")
        self.bot.gate.channel = "@kanal"; self.member = False
        self.bot.gate.is_member = lambda tg, fresh=False: self.member
        self.a = self.s.login({"id": 1, "first_name": "Madina"}); self.code = self.s.my_box(self.a)["code"]
    def sent(self): return json.dumps([b for m, b in FakeTG.sent if m == "sendMessage"], ensure_ascii=False)

    def test_guest_goes_straight_to_writing(self):
        self.bot.handle(msg(2, text=f"/start {self.code}"))
        self.assertIn(f"?box={self.code}", self.sent()); self.assertNotIn("t.me/kanal", self.sent()); self.assertNotIn("Tilni tanlang", self.sent())
        self.assertEqual(self.s.growth()["sources"], [{"s": "box", "n": 1, "wrote": 0, "own": 0}])
        self.assertEqual(self.s.growth()["top"], [{"name": "Madina", "n": 1}])

    def test_voice_letter_and_anonymous(self):
        self.bot.handle(msg(2, text=f"/start voice_{self.code}"))
        self.bot.handle(msg(2, text="salom")); self.assertIn("Ovozli xabar yuboring", self.sent())
        self.bot.handle(msg(2, voice={"file_id": "big", "duration": 90})); self.assertEqual(self.s.box_count(self.a["id"]), 0)
        self.bot.handle(msg(2, voice={"file_id": "F1", "duration": 20})); self.assertEqual(self.s.box_count(self.a["id"]), 1)
        b = self.s.login({"id": 3, "first_name": "Sardor"}); self.s.box_send(b, self.code, "yashirin", anon=True)
        self.assertEqual([h["initial"] for h in self.s.my_box(self.a)["hints"]], ["U", "?"])
        self.t = AFTER; one, two = self.s.my_box(self.a)["letters"]
        self.assertEqual((one["voice"], two["anon"], two["from"]), (True, True, ""))
        self.assertNotIn("Sardor", json.dumps(self.s.my_box(self.a)))
        self.assertEqual(self.s.voice_file(self.a, one["id"]), "F1")
        with self.assertRaises(ApiError): self.s.voice_file(b, one["id"])

    def test_guest_needs_subscription_for_own_box_and_gets_poster(self):
        srv = make_server(self.s, "T", tempfile.mkdtemp(), port=0, dev_auth=True, bot=self.bot, bot_username="sarcotabrikchi_bot", card_dir=tempfile.mkdtemp())
        threading.Thread(target=srv.serve_forever, daemon=True).start(); self.addCleanup(srv.server_close); self.addCleanup(srv.shutdown)
        def call(path, body=None):
            r = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}{path}", data=json.dumps(body).encode() if body is not None else None, headers={"X-Dev-User": "5:Guest"})
            try: return urllib.request.urlopen(r).status
            except urllib.error.HTTPError as e: return e.code
        self.assertEqual(call("/api/box"), 403); self.assertEqual(call(f"/api/box/{self.code}/letter", {"text": "salom"}), 200)
        self.member = True; self.assertEqual(call("/api/box"), 200); self.assertEqual(call("/api/poster", {}), 200)

    def test_qr_and_poster(self):
        g = matrix("https://t.me/sarcotabrikchi_bot?start=grp_AbCd1234_-xY"); self.assertEqual(len(g), len(g[0]))
        with self.assertRaises(ValueError): matrix("x" * 200)
        self.assertEqual(poster("11-A", "https://t.me/x?start=1")[:4], b"\x89PNG")

if __name__ == "__main__": unittest.main()
