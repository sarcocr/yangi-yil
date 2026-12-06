import json, random, sys, time, unittest, pathlib
from datetime import datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from sarco import auth, i18n, letters, scoring
from sarco.timeutil import TASHKENT, new_year_unlock
from sarco.trees import TreeService, TreeError

TOKEN = "123:TEST"
QS = json.loads((i18n.ROOT / "data" / "questions.json").read_text(encoding="utf-8"))

class TestAuth(unittest.TestCase):
    def fields(self, age=0):
        return {"auth_date": str(int(time.time()) - age), "query_id": "q1",
                "user": json.dumps({"id": 42, "first_name": "Aziz", "language_code": "uz"})}
    def test_valid(self):
        u = auth.validate_init_data(auth.build_init_data(self.fields(), TOKEN), TOKEN)
        self.assertEqual(u["id"], 42)
    def test_tampered_user(self):
        d = auth.build_init_data(self.fields(), TOKEN).replace("42", "43")
        with self.assertRaises(auth.AuthError): auth.validate_init_data(d, TOKEN)
    def test_wrong_token(self):
        with self.assertRaises(auth.AuthError):
            auth.validate_init_data(auth.build_init_data(self.fields(), TOKEN), "999:OTHER")
    def test_expired(self):
        with self.assertRaises(auth.AuthError):
            auth.validate_init_data(auth.build_init_data(self.fields(age=100000), TOKEN), TOKEN)
    def test_missing_hash(self):
        with self.assertRaises(auth.AuthError): auth.validate_init_data("a=1", TOKEN)

class TestScoring(unittest.TestCase):
    def test_score(self):
        self.assertEqual(scoring.score([0,1,2,3]*2+[0,1], [0,1,2,3]*2+[0,1]), 10)
        self.assertEqual(scoring.score([0]*10, [1]*10), 0)
    def test_wrong_length(self):
        with self.assertRaises(ValueError): scoring.score([0]*10, [0]*9)
    def test_tiers(self):
        self.assertEqual([scoring.tier(p) for p in (10,9,8,7,6,5,4,0)],
                         ["top","top","upper","upper","lower","lower","gift_box","gift_box"])
    def test_rank_tiebreak_earliest_first(self):
        t0 = datetime(2026,12,6,tzinfo=timezone.utc)
        r = scoring.rank([{"score":7,"submitted_at":t0+timedelta(minutes=5),"n":"b"},
                          {"score":9,"submitted_at":t0+timedelta(minutes=9),"n":"c"},
                          {"score":7,"submitted_at":t0,"n":"a"}])
        self.assertEqual([x["n"] for x in r], ["c","a","b"])
        self.assertEqual([x["place"] for x in r], [1,2,3])

class TestTree(unittest.TestCase):
    def setUp(self):
        self.s = TreeService([q["id"] for q in QS], random.Random(1))
        self.tid = self.s.create_tree(1, "Owner")
        self.now = datetime(2026,12,10,tzinfo=timezone.utc)
    def ready(self):
        self.s.set_owner_answers(self.tid, 1, [0,1,2,3,0,1,2,3,0,1])
    def test_ten_unique_questions(self):
        q = self.s.questions_for(self.tid)
        self.assertEqual(len(q), 10); self.assertEqual(len(set(q)), 10)
    def test_public_view_hides_answers(self):
        self.ready()
        self.assertNotIn("correct", json.dumps(self.s.public_view(self.tid)))
        self.assertNotIn("0, 1, 2, 3", json.dumps(self.s.public_view(self.tid)))
    def test_cannot_play_before_ready(self):
        with self.assertRaises(TreeError): self.s.friend_submit(self.tid, 2, "F", [0]*10, "", self.now)
    def test_only_owner_sets_answers(self):
        with self.assertRaises(TreeError): self.s.set_owner_answers(self.tid, 2, [0]*10)
    def test_owner_answers_set_once(self):
        self.ready()
        with self.assertRaises(TreeError): self.ready()
    def test_duplicate_participation_blocked(self):
        self.ready(); self.s.friend_submit(self.tid, 2, "F", [0]*10, "", self.now)
        with self.assertRaises(TreeError): self.s.friend_submit(self.tid, 2, "F", [0]*10, "", self.now)
    def test_owner_cannot_play(self):
        self.ready()
        with self.assertRaises(TreeError): self.s.friend_submit(self.tid, 1, "Owner", [0]*10, "", self.now)
    def test_invalid_answers_rejected(self):
        self.ready()
        with self.assertRaises(TreeError): self.s.friend_submit(self.tid, 2, "F", [7]*10, "", self.now)
        with self.assertRaises(TreeError): self.s.friend_submit(self.tid, 2, "F", [0]*9, "", self.now)
    def test_ranking_and_result_does_not_leak(self):
        self.ready()
        res = self.s.friend_submit(self.tid, 2, "Best", [0,1,2,3,0,1,2,3,0,1], "Happy NY", self.now)
        self.assertEqual(res, {"score": 10, "tier": "top"})
        self.s.friend_submit(self.tid, 3, "Mid", [0,1,2,3,0,1,2,3,3,3], "", self.now + timedelta(1))
        view = self.s.owner_view(self.tid, 1)
        self.assertEqual([v["name"] for v in view], ["Best","Mid"])
        self.assertEqual(view[1]["tier"], "upper")
    def test_non_owner_cannot_view_ranking(self):
        with self.assertRaises(TreeError): self.s.owner_view(self.tid, 2)

class TestLetters(unittest.TestCase):
    def setUp(self):
        self.box = letters.Box(owner_id=1, year=2027)
        self.before = datetime(2026,12,31,18,59,59,tzinfo=timezone.utc)  # 23:59:59 Tashkent
        self.after = datetime(2026,12,31,19,0,0,tzinfo=timezone.utc)      # 00:00:00 Tashkent
    def test_unlock_moment_is_tashkent_midnight(self):
        self.assertEqual(new_year_unlock(2027).astimezone(timezone.utc), self.after)
    def test_locked_shows_hints_only(self):
        self.box.send(2, "Madina", "Secret text", self.before - timedelta(days=5))
        v = self.box.view(self.before)
        self.assertFalse(v["open"]); self.assertEqual(v["hints"][0]["initial"], "M")
        self.assertNotIn("Secret text", json.dumps(v)); self.assertNotIn("Madina", json.dumps(v))
        self.assertEqual(v["opens_in_seconds"], 1)
    def test_opens_at_exact_second(self):
        self.box.send(2, "Madina", "Secret text", self.before - timedelta(days=5))
        v = self.box.view(self.after)
        self.assertTrue(v["open"]); self.assertEqual(v["letters"][0]["text"], "Secret text")
    def test_no_sending_after_open(self):
        with self.assertRaises(letters.LetterError): self.box.send(2, "A", "hi", self.after)
    def test_rules(self):
        with self.assertRaises(letters.LetterError): self.box.send(1, "Owner", "hi", self.before)
        with self.assertRaises(letters.LetterError): self.box.send(2, "A", "  ", self.before)
        with self.assertRaises(letters.LetterError): self.box.send(2, "A", "x"*1001, self.before)
        for _ in range(3): self.box.send(2, "A", "hi", self.before)
        with self.assertRaises(letters.LetterError): self.box.send(2, "A", "hi", self.before)
    def test_reported_letter_hidden_when_open(self):
        self.box.send(2, "A", "bad", self.before - timedelta(days=1))
        self.box.letters[0].reported = True
        self.assertEqual(self.box.view(self.after)["letters"], [])

class TestI18n(unittest.TestCase):
    def test_locales_and_questions_complete(self):
        self.assertEqual(i18n.check(i18n.load_locales(), QS), [])
    def test_question_bank(self):
        self.assertGreaterEqual(len(QS), 30)
        self.assertEqual(len({q["id"] for q in QS}), len(QS))
        for q in QS: self.assertEqual(len(q["options"]), 4)
    def test_checker_detects_problems(self):
        loc = i18n.load_locales(); del loc["ru"]["app.name"]; loc["en"]["error.generic"] = ""
        self.assertEqual(len(i18n.check(loc, [])), 2)
    def test_detect_language(self):
        self.assertEqual(i18n.detect_language("ru-RU"), "ru")
        self.assertEqual(i18n.detect_language("de"), "uz")
        self.assertEqual(i18n.detect_language(None), "uz")
        self.assertEqual(i18n.detect_language("ru", saved="en"), "en")
    def test_t_and_fallback(self):
        loc = i18n.load_locales()
        self.assertEqual(i18n.t(loc, "en", "settings.sound"), "Sound")
        self.assertEqual(i18n.t(loc, "xx", "settings.sound"), "Tovush")

if __name__ == "__main__":
    unittest.main(verbosity=2)
