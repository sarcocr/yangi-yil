import os; os.environ["REQUIRED_CHANNEL"] = ""   # old tests run without the forced-subscription gate (see test_gate_admin.py)
import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fake_tg import FakeTG, start
from sarco.service import Service
from sarco.bot import Bot
from sarco import wishes as W
from sarco.cards.render import TEMPLATE_ORDER
Q = str(pathlib.Path(__file__).resolve().parent.parent / "data" / "questions.json")

class CardFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.srv = start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()
    def setUp(self):
        FakeTG.sent.clear(); FakeTG.fail403.clear(); self.svc = Service(":memory:", Q); self.mk()
        self.bot.handle({"update_id": 1, "message": self.msg("/start")}); self.tap("L:uz", raw=True); FakeTG.sent.clear()
    def mk(self):
        self.bot = Bot("T", self.svc, "my-app.example", f"http://127.0.0.1:{self.srv.server_address[1]}"); self.bot.flow.min_gap = 0
    def msg(self, text, uid=7): return {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "Ali", "language_code": "uz"}, "text": text}
    def say(self, text, uid=7): self.bot.handle({"update_id": 2, "message": self.msg(text, uid)})
    def tap(self, data, uid=7, raw=False, mid=1):
        self.bot.handle({"update_id": 3, "callback_query": {"id": "c", "from": {"id": uid, "first_name": "Ali"}, "message": {"chat": {"id": uid}, "message_id": mid}, "data": data if raw else "cf:" + data}})
    def calls(self, m): return [b for x, b in FakeTG.sent if x == m]
    def last_kb(self):
        for m, b in reversed(FakeTG.sent):
            if m in ("sendMessage", "sendPhoto") and b.get("reply_markup"): return b["reply_markup"]["inline_keyboard"]
    def labels(self): return [x["text"] for r in self.last_kb() for x in r]

    def full_flow(self):
        self.tap("new"); self.say("Sardor"); self.tap("r:mother"); self.tap("d:6"); self.tap("w:2"); self.tap("f:3")

    def test_whole_flow_inside_the_chat(self):
        self.tap("new"); self.assertIn("Tabriknoma kimga?", self.calls("sendMessage")[-1]["text"])
        self.say("Sardor"); self.assertIn("senga kim bo‘ladi", self.calls("sendMessage")[-1]["text"]); self.assertIn("💐 Onamga", self.labels())
        self.tap("r:mother"); ph = self.calls("sendPhoto")[-1]; self.assertTrue(ph["_jpg"]); self.assertIn("dizaynni tanla", ph["caption"])
        self.assertEqual([b["text"] for r in ph["reply_markup"]["inline_keyboard"][:3] for b in r], [str(i) for i in range(1, 13)])
        self.tap("d:6"); t = self.calls("sendMessage")[-1]["text"]; self.assertIn("tilakni tanla", t); self.assertIn("<b>1.</b> Onajonim", t); self.assertEqual(len(self.last_kb()[0]), 5)
        self.assertTrue(any("Kimga: Onamga" in x for x in self.labels())); self.assertIn("📝 Imzo qo‘shish", self.labels()); self.assertIn("🔄 Boshqa tilaklar", self.labels())
        self.tap("w:2"); ph = self.calls("sendPhoto")[-1]; self.assertIn("shriftini tanla", ph["caption"]); self.assertEqual([x["text"] for x in ph["reply_markup"]["inline_keyboard"][0]], ["1 · Klassik", "2 · Qo‘lyozma", "3 · Bayram"])
        self.tap("f:2"); fin = self.calls("sendPhoto")[-1]; self.assertTrue(fin["_jpg"]); self.assertIn("Yangi yil tabrigi", fin["caption"]); self.assertIn("t.me/SarcoBot", fin["caption"])
        lab = self.labels(); self.assertEqual(lab, ["📤 Yuborish", "🔄 Boshqa tilak", "✏️ O‘zgartirish", "🎁 Yangi tabrik", "📥 Rasmni yuklash"])
        self.assertTrue(self.last_kb()[0][0]["url"].startswith("https://t.me/share/url?url="))
        self.assertEqual(self.svc.draft_get(self.svc.login({"id": 7, "first_name": "Ali"}))["design"], TEMPLATE_ORDER[5])

    def test_send_button_uses_inline_mode_when_enabled(self):
        import tempfile
        from sarco.server import CardStore
        FakeTG.inline = True
        try:
            self.mk(); self.bot.cards = CardStore(tempfile.mkdtemp()); self.full_flow()
            q = self.last_kb()[0][0]["switch_inline_query"]; self.assertTrue(q.startswith("c_"))
            self.bot.handle({"update_id": 9, "inline_query": {"id": "iq", "from": {"id": 7, "first_name": "Ali"}, "query": q, "offset": ""}})
            r = self.calls("answerInlineQuery")[-1]["results"][0]; self.assertTrue(r["photo_url"].endswith(".jpg")); self.assertIn("o‘z tabrigingizni", r["reply_markup"]["inline_keyboard"][0][0]["text"])
            self.assertEqual(r["reply_markup"]["inline_keyboard"][0][0]["url"], "https://t.me/SarcoBot")
        finally: FakeTG.inline = False

    def test_menu_button_and_command_start_builder(self):
        self.tap("new"); self.assertEqual(len(self.calls("sendMessage")), 1)
        FakeTG.sent.clear(); self.say("/tabrik"); self.assertIn("Tabriknoma kimga?", self.calls("sendMessage")[-1]["text"])

    def test_bad_name_keeps_waiting_and_apostrophe_is_ok(self):
        self.tap("new"); self.say("<b>x</b>"); self.assertIn("1–24", self.calls("sendMessage")[-1]["text"]); self.say("x" * 30); self.assertIn("1–24", self.calls("sendMessage")[-1]["text"])
        self.say("G'ayrat"); self.assertIn("G‘ayrat", self.calls("sendMessage")[-1]["text"])   # accepted; typographic apostrophe shown in the 'who is it' step

    def test_stale_and_foreign_buttons_are_rejected(self):
        self.tap("d:3"); self.assertTrue(self.calls("answerCallbackQuery")[-1].get("text"))        # no draft at all
        self.tap("new"); self.say("Ali"); FakeTG.sent.clear(); self.tap("f:1"); self.assertEqual(self.calls("sendPhoto"), [])  # font button while at the 'who' step
        self.tap("d:99"); self.assertEqual(self.calls("sendPhoto"), [])
        self.tap("r:hacker"); self.assertEqual(self.calls("sendPhoto"), [])

    def test_more_wishes_cycles_and_own_wish_and_signature(self):
        self.tap("new"); self.say("Madina"); self.tap("r:friend"); self.tap("d:2")
        p1 = self.calls("sendMessage")[-1]["text"]; self.tap("wmore"); p2 = self.calls("sendMessage")[-1]["text"]; self.assertNotEqual(p1, p2)
        self.tap("wmore"); self.assertEqual(self.calls("sendMessage")[-1]["text"], p1)                    # wraps around
        self.tap("sig"); self.say("-" * 1 + "A" * 30); self.assertIn("24", self.calls("sendMessage")[-1]["text"])
        self.say("Aziz"); self.assertIn("Imzo: Aziz", self.labels()[-2])
        self.tap("wown"); self.say(""); self.say("Ko‘p yashang!"); self.assertIn("shriftini tanla", self.calls("sendPhoto")[-1]["caption"])
        u = self.svc.login({"id": 7, "first_name": "Ali"}); d = self.svc.draft_get(u); self.assertEqual((d["wish"], d["sig"]), ("Ko‘p yashang!", "Aziz"))

    def test_change_relation_from_wish_step_returns_to_wishes(self):
        self.tap("new"); self.say("Dilya"); self.tap("r:friend"); self.tap("d:1"); self.tap("wrel"); self.assertIn("kim bo‘ladi", self.calls("sendMessage")[-1]["text"])
        self.tap("r:father"); self.assertIn("<b>1.</b> Otajonim", self.calls("sendMessage")[-1]["text"])

    def test_back_cancel_and_edit(self):
        self.tap("new"); self.say("Ali"); self.tap("r:skip"); self.tap("back"); self.assertIn("kim bo‘ladi", self.calls("sendMessage")[-1]["text"])
        self.tap("cancel"); self.assertIn("Bekor qilindi", self.calls("sendMessage")[-1]["text"]); self.assertIsNone(self.svc.draft_get(self.svc.login({"id": 7, "first_name": "Ali"})))
        self.full_flow(); n_photos = len(self.calls("sendPhoto"))
        self.tap("edit"); self.assertIn("Nimani o‘zgartiramiz", self.calls("sendMessage")[-1]["text"]); self.tap("e:design"); self.tap("d:11")
        self.assertEqual(len(self.calls("sendPhoto")), n_photos + 2)                                       # sheet + the new final card (no walk through all steps again)
        self.assertTrue(self.calls("editMessageReplyMarkup"))                                              # old card keeps only its send button
        self.tap("edit"); self.tap("e:name"); self.say("Vali"); self.assertIn("Yangi yil tabrigi", self.calls("sendPhoto")[-1]["caption"])
        self.tap("edit"); self.tap("back"); self.assertEqual(self.svc.draft_get(self.svc.login({"id": 7, "first_name": "Ali"}))["step"], "final")   # back from the edit menu = keep the card

    def test_another_wish_and_download_file_from_final(self):
        self.full_flow(); self.tap("again"); self.assertIn("tilakni tanla", self.calls("sendMessage")[-1]["text"]); self.tap("w:1"); self.assertIn("Yangi yil tabrigi", self.calls("sendPhoto")[-1]["caption"])
        self.tap("file"); doc = self.calls("sendDocument")[-1]; self.assertTrue(doc["_png"])

    def test_draft_survives_restart(self):
        self.tap("new"); self.say("Zarina"); self.tap("r:love"); self.mk()                                  # "restart": new Bot object, same database
        self.tap("d:4"); self.assertIn("<b>1.</b> Jonim", self.calls("sendMessage")[-1]["text"])

    def test_command_while_typing_a_name_stops_waiting(self):
        self.tap("new"); self.say("/menu"); FakeTG.sent.clear(); self.say("hello there"); self.assertEqual(FakeTG.sent, [])

    def test_public_share_link_uses_card_store_when_available(self):
        import tempfile; from sarco.server import CardStore
        self.bot.cards = CardStore(tempfile.mkdtemp()); self.bot.web = "https://my-app.example"; self.full_flow()
        self.assertIn("url=https%3A%2F%2Fmy-app.example%2Fcard%2F", self.last_kb()[0][0]["url"])

    def test_throttle_blocks_rapid_renders(self):
        self.bot.flow.min_gap = 5; self.tap("new"); self.say("Ali"); FakeTG.sent.clear(); self.tap("r:friend"); self.assertEqual(self.calls("sendPhoto"), [])
        self.assertIn("Biroz kuting", self.calls("answerCallbackQuery")[-1]["text"])

    def test_russian_and_english_flow(self):
        for lang, word in (("ru", "Для кого"), ("en", "Who is the card for")):
            self.svc.settings(self.svc.login({"id": 7, "first_name": "Ali"}), lang=lang); FakeTG.sent.clear(); self.tap("new"); self.assertIn(word, self.calls("sendMessage")[-1]["text"])
            self.say("Anna"); self.tap("r:friend"); self.tap("d:1"); self.tap("w:1"); self.tap("f:1"); self.assertIn("Новогодн" if lang == "ru" else "New Year", self.calls("sendPhoto")[-1]["caption"])

    def test_every_wish_fits_one_card(self):
        self.assertTrue(all(len(t) <= 200 for v in W.UZ.values() for t in v)); self.assertTrue(all(len(v) % 5 == 0 and len(v) >= 10 for v in W.UZ.values()))
        self.assertEqual(set(W.UZ), set(W.RELATIONS))
if __name__ == "__main__": unittest.main()
