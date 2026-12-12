import os; os.environ["REQUIRED_CHANNEL"] = ""   # old tests run without the forced-subscription gate (see test_gate_admin.py)
import sys, pathlib, unittest
from datetime import datetime, timedelta
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fake_tg import FakeTG, start
from sarco.service import Service
from sarco.bot import Bot
from sarco.timeutil import TASHKENT
Q = str(pathlib.Path(__file__).resolve().parent.parent / "data" / "questions.json")
def tk(day, h, m=0): return datetime(2026, 12, day, h, m, tzinfo=TASHKENT)

class RemindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.srv = start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()
    def setUp(self):
        os.environ["REMIND_HOURS"] = "11,16,20"; self.addCleanup(os.environ.pop, "REMIND_HOURS", None)
        FakeTG.sent.clear(); FakeTG.fail403.clear(); self.t = tk(1, 9)
        self.svc = Service(":memory:", Q, clock=lambda: self.t)                       # signup happened on Dec 1
        self.bot = Bot("T", self.svc, "my-app.example", f"http://127.0.0.1:{self.srv.server_address[1]}")
        for i in (1, 2, 3): self.svc.login({"id": i, "first_name": f"U{i}"})
        self.t = tk(8, 9); self.bot.clock = lambda: self.t.astimezone()
    def at(self, h, m=0): self.t = tk(8, h, m)
    def tick(self): FakeTG.sent.clear(); n = self.bot.reminder_tick(); return n, [b for m, b in FakeTG.sent if m == "sendMessage"]

    def test_three_different_reminders_a_day_each_sent_once(self):
        self.at(9); self.assertEqual(self.tick()[0], 0)                               # before the first slot
        self.at(11, 5); n, ms = self.tick(); self.assertEqual(n, 3); self.assertTrue(all("Archangizni bezatishni unutmang" in m["text"] for m in ms))
        self.assertEqual(ms[0]["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"], "https://my-app.example/?go=tree")
        self.at(11, 40); self.assertEqual(self.tick()[0], 0)                          # same slot again: nobody gets it twice
        self.at(14); self.assertEqual(self.tick()[0], 0)                              # between slots
        self.at(16, 10); n, ms = self.tick(); self.assertEqual(n, 3); self.assertTrue(all("hali hech kim bezamadi" in m["text"] for m in ms))
        self.assertIn("🔕", ms[0]["reply_markup"]["inline_keyboard"][-1][0]["text"])
        self.at(20, 5); n, ms = self.tick(); self.assertEqual(n, 3); self.assertEqual(ms[0]["reply_markup"]["inline_keyboard"][0][0]["callback_data"], "cf:new")
        self.at(21, 30); self.assertEqual(self.tick()[0], 0)                          # never a 4th

    def test_next_day_starts_again(self):
        self.at(11); self.tick(); self.t = tk(9, 11); self.assertEqual(self.tick()[0], 3)

    def test_late_restart_does_not_send_at_night(self):
        self.at(23, 30); self.assertEqual(self.tick()[0], 0); self.at(14, 30); self.assertEqual(self.tick()[0], 0)

    def test_slot_two_shares_the_invite_link_and_adapts_to_friends(self):
        o = self.svc.login({"id": 1, "first_name": "U1"}); self.svc.create_tree(o, "Own"); self.svc.set_owner_answers(o, [0] * 12); code = self.svc.my_tree(o)["invite_code"]
        self.at(16, 5); ms = self.tick()[1]; own = next(m for m in ms if m["chat_id"] == 1); btn = own["reply_markup"]["inline_keyboard"][0][0]
        self.assertIn("https%3A%2F%2Ft.me%2FSarcoBot%3Fstart%3Dtree_" + code, btn["url"]); self.assertIn("Tezroq yuborish", btn["text"])
        self.svc.submit(self.svc.login({"id": 9, "first_name": "F"}), code, [0] * 12); self.t = tk(9, 16, 5)
        ms = self.tick()[1]; own = next(m for m in ms if m["chat_id"] == 1); self.assertIn("1 ta do‘st", own["text"])

    def test_opt_out_blocked_and_new_users_are_skipped(self):
        self.svc.set_remind_by_tg(2, False); FakeTG.fail403.add(3)
        self.at(10, 40); self.svc.login({"id": 4, "first_name": "New"})                                          # signs up 25 minutes before the slot
        self.at(11, 5); n, ms = self.tick(); self.assertEqual({m["chat_id"] for m in ms}, {1})                   # too new (and 2 opted out, 3 blocked): only user 1
        self.assertEqual(self.svc._1("SELECT remind FROM users WHERE tg_id=3")["remind"], 0)                     # blocked the bot -> reminders off for good
        FakeTG.fail403.clear(); self.at(16, 5); self.assertEqual({m["chat_id"] for m in self.tick()[1]}, {1, 4}) # by the next slot user 4 is old enough
    def test_eslatma_command_toggles_and_off_button_works(self):
        msg = lambda text: {"update_id": 1, "message": {"chat": {"id": 1, "type": "private"}, "from": {"id": 1, "first_name": "U1"}, "text": text}}
        self.bot.handle(msg("/eslatma")); self.assertEqual(self.svc._1("SELECT remind FROM users WHERE tg_id=1")["remind"], 0); self.assertIn("o‘chirildi", FakeTG.sent[-1][1]["text"])
        self.bot.handle(msg("/eslatma")); self.assertEqual(self.svc._1("SELECT remind FROM users WHERE tg_id=1")["remind"], 1)
        self.bot.handle({"update_id": 2, "callback_query": {"id": "c", "from": {"id": 1, "first_name": "U1"}, "message": {"chat": {"id": 1}}, "data": "rem:off"}})
        self.assertEqual(self.svc._1("SELECT remind FROM users WHERE tg_id=1")["remind"], 0)
        self.at(11); self.assertNotIn(1, {m["chat_id"] for m in self.tick()[1]})

    def test_stops_after_new_year(self):
        self.t = datetime(2027, 1, 2, 11, 0, tzinfo=TASHKENT); self.assertEqual(self.tick()[0], 0)

    def test_admin_can_preview_all_three(self):
        self.bot.svc.admins = {1}; FakeTG.sent.clear()
        self.bot.handle({"update_id": 1, "message": {"chat": {"id": 1, "type": "private"}, "from": {"id": 1, "first_name": "U1"}, "text": "/remtest"}})
        self.assertEqual(len([1 for m, b in FakeTG.sent if m == "sendMessage"]), 3)
        FakeTG.sent.clear(); self.bot.handle({"update_id": 1, "message": {"chat": {"id": 2, "type": "private"}, "from": {"id": 2, "first_name": "U2"}, "text": "/remtest"}}); self.assertEqual(FakeTG.sent, [])  # ignored for non-admins
if __name__ == "__main__": unittest.main()
