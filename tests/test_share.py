import os; os.environ["REQUIRED_CHANNEL"] = ""   # old tests run without the forced-subscription gate (see test_gate_admin.py)
import sys, pathlib, json, tempfile, threading, time, unittest, urllib.request, urllib.error, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from http.server import BaseHTTPRequestHandler, HTTPServer
from sarco.service import Service
from sarco.server import make_server, CardStore
from sarco.bot import Bot
from sarco.auth import build_init_data
Q = str(pathlib.Path(__file__).parent.parent / "data" / "questions.json"); TOKEN = "123456:TESTTOKEN"

class FakeTG(BaseHTTPRequestHandler):
    photos = []
    def log_message(self, *a): pass
    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path.endswith("/sendPhoto"): FakeTG.photos.append((self.headers["Content-Type"], raw))
        out = b'{"ok":true,"result":{"photo":[{"file_id":"x"}]}}'
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)

class ShareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tg = HTTPServer(("127.0.0.1", 0), FakeTG); threading.Thread(target=cls.tg.serve_forever, daemon=True).start()
        svc = Service(tempfile.mktemp(suffix=".db"), Q, [])
        bot = Bot(TOKEN, svc, "https://sarco.example", f"http://127.0.0.1:{cls.tg.server_address[1]}")
        cls.srv = make_server(svc, TOKEN, tempfile.mkdtemp(), port=0, rate=1000, bot=bot, public_url="sarco.example", card_dir=tempfile.mkdtemp())
        cls.port = cls.srv.server_address[1]; threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.tg.shutdown()
    def post(self, path, body, uid=4242):
        init = build_init_data({"auth_date": str(int(time.time())), "query_id": "q", "user": json.dumps({"id": uid, "first_name": "Aziz"})}, TOKEN)
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method="POST", data=json.dumps(body).encode(), headers={"Authorization": "tma " + init})
        with urllib.request.urlopen(req) as r: return json.loads(r.read())
    def test_send_to_chat_with_share_button_and_public_image(self):
        FakeTG.photos.clear()
        r = self.post("/api/greeting/share", {"to": "Madina", "relation": "friend", "style": "warm", "length": "short", "template": "aurora", "send": True})
        self.assertTrue(r["sent"]); self.assertTrue(r["url"].startswith("https://sarco.example/card/") and r["url"].endswith(".png"))
        ctype, raw = FakeTG.photos[-1]; self.assertIn("multipart/form-data", ctype)
        self.assertIn(b'name="chat_id"\r\n\r\n4242', raw)                       # goes to the user's own chat
        self.assertIn(b"\x89PNG", raw)                                          # real PNG uploaded
        self.assertIn(b"t.me/share/url?url=https%3A%2F%2Fsarco.example%2Fcard%2F", raw)   # 'share with a friend' button
        png = urllib.request.urlopen(f"http://127.0.0.1:{self.port}" + r["url"].split("sarco.example")[1]).read()
        self.assertTrue(png.startswith(b"\x89PNG"))                             # image is publicly fetchable (no login) for the share preview
    def test_share_without_send_does_not_message_chat(self):
        n = len(FakeTG.photos); r = self.post("/api/greeting/share", {"to": "Ali", "relation": "friend", "style": "warm", "length": "short"})
        self.assertFalse(r["sent"]); self.assertEqual(len(FakeTG.photos), n)
    def test_bad_name_and_unknown_card_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as c: self.post("/api/greeting/share", {"to": "<b>", "send": True})
        self.assertEqual(c.exception.code, 422)
        with self.assertRaises(urllib.error.HTTPError) as c: urllib.request.urlopen(f"http://127.0.0.1:{self.port}/card/AAAAAAAAAAAAAAAAAAAAAA.png")
        self.assertEqual(c.exception.code, 404)
    def test_store_expires(self):
        st = CardStore(tempfile.mkdtemp(), ttl=0); tok = st.put(b"\x89PNGdata"); time.sleep(.01); self.assertIsNone(st.get(tok))
if __name__ == "__main__": unittest.main()
