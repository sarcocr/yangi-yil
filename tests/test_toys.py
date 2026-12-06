import sys, pathlib, random, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from sarco.scoring import toy_layout, toy_y, Y_TOP, Y_BOTTOM, _half_width

def overlap(a, b):
    return abs(a["x"] - b["x"]) < (a["w"] + b["w"]) / 2 and abs(a["y"] - b["y"]) < (a["h"] + b["h"]) / 2

class ToyTests(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(toy_y(12), Y_TOP)                 # 12/12 -> very top
        self.assertEqual(toy_y(1), Y_BOTTOM)               # 12/1  -> very bottom
        self.assertEqual(toy_y(0), Y_BOTTOM)               # 0/12 sits with 1/12
    def test_strictly_higher_for_higher_score(self):
        ys = [toy_y(k) for k in range(1, 13)]
        self.assertTrue(all(a > b for a, b in zip(ys, ys[1:])))
        steps = [round(a - b, 1) for a, b in zip(ys, ys[1:])]
        self.assertLess(max(steps) - min(steps), .2)       # linear
    def test_layout_places_by_score_with_name(self):
        L = toy_layout([{"name": "Ali", "score": 12}, {"name": "Vali", "score": 1}, {"name": "Sami", "score": 6}])
        by = {t["name"]: t for t in L}
        self.assertLess(by["Ali"]["y"], by["Sami"]["y"]); self.assertLess(by["Sami"]["y"], by["Vali"]["y"])
        self.assertEqual(by["Ali"]["label"], "Ali")
    def test_no_overlap_and_inside_canvas_random(self):
        rnd = random.Random(5)
        for _ in range(200):
            fr = [{"name": "".join(rnd.choice("abcdefgxyz") for _ in range(rnd.randint(1, 20))), "score": rnd.randint(0, 12)} for _ in range(rnd.randint(1, 60))]
            L = toy_layout(fr)
            for i, a in enumerate(L):
                self.assertGreaterEqual(a["x"] - a["w"] / 2, -1); self.assertLessEqual(a["x"] + a["w"] / 2, 201)
                for b in L[i + 1:]: self.assertFalse(overlap(a, b), (a, b))
            for k in range(0, 13):                                   # every friend is accounted for: shown or folded into +N
                kk = max(1, k); n = sum(1 for f in fr if max(1, f["score"]) == kk)
                shown = [t for t in L if abs(t["y"] - toy_y(kk)) < .01]
                if n: self.assertEqual(sum(1 if not t["more"] else t["more"] for t in shown), n)
    def test_same_score_same_row_and_fold(self):
        L = toy_layout([{"name": f"Friend{i}", "score": 8} for i in range(15)])
        self.assertEqual({t["y"] for t in L}, {toy_y(8)})
        self.assertTrue(any(t["more"] for t in L))
    def test_top_toy_not_above_star_and_on_tree_width(self):
        t = toy_layout([{"name": "Madina", "score": 12}])[0]
        self.assertGreaterEqual(t["y"] - t["h"] / 2, 46)   # star occupies y<46
        self.assertGreater(_half_width(t["y"]), 8)
if __name__ == "__main__": unittest.main()
