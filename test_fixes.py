import os; os.environ["REQUIRED_CHANNEL"] = ""
import pathlib, random, sqlite3, tempfile, threading, unittest, urllib.request, urllib.error, json
from datetime import datetime, timezone, timedelta
from sarco.service import Service, ApiError
from sarco.server import make_server
from sarco.moderation import has_bad_words

Q = str(pathlib.Path(__file__).resolve().parent.parent / "data" / "questions.json")
BEFORE = datetime(2026, 12, 12, tzinfo=timezone.utc); AFTER = datetime(2027, 1, 2, tzinfo=timezone.utc)

class FixTests(unittest.TestCase):
    def setUp(self):
        self.t = BEFORE; self.s = Service(":memory:", Q, (), "2026-12-31T00:00:00+05:00", lambda: self.t, random.Random(1))
        self.a, self.b, self.c = (self.s.login({"id": i, "first_name": f"U{i}"}) for i in (1, 2, 3))
        self.code = self.s.my_box(self.a)["code"]

    def err(self, code, fn, *a, **k):
        with self.assertRaises(ApiError) as e: fn(*a, **k)
        self.assertEqual(e.exception.code, code)

    def test_bad_words(self):
        for t in ("sen jalabsan", "QO'TOQ", "иди на хуй", "Сука ты"): self.assertTrue(has_bad_words(t), t)
        for t in ("Yangi yilingiz muborak!", "Sizga baxt tilayman, do'stim", "С новым годом, желаю счастья", "Amirga salom, sikl tugadi"): self.assertFalse(has_bad_words(t), t)
        self.err("bad_words", self.s.box_send, self.b, self.code, "haromi")

    def test_delete_and_report(self):
        one = self.s.box_send(self.b, self.code, "bir")["id"]; two = self.s.box_send(self.b, self.code, "ikki")["id"]
        self.err("box_locked", self.s.letter_remove, self.a, one)
        self.t = AFTER
        self.err("not_found", self.s.letter_remove, self.c, one)                      # begona odam
        self.s.letter_remove(self.a, one); self.s.letter_remove(self.a, two, report=True)
        self.assertEqual(self.s.my_box(self.a)["letters"], [])
        self.assertEqual([r["text"] for r in self.s.recent_reports()], ["ikki"])

    def test_group_moderation(self):
        g = self.s.group_create(self.a, "11-A sinf")["code"]
        lid = self.s.group_send(self.b, g, "salom")["id"]; lid2 = self.s.group_send(self.b, g, "yana")["id"]; self.s.group_view(self.c, g)
        self.t = AFTER
        self.err("not_found", self.s.letter_remove, self.c, lid, group=True)          # a'zo o'chira olmaydi
        self.s.letter_remove(self.c, lid, group=True, report=True)                    # lekin shikoyat qila oladi
        self.s.letter_remove(self.a, lid2, group=True)                                # guruh egasi o'chiradi
        self.assertEqual(self.s.group_view(self.a, g)["count"], 0)

    def test_new_year_and_backup(self):
        self.assertTrue(self.s.time_info()["new_year"].startswith("2026-12-31T19:00"))   # 1-yanvar 00:00 Toshkent
        d = tempfile.mkdtemp(); p = self.s.backup(d, keep=2)
        self.assertEqual(sqlite3.connect(p).execute("SELECT COUNT(*) FROM users").fetchone()[0], 3)
        self.assertIsNone(self.s.backup(d))
        for _ in range(3): self.t += timedelta(days=1); self.s.backup(d, keep=2)
        self.assertEqual(len(list(pathlib.Path(d).glob("*.db"))), 2)

    def test_rate_limit_is_per_user_behind_a_proxy(self):
        srv = make_server(self.s, "T", tempfile.mkdtemp(), port=0, dev_auth=True, rate=3, card_dir=tempfile.mkdtemp())
        threading.Thread(target=srv.serve_forever, daemon=True).start(); self.addCleanup(srv.server_close); self.addCleanup(srv.shutdown)
        def get(uid):
            try: return urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/api/me", headers={"X-Dev-User": f"{uid}:U"} if uid else {})).status
            except urllib.error.HTTPError as e: return e.code
        self.assertEqual({get(100 + i) for i in range(20)}, {200})
        self.assertEqual([get(7) for _ in range(4)], [200, 200, 200, 429])
        self.assertEqual([get(None) for _ in range(4)], [401, 401, 401, 429])

if __name__ == "__main__": unittest.main()
