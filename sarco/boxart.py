"""Yangi yil qutisi va archa uchun rasmlar (Pillow):
  share_card()  — chatga/do'stlarga yuboriladigan kartochka (JPEG, 1080x1200)
  story_box()   — storyga mo'ljallangan quti rasmi (PNG, 1080x1920, «Havola shu yerda» joyi bilan)
  story_tree()  — xuddi shunday, archa uchun
  mailbox_svg() — veb-ilova uchun quti rasmi (rasmlar bilan bir xil chizma ma'lumotidan chiqadi)
Shakllar bitta ro'yxatda («prim») saqlanadi: ham SVG, ham Pillow shu ro'yxatdan chizadi — ko'rinish hamma joyda bir xil."""
import io, math, os, random, unicodedata
from PIL import Image, ImageColor, ImageDraw, ImageFont

FONTS = os.path.join(os.path.dirname(__file__), "channel", "assets", "fonts")
CARDS_FONTS = os.path.join(os.path.dirname(__file__), "cards", "fonts")
GOLD = (255, 209, 102); WHITE = (255, 255, 255)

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
    """Qizil pochta qutisi: tepasida konvert, «2027» belgisi, ostida ustun. 200x270."""
    env = lambda pts: _rot(pts, 100, 66, -9)
    P = [("ellipse", 100, 262, 56, 8, "#00000030"),
         ("rrect", 82, 196, 36, 68, 5, "#7a4a2b"), ("rrect", 82, 196, 12, 68, 5, "#8d5834"),
         ("dome", 16, 56, 168, 172, "#a31d2b"),                      # qora-qizil hoshiya
         ("dome", 23, 63, 154, 160, "#e23744"),                      # asosiy qizil
         ("rrect", 34, 96, 13, 96, 6, "#ef5a64"),                    # yorug' chiziq
         ("poly", env([(60, 30), (140, 30), (140, 94), (60, 94)]), "#e2c58c"),   # konvert
         ("poly", env([(63, 33), (137, 33), (137, 91), (63, 91)]), "#fff3d9"),
         ("poly", env([(63, 33), (100, 64), (137, 33)]), "#f7dfae"),
         ("ellipse", *env([(100, 62)])[0], 10, 10, "#e23744"), ("ellipse", *env([(100, 62)])[0], 3.5, 3.5, "#ffd9dc"),
         ("rrect", 40, 78, 120, 15, 7.5, "#6d0f1c"),                  # tirqish (konvertning pastki qismini yopadi)
         ("rrect", 44, 118, 112, 60, 12, "#f1c75f"), ("rrect", 50, 124, 100, 48, 8, "#a8202e"),
         ("text", 100, 149, 34, "#ffe9a8", "2027")]
    return Art(200, 270, P)

def mailbox_svg(): return mailbox_art().svg()

def tree_art(level=0, star=True):
    """Archa: 3 pog'ona + yulduz, `level` ta rangli shar. 200x300."""
    cols = ["#ff7ab8", "#ffd98a", "#7ad7ff", "#b69cff", "#ff9a6b", "#9dffd0"]
    pts = [(100, 92), (84, 114), (116, 116), (100, 138), (72, 160), (128, 162), (60, 186), (140, 188), (100, 196), (66, 222), (134, 224), (44, 252), (80, 246), (120, 248), (158, 252), (100, 262)]
    P = [("ellipse", 100, 292, 70, 8, "#ffffff22"), ("rrect", 90, 262, 20, 30, 4, "#8b5a2b"),
         ("poly", [(100, 150), (192, 268), (8, 268)], "#1c8a5a"), ("poly", [(100, 95), (168, 202), (32, 202)], "#23a06b"), ("poly", [(100, 40), (146, 130), (54, 130)], "#2db37a")]
    for i, (x, y) in enumerate(pts):
        on = i < level; P.append(("ellipse", x, y, 8 if on else 3.4, 8 if on else 3.4, cols[i % 6] if on else "#ffffff66"))
    if star:
        c = []; cx, cy, r = 100, 34, 22
        for i in range(10):
            rr = r if i % 2 == 0 else r * .45; c.append((cx + rr * math.sin(i * math.pi / 5), cy - rr * math.cos(i * math.pi / 5)))
        P.append(("poly", c, "#ffd45e"))
    return Art(200, 300, P)

# ---------------------------------------------------------------- umumiy chizish yordamchilari
def _bg_radial(w, h, cx, cy, inner, outer, spread=1.15):
    g = Image.radial_gradient("L").resize((int(w * spread * 2), int(h * spread * 2)))
    ox, oy = int(w * spread - cx), int(h * spread - cy); mask = g.crop((ox, oy, ox + w, oy + h))
    return Image.composite(Image.new("RGB", (w, h), outer), Image.new("RGB", (w, h), inner), mask)

def _bg_vertical(w, h, top, bot):
    m = Image.linear_gradient("L").resize((w, h)); return Image.composite(Image.new("RGB", (w, h), bot), Image.new("RGB", (w, h), top), m)

def _rays(im, cx, cy, n=22, alpha=16):
    L = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L); R = max(im.size) * 1.5
    for k in range(n):
        a0 = math.radians(k * 360 / n); a1 = a0 + math.radians(180 / n)
        d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)), (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=(255, 255, 255, alpha))
    im.paste(Image.alpha_composite(im.convert("RGBA"), L).convert("RGB"))

def _stars(im, rnd, n, area=None):
    d = ImageDraw.Draw(im, "RGBA"); w, h = im.size; x0, y0, x1, y1 = area or (0, 0, w, h)
    for _ in range(n):
        x, y = rnd.randint(x0, x1), rnd.randint(y0, y1); r = rnd.choice((1, 1, 2, 2, 3)); a = rnd.randint(110, 230)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))

def _confetti(im, rnd, n, avoid):
    L = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L); w, h = im.size
    cols = [(255, 120, 180), (255, 209, 102), (120, 215, 255), (182, 156, 255), (157, 255, 208)]
    for _ in range(n):
        x, y = rnd.randint(10, w - 10), rnd.randint(10, h - 10)
        if any(a[0] < x < a[2] and a[1] < y < a[3] for a in avoid): continue
        c = rnd.choice(cols); s = rnd.randint(5, 11)
        if rnd.random() < .5: d.ellipse((x, y, x + s, y + s), fill=(*c, 190))
        else: d.polygon(_rot([(x, y), (x + s * 2, y), (x + s * 2, y + s), (x, y + s)], x, y, rnd.randint(0, 90)), fill=(*c, 190))
    im.paste(Image.alpha_composite(im.convert("RGBA"), L).convert("RGB"))

def _mini_envelope(size, angle):
    S = size * 3; im = Image.new("RGBA", (S, int(S * .72)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w, h = im.size
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=S // 14, fill=(236, 214, 166, 255)); d.rounded_rectangle((S // 40, S // 40, w - S // 40, h - S // 40), radius=S // 16, fill=(255, 244, 222, 255))
    d.polygon([(S // 40, S // 40), (w // 2, int(h * .62)), (w - S // 40, S // 40)], fill=(247, 223, 174, 255))
    d.ellipse((w // 2 - S // 12, int(h * .62) - S // 12, w // 2 + S // 12, int(h * .62) + S // 12), fill=(226, 55, 68, 255))
    return im.resize((size, int(size * .72)), Image.LANCZOS).rotate(angle, expand=True, resample=Image.BICUBIC)

def _paste_c(im, sprite, cx, cy):
    im.paste(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)), sprite)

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

def _center(draw, text, y, fnt, fill, W, shadow=None):
    if shadow: draw.text((W / 2 + 3, y + 4), text, font=fnt, fill=shadow, anchor="ma")
    draw.text((W / 2, y), text, font=fnt, fill=fill, anchor="ma")

def _tiles(im, y, vals, labels, W, tile_w=170, tile_h=124, gap=26, num_size=62, lab_size=21):
    d = ImageDraw.Draw(im, "RGBA"); total = 3 * tile_w + 2 * gap; x = (W - total) // 2
    for v, lab in zip(vals, labels):
        d.rounded_rectangle((x, y, x + tile_w, y + tile_h), radius=26, fill=(17, 24, 74, 255), outline=(255, 255, 255, 110), width=3)
        d.text((x + tile_w / 2, y + tile_h * .43), f"{v:02d}", font=font(num_size, "ExtraBold"), fill=WHITE, anchor="mm")
        d.text((x + tile_w / 2, y + tile_h * .8), lab, font=font(lab_size, "Bold"), fill=(176, 186, 245), anchor="mm"); x += tile_w + gap

def _badge(im, cx, cy, n, r=46):
    d = ImageDraw.Draw(im, "RGBA"); d.ellipse((cx - r - 5, cy - r - 5, cx + r + 5, cy + r + 5), fill=(255, 255, 255, 235)); d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 195, 61, 255))
    t = str(n) if n < 100 else "99+"; d.text((cx, cy + 2), t, font=font(int(r * (1.0 if len(t) == 1 else .78)), "ExtraBold"), fill=(70, 42, 8), anchor="mm")

def hms(ms):
    ms = max(0, int(ms)); s = ms // 1000; return s // 86400, s % 86400 // 3600, s % 3600 // 60

# ---------------------------------------------------------------- 1) ulashish kartasi (chatga yuboriladi) — JPEG
def share_card(name, count, ms_left, lang="uz"):
    T = tx(lang); name = clean_name(name).upper(); W, H = 1080, 1200; rnd = random.Random(11)
    im = _bg_radial(W, H, W / 2, 600, (86, 58, 214), (22, 14, 72)); _rays(im, W / 2, 600)
    _confetti(im, rnd, 70, [(80, 40, 1000, 300), (140, 800, 940, 1110)])
    for (x, y, s, a) in ((170, 360, 120, -22), (150, 560, 100, 18), (275, 725, 90, -12), (905, 430, 120, 20), (950, 635, 100, -16), (810, 760, 90, 14)):
        _paste_c(im, _mini_envelope(s, a), x, y)
    d = ImageDraw.Draw(im, "RGBA")
    poss = T["poss"].format(n=name); f1, _ = _fit(d, poss, lambda s: font(s, "ExtraBold"), 960, 68, 34)
    _center(d, poss, 58, f1, GOLD, W)
    f2, _ = _fit(d, T["title"], lambda s: font(s, "ExtraBold"), 960, 118, 50); _center(d, T["title"], 140, f2, WHITE, W, shadow=(0, 0, 0, 40))
    box = mailbox_art().render(500); im.paste(box, (W // 2 - box.width // 2, 300), box); _badge(im, W // 2 + 190, 415, count)
    ptxt = T["waiting"].format(n=count) if count else T["empty"]; pf, _ = _fit(d, ptxt, lambda s: font(s, "ExtraBold"), 640, 42, 24)
    d.rounded_rectangle((W // 2 - 380, 828, W // 2 + 380, 918), radius=45, fill=(60, 38, 150, 230), outline=(160, 140, 255, 255), width=3); d.text((W // 2, 874), ptxt, font=pf, fill=WHITE, anchor="mm")
    dd, hh, mm = hms(ms_left); _tiles(im, 962, (dd, hh, mm), (T["d"], T["h"], T["m"]), W)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=90, optimize=True); return buf.getvalue()

# ---------------------------------------------------------------- 2) story (9:16): quti yoki archa
def _story_base(rnd):
    W, H = 1080, 1920; im = _bg_vertical(W, H, (28, 48, 112), (8, 13, 40)); _stars(im, rnd, 150)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(L).ellipse((W / 2 - 520, 800, W / 2 + 520, 1700), fill=(90, 130, 255, 26)); im.paste(Image.alpha_composite(im.convert("RGBA"), L).convert("RGB")); return im

def _story_top(im, pill, title, sub, icon_letter, lang, name_for_font):
    W = im.width; d = ImageDraw.Draw(im, "RGBA"); pf = font(30, "Bold"); pw = int(d.textlength(pill, font=pf)) + 90
    d.rounded_rectangle((W / 2 - pw / 2, 190, W / 2 + pw / 2, 262), radius=36, fill=(255, 209, 102, 38), outline=GOLD, width=3); d.text((W / 2, 226), pill, font=pf, fill=GOLD, anchor="mm")
    tf, _ = _fit(d, title, lambda s: serif(s, title), 940, 96, 44); d.text((W / 2, 395), title, font=tf, fill=WHITE, anchor="mm")
    sf, _ = _fit(d, sub, lambda s: font(s, "Bold"), 860, 40, 26); tw = d.textlength(sub, font=sf); ix = W / 2 - tw / 2 - 18
    d.text((W / 2 + (30 if icon_letter else 0), 500), sub, font=sf, fill=GOLD, anchor="mm")
    if icon_letter: _letter_icon(d, W / 2 - tw / 2 - 6, 502, 22)

def _story_bottom(im, T, site):
    W, H = im.size; d = ImageDraw.Draw(im, "RGBA"); lf = font(38, "Bold"); lw = d.textlength(T["link"], font=lf)
    bw = int(lw + 190); x0, x1, y0, y1 = W / 2 - bw / 2, W / 2 + bw / 2, 1560, 1664
    d.rounded_rectangle((x0, y0, x1, y1), radius=52, fill=(255, 255, 255, 18)); _dashed_rrect(d, (x0, y0, x1, y1), 52, (255, 209, 102, 255), 4)
    _chain(d, x0 + 70, (y0 + y1) / 2, 17, (255, 209, 102), 5); d.text((x0 + 118, (y0 + y1) / 2 + 1), T["link"], font=lf, fill=WHITE, anchor="lm")
    if site: d.text((W / 2, 1735), site, font=font(30, "Bold"), fill=(150, 165, 215), anchor="mm")

def story_box(name, count, lang="uz", site=""):
    T = tx(lang); name = clean_name(name); im = _story_base(random.Random(5)); title = T["story_box"].format(n=name)
    _story_top(im, T["pill"], title, (T["secret"].format(n=count) if count else T["secret0"]), True, lang, name)
    box = mailbox_art().render(700); im.paste(box, (im.width // 2 - box.width // 2, 780), box); _story_bottom(im, T, site)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); return buf.getvalue()

def story_tree(name, level, friends, lang="uz", site=""):
    T = tx(lang); name = clean_name(name); im = _story_base(random.Random(9)); title = T["story_tree"].format(n=name)
    _story_top(im, T["pill_tree"], title, (T["tree_sub_n"].format(n=friends) if friends else T["tree_sub"]), False, lang, name)
    tr = tree_art(max(0, min(16, level))).render(790); im.paste(tr, (im.width // 2 - tr.width // 2, 700), tr); _story_bottom(im, T, site)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); return buf.getvalue()
