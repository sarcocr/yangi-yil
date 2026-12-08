"""Yangi yil qutisi va archa uchun rasmlar (Pillow):
  share_card()  — chatga/do'stlarga yuboriladigan kartochka (JPEG, 1080x1200)
  story_box()   — storyga mo'ljallangan quti rasmi (PNG, 1080x1920, «Havola shu yerda» joyi bilan)
  story_tree()  — xuddi shunday, archa uchun
  mailbox_svg() — veb-ilova uchun quti rasmi (rasmlar bilan bir xil chizma ma'lumotidan chiqadi)
Shakllar bitta ro'yxatda («prim») saqlanadi: ham SVG, ham Pillow shu ro'yxatdan chizadi — ko'rinish hamma joyda bir xil."""
import io, math, os, random, unicodedata
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont

FONTS = os.path.join(os.path.dirname(__file__), "channel", "assets", "fonts")
CARDS_FONTS = os.path.join(os.path.dirname(__file__), "cards", "fonts")
GOLD = (255, 217, 138); PINK = (255, 143, 208); LAV = (201, 182, 255); WHITE = (255, 255, 255)   # ilovadagi ranglar: --gold, --pk, --lav

# ---------------------------------------------------------------- matnlar (rasm ustidagi yozuvlar)
TXT = {
    "uz": {"title": "Yangi yil qutisi", "poss": "{n}ning", "waiting": "{n} ta maktub kutyapti", "empty": "Quti ochiq — birinchi maktubni tashla!", "d": "KUN", "h": "SOAT", "m": "DAQIQA",
           "pill": "YANGI YIL QUTISI", "pill_tree": "YANGI YIL ARCHASI", "story_box": "{n}ning qutisi", "story_tree": "{n}ning archasi", "secret": "{n} ta sirli maktub bor", "secret0": "Menga maktub tashla!",
           "tree_sub": "12 ta savol — meni qanchalik bilasan?", "tree_sub_n": "{n} ta do‘st allaqachon bezadi", "link": "Havola shu yerda"},
    "ru": {"title": "Новогодний ящик", "poss": "{n}", "waiting": "Писем ждёт: {n}", "empty": "Ящик открыт — брось первое письмо!", "d": "ДНЕЙ", "h": "ЧАСОВ", "m": "МИНУТ",
           "pill": "НОВОГОДНИЙ ЯЩИК", "pill_tree": "НОВОГОДНЯЯ ЁЛКА", "story_box": "Ящик: {n}", "story_tree": "Ёлка: {n}", "secret": "Тайных писем: {n}", "secret0": "Брось мне письмо!",
           "tree_sub": "12 вопросов — как хорошо ты меня знаешь?", "tree_sub_n": "Друзей уже украсили: {n}", "link": "Ссылка здесь"},
    "en": {"title": "New Year box", "poss": "{n}’s", "waiting": "{n} letter(s) waiting", "empty": "The box is open — drop the first letter!", "d": "DAYS", "h": "HOURS", "m": "MIN",
           "pill": "NEW YEAR BOX", "pill_tree": "NEW YEAR TREE", "story_box": "{n}’s box", "story_tree": "{n}’s tree", "secret": "{n} secret letter(s)", "secret0": "Drop me a letter!",
           "tree_sub": "12 questions — how well do you know me?", "tree_sub_n": "{n} friends already decorated it", "link": "Link goes here"},
}
TXT["uz"].update({"pill_recap": "MENING {y} MAKTUBLARIM", "recap_title": "{n} ta maktub oldim", "recap_sub": "{f} ta do‘stdan", "recap_sub0": "o‘zimdan o‘zimga", "recap_lab": "MAKTUB", "recap_cta": "Sen ham quti och", "photo_pill": "YANGI YIL TABRIGI", "photo_title": "Yangi yil muborak!", "photo_year": "{y}"})
TXT["ru"].update({"pill_recap": "МОИ ПИСЬМА {y}", "recap_title": "Получил(а) писем: {n}", "recap_sub": "от друзей: {f}", "recap_sub0": "от самого себя", "recap_lab": "ПИСЕМ", "recap_cta": "Открой и ты ящик", "photo_pill": "НОВОГОДНЯЯ ОТКРЫТКА", "photo_title": "С Новым годом!", "photo_year": "{y}"})
TXT["en"].update({"pill_recap": "MY {y} LETTERS", "recap_title": "I got {n} letters", "recap_sub": "from {f} friends", "recap_sub0": "from myself", "recap_lab": "LETTERS", "recap_cta": "Get your own box", "photo_pill": "NEW YEAR CARD", "photo_title": "Happy New Year!", "photo_year": "{y}"})
def tx(lang): return TXT.get(lang) or TXT["uz"]

# ---------------------------------------------------------------- shriftlar
_fc = {}
def font(size, weight="ExtraBold"):
    k = (int(size), weight)
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FONTS, "Montserrat-VF.ttf"), int(size))
        try: f.set_variation_by_name(weight)
        except Exception: pass
        _fc[k] = f
    return _fc[k]

def serif(size, text=""):
    """Cardo (lotin) yoki, kirill/boshqa yozuv bo'lsa, DejaVu Serif."""
    needs_fallback = any(ord(c) > 0x2FF and not (0x2000 <= ord(c) <= 0x206F) for c in text)
    k = (int(size), "serif-dv" if needs_fallback else "serif")
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(CARDS_FONTS, "DejaVuSerif-Bold.ttf") if needs_fallback else os.path.join(FONTS, "Cardo-Bold.ttf"), int(size))
    return _fc[k]

def clean_name(s, default="Do‘st", limit=24):
    """Telegram ismidagi emoji/belgilar rasm shriftida «kvadrat» bo'lib chiqmasin."""
    out = "".join(c for c in (s or "") if ord(c) < 0x2190 and unicodedata.category(c)[0] in "LNPZM" and c not in "\u200b\u200d\ufe0f").strip()
    return (out or default)[:limit]

def _fit(draw_text, text, make_font, max_w, size, min_size):
    """Matn kengligi max_w ga sig'maguncha shrift kichrayadi."""
    img = Image.new("L", (4, 4)); d = ImageDraw.Draw(img)
    while size > min_size:
        if d.textlength(text, font=make_font(size)) <= max_w: break
        size -= 2
    return make_font(size), size

# ---------------------------------------------------------------- shakllar ro'yxati (SVG + Pillow)
def _rgba(c):
    if isinstance(c, tuple): return c if len(c) == 4 else (*c, 255)
    return ImageColor.getcolor(c, "RGBA")

def _rot(pts, cx, cy, deg):
    a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]

class Art:
    def __init__(self, w, h, prims): self.w, self.h, self.prims = w, h, prims

    def svg(self):
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}">']
        for p in self.prims:
            k = p[0]
            if k == "text":
                _, x, y, size, col, s = p; r, g, b, a = _rgba(col)
                o.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="900" font-family="Nunito,Montserrat,system-ui,sans-serif" text-anchor="middle" dominant-baseline="central" fill="rgb({r},{g},{b})">{s}</text>'); continue
            col = p[-1]; r, g, b, a = _rgba(col); f = f'fill="rgb({r},{g},{b})" fill-opacity="{a / 255:.3f}"'
            if k == "rrect": _, x, y, w, h, rr, _c = p; o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rr}" {f}/>')
            elif k == "ellipse": _, cx, cy, rx, ry, _c = p; o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" {f}/>')
            elif k == "dome": _, x, y, w, h, _c = p; rr = w / 2; o.append(f'<path d="M{x} {y + h}V{y + rr}A{rr} {rr} 0 0 1 {x + w} {y + rr}V{y + h}Z" {f}/>')
            elif k == "poly": o.append(f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in p[1])}" {f}/>')
        o.append("</svg>"); return "".join(o)

    def render(self, height_px, k=3):
        """RGBA tasvir, balandligi height_px (k-karra kattalashtirib chizib, kichraytiriladi -> silliq chekkalar)."""
        s = height_px / self.h * k; W, H = int(self.w * s), int(self.h * s)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for p in self.prims:
            kd = p[0]
            if kd == "text":
                _, x, y, size, col, t = p; d.text((x * s, y * s), t, font=font(size * s, "Black"), fill=_rgba(col), anchor="mm"); continue
            col = _rgba(p[-1])
            if kd == "rrect": _, x, y, w, h, rr, _c = p; d.rounded_rectangle((x * s, y * s, (x + w) * s, (y + h) * s), radius=rr * s, fill=col)
            elif kd == "ellipse": _, cx, cy, rx, ry, _c = p; d.ellipse(((cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s), fill=col)
            elif kd == "dome": _, x, y, w, h, _c = p; d.ellipse((x * s, y * s, (x + w) * s, (y + w) * s), fill=col); d.rectangle((x * s, (y + w / 2) * s, (x + w) * s, (y + h) * s), fill=col)
            elif kd == "poly": d.polygon([(x * s, y * s) for x, y in p[1]], fill=col)
        return im.resize((int(self.w * height_px / self.h), int(height_px)), Image.LANCZOS)

def mailbox_art():
    """Pochta qutisi — ilovaning binafsha/oltin ranglarida: tepasida konvert, «2027» belgisi, ostida ustun. 200x270."""
    env = lambda pts: _rot(pts, 100, 66, -9)
    P = [("ellipse", 100, 262, 56, 8, "#00000045"),
         ("rrect", 82, 196, 36, 68, 5, "#3a1280"), ("rrect", 82, 196, 12, 68, 5, "#5b23b8"), ("rrect", 78, 228, 44, 8, 3, "#ffd98a"),
         ("dome", 16, 56, 168, 172, "#4a1a9c"),                      # to'q binafsha hoshiya
         ("dome", 23, 63, 154, 160, "#9a4fe8"),                      # asosiy binafsha
         ("dome", 23, 63, 154, 80, "#a463ee"),                       # tepa qismi yorug'roq (yaltiroq)
         ("rrect", 34, 96, 13, 96, 6, "#cfb0ff"),                    # yorug' chiziq
         ("rrect", 40, 78, 120, 15, 7.5, "#2a0a5e"),                  # tirqish
         ("poly", env([(60, 30), (140, 30), (140, 94), (60, 94)]), "#e9c9ff"),   # konvert
         ("poly", env([(63, 33), (137, 33), (137, 91), (63, 91)]), "#fff6e6"),
         ("poly", env([(63, 33), (100, 64), (137, 33)]), "#ffdff0"),
         ("ellipse", *env([(100, 62)])[0], 10, 10, "#ff8fd0"), ("ellipse", *env([(100, 62)])[0], 3.5, 3.5, "#ffffff"),
         ("rrect", 40, 86, 120, 8, 4, "#2a0a5e"),                    # tirqishning old chetini konvert ustidan yopadi
         ("rrect", 44, 118, 112, 60, 12, "#ffd98a"), ("rrect", 50, 124, 100, 48, 8, "#2f0f6e"),
         ("text", 100, 149, 34, "#ffd98a", "2027")]
    return Art(200, 270, P)

def mailbox_svg(): return mailbox_art().svg()

COL6 = [(255, 122, 184), (255, 217, 138), (122, 215, 255), (182, 156, 255), (255, 154, 107), (157, 255, 208)]
TREE_PTS = [(100, 70), (78, 98), (122, 100), (62, 130), (100, 132), (138, 134), (48, 166), (84, 170), (120, 168), (154, 170), (36, 200), (74, 206), (112, 204), (150, 206), (168, 208), (100, 236)]
TREE_SHAPE = [(100, 28), (146, 100), (124, 100), (166, 164), (138, 164), (184, 240), (16, 240), (62, 164), (34, 164), (76, 100), (54, 100)]

def _lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def tree_art(level=0, height=790, k=3):
    """Ilovadagi archaning o'zi: binafsha gradient, oltin nuqtali girlyandalar, rangli sharlar (`level` ta), yulduz. viewBox 200x290."""
    s = height / 290 * k; W, H = int(200 * s), int(290 * s)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    X = lambda v: v * s
    d.ellipse((X(30), X(265), X(170), X(283)), fill=(255, 255, 255, 51))
    d.rounded_rectangle((X(92), X(244), X(108), X(270)), radius=X(3), fill=(168, 104, 58, 255))
    # gradient to'ldirish (tepadan pastga: #d9c2ff -> #a45cf0 -> #5b23b8)
    g = Image.new("RGBA", (W, H)); gd = ImageDraw.Draw(g); y0, y1 = 28 * s, 240 * s
    for y in range(int(y0), int(y1) + 1):
        t = (y - y0) / (y1 - y0); c = _lerp((217, 194, 255), (164, 92, 240), t / .5) if t < .5 else _lerp((164, 92, 240), (91, 35, 184), (t - .5) / .5)
        gd.line((0, y, W, y), fill=(*c, 255))
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([(X(x), X(y)) for x, y in TREE_SHAPE], fill=255); im.paste(g, (0, 0), m)
    d.line([(X(x), X(y)) for x, y in TREE_SHAPE + [TREE_SHAPE[0]]], fill=(255, 255, 255, 102), width=max(2, int(1.5 * s)), joint="curve")
    # oltin nuqtali girlyandalar (kvadratik Bezye egri chiziqlari)
    for p0, p1, p2 in (((44, 150), (100, 128), (160, 152)), ((30, 216), (100, 190), (172, 218))):
        pts = [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / 200 for i in range(201)]]
        acc = 0.0; last = pts[0]
        for q in pts[1:]:
            acc += math.hypot(q[0] - last[0], q[1] - last[1]); last = q
            if acc >= 6: acc = 0; d.ellipse((X(q[0] - 1.3), X(q[1] - 1.3), X(q[0] + 1.3), X(q[1] + 1.3)), fill=(255, 217, 138, 255))
    for i, (x, y) in enumerate(TREE_PTS):
        if i < level:
            r = 7; d.ellipse((X(x - r), X(y - r), X(x + r), X(y + r)), fill=(*COL6[i % 6], 255), outline=(255, 255, 255, 136), width=max(1, int(1.2 * s)))
            d.ellipse((X(x - 3.2), X(y - 3.2), X(x - 0.8), X(y - 0.8)), fill=(255, 255, 255, 150))
        else: d.ellipse((X(x - 3), X(y - 3), X(x + 3), X(y + 3)), fill=(255, 255, 255, 85))
    st = [(100, 6), (106, 21), (122, 22), (109, 32), (114, 48), (100, 39), (86, 48), (91, 32), (78, 22), (94, 21)]
    d.polygon([(X(x), X(y)) for x, y in st], fill=(255, 217, 138, 255))
    d.polygon([(X(100 + (x - 100) * .5), X(28 + (y - 28) * .5)) for x, y in st], fill=(255, 255, 255, 235))
    return im.resize((int(200 * height / 290), int(height)), Image.LANCZOS)

# ---------------------------------------------------------------- umumiy chizish yordamchilari (binafsha shisha uslubi)
def _bg_vertical(w, h, top, bot):
    m = Image.linear_gradient("L").resize((w, h)); return Image.composite(Image.new("RGB", (w, h), bot), Image.new("RGB", (w, h), top), m)

def _dashed_rrect(draw, box, r, color, width=4, dash=22, gap=16):
    """Uzuq-uzuq chiziqli yumaloq to'rtburchak (story'da «havola shu yerda» joyi)."""
    x0, y0, x1, y1 = box; pts = []
    def arc(cx, cy, a0):
        for i in range(0, 91, 6): a = math.radians(a0 + i); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append((x0 + r, y0)); pts.append((x1 - r, y0)); arc(x1 - r, y0 + r, 270); pts.append((x1, y1 - r)); arc(x1 - r, y1 - r, 0)
    pts.append((x0 + r, y1)); arc(x0 + r, y1 - r, 90); pts.append((x0, y0 + r)); arc(x0 + r, y0 + r, 180); pts.append((x0 + r, y0))
    dense = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(bx - ax, by - ay) / 3))
        dense += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
    acc, on = 0.0, True
    for (ax, ay), (bx, by) in zip(dense, dense[1:]):
        seg = math.hypot(bx - ax, by - ay)
        if on: draw.line((ax, ay, bx, by), fill=color, width=width)
        acc += seg
        if acc >= (dash if on else gap): acc, on = 0.0, not on

def _chain(draw, cx, cy, s, color, w=5):
    """Zanjir belgisi (🔗 o'rniga): ikki tutashgan halqa."""
    for dx in (-s * .55, s * .55):
        draw.rounded_rectangle((cx + dx - s * .75, cy - s * .38, cx + dx + s * .75, cy + s * .38), radius=int(s * .38), outline=color, width=w)

def _letter_icon(draw, cx, cy, s, fill=(255, 217, 138)):
    draw.rounded_rectangle((cx - s, cy - s * .7, cx + s, cy + s * .7), radius=int(s * .18), outline=fill, width=max(3, int(s * .12)))
    draw.line((cx - s, cy - s * .62, cx, cy + s * .12, cx + s, cy - s * .62), fill=fill, width=max(3, int(s * .12)), joint="curve")

def _blob(size, boxes):
    """Yumshoq nur dog'lari: kichik rasmda chizilib, kattalashtiriladi (tez va silliq)."""
    w, h = size; q = 4; L = Image.new("RGBA", (w // q, h // q), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for (x0, y0, x1, y1, col) in boxes: d.ellipse((x0 // q, y0 // q, x1 // q, y1 // q), fill=col)
    return L.filter(ImageFilter.GaussianBlur(28)).resize((w, h), Image.BICUBIC)

def _violet_bg(w, h, glows=()):
    """Ilova fonidagi gradient: tepada #4a1d8f, pastda #1a0b3d + pushti/lavanda nur dog'lari."""
    im = _bg_vertical(w, h, (84, 34, 160), (22, 9, 54)).convert("RGBA")
    if glows: im = Image.alpha_composite(im, _blob((w, h), glows))
    return im.convert("RGB")

def _snow(im, rnd, n, area=None):
    w, h = im.size; x0, y0, x1, y1 = area or (0, 0, w, h); L = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for _ in range(n):
        x, y = rnd.randint(x0, x1), rnd.randint(y0, y1); r = rnd.choice((2, 2, 3, 3, 4, 6, 9)); a = rnd.randint(70, 215) if r < 6 else rnd.randint(28, 60)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
    im.paste(Image.alpha_composite(im.convert("RGBA"), L.filter(ImageFilter.GaussianBlur(.6))).convert("RGB"))

def _sparkle(d, x, y, r, col):
    d.polygon([(x, y - r), (x + r * .22, y - r * .22), (x + r, y), (x + r * .22, y + r * .22), (x, y + r), (x - r * .22, y + r * .22), (x - r, y), (x - r * .22, y - r * .22)], fill=col)

def _sparkles(im, rnd, n, avoid=()):
    d = ImageDraw.Draw(im, "RGBA"); w, h = im.size; k = 0
    while k < n:
        x, y = rnd.randint(30, w - 30), rnd.randint(30, h - 30)
        if any(a[0] < x < a[2] and a[1] < y < a[3] for a in avoid): continue
        k += 1; _sparkle(d, x, y, rnd.randint(8, 18), rnd.choice(((255, 217, 138, 220), (255, 255, 255, 200), (255, 143, 208, 200))))

def _glass(im, box, r, fill=26, line=64, tint=None, shadow=True):
    """Ilovadagi «shisha» karta: shaffof oq to'ldirish, ingichka chiziq, yuqorida yorug' chekka, ostida yumshoq soya."""
    x0, y0, x1, y1 = [int(v) for v in box]
    if shadow:
        S = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(S).rounded_rectangle((x0, y0 + 14, x1, y1 + 14), radius=r, fill=(10, 0, 40, 95)); S = S.filter(ImageFilter.GaussianBlur(16))
        im.paste(Image.alpha_composite(im.convert("RGBA"), S).convert("RGB"))
    d = ImageDraw.Draw(im, "RGBA"); d.rounded_rectangle((x0, y0, x1, y1), radius=r, fill=tint or (255, 255, 255, fill), outline=(255, 255, 255, line), width=2)
    d.arc((x0 + 2, y0 + 2, x0 + 2 * r, y0 + 2 * r), 180, 270, fill=(255, 255, 255, 120), width=2); d.line((x0 + r, y0 + 2, x1 - r, y0 + 2), fill=(255, 255, 255, 120), width=2); d.arc((x1 - 2 * r, y0 + 2, x1 - 2, y0 + 2 * r), 270, 360, fill=(255, 255, 255, 120), width=2)

def _glow_text(im, xy, text, fnt, fill, glow=(255, 143, 208), strength=110, blur=14):
    G = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(G).text(xy, text, font=fnt, fill=(*glow, strength), anchor="ma"); G = G.filter(ImageFilter.GaussianBlur(blur))
    im.paste(Image.alpha_composite(im.convert("RGBA"), G).convert("RGB")); ImageDraw.Draw(im).text(xy, text, font=fnt, fill=fill, anchor="ma")

def _mini_envelope(size, angle):
    S = size * 3; im = Image.new("RGBA", (S, int(S * .72)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w, h = im.size
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=S // 14, fill=(233, 201, 255, 255)); d.rounded_rectangle((S // 40, S // 40, w - S // 40, h - S // 40), radius=S // 16, fill=(255, 246, 230, 255))
    d.polygon([(S // 40, S // 40), (w // 2, int(h * .62)), (w - S // 40, S // 40)], fill=(255, 223, 240, 255))
    d.ellipse((w // 2 - S // 12, int(h * .62) - S // 12, w // 2 + S // 12, int(h * .62) + S // 12), fill=(255, 143, 208, 255))
    return im.resize((size, int(size * .72)), Image.LANCZOS).rotate(angle, expand=True, resample=Image.BICUBIC)

def _paste_c(im, sprite, cx, cy, glow=(255, 143, 208)):
    """Sprite + atrofida yumshoq nur (ilovadagi `drop-shadow` kabi)."""
    if glow:
        pad = 40; G = Image.new("RGBA", (sprite.width + 2 * pad, sprite.height + 2 * pad), (0, 0, 0, 0)); a = sprite.getchannel("A")
        G.paste(Image.new("RGBA", sprite.size, (*glow, 120)), (pad, pad), a); G = G.filter(ImageFilter.GaussianBlur(16))
        base = im.convert("RGBA"); base.alpha_composite(G, (int(cx - G.width / 2), int(cy - G.height / 2))); im.paste(base.convert("RGB"))
    im.paste(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)), sprite)

def _tiles(im, y, vals, labels, W, tile_w=170, tile_h=124, gap=26, num_size=62, lab_size=21):
    total = 3 * tile_w + 2 * gap; x = (W - total) // 2
    for v, lab in zip(vals, labels):
        _glass(im, (x, y, x + tile_w, y + tile_h), 28, fill=26, line=70); d = ImageDraw.Draw(im, "RGBA")
        d.text((x + tile_w / 2, y + tile_h * .43), f"{v:02d}", font=font(num_size, "ExtraBold"), fill=GOLD, anchor="mm")
        d.text((x + tile_w / 2, y + tile_h * .8), lab, font=font(lab_size, "Bold"), fill=(205, 189, 242), anchor="mm"); x += tile_w + gap

def _badge(im, cx, cy, n, r=46):
    d = ImageDraw.Draw(im, "RGBA"); d.ellipse((cx - r - 12, cy - r - 12, cx + r + 12, cy + r + 12), fill=(255, 217, 138, 55))
    d.ellipse((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), fill=(58, 18, 128, 255)); d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD + (255,)); d.ellipse((cx - r + 8, cy - r + 6, cx + r - 8, cy - 4), fill=(255, 240, 196, 120))
    t = str(n) if n < 100 else "99+"; d.text((cx, cy + 2), t, font=font(int(r * (1.0 if len(t) == 1 else .78)), "ExtraBold"), fill=(42, 10, 94), anchor="mm")

def _hill(im, y_top):
    """Pastda qorli tepalik (binafsha-lavanda), ustida narsalar turadi."""
    W, H = im.size; L = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.ellipse((-420, y_top + 40, W + 420, y_top + 560), fill=(150, 120, 230, 70)); d.ellipse((-300, y_top + 90, W + 300, y_top + 620), fill=(96, 60, 190, 150))
    d.arc((-300, y_top + 90, W + 300, y_top + 620), 200, 340, fill=(255, 255, 255, 90), width=3)
    im.paste(Image.alpha_composite(im.convert("RGBA"), L).convert("RGB"))

def hms(ms):
    ms = max(0, int(ms)); s = ms // 1000; return s // 86400, s % 86400 // 3600, s % 3600 // 60

# ---------------------------------------------------------------- 1) ulashish kartasi (chatga yuboriladi) — JPEG
def share_card(name, count, ms_left, lang="uz"):
    T = tx(lang); name = clean_name(name).upper(); W, H = 1080, 1200; rnd = random.Random(11)
    im = _violet_bg(W, H, [(120, 380, 960, 1020, (255, 143, 208, 70)), (-200, -240, 700, 320, (201, 182, 255, 60)), (500, 700, 1300, 1400, (120, 70, 230, 80))])
    _snow(im, rnd, 120); _sparkles(im, rnd, 14, [(60, 40, 1020, 290), (240, 300, 840, 800), (140, 800, 940, 1110)])
    for (x, y, s, a) in ((170, 370, 120, -22), (150, 570, 100, 18), (275, 735, 90, -12), (905, 440, 120, 20), (950, 645, 100, -16), (810, 770, 90, 14)):
        _paste_c(im, _mini_envelope(s, a), x, y)
    d = ImageDraw.Draw(im, "RGBA")
    poss = T["poss"].format(n=name); f1, _ = _fit(d, poss, lambda s: font(s, "ExtraBold"), 960, 68, 34)
    _glow_text(im, (W / 2, 58), poss, f1, GOLD, glow=(255, 217, 138), strength=70)
    f2, _ = _fit(d, T["title"], lambda s: font(s, "ExtraBold"), 960, 118, 50); _glow_text(im, (W / 2, 140), T["title"], f2, WHITE, glow=(255, 143, 208), strength=120, blur=18)
    box = mailbox_art().render(500); _paste_c(im, box, W // 2, 300 + box.height // 2, glow=(255, 143, 208)); _badge(im, W // 2 + 190, 415, count)
    ptxt = T["waiting"].format(n=count) if count else T["empty"]; pf, _ = _fit(d, ptxt, lambda s: font(s, "ExtraBold"), 640, 42, 24)
    _glass(im, (W // 2 - 380, 828, W // 2 + 380, 918), 45, fill=30, line=110); ImageDraw.Draw(im, "RGBA").text((W // 2, 874), ptxt, font=pf, fill=WHITE, anchor="mm")
    dd, hh, mm = hms(ms_left); _tiles(im, 962, (dd, hh, mm), (T["d"], T["h"], T["m"]), W)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=90, optimize=True); return buf.getvalue()

# ---------------------------------------------------------------- 2) story (9:16): quti yoki archa
def _story_base(rnd):
    W, H = 1080, 1920
    im = _violet_bg(W, H, [(60, 700, 1020, 1560, (255, 143, 208, 75)), (-260, -300, 900, 500, (201, 182, 255, 70)), (400, 1100, 1500, 1900, (120, 70, 230, 90))])
    _snow(im, rnd, 170); _sparkles(im, rnd, 16, [(120, 150, 960, 560), (150, 700, 930, 1500), (150, 1540, 930, 1690)]); _hill(im, 1440); return im

def _story_top(im, pill, title, sub, icon_letter, lang, name_for_font):
    W = im.width; d = ImageDraw.Draw(im, "RGBA"); pf = font(30, "Bold"); pw = int(d.textlength(pill, font=pf)) + 90
    _glass(im, (W / 2 - pw / 2, 190, W / 2 + pw / 2, 262), 36, fill=22, line=0, tint=(255, 217, 138, 34), shadow=False); d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle((W / 2 - pw / 2, 190, W / 2 + pw / 2, 262), radius=36, outline=GOLD, width=3); d.text((W / 2, 226), pill, font=pf, fill=GOLD, anchor="mm")
    tf, _ = _fit(d, title, lambda s: font(s, "ExtraBold"), 940, 92, 44); _glow_text(im, (W / 2, 330), title, tf, WHITE, glow=(255, 143, 208), strength=120, blur=18)
    d = ImageDraw.Draw(im, "RGBA"); sf, _ = _fit(d, sub, lambda s: font(s, "Bold"), 860, 40, 26); tw = d.textlength(sub, font=sf)
    d.text((W / 2 + (30 if icon_letter else 0), 500), sub, font=sf, fill=GOLD, anchor="mm")
    if icon_letter: _letter_icon(d, W / 2 - tw / 2 - 6, 502, 22)

def _story_bottom(im, T, site, pill=True, site_y=1735):
    W, H = im.size
    if pill:
        lf = font(38, "Bold"); lw = ImageDraw.Draw(im).textlength(T["link"], font=lf)
        bw = int(lw + 190); x0, x1, y0, y1 = W / 2 - bw / 2, W / 2 + bw / 2, 1560, 1664
        _glass(im, (x0, y0, x1, y1), 52, fill=30, line=0); d = ImageDraw.Draw(im, "RGBA"); _dashed_rrect(d, (x0, y0, x1, y1), 52, GOLD + (255,), 4)
        _chain(d, x0 + 70, (y0 + y1) / 2, 17, GOLD, 5); d.text((x0 + 118, (y0 + y1) / 2 + 1), T["link"], font=lf, fill=WHITE, anchor="lm")
    if site: ImageDraw.Draw(im, "RGBA").text((W / 2, site_y), site, font=font(30, "Bold"), fill=LAV, anchor="mm")

def story_box(name, count, lang="uz", site=""):
    T = tx(lang); name = clean_name(name); im = _story_base(random.Random(5)); title = T["story_box"].format(n=name)
    _story_top(im, T["pill"], title, (T["secret"].format(n=count) if count else T["secret0"]), True, lang, name)
    for (x, y, s, a) in ((190, 860, 130, -20), (890, 800, 140, 18), (150, 1180, 110, 15), (935, 1210, 120, -14)): _paste_c(im, _mini_envelope(s, a), x, y)
    box = mailbox_art().render(700); _paste_c(im, box, im.width // 2, 780 + box.height // 2, glow=(255, 143, 208)); _story_bottom(im, T, site)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); return buf.getvalue()

def story_tree(name, level, friends, lang="uz", site=""):
    T = tx(lang); name = clean_name(name); im = _story_base(random.Random(9)); title = T["story_tree"].format(n=name)
    _story_top(im, T["pill_tree"], title, (T["tree_sub_n"].format(n=friends) if friends else T["tree_sub"]), False, lang, name)
    tr = tree_art(max(0, min(16, level)), 790); _paste_c(im, tr, im.width // 2, 700 + tr.height // 2, glow=(255, 150, 220)); _story_bottom(im, T, site)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); return buf.getvalue()


def story_recap(year, count, friends, initials, name, lang="uz", site=""):
    """1-yanvar kartochkasi «Mening 2027 maktublarim» (9:16). Ommaviy rasmda do'stlarning faqat bosh harflari ko'rinadi, ismlari yo'q."""
    T = tx(lang); name = clean_name(name); im = _story_base(random.Random(27))
    _story_top(im, T["pill_recap"].format(y=year), T["recap_title"].format(n=count), (T["recap_sub"].format(f=friends) if friends else T["recap_sub0"]), True, lang, name)
    _glass(im, (110, 640, 970, 1370), 56, fill=26, line=70); d = ImageDraw.Draw(im, "RGBA")
    for (x, y, sz, a) in ((170, 640, 120, -18), (930, 660, 130, 16), (150, 1360, 100, 14), (940, 1350, 110, -12)): _paste_c(im, _mini_envelope(sz, a), x, y)
    d = ImageDraw.Draw(im, "RGBA"); num = str(count); nf, _ = _fit(d, num, lambda z: font(z, "ExtraBold"), 700, 330, 120)
    _glow_text(im, (540, 700), num, nf, GOLD, glow=(255, 217, 138), strength=90, blur=22); d = ImageDraw.Draw(im, "RGBA")
    d.text((540, 1090), T["recap_lab"], font=font(40, "Bold"), fill=(205, 189, 242), anchor="mm")
    ini = [clean_name(c, default="•", limit=1) for c in (initials or [])][:6]
    if ini:
        r = 54; gap = 20; total = len(ini) * 2 * r + (len(ini) - 1) * gap; x = 540 - total / 2 + r
        for i, c in enumerate(ini):
            d.ellipse((x - r - 4, 1215 - r - 4, x + r + 4, 1215 + r + 4), fill=(255, 255, 255, 60)); d.ellipse((x - r, 1215 - r, x + r, 1215 + r), fill=COL6[i % 6] + (255,))
            d.text((x, 1218), c, font=font(52, "ExtraBold"), fill=(42, 10, 94), anchor="mm"); x += 2 * r + gap
    d.text((540, 1470), T["recap_cta"], font=font(40, "Bold"), fill=WHITE, anchor="mm"); _story_bottom(im, T, site)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); return buf.getvalue()
