import os; os.environ["REQUIRED_CHANNEL"] = ""   # old tests run without the forced-subscription gate (see test_gate_admin.py)
import json, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from sarco.service import Service
from sarco.bot import Bot, T
Q = str(Path(__file__).parent.parent / "data" / "questions.json")

class Fake(BaseHTTPRequestHandler):
    sent = []; fail403 = set()
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        method = self.path.rsplit("/", 1)[1]
        if method == "sendMessage" and body["chat_id"] in Fake.fail403:
            self.send_response(403); self.end_headers(); self.wfile.write(b'{"ok":false}'); return
        Fake.sent.append((method, body)); out = json.dumps({"ok": True, "result": True}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)

def upd(text, uid=7, lang="uz"):
    return {"update_id": 1, "message": {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "Ali", "language_code": lang}, "text": text}}

class BotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()
    def setUp(self):
        Fake.sent.clear(); Fake.fail403.clear(); self.svc = Service(":memory:", Q)
        self.bot = Bot("TOKEN", self.svc, "my-app.up.railway.app", f"http://127.0.0.1:{self.srv.server_address[1]}")
    def msgs(self): return [b for m, b in Fake.sent if m == "sendMessage"]
    def test_webapp_url_gets_https(self): self.assertEqual(self.bot.web, "https://my-app.up.railway.app")
    def pick(self, lang, extra="", uid=7):
        self.bot.handle({"update_id": 2, "callback_query": {"id": "c1", "from": {"id": uid, "first_name": "Ali"}, "message": {"chat": {"id": uid}}, "data": "L:" + lang + extra}})
    def photos(self): return [b for m, b in Fake.sent if m == "sendPhoto"]
    def test_first_start_asks_language_only_then_welcome_photo_with_menu(self):
        self.bot.handle(upd("/start"))
        self.assertIsNotNone(self.svc._1("SELECT 1 FROM users WHERE tg_id=7"))
        self.assertEqual(len(Fake.sent), 1); self.assertEqual(Fake.sent[0][0], "sendMessage")  # nothing else before the language is chosen
        self.assertEqual(len(Fake.sent[0][1]["reply_markup"]["inline_keyboard"][0]), 3)
        self.pick("ru"); p = self.photos()[0]
        self.assertTrue(p["photo"].endswith("/welcome.jpg")); self.assertIn("Добро пожаловать", p["caption"])
        urls = [b["web_app"]["url"] for row in p["reply_markup"]["inline_keyboard"] for b in row if "web_app" in b]
        self.assertEqual(len(urls), 5)  # the card button is a callback now (in-chat builder); self.assertTrue(all(u.startswith("https://my-app.up.railway.app/") for u in urls))
        self.assertEqual(self.svc._1("SELECT lang, lang_chosen FROM users WHERE tg_id=7")["lang"], "ru")
    def test_returning_user_gets_photo_without_language_question(self):
        self.bot.handle(upd("/start")); self.pick("uz"); Fake.sent.clear(); self.bot.handle(upd("/start"))
        self.assertEqual([m for m, _ in Fake.sent], ["sendPhoto"])
    def test_friend_link_keeps_code_through_language_step(self):
        self.bot.handle(upd("/start tree_AbC123xyz")); self.assertEqual(len(Fake.sent), 1)
        self.assertIn(":AbC123xyz", Fake.sent[0][1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"])
        self.pick("uz", ":AbC123xyz"); last = self.msgs()[-1]
        self.assertEqual(last["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"], "https://my-app.up.railway.app/?code=AbC123xyz")
    def test_http_webapp_url_never_sent_as_webapp_button(self):
        b = Bot("T", self.svc, "http://insecure.example", f"http://127.0.0.1:{self.srv.server_address[1]}")
        kb = b.menu("uz"); self.assertFalse(any("web_app" in x for r in kb["inline_keyboard"] for x in r))
    def test_group_chats_ignored(self):
        u = upd("/start"); u["message"]["chat"]["type"] = "group"; self.bot.handle(u); self.assertEqual(Fake.sent, [])
    def test_outbox_delivery_and_blocked_user(self):
        o = self.svc.login({"id": 1, "first_name": "Own"}); self.svc.create_tree(o, "Own"); self.svc.set_owner_answers(o, [0] * 12)
        code = self.svc.my_tree(o)["invite_code"]; self.svc.submit(self.svc.login({"id": 2, "first_name": "Fr"}), code, [0] * 12)
        self.bot.flush_outbox(); texts = [m["text"] for m in self.msgs()]
        self.assertTrue(any("Fr" in x and "12/12" in x for x in texts)); self.assertEqual(self.svc.outbox(), [])
        # blocked: Telegram answers 403 -> marked sent, not retried forever
        Fake.fail403.add(1); o2 = self.svc.login({"id": 3, "first_name": "O3"}); self.svc.create_tree(o2, "O3"); self.svc.set_owner_answers(o2, [0] * 12)
        self.svc.submit(self.svc.login({"id": 4, "first_name": "F"}), self.svc.my_tree(o2)["invite_code"], [0] * 12); Fake.fail403.add(3)
        self.bot.flush_outbox(); self.assertEqual(self.svc.outbox(), [])
if __name__ == "__main__": unittest.main()
