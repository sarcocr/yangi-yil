import json, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from sarco.service import Service
from sarco.bot import Bot
from sarco.gate import Gate, parse_channel
import sarco.admin as admin_mod
admin_mod.RATE_SLEEP = 0
Q = str(Path(__file__).parent.parent / "data" / "questions.json")
ADMIN = 1000

class Fake(BaseHTTPRequestHandler):
    sent = []; members = set(); gone = set(); chat_err = None
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); method = self.path.rsplit("/", 1)[1]
        if method == "getChatMember" and Fake.chat_err: self.send_response(Fake.chat_err); self.end_headers(); self.wfile.write(b'{"ok":false}'); return
        if method == "copyMessage" and body["chat_id"] in Fake.gone: self.send_response(403); self.end_headers(); self.wfile.write(b'{"ok":false}'); return
        Fake.sent.append((method, body)); res = {"message_id": len(Fake.sent)}
        if method == "getChatMember": res = {"status": "member" if body["user_id"] in Fake.members else "left"}
        out = json.dumps({"ok": True, "result": res}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)

def msg(uid, text, mid=1): return {"update_id": 1, "message": {"message_id": mid, "chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "U%d" % uid, "language_code": "uz"}, "text": text}}
def cb(uid, data, mid=5): return {"update_id": 1, "callback_query": {"id": "c", "from": {"id": uid, "first_name": "U%d" % uid}, "message": {"message_id": mid, "chat": {"id": uid}}, "data": data}}

class GateAdminTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.srv = HTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()
    def setUp(self):
        Fake.sent.clear(); Fake.members.clear(); Fake.gone.clear(); Fake.chat_err = None
        self.svc = Service(":memory:", Q, admin_ids=[ADMIN])
        self.bot = Bot("T", self.svc, "app.example.com", f"http://127.0.0.1:{self.srv.server_address[1]}")
        self.bot.gate = Gate(self.bot, "@yangiyil_tabrigi2027")
    def calls(self, m): return [b for x, b in Fake.sent if x == m]
    def texts(self): return [b.get("text", "") for b in self.calls("sendMessage")]

    def test_parse_channel(self):
        for v in ("@yangiyil_tabrigi2027", "https://t.me/yangiyil_tabrigi2027", "t.me/yangiyil_tabrigi2027/", "yangiyil_tabrigi2027"): self.assertEqual(parse_channel(v), "@yangiyil_tabrigi2027")
        self.assertEqual(parse_channel(""), "")

    def lang(self, uid, code="", l="uz"): self.bot.handle(cb(uid, "L:" + l + (":" + code if code else "")))

    def test_first_start_asks_language_then_gate(self):
        self.bot.handle(msg(7, "/start")); m = self.calls("sendMessage"); self.assertEqual(len(m), 1)
        self.assertIn("L:uz", json.dumps(m[0]["reply_markup"])); self.assertEqual(self.calls("getChatMember"), [])      # language first, no gate yet
        Fake.sent.clear(); self.lang(7, l="ru"); ask = self.calls("sendMessage")[0]
        self.assertIn("подпишитесь", ask["text"]); self.assertEqual(self.calls("sendPhoto"), [])                        # gate in the chosen language
        self.assertEqual(self.svc._1("SELECT lang, lang_chosen c FROM users WHERE tg_id=7")["lang"], "ru")

    def test_language_then_member_goes_straight_to_welcome(self):
        Fake.members.add(7); self.bot.handle(msg(7, "/start")); Fake.sent.clear(); self.lang(7); self.assertEqual(len(self.calls("sendPhoto")), 1)

    def test_non_member_is_blocked_with_join_button(self):
        self.bot.handle(msg(7, "/start")); self.lang(7); Fake.sent.clear(); self.bot.handle(msg(7, "/start"))
        m = self.calls("sendMessage"); self.assertEqual(len(m), 1)
        kb = m[0]["reply_markup"]["inline_keyboard"]
        self.assertEqual(kb[0][0]["url"], "https://t.me/yangiyil_tabrigi2027"); self.assertTrue(kb[1][0]["callback_data"].startswith("sub:"))
        self.assertEqual(self.calls("sendPhoto"), [])
        self.assertIsNotNone(self.svc._1("SELECT 1 FROM users WHERE tg_id=7"))    # user is still stored (broadcast reaches them)

    def test_every_command_and_button_is_gated(self):
        self.bot.handle(msg(7, "/start")); self.lang(7)
        for t in ("/tabrik", "/menu", "/help", "/eslatma", "hello"):
            Fake.sent.clear(); self.bot.handle(msg(7, t)); self.assertIn("sub:", json.dumps(self.calls("sendMessage")[0]["reply_markup"]), t)
        Fake.sent.clear(); self.bot.handle(cb(7, "cf:new")); self.assertTrue(self.calls("answerCallbackQuery")[0]["show_alert"]); self.assertEqual(len(self.calls("sendMessage")), 1)

    def test_member_passes_and_check_button_continues_start_with_invite_code(self):
        self.bot.handle(msg(7, "/start tree_AbC-123_x")); self.assertIn("L:uz:AbC-123_x", json.dumps(self.calls("sendMessage")[0]["reply_markup"]))   # code travels through the language step
        Fake.sent.clear(); self.lang(7, "AbC-123_x"); ask = self.calls("sendMessage")[0]["reply_markup"]["inline_keyboard"][1][0]["callback_data"]
        self.assertEqual(ask, "sub:AbC-123_x")
        Fake.sent.clear(); self.bot.handle(cb(7, ask)); self.assertTrue(self.calls("answerCallbackQuery")[0]["show_alert"]); self.assertEqual(self.calls("sendMessage"), [])   # still not subscribed
        Fake.members.add(7); Fake.sent.clear(); self.bot.handle(cb(7, ask))
        w = self.calls("sendMessage"); self.assertIn("tree=" if False else "code=AbC-123_x", json.dumps(self.calls("sendPhoto") + w))   # welcome + the friend's tree button
        Fake.sent.clear(); self.bot.handle(msg(7, "/menu")); self.assertNotIn("sub:", json.dumps(Fake.sent))

    def test_returning_user_goes_straight_to_welcome_after_check(self):
        Fake.members.add(7); self.bot.handle(msg(7, "/start")); self.bot.handle(cb(7, "L:uz")); self.assertEqual(self.svc._1("SELECT lang_chosen c FROM users WHERE tg_id=7")["c"], 1)
        Fake.members.clear(); self.bot.gate.cache.clear(); Fake.sent.clear(); self.bot.handle(msg(7, "/start")); self.assertIn("sub:", json.dumps(Fake.sent))
        Fake.members.add(7); Fake.sent.clear(); self.bot.handle(cb(7, "sub:")); self.assertEqual(len(self.calls("sendPhoto")), 1)

    def test_member_check_is_cached_and_leaving_is_noticed_after_ttl(self):
        Fake.members.add(7); self.bot.handle(msg(7, "/menu")); self.bot.handle(msg(7, "/menu")); self.assertEqual(len(self.calls("getChatMember")), 1)
        self.bot.gate.cache[7] -= 10_000; Fake.members.clear(); Fake.sent.clear(); self.bot.handle(msg(7, "/menu")); self.assertIn("sub:", json.dumps(Fake.sent))

    def test_admin_is_exempt_and_gets_warning_if_bot_is_not_channel_admin(self):
        self.bot.handle(msg(ADMIN, "/menu")); self.assertEqual(self.calls("getChatMember"), [])
        Fake.chat_err = 400; Fake.sent.clear(); self.bot.handle(msg(7, "/menu"))             # bot is not admin of the channel -> fail open + warn once
        self.assertEqual(len(self.calls("sendMessage")), 2); self.assertTrue(any("admin emas" in t for t in self.texts()))
        Fake.sent.clear(); self.bot.gate.cache.clear(); self.bot.handle(msg(8, "/menu")); self.assertFalse(any("admin emas" in t for t in self.texts()))

    def test_gate_off_when_channel_empty(self):
        self.bot.gate = Gate(self.bot, ""); self.bot.handle(msg(7, "/menu")); self.assertEqual(self.calls("getChatMember"), [])

    def test_admin_panel_only_for_admins(self):
        self.bot.handle(msg(7, "/admin")); self.assertNotIn("Admin panel", " ".join(self.texts()))
        Fake.sent.clear(); self.bot.handle(msg(ADMIN, "/admin")); self.assertIn("Admin panel", self.texts()[0])
        Fake.sent.clear(); self.bot.handle(cb(7, "adm:bc")); self.assertEqual(self.calls("sendMessage"), [])
        Fake.sent.clear(); self.bot.handle(cb(ADMIN, "adm:stats")); self.assertIn("Foydalanuvchilar", self.texts()[0])

    def test_broadcast_preview_confirm_send_and_blocked_users_are_marked(self):
        for u in (11, 12, 13): self.bot.handle(msg(u, "/start"))
        banned = self.svc.login({"id": 14, "first_name": "B"}); self.svc.admin_block(self.svc.login({"id": ADMIN, "first_name": "A"}), 14)
        Fake.gone.add(13); Fake.sent.clear()
        self.bot.handle(cb(ADMIN, "adm:bc")); self.assertIn(ADMIN, self.bot.admin.wait)
        self.bot.handle(msg(ADMIN, "Yangi yil muborak!", mid=77))
        self.assertEqual(self.calls("copyMessage")[0], {"chat_id": ADMIN, "from_chat_id": ADMIN, "message_id": 77})        # preview
        confirm = self.calls("sendMessage")[-1]; self.assertIn("<b>4</b>", confirm["text"])                               # 11,12,13 + admin; banned excluded
        Fake.sent.clear(); self.bot.handle(cb(ADMIN, "adm:go")); self.bot.admin.job["th"].join(10)
        got = sorted(b["chat_id"] for b in self.calls("copyMessage")); self.assertEqual(got, [11, 12, ADMIN])
        self.assertTrue(all(b["message_id"] == 77 for b in self.calls("copyMessage")))
        self.assertEqual(self.svc._1("SELECT bot_blocked FROM users WHERE tg_id=13")["bot_blocked"], 1)
        self.assertIn("Yetkazildi: <b>3</b>", self.calls("editMessageText")[-1]["text"])
        self.assertEqual(self.svc._1("SELECT action FROM audit_logs WHERE action='broadcast'")["action"], "broadcast")
        self.assertNotIn(13, self.svc.broadcast_audience())
        self.bot.handle(msg(13, "/start")); self.assertIn(13, self.svc.broadcast_audience())                              # writes again -> reachable again

    def test_broadcast_cancel_and_double_go(self):
        self.bot.handle(cb(ADMIN, "adm:bc")); self.bot.handle(msg(ADMIN, "x", mid=5)); self.bot.handle(cb(ADMIN, "adm:x")); Fake.sent.clear()
        self.bot.handle(cb(ADMIN, "adm:go")); self.assertEqual(self.calls("copyMessage"), []); self.assertTrue(self.calls("answerCallbackQuery")[0]["show_alert"])

    def test_other_command_cancels_waiting(self):
        self.bot.handle(cb(ADMIN, "adm:bc")); self.bot.handle(msg(ADMIN, "/menu")); self.assertNotIn(ADMIN, self.bot.admin.wait)

if __name__ == "__main__": unittest.main()
