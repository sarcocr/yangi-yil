import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from sarco.cards.render import render_card, FORMATS, TEMPLATES
class TestCards(unittest.TestCase):
    def test_all_templates_and_formats(self):
        for t in TEMPLATES:
            for f, size in FORMATS.items():
                self.assertEqual(render_card(t, f, "Madina", "Aziz", "Yangi yil muborak!", 2027).size, size)
    def test_cyrillic_and_uzbek_do_not_crash(self):
        render_card("midnight_gold", "square", "Мадина Алиева", "Азиз", "С Новым годом! Счастья и здоровья вам и вашей семье.", 2027)
        render_card("emerald_ivory", "portrait", "G'ayrat", "O'tkir", "Yangi yilingiz muborak bo'lsin!", 2027)
    def test_twelve_distinct_designs(self):
        from sarco.cards.render import TEMPLATE_ORDER
        self.assertEqual(len(TEMPLATE_ORDER), 12)
        imgs = {t: render_card(t, "portrait", "Madina", "Aziz", "Yangi yil muborak!", 2027).tobytes() for t in TEMPLATE_ORDER}
        self.assertEqual(len(set(imgs.values())), 12)
        with self.assertRaises(ValueError): render_card("nope", "square", "A", "B", "C", 2027)
    def test_long_message_stays_inside_frame(self):
        im = render_card("fireworks", "square", "A" * 30, "B" * 24, "uzun matn " * 80, 2027)
        self.assertEqual(im.size, (1080, 1080))
if __name__ == "__main__": unittest.main()
