"""«Yangi yilga N kun qoldi!» rasmi. Asos — kanalning o'z rasmi (assets/countdown_base.png: raqam olib tashlangan, qolgan hamma narsa o'zgarmagan),
ustiga har kuni yangi raqam oltin rangda, qor qalpoqchasi va hajm bilan chiziladi (faqat Pillow)."""
import os, random
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

A = os.path.join(os.path.dirname(__file__), "assets")
BOX = (410, 530, 918, 835)          # raqam joylashadigan maydon (asosiy rasm 1254x1254)
SNOW = (246, 250, 255)

def _grad(w, h, stops):
    img = Image.new("RGB", (w, h)); d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t0 <= t <= t1:
                k = (t - t0) / (t1 - t0); d.line((0, y, w, y), fill=tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3))); break
    return img

def _paste(layer, color, mask, off=(0, 0)):
    layer.paste(Image.new("RGBA", layer.size, color + (255,)) if len(color) == 3 else color, off, mask)

def number_layer(text, max_w=BOX[2] - BOX[0], max_h=BOX[3] - BOX[1] - 12, seed=1):
    """RGBA layer with the golden 3D number (transparent background)."""
    rnd = random.Random(seed); font_path = os.path.join(A, "fonts", "Poppins-Bold.ttf")
    size = 430
    while True:
        f = ImageFont.truetype(font_path, size); sw = max(3, size // 55); l, t, r, b = f.getbbox(text, stroke_width=sw)
        if (r - l) <= max_w - 40 and (b - t) <= max_h - 30 or size < 120: break
        size -= 8
    m = 60; W, H = (r - l) + 2 * m, (b - t) + 2 * m
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).text((m - l, m - t), text, font=f, fill=255, stroke_width=sw)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(20)); out.paste(Image.new("RGBA", (W, H), (255, 170, 40, 255)), (0, 0), glow.point(lambda v: int(v * .55)))
    shadow = ImageChops.offset(mask, 12, 20).filter(ImageFilter.GaussianBlur(11)); out.paste(Image.new("RGBA", (W, H), (15, 6, 0, 255)), (0, 0), shadow.point(lambda v: int(v * .6)))
    depth = max(14, size // 16)
    for i in range(depth, 0, -1):                       # extrusion: darker with depth
        k = i / depth; col = (int(205 - 80 * k), int(115 - 60 * k), int(12 - 8 * k), 255)
        out.paste(Image.new("RGBA", (W, H), col), (int(i * .45), i), mask)
    rim = mask.filter(ImageFilter.MaxFilter(7)); out.paste(Image.new("RGBA", (W, H), (96, 44, 4, 255)), (0, 0), rim)       # dark bevel edge
    face = _grad(W, H, [(0, (255, 232, 122)), (.3, (255, 196, 52)), (.68, (234, 144, 14)), (1, (188, 92, 4))])
    out.paste(face.convert("RGBA"), (0, 0), mask)
    inner = mask.filter(ImageFilter.MinFilter(max(9, size // 22) | 1)).filter(ImageFilter.GaussianBlur(3))   # lighter inner face = bevel
    lighter = _grad(W, H, [(0, (255, 244, 160)), (.5, (255, 214, 84)), (1, (246, 168, 36))]); out.paste(lighter.convert("RGBA"), (0, 0), inner.point(lambda v: int(v * .5)))
    spark = Image.effect_noise((W, H), 90).point(lambda v: 255 if v > 214 else 0).filter(ImageFilter.GaussianBlur(.6))        # glitter
    out.paste(Image.new("RGBA", (W, H), (255, 255, 240, 255)), (0, 0), ImageChops.multiply(spark, inner).point(lambda v: int(v * .7)))
    top_gloss = Image.new("L", (W, H), 0); ImageDraw.Draw(top_gloss).ellipse((-W * .2, -H * .55, W * 1.2, H * .42), fill=46)
    out.paste(Image.new("RGBA", (W, H), (255, 255, 255, 255)), (0, 0), ImageChops.multiply(mask, top_gloss.filter(ImageFilter.GaussianBlur(8))))
    # snow caps on every upward-facing edge
    lift = max(12, size // 24); cap = ImageChops.subtract(mask, ImageChops.offset(mask, 0, lift)).filter(ImageFilter.GaussianBlur(2.2))
    bumps = Image.effect_noise((W, H), 60).filter(ImageFilter.GaussianBlur(4)).point(lambda v: min(255, max(0, (v - 96) * 6)))
    cap = ImageChops.multiply(cap.point(lambda v: 255 if v > 70 else 0), Image.new("L", (W, H), 255)); cap = ImageChops.lighter(cap.point(lambda v: v), Image.new("L", (W, H), 0))
    cap = ImageChops.multiply(cap, bumps.point(lambda v: 160 + v * 95 // 255)).filter(ImageFilter.GaussianBlur(1.4))
    out.paste(_grad(W, H, [(0, SNOW), (1, (206, 222, 244))]).convert("RGBA"), (0, 0), cap)
    d = ImageDraw.Draw(out)
    for _ in range(5):                                    # little four-point glints
        x, y = rnd.randrange(m, W - m), rnd.randrange(m, H - m)
        if mask.getpixel((x, y)) > 200: r = rnd.randrange(10, 20); d.line((x - r, y, x + r, y), fill=(255, 255, 255, 230), width=2); d.line((x, y - r, x, y + r), fill=(255, 255, 255, 230), width=2)
    return out

def render_countdown(days: int, seed: int = 1) -> Image.Image:
    """days: Yangi yilgacha qolgan kunlar (>=1). Natija: 1254x1254 RGB."""
    base = Image.open(os.path.join(A, "countdown_base.png")).convert("RGBA")
    num = number_layer(str(int(days)), seed=seed); cx, cy = (BOX[0] + BOX[2]) // 2, (BOX[1] + BOX[3]) // 2 + 4
    if len(str(int(days))) == 1: cx += 70                 # bitta xona: «kun» so'ziga yaqinroq
    base.alpha_composite(num, (cx - num.width // 2, cy - num.height // 2))
    return base.convert("RGB")
