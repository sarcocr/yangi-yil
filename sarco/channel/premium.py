"""Premium dizayn dvigateli (faqat Pillow): kanal postlari uchun «sahna + shisha panel + tipografiya».
Qatlamlar: 1) sahna (osmon gradienti, nur dog'lari, yulduzlar, oy/shimol nuri, qorli archalar, gulchambar/shar bezaklari)
          2) shisha panel (orqa fonni xiralashtirib, oltin hoshiya bilan)  3) matn (oltin gradientli sarlavha, ixcham tipografiya)
          4) jonli qatlamlar (chiroqlar yilt-yilti, qor, yaltirash) — GIF/video uchun.
Hamma narsa params (JSON) dan qayta chiziladi; shriftlar loyiha ichida (assets/fonts), tizim shriftlariga bog'liq emas."""
import math, os, random
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

A = os.path.join(os.path.dirname(__file__), "assets"); FD = os.path.join(A, "fonts"); ED = os.path.join(A, "emoji")
HANDLE = "@Yangiyil_Tabrigi2027"
SIZES = {"square": (1080, 1080), "portrait": (1080, 1350)}
GEOM = {"portrait": dict(top=250, bottom=245, kick=62, body_top=168, body_bot=132), "square": dict(top=205, bottom=175, kick=54, body_top=150, body_bot=120)}

THEMES = {
    "midnight": dict(top=(7, 11, 38), bot=(28, 34, 92), glow=(80, 100, 220), warm=(255, 190, 100), accent=(238, 196, 106), hi=(255, 240, 186), lo=(176, 124, 40), ink=(252, 246, 232), tree=(5, 9, 28), snow=(226, 236, 255), bulbs=[(255, 214, 120), (255, 150, 90), (140, 200, 255), (255, 255, 255)]),
    "emerald": dict(top=(2, 26, 24), bot=(10, 78, 62), glow=(40, 180, 130), warm=(255, 200, 110), accent=(240, 204, 120), hi=(255, 242, 196), lo=(176, 128, 44), ink=(250, 248, 236), tree=(2, 20, 18), snow=(226, 246, 238), bulbs=[(255, 214, 120), (255, 120, 100), (255, 255, 255), (150, 240, 200)]),
    "ruby": dict(top=(38, 6, 18), bot=(126, 22, 44), glow=(220, 60, 90), warm=(255, 190, 120), accent=(246, 216, 162), hi=(255, 244, 222), lo=(190, 140, 76), ink=(255, 247, 238), tree=(28, 4, 12), snow=(255, 236, 240), bulbs=[(255, 224, 150), (255, 130, 120), (255, 255, 255), (255, 190, 90)]),
    "aurora": dict(top=(4, 12, 34), bot=(12, 62, 84), glow=(60, 240, 170), warm=(190, 150, 255), accent=(196, 240, 255), hi=(255, 255, 255), lo=(110, 180, 220), ink=(244, 252, 255), tree=(3, 10, 26), snow=(224, 244, 255), bulbs=[(190, 240, 255), (170, 150, 255), (140, 255, 200), (255, 255, 255)]),
    "royal": dict(top=(18, 8, 48), bot=(74, 32, 126), glow=(150, 90, 255), warm=(255, 196, 120), accent=(240, 200, 116), hi=(255, 240, 190), lo=(178, 124, 46), ink=(252, 246, 236), tree=(14, 6, 36), snow=(240, 232, 255), bulbs=[(255, 214, 120), (255, 150, 200), (160, 200, 255), (255, 255, 255)]),
    "frost": dict(top=(12, 30, 66), bot=(64, 116, 176), glow=(150, 210, 255), warm=(255, 224, 170), accent=(255, 238, 200), hi=(255, 255, 250), lo=(190, 160, 100), ink=(255, 255, 255), tree=(8, 22, 52), snow=(240, 248, 255), bulbs=[(255, 244, 200), (190, 225, 255), (255, 255, 255), (255, 190, 160)]),
}
THEME_ORDER = list(THEMES)
DECORS = ["garland", "baubles", "moon"]
BALL_COLORS = [(214, 40, 58), (238, 196, 106), (70, 130, 230), (240, 240, 250), (60, 180, 130), (200, 90, 200)]
ICON = {"fact": "bulb", "tip": "gift", "wish": "tree", "quote": "star", "gif": "snow", "video": "snow", "newyear": "fire", "countdown": "clock"}

# ------------------------------------------------------------------ yordamchilar
@lru_cache(maxsize=None)
def font(name, size, wght=None):
    f = ImageFont.truetype(os.path.join(FD, name), size)
    if wght: f.set_variation_by_axes([wght])
    return f

def mix(a, b, k): return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(len(a)))

@lru_cache(maxsize=64)
def vgrad(w, h, stops):
    """stops: ((t, (r,g,b)), ...) — vertikal gradient."""
    col = Image.new("RGB", (1, 256)); px = col.load()
    for y in range(256):
        t = y / 255
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t0 <= t <= t1: px[0, y] = mix(c0, c1, (t - t0) / max(1e-6, t1 - t0)); break
    return col.resize((w, h), Image.BILINEAR)

@lru_cache(maxsize=64)
def sprite(r, color):
    """Yumshoq nur dog'i (RGBA), diametri 4r."""
    s = max(8, 4 * r); m = Image.radial_gradient("L").resize((s, s)).point(lambda v: int(255 * max(0, 1 - v / 175) ** 2.2))
    im = Image.new("RGBA", (s, s), color + (255,)); im.putalpha(m); return im

@lru_cache(maxsize=32)
def emoji(name, size):
    im = Image.open(os.path.join(ED, name + ".png")).convert("RGBA"); k = size / max(im.size); return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)

@lru_cache(maxsize=2)
def logo(size):
    im = Image.open(os.path.join(A, "logo.png")).convert("RGBA").resize((size, size), Image.LANCZOS); m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), radius=size * 4 // 4, fill=255); im.putalpha(m.resize((size, size), Image.LANCZOS)); return im

def rrect_mask(w, h, r, ss=3):
    m = Image.new("L", (w * ss, h * ss), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius=r * ss, fill=255); return m.resize((w, h), Image.LANCZOS)

# ------------------------------------------------------------------ sahna
def _tree(d, cx, base, h, col, snow=None):
    """Bir archa: 4 pog'ona, pastki chekkasi yumaloq; qor — har pog'onaning yuqori qismida bo'laklar."""
    n = 4; tr = h * .05; d.rectangle((cx - tr, base - h * .06, cx + tr, base + 20), fill=col); tiers = []
    for i in range(n):
        ty = base - h + i * h * .2; by = ty + h * .4; hw = h * .27 * (.45 + .55 * (i + 1) / n); tiers.append((ty, by, hw))
        d.polygon([(cx, ty), (cx - hw, by), (cx - hw * .5, by + h * .02), (cx, by - h * .015), (cx + hw * .5, by + h * .02), (cx + hw, by)], fill=col)
    if snow:
        for ty, by, hw in tiers:
            k = .5; lx, rx, yy = cx - hw * k, cx + hw * k, ty + (by - ty) * k
            d.polygon([(cx, ty), (lx, yy), (rx, yy)], fill=snow)
            for j in range(3):
                x = lx + (rx - lx) * (j + .5) / 3; rr = (rx - lx) / 6.2; d.ellipse((x - rr, yy - rr * .8, x + rr, yy + rr * 1.1), fill=snow)

def _forest(img, T, rnd, W, H, bulbs):
    band = 380; layers = [(.5, 90, 150, 17, False), (.75, 120, 200, 13, False), (1.0, 150, 255, 9, True)]
    for depth, hmin, hmax, count, near in layers:
        L = Image.new("RGBA", (W * 2, band * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        col = mix(T["bot"], T["tree"], .3 + .7 * depth) + (255,); base = band * 2 - (46 if near else 80 - int(36 * depth)) * 2
        snow = mix(T["snow"], T["bot"], .12) + (245,) if near else None
        for i in range(count):
            cx = (i + .15 + rnd.random() * .7) * W * 2 / count; h = rnd.randint(hmin, hmax) * 2; _tree(d, cx, base + rnd.randint(-10, 10), h, col, snow)
            if near:
                for _ in range(rnd.randint(2, 4)):
                    ly = base - h * rnd.uniform(.2, .8); lw = h * .27 * (.45 + .55 * (1 - (base - ly) / h)) * .5; bulbs.append(((cx + rnd.uniform(-lw, lw)) / 2, (H - band) + ly / 2, rnd.choice(T["bulbs"]), 1))
        img.alpha_composite(L.resize((W, band), Image.LANCZOS), (0, H - band))
    gy = H - 70; G = Image.new("L", (W, 160), 0); pts = [(x, 40 + 14 * math.sin(x / 150 + 1) + 8 * math.sin(x / 60)) for x in range(0, W + 20, 20)] + [(W, 160), (0, 160)]; ImageDraw.Draw(G).polygon(pts, fill=255)
    sh = vgrad(W, 160, ((0, mix(T["snow"], T["bot"], .08)), (1, mix(T["snow"], T["bot"], .5)))).convert("RGBA"); sh.putalpha(G); img.alpha_composite(sh, (0, gy - 40))

def _stars(img, rnd, W, H, T):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for _ in range(140):
        x, y = rnd.random() * W, rnd.random() ** 1.4 * H * .62; r = rnd.choice((1, 1, 1.5, 2)); a = rnd.randint(90, 230); d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
    for _ in range(9):
        x, y = rnd.random() * W, rnd.random() * H * .4; r = rnd.randint(9, 17); c = (255, 255, 255, 190); d.line((x - r, y, x + r, y), fill=c, width=2); d.line((x, y - r, x, y + r), fill=c, width=2)
    img.alpha_composite(L)

def _glows(img, T, rnd, W, H):
    g = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    spots = [(.5, .28, .5, T["glow"], 120), (.1, .08, .32, T["glow"], 90), (.92, .2, .3, T["warm"], 60), (.5, 1.0, .55, T["warm"], 105), (.15, .75, .3, T["glow"], 60)]
    for fx, fy, fr, col, a in spots:
        r = fr * W / 4; cx, cy = fx * W / 4, fy * H / 4; d.ellipse((cx - r, cy - r * .8, cx + r, cy + r * .8), fill=col + (a,))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(26)).resize((W, H), Image.BICUBIC))
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)           # bokeh
    for _ in range(26):
        x, y, r = rnd.random() * W, rnd.random() * H * .8, rnd.randint(14, 46); c = rnd.choice(T["bulbs"] + [T["glow"]]); d.ellipse((x - r, y - r, x + r, y + r), fill=c + (rnd.randint(14, 34),))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(4)))

def _moon(img, T, W, H):
    cx, cy, r = int(W * .82), 128, 56; glow = sprite(r * 2, mix(T["hi"], T["warm"], .4)); img.alpha_composite(glow, (cx - glow.width // 2, cy - glow.height // 2))
    m = Image.new("RGBA", (r * 8, r * 8), (0, 0, 0, 0)); d = ImageDraw.Draw(m); c = r * 4
    d.ellipse((c - r * 4 + 8, c - r * 4 + 8, c + r * 4 - 8, c + r * 4 - 8), fill=(250, 244, 226, 255))
    for ox, oy, rr, a in ((-.3, -.2, .28, 14), (.25, .1, .22, 12), (-.1, .35, .18, 10), (.35, -.3, .14, 12)): d.ellipse((c + ox * r * 4 - rr * r * 4, c + oy * r * 4 - rr * r * 4, c + ox * r * 4 + rr * r * 4, c + oy * r * 4 + rr * r * 4), fill=(190, 180, 160, a))
    m = m.resize((r * 2, r * 2), Image.LANCZOS); img.alpha_composite(m, (cx - r, cy - r))

def _aurora(img, T, rnd, W, H):
    L = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for k, col in enumerate((T["glow"], T["warm"])):
        ph, amp, y0 = rnd.random() * 6, 28 + 16 * k, 150 + 70 * k; top = [(x, y0 + amp * math.sin(x / 90 + ph)) for x in range(0, W // 2 + 10, 10)]
        d.polygon(top + [(x, y + 70 + 20 * math.sin(x / 50)) for x, y in reversed(top)], fill=col + (95,))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(20)).resize((W, H), Image.BICUBIC))

def _garland(img, T, rnd, W, bulbs):
    d = ImageDraw.Draw(img); n = 3; seg = W / n
    for i in range(n):
        x0, x1 = i * seg - 20, (i + 1) * seg + 20; sag = 78 + 18 * (i % 2); pts = [(x0 + (x1 - x0) * t / 40, 14 + sag * 4 * (t / 40) * (1 - t / 40)) for t in range(41)]
        d.line(pts, fill=(14, 22, 18, 255), width=5)
        for j in range(1, 14):
            t = j / 14; x = x0 + (x1 - x0) * t; y = 14 + sag * 4 * t * (1 - t) + 2; c = T["bulbs"][(i * 14 + j) % len(T["bulbs"])]
            d.rectangle((x - 4, y, x + 4, y + 10), fill=(20, 28, 22, 255)); d.ellipse((x - 8, y + 6, x + 8, y + 30), fill=mix(c, (0, 0, 0), .35) + (255,)); bulbs.append((x, y + 18, c, 0))

def _ball(r, color):
    ss = 4; R = r * ss; D = 2 * R; dark, light = mix(color, (0, 0, 0), .5), mix(color, (255, 255, 255), .55); body = Image.new("RGB", (D, D), dark); d = ImageDraw.Draw(body)
    for i in range(14):
        k = i / 13; rr = R * (1 - .78 * k); ox, oy = -.30 * R * k, -.34 * R * k; d.ellipse((R + ox - rr, R + oy - rr, R + ox + rr, R + oy + rr), fill=mix(dark, light, k ** .8))
    body = body.filter(ImageFilter.GaussianBlur(R * .05)); m = Image.new("L", (D, D), 0); ImageDraw.Draw(m).ellipse((0, 0, D - 1, D - 1), fill=255); out = Image.new("RGBA", (D, D), (0, 0, 0, 0)); out.paste(body, (0, 0), m)
    sp = Image.new("L", (D, D), 0); ImageDraw.Draw(sp).ellipse((R * .42, R * .28, R * .86, R * .62), fill=240); out.paste(Image.new("RGBA", (D, D), (255, 255, 255, 255)), (0, 0), ImageChops.multiply(sp.filter(ImageFilter.GaussianBlur(R * .05)), m))
    ImageDraw.Draw(out).arc((R * .15, R * .15, D - R * .15, D - R * .15), 20, 160, fill=mix(color, (255, 255, 255), .25) + (150,), width=int(R * .06))
    return out.resize((r * 2, r * 2), Image.LANCZOS)

def _baubles(img, T, rnd, W, H):
    d = ImageDraw.Draw(img); xs = [64, 160, 250, W - 250, W - 160, W - 64]; cols = rnd.sample(BALL_COLORS, len(BALL_COLORS))
    for i, x in enumerate(xs):
        r = rnd.choice((30, 36, 42, 48)); ln = rnd.randint(70, 150) if i not in (0, 5) else rnd.randint(110, 170); col = cols[i]
        d.line((x, -4, x, ln), fill=mix(T["accent"], (0, 0, 0), .35) + (255,), width=2); d.rounded_rectangle((x - 8, ln - 4, x + 8, ln + 10), radius=3, fill=T["accent"] + (255,))
        gl = sprite(r, col); gl = gl.resize((r * 4, r * 4)); gl.putalpha(gl.getchannel("A").point(lambda v: v // 4)); img.alpha_composite(gl, (x - r * 2, ln + 8 + r - r * 2))
        img.alpha_composite(_ball(r, col), (x - r, ln + 8))

def build_scene(theme, decor, fmt, seed):
    """-> (base RGBA, bulbs[(x, y, rang, 0/1)]). Panel va matnsiz sahna."""
    W, H = SIZES[fmt]; T = THEMES[theme]; rnd = random.Random(f"{theme}|{decor}|{fmt}|{seed}"); bulbs = []
    img = vgrad(W, H, ((0, T["top"]), (.55, mix(T["top"], T["bot"], .65)), (1, T["bot"]))).convert("RGBA")
    _glows(img, T, rnd, W, H); _stars(img, rnd, W, H, T)
    if theme == "aurora": _aurora(img, T, rnd, W, H)
    if decor == "moon": _moon(img, T, W, H)
    _forest(img, T, rnd, W, H, bulbs)
    if decor == "garland": _garland(img, T, rnd, W, bulbs)
    if decor == "baubles": _baubles(img, T, rnd, W, H)
    vg = Image.radial_gradient("L").resize((W, H)).point(lambda v: int(max(0, v - 120) * 1.1)); dark = Image.new("RGBA", (W, H), (0, 0, 0, 255)); dark.putalpha(vg.point(lambda v: min(140, v)))
    img.alpha_composite(dark)
    return img, bulbs

# ------------------------------------------------------------------ matn bloklari
def wrap(d, text, f, max_w):
    out = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= max_w: cur = t
            else:
                if cur: out.append(cur)
                cur = w
        out.append(cur)
    return out

def fit(d, text, name, sizes, max_w, max_h, lh=1.16, max_lines=99, wght=None):
    """Sig'adigan eng katta o'lcham: (font, qatorlar, qator balandligi). Sig'masa ValueError."""
    for s in sizes:
        f = font(name, s, wght); lines = wrap(d, text, f, max_w)
        if len(lines) <= max_lines and len(lines) * s * lh <= max_h and all(d.textlength(l, font=f) <= max_w for l in lines): return f, lines, int(s * lh)
    raise ValueError("matn kartaga sig‘madi")

def spaced(d, cx, y, text, f, fill, tr, anchor="ma"):
    w = sum(d.textlength(c, font=f) for c in text) + tr * (len(text) - 1); x = cx - w / 2
    for c in text: d.text((x, y), c, font=f, fill=fill, anchor="la" if anchor == "ma" else anchor); x += d.textlength(c, font=f) + tr
    return w

def gold_text(layer, lines, f, cx, y, lh, T, glow=True):
    """Oltin gradient + yumshoq soya/nur bilan matn bloki."""
    W, H = layer.size; mask = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mask)
    for i, l in enumerate(lines): md.text((cx, y + i * lh), l, font=f, fill=255, anchor="ma")
    bb = mask.getbbox()
    if not bb: return
    sh = ImageChops.offset(mask, 0, 5).filter(ImageFilter.GaussianBlur(7)); layer.paste(Image.new("RGBA", (W, H), (0, 0, 0, 255)), (0, 0), sh.point(lambda v: int(v * .55)))
    if glow: layer.paste(Image.new("RGBA", (W, H), T["accent"] + (255,)), (0, 0), mask.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .32)))
    g = vgrad(bb[2] - bb[0], bb[3] - bb[1], ((0, T["hi"]), (.45, T["accent"]), (1, T["lo"]))).convert("RGBA"); layer.paste(g, (bb[0], bb[1]), mask.crop(bb))

def plain_text(layer, lines, f, cx, y, lh, fill):
    d = ImageDraw.Draw(layer)
    for i, l in enumerate(lines): d.text((cx, y + i * lh), l, font=f, fill=fill, anchor="ma")

def divider(layer, cx, y, T, half=150):
    d = ImageDraw.Draw(layer)
    for side in (-1, 1):
        for i in range(half):
            a = int(210 * (1 - i / half) ** 1.5); x = cx + side * (22 + i); d.point((x, y), fill=T["accent"] + (a,)); d.point((x, y + 1), fill=T["accent"] + (a // 2,))
    d.polygon([(cx, y - 8), (cx + 8, y), (cx, y + 8), (cx - 8, y)], fill=T["accent"] + (255,)); d.ellipse((cx - 3, y - 3, cx + 3, y + 3), fill=mix(T["top"], (0, 0, 0), .5) + (255,))
    for s in (-1, 1): d.ellipse((cx + s * 20 - 2, y - 2, cx + s * 20 + 2, y + 2), fill=T["hi"] + (255,))

def kicker(layer, cx, y, label, icon, T, h=64):
    d = ImageDraw.Draw(layer); f = font("Montserrat-VF.ttf", 25, 700); tr = 5; tw = sum(d.textlength(c, font=f) for c in label) + tr * (len(label) - 1); ic = emoji(icon, 36) if icon else None
    w = int(tw + 76 + (ic.width + 14 if ic else 0)); x0 = cx - w // 2
    pill = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0)); pd = ImageDraw.Draw(pill); pd.rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), radius=h * 3 // 2, fill=T["accent"] + (34,), outline=T["accent"] + (230,), width=5)
    layer.alpha_composite(pill.resize((w, h), Image.LANCZOS), (x0, y)); x = x0 + 38
    if ic: layer.alpha_composite(ic, (x, y + (h - ic.height) // 2)); x += ic.width + 14
    for c in label: d.text((x, y + h // 2 + 1), c, font=f, fill=T["hi"] + (255,), anchor="lm"); x += d.textlength(c, font=f) + tr

def footer(layer, cx, y, T):
    d = ImageDraw.Draw(layer); f = font("Montserrat-VF.ttf", 24, 600); lg = logo(58); tw = d.textlength(HANDLE, font=f); w = int(58 + 18 + tw); x0 = cx - w // 2
    layer.alpha_composite(lg, (x0, y)); d.text((x0 + 76, y + 29), HANDLE, font=f, fill=mix(T["ink"], T["top"], .15) + (235,), anchor="lm")

def corner_gems(layer, box, T):
    d = ImageDraw.Draw(layer); x0, y0, x1, y1 = box; cxm = (x0 + x1) // 2
    for (x, y) in ((cxm, y0), (cxm, y1)):
        d.polygon([(x, y - 11), (x + 11, y), (x, y + 11), (x - 11, y)], fill=T["accent"] + (255,)); d.polygon([(x, y - 5), (x + 5, y), (x, y + 5), (x - 5, y)], fill=mix(T["top"], (0, 0, 0), .4) + (255,))
    for (x, y) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)): d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=T["accent"] + (255,))

def build_panel(base, fmt, T):
    """-> (panel RGBA butun kadr o'lchamida, box). Shisha: orqa fon xiralashtiriladi + qora-ko'k qoplama + oltin hoshiya."""
    W, H = base.size; g = GEOM[fmt]; box = (64, g["top"], W - 64, H - g["bottom"]); w, h = box[2] - box[0], box[3] - box[1]; R = 54
    crop = base.crop(box).filter(ImageFilter.GaussianBlur(24)).convert("RGB"); tint = Image.new("RGB", (w, h), mix(T["top"], (0, 0, 0), .35))
    crop = Image.blend(crop, tint, .58); lite = vgrad(w, h, ((0, (255, 255, 255)), (.35, mix(T["glow"], (255, 255, 255), .5)), (1, (0, 0, 0)))); crop = Image.blend(crop, lite, .06)
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0)); m = rrect_mask(w, h, R)
    shadow = Image.new("L", (W, H), 0); shadow.paste(m, (box[0], box[1] + 16)); shadow = shadow.filter(ImageFilter.GaussianBlur(26)); panel.paste(Image.new("RGBA", (W, H), (0, 0, 0, 255)), (0, 0), shadow.point(lambda v: int(v * .62)))
    panel.paste(crop.convert("RGBA"), (box[0], box[1]), m)
    inner = rrect_mask(w - 8, h - 8, R - 4); b2 = Image.new("L", (w, h), 0); b2.paste(inner, (4, 4)); border = ImageChops.subtract(m, b2)
    gold = vgrad(w, h, ((0, T["hi"]), (.3, T["accent"]), (.7, T["lo"]), (1, T["accent"]))).convert("RGBA"); panel.paste(gold, (box[0], box[1]), border)
    ss = 3; th = Image.new("L", (w * ss, h * ss), 0); ImageDraw.Draw(th).rounded_rectangle((18 * ss, 18 * ss, (w - 18) * ss, (h - 18) * ss), radius=(R - 14) * ss, outline=255, width=ss + 1)
    panel.paste(Image.new("RGBA", (w, h), T["accent"] + (255,)), (box[0], box[1]), th.resize((w, h), Image.LANCZOS).point(lambda v: int(v * .4)))
    return panel, box

def build_text(p, fmt, T, box):
    """Matn qatlami. p: kind, head, title, hook, body. Qaytaradi RGBA (butun kadr)."""
    W, H = SIZES[fmt]; layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer); g = GEOM[fmt]; cx = W // 2; kind = p.get("kind", "wish")
    mw = box[2] - box[0] - 170; y0, y1 = box[1] + g["body_top"], box[3] - g["body_bot"]; ch = y1 - y0
    kicker(layer, cx, box[1] + g["kick"], p.get("head") or "YANGI YIL", ICON.get(kind), T); corner_gems(layer, box, T)
    footer(layer, cx, box[3] - 96, T)
    hook, body = (p.get("hook") or "").strip(), (p.get("body") or "").strip()
    if kind in ("fact", "tip") and hook:
        hf, hl, hlh = fit(d, hook, "Cardo-Bold.ttf", range(100, 51, -4), mw, ch * .46, 1.1, 4); bf, bl, blh = fit(d, body, "Cardo-Regular.ttf", range(50, 31, -2), mw, ch - len(hl) * hlh - 96, 1.3)
        tot = len(hl) * hlh + 70 + len(bl) * blh; y = y0 + (ch - tot) // 2; gold_text(layer, hl, hf, cx, y, hlh, T); y += len(hl) * hlh + 36; divider(layer, cx, y, T); y += 36
        plain_text(layer, bl, bf, cx, y, blh, T["ink"] + (244,))
    elif kind == "newyear":
        yf = font("Cardo-Bold.ttf", 250 if fmt == "portrait" else 190); gold_text(layer, ["2027"], yf, cx, y0 - 10, 0, T); y = y0 + (315 if fmt == "portrait" else 235)
        bf, bl, blh = fit(d, body, "Cardo-Italic.ttf", range(56, 34, -2), mw, y1 - y - 10, 1.28); plain_text(layer, bl, bf, cx, y, blh, T["ink"] + (248,))
    else:                                                       # wish / quote / gif / video
        q = font("Cardo-Bold.ttf", 190); qh = 96 if fmt == "portrait" else 70
        d.text((cx, y0 - 38), "“", font=q, fill=T["accent"] + (235,), anchor="ma")
        sign = (p.get("title") or "").strip(); sh = 74 if sign else 20
        bf, bl, blh = fit(d, body, "Cardo-Italic.ttf", range(78, 38, -3) if kind == "quote" else range(70, 36, -3), mw, ch - qh - sh - 20, 1.26)
        tot = len(bl) * blh; y = y0 + qh + max(0, (ch - qh - sh - tot) // 2) - 6; plain_text(layer, bl, bf, cx, y, blh, T["ink"] + (250,)); y += tot + 24
        if sign: divider(layer, cx, y + 8, T, 90); d.text((cx, y + 30), sign, font=font("CrimsonText-SemiBoldItalic.ttf", 44), fill=T["accent"] + (255,), anchor="ma")
    return layer

# ------------------------------------------------------------------ jonli qatlamlar
def make_flakes(seed, W, H, n=70):
    r = random.Random(f"snow{seed}"); return [dict(x=r.random() * W, y=r.random() * H, k=r.choice((1, 1, 2)), r=r.choice((2, 2, 3, 3, 5)), ph=r.random() * math.tau, sw=r.choice((1, 1, 2)), a=r.randrange(110, 230)) for _ in range(n)]

def snow_layer(flakes, t, W, H, scale=1.0):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for f in flakes:
        y = (f["y"] * scale + f["k"] * t * H) % H; x = (f["x"] * scale + 16 * scale * math.sin(f["ph"] + math.tau * f["sw"] * t)) % W; r = f["r"] * W / 1080 * 1.3
        if r > 3.2 * W / 1080 * 1.3: d.ellipse((x - r * 1.9, y - r * 1.9, x + r * 1.9, y + r * 1.9), fill=(255, 255, 255, f["a"] // 5))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, f["a"]))
    return L

def bulb_layer(bulbs, t, W, H, scale=1.0):
    """t None -> hammasi yonib turadi (rasm); aks holda t in [0,1) bo'yicha yilt-yilt (aylanish butun sonli — takror uzluksiz)."""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for i, (x, y, col, kind) in enumerate(bulbs):
        k = .8 if t is None else .5 + .5 * math.sin(math.tau * (t * (1 + i % 2) + i * .37)); rad = max(3, int((9 if kind == 0 else 5.5) * scale)); s = sprite(rad, col)
        sp = s.copy(); sp.putalpha(s.getchannel("A").point(lambda v, k=k: int(v * k * .9))); px, py = int(x * scale), int(y * scale); L.alpha_composite(sp, (px - sp.width // 2, py - sp.height // 2))
        c = max(1.6, rad * (.3 if kind == 0 else .36)); d.ellipse((px - c, py - c, px + c, py + c), fill=mix(col, (255, 255, 255), .6) + (int(120 + 135 * k),))
    return L

GLINTS = [(.17, .22, 1), (.84, .24, 2), (.5, .18, 3), (.12, .74, 2), (.9, .8, 1), (.3, .12, 4), (.72, .1, 3)]
def glint_layer(t, W, H, fmt):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for fx, fy, k in GLINTS:
        a = max(0, math.sin(math.tau * (t * (1 + k % 2) + k * .21))) ** 4
        if a < .04: continue
        x, y = fx * W, fy * H; r = (14 + 8 * k) * W / 1080 * (.6 + .6 * a); c = (255, 255, 255, int(235 * a))
        d.polygon([(x, y - r), (x + r * .14, y - r * .14), (x + r, y), (x + r * .14, y + r * .14), (x, y + r), (x - r * .14, y + r * .14), (x - r, y), (x - r * .14, y - r * .14)], fill=c)
    return L

@lru_cache(maxsize=4)
def shine_band(W, H):
    strip = Image.new("L", (W * 3, H), 0); sd = ImageDraw.Draw(strip); bw = int(W * .32)
    for i in range(bw * 2):
        sd.line((W * 3 // 2 - bw + i, 0, W * 3 // 2 - bw + i, H), fill=int(255 * math.sin(math.pi * i / (bw * 2)) ** 2))
    return strip.transform((W * 3, H), Image.AFFINE, (1, .38, -H * .19, 0, 1, 0), Image.BILINEAR)

# ------------------------------------------------------------------ umumiy interfeys
def design_of(p):
    seed = int(p.get("seed", 7)); theme = p.get("template") if p.get("template") in THEMES else THEME_ORDER[seed % len(THEME_ORDER)]
    decor = p.get("style") if p.get("style") in DECORS else DECORS[seed % len(DECORS)]; fmt = p.get("fmt") if p.get("fmt") in SIZES else "portrait"
    return theme, decor, fmt, seed

def split_text(p):
    """hook/body yo'q bo'lsa matnni ajratadi: fakt/maslahat uchun birinchi qator — sarlavha."""
    q = dict(p); body = (q.get("body") or "").strip()
    if "hook" not in q:
        kind = q.get("kind")
        if kind in ("fact", "tip") and "\n" in body: q["hook"], q["body"] = body.split("\n", 1)
        else: q["hook"], q["body"] = "", body
    q["kind"] = q.get("kind") or "wish"; return q

class Post:
    """Bitta post uchun hamma qatlamlar (bir marta quriladi; GIF/video kadrlari shundan yig'iladi)."""
    def __init__(self, p):
        p = split_text(p); self.theme, self.decor, self.fmt, self.seed = design_of(p); self.T = THEMES[self.theme]; self.W, self.H = SIZES[self.fmt]
        self.base, self.bulbs = build_scene(self.theme, self.decor, self.fmt, self.seed); self.panel, self.box = build_panel(self.base, self.fmt, self.T); self.text = build_text(p, self.fmt, self.T, self.box)
        self.flakes = make_flakes(self.seed, self.W, self.H)

    def still(self):
        img = self.base.copy(); img.alpha_composite(bulb_layer(self.bulbs, None, self.W, self.H)); img.alpha_composite(snow_layer(self.flakes, .37, self.W, self.H))
        img.alpha_composite(self.panel); img.alpha_composite(self.text); img.alpha_composite(glint_layer(.2, self.W, self.H, self.fmt)); return img.convert("RGB")

    def frame(self, t, out_w, zoom=1.0, panel_a=1.0, text_a=1.0, rise=0, shine=None, fade=1.0):
        """t in [0,1). out_w — chiqish kengligi. zoom>1: fon sekin yaqinlashadi."""
        W, H = self.W, self.H; ow = out_w; oh = int(H * ow / W)
        if zoom > 1.0001: cw, ch = W / zoom, H / zoom; bg = self.base.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((ow, oh), Image.BILINEAR)
        else: bg = self.base.resize((ow, oh), Image.LANCZOS) if ow != W else self.base.copy()
        sc = ow / W; bg.alpha_composite(bulb_layer(self.bulbs, t, ow, oh, sc)); bg.alpha_composite(snow_layer(self.flakes, t, ow, oh, sc))
        pn = self.panel.resize((ow, oh), Image.LANCZOS) if ow != W else self.panel
        if panel_a < 1: pn = pn.copy(); pn.putalpha(pn.getchannel("A").point(lambda v: int(v * panel_a)))
        bg.alpha_composite(pn); tx = self.text.resize((ow, oh), Image.LANCZOS) if ow != W else self.text
        if rise: tx = ImageChops.offset(tx, 0, int(rise * sc))
        if text_a < 1: tx = tx.copy(); tx.putalpha(tx.getchannel("A").point(lambda v: int(v * text_a)))
        bg.alpha_composite(tx)
        if shine is not None and text_a >= 1:
            band = shine_band(ow, oh).crop((int(shine * ow * 2), 0, int(shine * ow * 2) + ow, oh)); m = ImageChops.multiply(band, tx.getchannel("A")).point(lambda v: int(v * .5)); bg.paste(Image.new("RGBA", (ow, oh), (255, 255, 255, 255)), (0, 0), m)
        bg.alpha_composite(glint_layer(t, ow, oh, self.fmt)); out = bg.convert("RGB")
        if fade < 1: out = Image.blend(Image.new("RGB", out.size, (0, 0, 0)), out, max(0, fade))
        return out

def render_still(p): return Post(p).still()
