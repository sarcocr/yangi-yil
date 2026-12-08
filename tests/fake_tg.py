"""Tiny fake Telegram Bot API for tests: records every call, answers with message ids, understands multipart uploads."""
import json, re, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

class FakeTG(BaseHTTPRequestHandler):
    sent = []; fail403 = set(); counter = 0; inline = False
    def log_message(self, *a): pass
    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"])); method = self.path.rsplit("/", 1)[1]
        if "multipart" in self.headers.get("Content-Type", ""):
            body = {m[0].decode(): m[1].decode() for m in re.findall(rb'name="(\w+)"\r\n\r\n(.*?)\r\n--', raw, re.S)}
            if "reply_markup" in body: body["reply_markup"] = json.loads(body["reply_markup"])
            body["_bytes"] = len(raw); body["_png"] = b"\x89PNG" in raw; body["_jpg"] = b"\xff\xd8" in raw
        else: body = json.loads(raw or b"{}")
        cid = body.get("chat_id")
        if method in ("sendMessage", "sendPhoto", "sendDocument") and str(cid) in {str(x) for x in FakeTG.fail403}:
            self.send_response(403); self.end_headers(); self.wfile.write(b'{"ok":false}'); return
        FakeTG.counter += 1; FakeTG.sent.append((method, body))
        res = {"message_id": FakeTG.counter, "photo": [{"file_id": "x"}]}
        if method == "getMe": res = {"username": "SarcoBot", "supports_inline_queries": FakeTG.inline}
        if method == "savePreparedInlineMessage": res = {"id": "prep123"}
        out = json.dumps({"ok": True, "result": res}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)

def start():
    srv = HTTPServer(("127.0.0.1", 0), FakeTG); threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
