"""Greeting card renderer (Pillow): 10 original designs, 3 formats.
Layout contract (so text never collides with decoration): decorations live in the top band (0-27% of height)
and the bottom band (last 9%); the text block (year, recipient, message, sender) sits in between.
Font dir is configurable via SARCO_FONT_DIR; DejaVu covers Latin, Cyrillic and Uzbek Latin."""
import os, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FORMATS = {"story": (1080, 1920), "square": (1080, 1080), "portrait": (1080, 1350)}
_BUNDLED = os.path.join(os.path.dirname(__file__), "fonts")   # DejaVu is shipped with the app: no dependence on system fonts
FONT_DIR = os.environ.get("SARCO_FONT_DIR") or _BUNDLED

def _font(bold_serif: bool, size: int):
    name = "DejaVuSerif-Bold.ttf" if bold_serif else "DejaVuSans.ttf"
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)

def _fontf(name: str, size: int):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)

# Text styles for the in-chat card builder: (title font, body font, gold shadow?)
STYLES = {"classic": ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf", False),
          "script":  ("DejaVuSerif-BoldItalic.ttf", "DejaVuSerif-Italic.ttf", False),
          "festive": ("DejaVuSerif-Bold.ttf", "DejaVuSans.ttf", True)}
STYLE_ORDER = list(STYLES)

def _wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w: cur = trial
        else:
            if cur: lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])

def _gradient(w, h, top, bottom):
    mask = Image.linear_gradient("L").resize((w, h))
    return Image.composite(Image.new("RGB", (w, h), bottom), Image.new("RGB", (w, h), top), mask)

def _star(d, cx, cy, r, fill, inner=.45):
    pts = [(cx + (r if i % 2 == 0 else r * inner) * math.sin(i * math.pi / 5),
            cy - (r if i % 2 == 0 else r * inner) * math.cos(i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill=fill)

def _flake(d, cx, cy, r, fill, w=3):
    for k in range(6):
        a = k * math.pi / 3; ex, ey = cx + r * math.cos(a), cy + r * math.sin(a)
        d.line((cx, cy, ex, ey), fill=fill, width=w)
        for s in (-1, 1):
            b = a + s * .5; mx, my = cx + r * .62 * math.cos(a), cy + r * .62 * math.sin(a)
            d.line((mx, my, mx + r * .28 * math.cos(b), my + r * .28 * math.sin(b)), fill=fill, width=w)

def _mini_tree(d, cx, base, h, fill, trunk):
    w = h * .62
    for i in range(3):
        top = base - h + i * h * .24; bot = base - h * .12 - (2 - i) * h * .2 + h * .14
        d.polygon([(cx, top), (cx - w * (.35 + i * .2), bot), (cx + w * (.35 + i * .2), bot)], fill=fill)
    d.rectangle((cx - h * .05, base - h * .13, cx + h * .05, base), fill=trunk)

def _bokeh(img, rnd, n, colors, rmin, rmax, band):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    W, H = img.size
    for _ in range(n):
        r = rnd.randint(rmin, rmax); x = rnd.randrange(W); y = rnd.randrange(int(H * band[0]), int(H * band[1]))
        d.ellipse((x - r, y - r, x + r, y + r), fill=rnd.choice(colors) + (rnd.randrange(50, 140),))
    return Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(3)))

def _snow(img, rnd, n, alpha=(60, 170), band=(0, 1)):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer); W, H = img.size
    for _ in range(n):
        x, y, r = rnd.randrange(W), rnd.randrange(int(H * band[0]), int(H * band[1])), rnd.choice((2, 3, 4, 6))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rnd.randrange(*alpha)))
    return Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(1.2)))

def _mountains(img, rnd, base_y, layers, smooth=True):
    """Soft, rounded mountain ridges (sum of sines, never spiky)."""
    W, H = img.size; layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for k, (col, amp, off) in enumerate(layers):
        ph = [rnd.uniform(0, 6.28) for _ in range(3)]
        pts = [(0, H)]
        for x in range(0, W + 8, 8):
            t = x / W
            y = base_y + off - amp * (.55 * math.sin(t * 3.1 + ph[0]) + .3 * math.sin(t * 6.2 + ph[1]) + .15 * math.sin(t * 11 + ph[2]))
            pts.append((x, y))
        pts.append((W, H)); d.polygon(pts, fill=col)
    return Image.alpha_composite(img, layer)

def _firework(d, cx, cy, r, col, rnd):
    for k in range(18):
        a = k * math.tau / 18
        d.line((cx + r * .35 * math.cos(a), cy + r * .35 * math.sin(a), cx + r * math.cos(a), cy + r * math.sin(a)), fill=col, width=4)
        d.ellipse((cx + r * math.cos(a) - 5, cy + r * math.sin(a) - 5, cx + r * math.cos(a) + 5, cy + r * math.sin(a) + 5), fill=col)

# Each design: background gradient, text colours, and a decorator(img, d, W, H, rnd) for the top band.
def _dec_gold_snow(img, W, H, rnd, T):
    img = _snow(img, rnd, int(W * H / 9000)); d = ImageDraw.Draw(img); _star(d, W // 2, int(H * .1), int(W * .06), T["accent"]); return img
def _dec_emerald(img, W, H, rnd, T):
    img = _bokeh(img, rnd, 24, [(240, 210, 130)], 6, 20, (0, .2)); d = ImageDraw.Draw(img)
    for i in range(7): _mini_tree(d, int(W * (.14 + i * .12)), int(H * .22), int(H * .07 + (i % 3) * 8), (20, 110, 80), (120, 80, 40))
    return img
def _dec_ruby(img, W, H, rnd, T):
    d = ImageDraw.Draw(img); n = 9
    d.line([(int(W * (i / (n - 1))), int(H * .06 + 40 * math.sin(i / (n - 1) * math.pi))) for i in range(n)], fill=(240, 220, 170), width=4)
    for i in range(n):
        x = int(W * (i / (n - 1))); y = int(H * .06 + 40 * math.sin(i / (n - 1) * math.pi)) + 34
        c = [(255, 255, 255), (240, 200, 90), (255, 140, 150)][i % 3]; d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=c); d.rectangle((x - 8, y - 38, x + 8, y - 24), fill=(200, 170, 90))
    return _snow(img, rnd, int(W * H / 14000), band=(.25, 1))
def _dec_aurora(img, W, H, rnd, T):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for k, col in enumerate([(80, 255, 200), (120, 160, 255), (200, 120, 255)]):
        for x in range(0, W, 6):
            y0 = H * (.1 + .03 * k) + 60 * math.sin(x / W * 5 + k)
            d.line((x, y0 - 100, x, y0 + 60 + 40 * math.sin(x / 90 + k)), fill=col + (38,), width=7)
    img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    for _ in range(90): x, y = rnd.randrange(W), rnd.randrange(int(H * .3)); d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 255, 255))
    return img
def _dec_stars(img, W, H, rnd, T):
    d = ImageDraw.Draw(img)
    for _ in range(26): _star(d, rnd.randrange(W), rnd.randrange(int(H * .25)), rnd.choice((10, 16, 24, 34)), (255, 215, 120) if rnd.random() < .6 else (255, 255, 255))
    _star(d, W // 2, int(H * .12), int(W * .08), T["accent"], .4); return img
def _dec_candy(img, W, H, rnd, T):
    img = _bokeh(img, rnd, 22, [(255, 255, 255), (255, 190, 230), (255, 230, 160)], 20, 60, (0, .2)); d = ImageDraw.Draw(img)
    for i in range(5): x = int(W * (.14 + i * .18)); d.ellipse((x - 30, int(H * .09) - 30, x + 30, int(H * .09) + 30), fill=[(255, 255, 255), (255, 120, 190), (255, 210, 120)][i % 3]); d.line((x, 0, x, int(H * .09) - 30), fill=(255, 255, 255), width=3)
    return img
def _dec_forest(img, W, H, rnd, T):
    img = _snow(img, rnd, int(W * H / 15000)); d = ImageDraw.Draw(img)
    for i in range(10): _mini_tree(d, int(W * (.06 + i * .098)), int(H * .22), int(H * .08 + (i * 37 % 5) * 9), (12, 70, 52), (60, 40, 20))
    _star(d, W // 2, int(H * .06), int(W * .04), T["accent"]); return img
def _dec_frost(img, W, H, rnd, T):
    d = ImageDraw.Draw(img)
    for i in range(7): _flake(d, int(W * (.1 + i * .13)), int(H * (.08 + .035 * (i % 2))), int(W * (.04 + .015 * (i % 3))), (90, 140, 200))
    return img
def _dec_sunset(img, W, H, rnd, T):
    d = ImageDraw.Draw(img); d.ellipse((W // 2 - 110, int(H * .14) - 110, W // 2 + 110, int(H * .14) + 110), fill=(255, 226, 160))
    img = _mountains(img, rnd, int(H * .945), [((140, 70, 130, 255), 34, -30), ((92, 46, 112, 255), 34, 0), ((46, 24, 76, 255), 28, 34)])
    return _snow(img, rnd, int(W * H / 20000), band=(0, .3))
def _dec_fireworks(img, W, H, rnd, T):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for cx, cy, r, c in [(.2, .1, 120, (255, 210, 90)), (.78, .08, 140, (255, 110, 150)), (.5, .17, 90, (120, 220, 255)), (.93, .2, 70, (190, 140, 255))]:
        _firework(d, int(W * cx), int(H * cy), r, c, rnd)
    return Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(.8)))

def _dec_parchment(img, W, H, rnd, T):
    d = ImageDraw.Draw(img)
    for i, dx in enumerate((-1, 0, 1)):
        cx, cy = W // 2 + dx * 46, int(H * .075) + (i % 2) * 10
        d.ellipse((cx - 17, cy - 17, cx + 17, cy + 17), fill=(178, 28, 40)); d.ellipse((cx - 8, cy - 9, cx - 2, cy - 3), fill=(255, 150, 150))
    for sgn in (-1, 1):
        for k in range(2):
            x = W // 2 + sgn * (66 + k * 30); y = int(H * .068) + k * 10
            d.polygon([(x, y), (x + sgn * 54, y - 20), (x + sgn * 96, y + 8), (x + sgn * 54, y + 24)], fill=(46, 104, 58))
    return _snow(img, rnd, int(W * H / 26000), alpha=(40, 90), band=(.25, 1))
def _dec_diamond(img, W, H, rnd, T):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer); cx, cy = W // 2, int(H * .13)
    for k in range(28):
        a = k * math.tau / 28 + .06; d.polygon([(cx, cy), (cx + 1400 * math.cos(a), cy + 1400 * math.sin(a)), (cx + 1400 * math.cos(a + .05), cy + 1400 * math.sin(a + .05))], fill=(190, 160, 255, 34))
    img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(2))); d = ImageDraw.Draw(img); r = int(W * .1)
    d.polygon([(cx - r * .7, cy - r * .35), (cx + r * .7, cy - r * .35), (cx + r, cy), (cx, cy + r * 1.1), (cx - r, cy)], fill=(150, 220, 255), outline=(255, 255, 255))
    for ln in [(cx - r * .7, cy - r * .35, cx - r * .3, cy), (cx + r * .7, cy - r * .35, cx + r * .3, cy), (cx - r, cy, cx + r, cy), (cx - r * .3, cy, cx, cy + r * 1.1), (cx + r * .3, cy, cx, cy + r * 1.1), (cx - r * .3, cy, cx, cy - r * .35), (cx + r * .3, cy, cx, cy - r * .35)]:
        d.line(ln, fill=(255, 255, 255), width=3)
    return _snow(img, rnd, int(W * H / 30000), alpha=(60, 150), band=(0, .3))

TEMPLATES = {
  "midnight_gold":  dict(top=(8, 18, 48), bottom=(14, 40, 70), ink=(244, 226, 170), sub=(220, 214, 196), accent=(244, 226, 170), dec=_dec_gold_snow, label="Tungi oltin"),
  "emerald_ivory":  dict(top=(6, 58, 44), bottom=(10, 30, 28), ink=(250, 244, 226), sub=(214, 190, 120), accent=(214, 190, 120), dec=_dec_emerald, label="Zumrad"),
  "ruby_garland":   dict(top=(120, 14, 36), bottom=(60, 8, 24), ink=(255, 244, 230), sub=(255, 214, 190), accent=(255, 214, 120), dec=_dec_ruby, label="Yoqut gulchambar"),
  "aurora":         dict(top=(6, 14, 40), bottom=(16, 50, 70), ink=(230, 255, 245), sub=(190, 225, 240), accent=(150, 255, 220), dec=_dec_aurora, label="Shimol nuri"),
  "royal_stars":    dict(top=(20, 20, 90), bottom=(8, 10, 44), ink=(255, 236, 180), sub=(210, 214, 250), accent=(255, 220, 120), dec=_dec_stars, label="Qirollik yulduzlari"),
  "candy_pink":     dict(top=(255, 150, 200), bottom=(150, 70, 190), ink=(255, 255, 255), sub=(255, 238, 250), accent=(255, 255, 255), dec=_dec_candy, label="Pushti shirinlik"),
  "pine_forest":    dict(top=(14, 36, 40), bottom=(6, 20, 24), ink=(246, 240, 220), sub=(200, 214, 190), accent=(255, 214, 120), dec=_dec_forest, label="Qarag'ay o'rmoni"),
  "frost_white":    dict(top=(238, 247, 255), bottom=(196, 222, 246), ink=(24, 52, 100), sub=(50, 80, 125), accent=(24, 52, 100), dec=_dec_frost, label="Qirov"),
  "sunset_peaks":   dict(top=(255, 150, 110), bottom=(110, 50, 130), ink=(255, 252, 240), sub=(255, 232, 214), accent=(255, 240, 200), dec=_dec_sunset, label="Tog' shafag'i"),
  "parchment":      dict(top=(250, 238, 208), bottom=(228, 204, 160), ink=(120, 34, 30), sub=(84, 56, 40), accent=(150, 52, 40), dec=_dec_parchment, label="Pergament"),
  "diamond":        dict(top=(40, 14, 96), bottom=(8, 4, 30), ink=(255, 255, 255), sub=(222, 214, 255), accent=(190, 230, 255), dec=_dec_diamond, label="Brilliant"),
  "fireworks":      dict(top=(6, 6, 24), bottom=(28, 14, 60), ink=(255, 240, 200), sub=(226, 220, 250), accent=(255, 210, 90), dec=_dec_fireworks, label="Salyut"),
}
TEMPLATE_ORDER = list(TEMPLATES)

def render_card(template: str, fmt: str, recipient: str, sender: str, message: str, year: int, seed: int = 7,
                style: str | None = None, headline: str | None = None, footer: str = "", strict: bool = False) -> Image.Image:
    if template not in TEMPLATES: raise ValueError("unknown template")
    W, H = FORMATS[fmt]; T = TEMPLATES[template]; rnd = random.Random(seed)
    img = _gradient(W, H, T["top"], T["bottom"]).convert("RGBA")
    img = T["dec"](img, W, H, rnd, T)
    d = ImageDraw.Draw(img); pad = int(W * .08); acc = T["accent"]
    d.rounded_rectangle((pad, pad, W - pad, H - pad), radius=36, outline=acc, width=4)
    d.rounded_rectangle((pad + 18, pad + 18, W - pad - 18, H - pad - 18), radius=24, outline=acc, width=1)
    tall = H / W
    if headline:   # chat layout: small headline, big auto-fitted name, divider, wish text
        tf, bf, shadow = STYLES.get(style or "classic", STYLES["classic"])
        y_head = int(H * (.40 if tall > 1.6 else .35 if tall > 1.2 else .33)); hfont = _fontf(tf, int(W * .042))
        d.text((W // 2, y_head), "\u2009".join(headline.upper()), font=hfont, fill=T["sub"], anchor="mm")
        nm = recipient.strip().upper() + "!"; max_w = W - 2 * pad - 70; size = int(W * .15)
        while size > int(W * .075) and d.textlength(nm, font=_fontf(tf, size)) > max_w: size -= 4
        nfont = _fontf(tf, size); lines = _wrap(d, nm, nfont, max_w)[:2]; lh = int(size * 1.15); y_n = y_head + int(W * .02) + size // 2 + int(W * .035)
        for i, ln in enumerate(lines):
            xy = (W // 2, y_n + i * lh)
            if shadow: d.text((xy[0] + 4, xy[1] + 5), ln, font=nfont, fill=(0, 0, 0), anchor="mm")
            d.text(xy, ln, font=nfont, fill=T["ink"] if not shadow else acc, anchor="mm")
        y_div = y_n + (len(lines) - 1) * lh + size // 2 + int(W * .045)
        d.line((W // 2 - int(W * .12), y_div, W // 2 - 14, y_div), fill=acc, width=2); d.line((W // 2 + 14, y_div, W // 2 + int(W * .12), y_div), fill=acc, width=2)
        d.polygon([(W // 2, y_div - 8), (W // 2 + 8, y_div), (W // 2, y_div + 8), (W // 2 - 8, y_div)], fill=acc)
        y = y_div + int(W * .075); y_max = H - pad - int(W * .16); bs = int(W * .043)
        while True:      # matn sig'masa shriftni kichraytiramiz (pastki chegara .03W); baribir sig'masa: strict=True xato beradi, aks holda oxiri kesiladi
            body = _fontf(bf, bs); wrapped = _wrap(d, message, body, W - 2 * pad - 90); step = int(bs * 1.49)
            if y + (len(wrapped) - 1) * step <= y_max or bs <= int(W * .03): break
            bs -= 2
        if strict and y + (len(wrapped) - 1) * step > y_max: raise ValueError("matn kartaga sig‘madi")
        for ln in wrapped[:9]:
            if y > y_max: break
            d.text((W // 2, y), ln, font=body, fill=T["sub"], anchor="mm"); y += step
        if sender: d.text((W // 2, H - pad - int(W * .075)), sender, font=_fontf(tf, int(W * .042)), fill=T["ink"], anchor="mm")
    else:          # original layout (used by the Mini App)
        y_year, y_name, y_msg = H * (.34 if tall > 1.2 else .38), H * (.48 if tall > 1.2 else .53), H * (.58 if tall > 1.2 else .63)
        d.text((W // 2, int(y_year)), str(year), font=_font(True, int(W * .20)), fill=T["ink"], anchor="mm")
        nm_font = _font(True, int(W * .075))
        for i, ln in enumerate(_wrap(d, recipient, nm_font, W - 2 * pad - 60)[:2]):
            d.text((W // 2, int(y_name) + i * int(W * .09)), ln, font=nm_font, fill=acc, anchor="mm")
        body = _font(False, int(W * .042)); y = int(y_msg); y_max = H - pad - int(W * .16)
        for ln in _wrap(d, message, body, W - 2 * pad - 80)[:8]:
            if y > y_max: break
            d.text((W // 2, y), ln, font=body, fill=T["sub"], anchor="mm"); y += int(W * .06)
        if sender: d.text((W // 2, H - pad - int(W * .07)), "— " + sender, font=_font(True, int(W * .045)), fill=T["ink"], anchor="mm")
    if footer: d.text((W // 2, H - pad // 2), footer, font=_font(False, int(W * .028)), fill=T["sub"], anchor="mm")
    return img.convert("RGB")


def _thumb(img, size): return img.resize(size, Image.LANCZOS)

def contact_sheet(name: str, headline: str, sample: str, cols: int = 4, thumb=(270, 338), gap=14, bg=(12, 16, 28)) -> Image.Image:
    """All designs as a numbered grid (one picture), so the user can pick by number."""
    n = len(TEMPLATE_ORDER); rows = -(-n // cols); W = cols * thumb[0] + (cols + 1) * gap; H = rows * thumb[1] + (rows + 1) * gap
    sheet = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(sheet); bf = _fontf("DejaVuSans-Bold.ttf", 30)
    for i, key in enumerate(TEMPLATE_ORDER):
        r, c = divmod(i, cols); x, y = gap + c * (thumb[0] + gap), gap + r * (thumb[1] + gap)
        sheet.paste(_thumb(render_card(key, "portrait", name, "", sample, 0, headline=headline, style="classic"), thumb), (x, y))
        d.rounded_rectangle((x, y, x + thumb[0], y + thumb[1]), radius=6, outline=(214, 176, 90), width=2)
        cx, cy = x + thumb[0] // 2, y + int(thumb[1] * .86)
        d.ellipse((cx - 24, cy - 24, cx + 24, cy + 24), fill=(14, 22, 44), outline=(214, 176, 90), width=3); d.text((cx, cy), str(i + 1), font=bf, fill=(255, 255, 255), anchor="mm")
    return sheet

def font_preview(template: str, name: str, headline: str, message: str, labels, footer: str = "", thumb=(330, 586), gap=14, bg=(12, 16, 28)) -> Image.Image:
    """The same card in the three text styles, side by side, with a caption under each."""
    n = len(STYLE_ORDER); lab_h = 64; W = n * thumb[0] + (n + 1) * gap; H = thumb[1] + lab_h + 2 * gap
    sheet = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(sheet); lf = _fontf("DejaVuSans-Bold.ttf", 26)
    for i, st in enumerate(STYLE_ORDER):
        x = gap + i * (thumb[0] + gap)
        sheet.paste(_thumb(render_card(template, "story", name, "", message, 0, style=st, headline=headline), thumb), (x, gap))
        d.text((x + thumb[0] // 2, gap + thumb[1] + lab_h // 2), labels[i], font=lf, fill=(240, 240, 240), anchor="mm")
    if footer: d.text((W // 2, H - 4), footer, font=_fontf("DejaVuSans.ttf", 15), fill=(120, 130, 150), anchor="mb")
    return sheet
