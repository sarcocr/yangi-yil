import json, os, re, tempfile, threading, unittest
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
os.environ["REQUIRED_CHANNEL"] = ""; os.environ["MM_VIDEO"] = "0"
from PIL import Image
from sarco.bot import Bot
from sarco.service import Service
from sarco.timeutil import TASHKENT
from sarco.channel import checks, designs, spell, texts
from sarco.channel.countdown import render_countdown
from sarco.channel import manager as M
Q = str(Path(__file__).parent.parent / "data" / "questions.json")
ADMIN, USER, CH = 1000, 77, "@yangiyil_tabrigi2027"

class Fake(BaseHTTPRequestHandler):
    sent = []; fail_channel = 0
    def log_message(self, *a): pass
    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"])); method = self.path.rsplit("/", 1)[1]
        if "multipart" in self.headers.get("Content-Type", ""):
            g = lambda n: (re.search(rb'name="%s"\r\n\r\n(.*?)\r\n--' % n.encode(), raw, re.S) or [None, b""])[1].decode()
            body = {"chat_id": int(g("chat_id")) if g("chat_id").lstrip("-").isdigit() else g("chat_id"), "caption": g("caption"), "reply_markup": json.loads(g("reply_markup") or "null"), "bytes": len(raw)}
        else: body = json.loads(raw)
        if Fake.fail_channel and body.get("chat_id") == CH and method.startswith("send"): self.send_response(Fake.fail_channel); self.end_headers(); self.wfile.write(b'{"ok":false}'); return
        Fake.sent.append((method, body)); res = {"message_id": 100 + len(Fake.sent)}
        if method == "sendPoll": res["poll"] = {"id": "poll%d" % len(Fake.sent)}
        if method == "getChatMemberCount": res = 1234
        out = json.dumps({"ok": True, "result": res}).encode(); self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)

T0 = datetime(2026, 12, 8, 7, 0, tzinfo=TASHKENT)        # 09:00 slotdan 2 soat oldin; Yangi yilgacha 23 kun
def cb(uid, data, chat=None, mid=9, cid="c1"): return {"update_id": 1, "callback_query": {"id": cid, "from": {"id": uid, "first_name": "X"}, "message": {"message_id": mid, "chat": {"id": chat or uid}}, "data": data}}
def msg(uid, text): return {"update_id": 1, "message": {"message_id": 1, "chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "U"}, "text": text}}

class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.srv = HTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()
    def setUp(self):
        Fake.sent.clear(); Fake.fail_channel = 0; os.environ["MM_MEDIA_DIR"] = tempfile.mkdtemp(); os.environ.pop("MM_AUTO", None)
        self.svc = Service(":memory:", Q, admin_ids=[ADMIN]); self.bot = Bot("T", self.svc, "app.example.com", f"http://127.0.0.1:{self.srv.server_address[1]}")
        self.now = T0; self.bot.clock = lambda: self.now; self.bot.username = "sarco_bot"; self.mm = self.bot.mm
    def calls(self, m, chat=None): return [b for x, b in Fake.sent if x == m and (chat is None or b.get("chat_id") == chat)]
    def at(self, h, mi=0, day=8): self.now = datetime(2026, 12, day, h, mi, tzinfo=TASHKENT); return self.now
    def post(self, slot=0, day="2026-12-08"): return self.mm._1("SELECT * FROM mm_posts WHERE for_date=? AND slot=?", day, slot)

class ContentTests(unittest.TestCase):
    def test_bank_has_no_spelling_problems(self):
        bad = []
        for k, pool in texts.POOLS.items():
            for t in pool: bad += [(k, t[:30], p) for p in spell.check(t)]
        for t in texts.COUNTDOWN + list(texts.COUNTDOWN_SPECIAL.values()): bad += [(t[:30], p) for p in spell.check(t.replace("{n}", "12"))]
        for q in texts.QUIZ: bad += [(q["q"][:30], p) for p in spell.check(q["q"] + "\n" + q["e"])]
        for t in M.CTA + list(texts.TAGS.values()) + texts.NEWYEAR: bad += [(t[:30], p) for p in spell.check(t)]
        self.assertEqual(bad, [])
    def test_spell_checker_catches_typos(self):
        for t, frag in (("Bayrom muborak!", "bayram"), ("Yangi yil  muborak", "bo‘shliq"), ("Dostlar, tabriklaymiz", "do‘st"), ("Yangiyil keldi!", "ikki so‘z"), ("Salom  Привет mir", ""), ("Yaxshi yil yil boʻlsin", "takrorlangan")):
            self.assertTrue(any(frag in p for p in spell.check(t)), t)
        self.assertEqual(spell.normalize("Yangi yil o'tdi, g'oya  ma'no"), "Yangi yil o‘tdi, g‘oya ma’no")
    def test_repetition_detection(self):
        a = "Yangi yilda sog‘lik, baxt va omad tilaymiz sizga hamisha!"
        self.assertGreaterEqual(checks.similarity(a, a), .99); self.assertGreaterEqual(checks.similarity(a, a.replace("hamisha", "doim")), .6); self.assertLess(checks.similarity(a, texts.FACT[0]), .3)
        errs, _ = checks.run(dict(kind="wish", text=a, design="x", for_date="2026-12-08"), 24, [a], None); self.assertTrue(any("takror" in e for e in errs))
    def test_date_and_topic_checks(self):
        ok = dict(kind="countdown", text="🎄 Yangi yilgacha 23 kun qoldi!", design=None, for_date="2026-12-08"); self.assertEqual(checks.run(ok, 23, [], None)[0], [])
        self.assertTrue(any("sana" in e for e in checks.run(ok, 25, [], None)[0]))
        self.assertTrue(any("sana" in e for e in checks.run(dict(ok, kind="wish", text="Yangi yilga 23 kun qoldi"), 23, [], None)[0]))
        self.assertTrue(any("mavzu" in e for e in checks.run(dict(kind="wish", text="Bugun aksiya: arzon telefonlar sotiladi.", design=None, for_date="x"), 24, [], None)[0]))
        self.assertTrue(any("taqiqlangan" in e for e in checks.run(dict(kind="wish", text="Yangi yil bonusi: https://x.uz", design=None, for_date="x"), 24, [], None)[0]))
    def test_countdown_images_for_every_number(self):
        for n in (25, 10, 9, 3, 1):
            im = render_countdown(n); self.assertEqual(im.size, (1254, 1254))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.jpg"); render_countdown(23).save(p, "JPEG"); self.assertEqual(checks.check_image(p), [])
            Image.new("RGB", (400, 400), (255, 0, 0)).save(os.path.join(d, "b.jpg")); self.assertTrue(checks.check_image(os.path.join(d, "b.jpg")))
    def test_whole_bank_fits_on_cards_without_cutting(self):
        from sarco.channel import premium
        for kind in ("wish", "fact", "quote", "tip"):
            for i, t in enumerate(texts.POOLS[kind]):
                hook, rest = t.split("\n", 1) if kind in ("fact", "tip") and "\n" in t else ("", t); ok = False
                for fmt in ("square", "portrait"):
                    try: designs.card_image(dict(kind=kind, template=premium.THEME_ORDER[i % 6], style=premium.DECORS[i % 3], fmt=fmt, head="Tabriklaymiz", title="Yangi yil muborak", hook=hook, body=rest, seed=i)); ok = True; break
                    except ValueError: pass
                self.assertTrue(ok, t)
    def test_every_theme_and_decor_renders(self):
        from sarco.channel import premium
        for th in premium.THEME_ORDER:
            for dc in premium.DECORS: self.assertEqual(designs.card_image(dict(kind="wish", template=th, style=dc, fmt="portrait", head="X", title="Y", body="Yangi yil muborak!", seed=1)).size, (1080, 1350))
    def test_old_style_params_still_render(self):
        im = designs.card_image(dict(template="midnight_gold", style="festive", fmt="square", head="BILASIZMI?", title="Qiziqarli fakt", body="Yangi yil — yangi umid.", seed=3)); self.assertEqual(im.size, (1080, 1080))
    def test_gif_is_animated_and_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = designs.render_gif(dict(kind="gif", template="aurora", style="garland", fmt="portrait", head="Tabriklaymiz", title="Bayram muborak", body=texts.WISH[0], seed=3), os.path.join(d, "a.gif"))
            self.assertGreaterEqual(Image.open(p).n_frames, 8); self.assertEqual(checks.check_image(p, "animation"), [])
    @unittest.skipUnless(designs.has_ffmpeg(), "ffmpeg yo'q")
    def test_video_is_valid_mp4(self):
        with tempfile.TemporaryDirectory() as d:
            p = designs.render_video(dict(kind="video", template="midnight", style="moon", fmt="portrait", head="Tabriklaymiz", title="Bayram muborak", body=texts.WISH[1], seed=3), os.path.join(d, "a.mp4"), secs=2)
            self.assertEqual(checks.check_image(p, "video"), []); self.assertEqual(open(p, "rb").read()[4:8], b"ftyp")

class PlanTests(Base):
    def test_plan_creates_four_slots_a_day_and_is_idempotent(self):
        self.assertEqual(self.mm.plan(T0), 12); self.assertEqual(self.mm.plan(T0), 0)
        rows = self.mm._q("SELECT * FROM mm_posts WHERE for_date='2026-12-08' ORDER BY slot"); self.assertEqual([self.mm._dt(r["slot_at"]).astimezone(TASHKENT).strftime("%H:%M") for r in rows], ["09:00", "13:00", "18:00", "21:00"])
        self.assertEqual(rows[0]["kind"], "countdown"); self.assertIn(rows[1]["kind"], ("fact", "quiz", "tip", "quote")); self.assertEqual(rows[2]["kind"], "wish"); self.assertNotIn(rows[3]["kind"], ("countdown", "video"))
        for d in ("2026-12-08", "2026-12-09", "2026-12-10"): ks = [r["kind"] for r in self.mm._q("SELECT kind FROM mm_posts WHERE for_date=?", d)]; self.assertEqual(len(ks), len(set(ks)), ks)
    def test_past_slots_are_skipped_and_campaign_end_respected(self):
        self.assertEqual(self.mm.plan(datetime(2026, 12, 8, 19, 0, tzinfo=TASHKENT)) , 2 + 8 + 0)   # 18:00 (hali 3 soat ichida) va 21:00 + keyingi 2 kun
        self.mm.end = datetime(2026, 12, 8).date(); self.mm.db.execute("DELETE FROM mm_posts"); self.assertEqual(self.mm.plan(datetime(2026, 12, 8, 6, 0, tzinfo=TASHKENT)), 4)
    def test_new_year_day_and_after(self):
        self.assertEqual(self.mm.choose_kind(datetime(2027, 1, 1).date(), 0), "newyear"); self.assertEqual(self.mm.choose_kind(datetime(2026, 12, 30).date(), 0), "countdown"); self.assertEqual(self.mm.days_left(datetime(2026, 12, 30).date()), 1); self.assertEqual(self.mm.choose_kind(datetime(2026, 12, 31).date(), 0), "newyear"); self.assertEqual(self.mm.choose_kind(datetime(2027, 1, 2).date(), 0), "quote")
        self.assertEqual(self.mm.days_left(datetime(2026, 12, 8).date()), 23)
    def test_plan_text_lists_posts(self):
        t = self.mm.plan_text(); self.assertIn("Sanoq", t); self.assertIn("Tabrik", t); self.assertIn("09:00", t)

class FlowTests(Base):
    def prepared(self):
        self.mm.tick(self.at(7)); return self.post()
    def test_preview_goes_to_admin_only_and_nothing_is_posted_without_approval(self):
        r = self.prepared(); self.assertEqual(r["status"], "pending"); self.assertEqual(self.calls("sendPhoto", ADMIN)[0]["caption"].count("23 kun"), 1)
        ctrl = self.calls("sendMessage", ADMIN)[-1]; kb = json.dumps(ctrl["reply_markup"]); self.assertIn(f"mm:ok:{r['id']}", kb); self.assertIn(f"mm:no:{r['id']}", kb); self.assertIn(f"mm:re:{r['id']}", kb); self.assertIn("toza", ctrl["text"])
        self.mm.tick(self.at(9, 5)); self.assertEqual(self.calls("sendPhoto", CH), []); self.assertEqual(self.post()["status"], "pending")
    def test_approve_then_post_goes_to_channel_at_slot_time(self):
        r = self.prepared(); self.bot.handle(cb(ADMIN, f"mm:ok:{r['id']}")); self.assertEqual(self.post()["status"], "approved")
        self.mm.tick(self.at(8, 30)); self.assertEqual(self.calls("sendPhoto", CH), [])            # vaqti hali kelmagan
        self.mm.tick(self.at(9, 0)); ph = self.calls("sendPhoto", CH); self.assertEqual(len(ph), 1)
        self.assertIn("23 kun", ph[0]["caption"]); self.assertIn("#yangiyil2027", ph[0]["caption"]); kb = json.dumps(ph[0]["reply_markup"]); self.assertIn("mm:l:", kb); self.assertIn("t.me/sarco_bot?start=ch", kb)
        p = self.post(); self.assertEqual(p["status"], "posted"); self.assertTrue(p["channel_msg_id"]); self.mm.tick(self.at(9, 1)); self.assertEqual(len(self.calls("sendPhoto", CH)), 1)   # ikkinchi marta yuborilmaydi
    def test_post_now_reject_and_regenerate(self):
        r = self.prepared(); self.bot.handle(cb(ADMIN, f"mm:re:{r['id']}")); p = self.post(); self.assertEqual(p["status"], "pending"); self.assertGreater(p["tries"], r["tries"]); self.assertEqual(len(self.calls("sendPhoto", ADMIN)), 2)
        self.bot.handle(cb(ADMIN, f"mm:now:{r['id']}")); self.assertEqual(self.post()["status"], "posted"); self.assertEqual(len(self.calls("sendPhoto", CH)), 1)
        self.bot.handle(cb(ADMIN, f"mm:no:{r['id']}")); self.assertEqual(self.post()["status"], "posted"); self.assertTrue(self.calls("answerCallbackQuery")[-1]["show_alert"])     # joylangan postni bekor qilib bo'lmaydi
        self.mm.tick(self.at(11, 5)); r2 = self.post(1); self.assertEqual(r2["status"], "pending"); self.bot.handle(cb(ADMIN, f"mm:no:{r2['id']}")); self.assertEqual(self.post(1)["status"], "rejected")
        self.mm.tick(self.at(13, 5)); self.assertEqual(self.calls("sendPoll", CH) + self.calls("sendPhoto", CH)[1:], [])
    def test_non_admin_cannot_control_posts(self):
        r = self.prepared(); Fake.sent.clear(); self.bot.handle(cb(USER, f"mm:now:{r['id']}")); self.assertEqual(self.post()["status"], "pending"); self.assertEqual(self.calls("answerCallbackQuery")[0]["text"], "⛔"); self.assertEqual(self.calls("sendPhoto", CH), [])
    def test_unapproved_post_expires_and_admin_is_told(self):
        self.prepared(); Fake.sent.clear(); self.mm.tick(self.at(12, 30)); self.assertEqual(self.post()["status"], "expired"); self.assertTrue(any("o‘tkazib yuborildi" in b["text"] for b in self.calls("sendMessage", ADMIN)))
    def test_auto_mode_posts_clean_posts_without_asking(self):
        self.bot.handle(msg(ADMIN, "/auto on")); self.assertIn("AVTOMATIK", self.calls("sendMessage", ADMIN)[-1]["text"]); Fake.sent.clear()
        self.mm.tick(self.at(7)); self.assertEqual(self.post()["status"], "approved"); self.assertEqual(self.calls("sendPhoto", ADMIN), []); self.mm.tick(self.at(9)); self.assertEqual(len(self.calls("sendPhoto", CH)), 1); self.assertEqual(self.post()["status"], "posted")
        self.bot.handle(msg(ADMIN, "/auto off")); self.assertIn("TASDIQLASH", self.calls("sendMessage", ADMIN)[-1]["text"])
    def test_failed_qa_is_never_posted_even_in_auto_mode(self):
        self.mm.set_kv("auto", 1); orig = texts.COUNTDOWN[:]; texts.COUNTDOWN[:] = ["🎄 Yangi yilgacha 99 kun qoldi!"]
        try: self.mm.tick(self.at(7))
        finally: texts.COUNTDOWN[:] = orig
        p = self.post(); self.assertEqual(p["status"], "error"); self.assertIn("sana", p["errors"]); self.mm.tick(self.at(9)); self.assertEqual(self.calls("sendPhoto", CH), [])
        self.assertIn("❌", self.calls("sendMessage", ADMIN)[-1]["text"]); self.assertNotIn("mm:ok", json.dumps(self.calls("sendMessage", ADMIN)[-1]["reply_markup"]))
    def test_pause_and_resume(self):
        r = self.prepared(); self.bot.handle(cb(ADMIN, f"mm:ok:{r['id']}")); self.bot.handle(msg(ADMIN, "/pause")); self.mm.tick(self.at(9, 1)); self.assertEqual(self.calls("sendPhoto", CH), [])
        self.bot.handle(msg(ADMIN, "/resume")); self.mm.tick(self.at(9, 2)); self.assertEqual(len(self.calls("sendPhoto", CH)), 1)
    def test_paused_old_post_is_not_posted_late(self):
        r = self.prepared(); self.bot.handle(cb(ADMIN, f"mm:ok:{r['id']}")); self.mm.set_kv("paused", 1); self.mm.tick(self.at(15)); self.mm.set_kv("paused", 0); self.mm.tick(self.at(15, 1)); self.assertEqual(self.calls("sendPhoto", CH), []); self.assertEqual(self.post()["status"], "expired")
    def test_publish_failure_is_reported_and_can_be_retried(self):
        r = self.prepared(); self.bot.handle(cb(ADMIN, f"mm:ok:{r['id']}")); Fake.fail_channel = 403; Fake.sent.clear(); self.mm.tick(self.at(9))
        p = self.post(); self.assertEqual(p["status"], "error"); t = self.calls("sendMessage", ADMIN)[-1]; self.assertIn("admin qiling", t["text"]); self.assertIn("mm:now:", json.dumps(t["reply_markup"]))
        Fake.fail_channel = 0; self.bot.handle(cb(ADMIN, f"mm:now:{r['id']}")); self.assertEqual(self.post()["status"], "posted"); self.assertEqual(len(self.calls("sendPhoto", CH)), 1)
    def test_missing_media_file_is_rebuilt_from_params(self):
        r = self.prepared(); self.bot.handle(cb(ADMIN, f"mm:ok:{r['id']}")); import shutil; shutil.rmtree(self.mm.media_dir); self.mm.tick(self.at(9)); self.assertEqual(self.post()["status"], "posted")
    def test_nothing_happens_without_admins_unless_auto(self):
        self.svc.admins.clear(); self.mm.tick(self.at(7)); self.assertEqual(self.post()["status"], "planned"); self.assertEqual(Fake.sent and [m for m, b in Fake.sent if m.startswith("send")], [])

class OtherKindsTests(Base):
    def run_kind(self, slot, kind, h):
        self.mm.plan(T0); self.mm.db.execute("UPDATE mm_posts SET kind=? WHERE for_date='2026-12-08' AND slot=?", (kind, slot)); self.mm.tick(self.at(h)); return self.post(slot)
    def test_every_kind_is_generated_and_passes_checks(self):
        for slot, kind in ((1, "fact"), (1, "quote"), (1, "tip"), (2, "wish"), (3, "gif"), (1, "quiz")):
            self.mm.db.execute("DELETE FROM mm_posts"); r = self.run_kind(slot, kind, 9 + slot * 4 if slot > 1 else 11)
            self.assertEqual((r["status"], json.loads(r["errors"])), ("pending", []), kind); self.assertTrue(r["text"])
    def test_quiz_is_sent_as_a_quiz_poll_and_votes_are_counted(self):
        r = self.run_kind(1, "quiz", 11); self.bot.handle(cb(ADMIN, f"mm:now:{r['id']}")); poll = self.calls("sendPoll", CH)[0]
        q = texts.QUIZ[json.loads(r["params"])["i"]]; self.assertEqual((poll["type"], poll["correct_option_id"], poll["question"]), ("quiz", q["a"], q["q"])); self.assertEqual([o["text"] for o in poll["options"]], q["o"])
        pid = self.post(1)["poll_id"]; self.bot.handle({"update_id": 2, "poll": {"id": pid, "total_voter_count": 17}}); self.assertEqual(self.post(1)["votes"], 17)
    def test_gif_post_is_sent_as_animation(self):
        r = self.run_kind(3, "gif", 19); self.bot.handle(cb(ADMIN, f"mm:now:{r['id']}")); self.assertEqual(len(self.calls("sendAnimation", CH)), 1); self.assertEqual(len(self.calls("sendPhoto", CH)), 0)
    @unittest.skipUnless(designs.has_ffmpeg(), "ffmpeg yo'q")
    def test_video_post(self):
        self.mm.video_on = True; r = self.run_kind(3, "video", 19); self.assertEqual(r["media_kind"], "video"); self.bot.handle(cb(ADMIN, f"mm:now:{r['id']}")); self.assertEqual(len(self.calls("sendVideo", CH)), 1)
    def test_video_falls_back_to_gif_when_ffmpeg_fails(self):
        orig = designs.render_video; designs.render_video = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("ffmpeg yo'q"))
        try: r = self.run_kind(3, "video", 19)
        finally: designs.render_video = orig
        self.assertEqual((r["status"], r["media_kind"]), ("pending", "animation"))
    def test_consecutive_posts_differ_in_text_and_design(self):
        seen_t, seen_d = set(), []
        for day in range(8, 14):
            for slot, kind in ((1, "fact"), (2, "wish")):
                self.mm.plan(datetime(2026, 12, day, 6, 0, tzinfo=TASHKENT)); self.mm.db.execute("UPDATE mm_posts SET kind=? WHERE for_date=? AND slot=?", (kind, f"2026-12-{day:02d}", slot))
                r = self.mm._1("SELECT id FROM mm_posts WHERE for_date=? AND slot=?", f"2026-12-{day:02d}", slot); self.assertEqual(self.mm.prepare(r["id"], to=ADMIN), "pending"); p = self.mm._post(r["id"]); self.assertNotIn(p["text"], seen_t); seen_t.add(p["text"]); seen_d.append(p["design"])
        self.assertGreaterEqual(len(set(seen_d)), 10)
    def test_caption_fits_telegram_limit_and_is_spelled_right(self):
        for kind in ("wish", "fact", "quote", "tip", "gif", "video", "countdown", "newyear"):
            for body in texts.POOLS.get(kind, ["🎄 Yangi yilgacha 23 kun qoldi!"]):
                row = {"id": 5, "kind": kind, "text": body}; c = self.mm.caption(row); self.assertLessEqual(len(c), 1000); self.assertEqual(spell.check(c), [], c)

class CommandAndStatsTests(Base):
    def test_commands_are_admin_only(self):
        for c in ("/pause", "/resume", "/stats", "/preview", "/plan", "/auto on"): Fake.sent.clear(); self.bot.handle(msg(USER, c)); self.assertEqual([m for m, b in Fake.sent if m == "sendMessage" and "Kanal" in b.get("text", "")], [], c)
        self.assertEqual(self.mm.kv("paused"), "")
    def test_preview_builds_next_post_on_demand(self):
        self.at(8); self.bot.handle(msg(ADMIN, "/preview")); self.assertEqual(len(self.calls("sendPhoto", ADMIN)), 1); self.assertEqual(self.post()["status"], "pending"); self.assertIn("mm:ok", json.dumps(self.calls("sendMessage", ADMIN)[-1]["reply_markup"]))
        Fake.sent.clear(); self.bot.handle(msg(ADMIN, "/preview")); self.assertEqual(len(self.calls("sendPhoto", ADMIN)), 1)      # qayta tayyorlanmaydi, o'sha post ko'rsatiladi
    def test_plan_and_stats_commands(self):
        self.at(8); self.bot.handle(msg(ADMIN, "/plan")); self.assertIn("Sanoq", self.calls("sendMessage", ADMIN)[-1]["text"])
        self.bot.handle(msg(ADMIN, "/stats")); s = self.calls("sendMessage", ADMIN)[-1]["text"]; self.assertIn("A’zolar: 1234", s); self.assertIn("tasdiqlash", s); self.assertIn("Ko‘rishlar", s)
    def test_likes_count_once_per_person_update_button_and_do_not_create_users(self):
        r = self.run_posted(); before = self.svc._1("SELECT COUNT(*) c FROM users")["c"]; Fake.sent.clear()
        self.bot.handle(cb(USER, f"mm:l:{r['id']}", chat=-100, mid=5, cid="a")); self.assertEqual(self.mm._post(r["id"])["likes"], 1); self.assertEqual(self.calls("answerCallbackQuery")[0]["text"], "🎄 Rahmat!")
        e = self.calls("editMessageReplyMarkup")[0]; self.assertEqual((e["chat_id"], e["message_id"]), (CH, r["channel_msg_id"])); self.assertIn("Yoqdi · 1", json.dumps(e["reply_markup"], ensure_ascii=False))
        self.bot.handle(cb(USER, f"mm:l:{r['id']}", chat=-100, cid="b")); self.assertEqual(self.mm._post(r["id"])["likes"], 1); self.assertIn("allaqachon", self.calls("answerCallbackQuery")[-1]["text"])
        self.bot.handle(cb(USER + 1, f"mm:l:{r['id']}", chat=-100, cid="c")); self.assertEqual(self.mm._post(r["id"])["likes"], 2); self.assertEqual(self.svc._1("SELECT COUNT(*) c FROM users")["c"], before)
    def run_posted(self):
        self.mm.tick(self.at(7)); r = self.post(); self.bot.handle(cb(ADMIN, f"mm:now:{r['id']}")); return self.post()
    def test_strategy_prefers_kinds_with_more_engagement(self):
        for i, (k, e) in enumerate([("wish", 30)] * 3 + [("fact", 10)] * 3 + [("tip", 2)] * 3):
            self.mm.db.execute("INSERT INTO mm_posts(for_date,slot,slot_at,kind,status,likes,created_at) VALUES(?,?,?,?,?,?,?)", (f"2026-11-{i + 1:02d}", 0, "2026-11-01T00:00:00+00:00", k, "posted", e, "x"))
        w = self.mm.weights(); self.assertGreater(w["wish"], w["fact"]); self.assertGreater(w["fact"], w["tip"]); self.assertLessEqual(max(w.values()), 1.8); self.assertGreaterEqual(min(w.values()), .6)
        self.mm.db.execute("UPDATE mm_posts SET likes=0"); self.assertEqual(set(self.mm.weights().values()), {1.0})
        self.bot.handle(msg(ADMIN, "/stats")); self.assertIn("🎯", self.calls("sendMessage", ADMIN)[-1]["text"])
    def test_member_snapshots_and_growth(self):
        self.mm.db.execute("INSERT INTO mm_members(day,n) VALUES('2026-12-07',1200),('2026-12-01',1000)"); self.at(8); self.bot.handle(msg(ADMIN, "/stats")); s = self.calls("sendMessage", ADMIN)[-1]["text"]; self.assertIn("24 soat: +34", s); self.assertIn("7 kun: +234", s)

class ConfigTests(unittest.TestCase):
    def test_times_parsing(self): self.assertEqual(M.parse_times("21:00, 9:30;x;25:00"), [(9, 30), (21, 0)]); self.assertEqual(M.parse_times(""), [(9, 0), (13, 0), (18, 0), (21, 0)])

if __name__ == "__main__": unittest.main()
