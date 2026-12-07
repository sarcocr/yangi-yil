"""Avtomatik tekshiruvlar: imlo, sana, takroriy matn, rasm sifati, kanal mavzusi.
run() -> (errors, warnings). errors bo'lsa post o'zi (auto rejimda) joylanmaydi; admin ko'radi."""
import os, re
from . import spell, texts

THEME = ("yangi yil", "bayram", "2027", "tabrik", "archa", "qor", "sovg", "orzu", "tilak", "niyat", "mo‘jiza", "quvonch", "tabassum", "oila", "do‘st", "yaqin", "chiroq", "dasturxon", "qish", "umid", "omad", "baxt", "sog‘lik")
BANNED = ("siyosat", "saylov", "reklama", "kredit", "tikish", "kazino", "18+", "http://", "https://")   # kanal mavzusidan tashqari / xavfli so'zlar
NO_THEME_NEEDED = {"countdown", "newyear", "fact", "quiz"}

def tokens(t):
    t = re.sub(r"[^\w‘’\s]", " ", t.lower().replace("{n}", " ")); t = re.sub(r"\d+", " ", t)
    return [w for w in t.split() if len(w) > 1]

def similarity(a, b):
    """0..1: so'zlar va ikki so'zli juftliklar bo'yicha Jaccard (kattasi)."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb: return 0.0
    j1 = len(set(ta) & set(tb)) / len(set(ta) | set(tb))
    ba, bb = set(zip(ta, ta[1:])), set(zip(tb, tb[1:])); j2 = len(ba & bb) / len(ba | bb) if ba and bb else 0.0
    return max(j1, j2)

def most_similar(text, history):
    best = 0.0
    for h in history: best = max(best, similarity(text, h))
    return best

def check_image(path, kind="photo"):
    from PIL import Image, ImageStat
    errs = []
    size = os.path.getsize(path)
    if size > (10 if kind == "photo" else 40) * 1024 * 1024: errs.append("fayl juda katta")
    if kind == "photo":
        with Image.open(path) as im:
            w, h = im.size
            if min(w, h) < 700: errs.append(f"rasm sifati past ({w}x{h})")
            if max(w, h) / min(w, h) > 3: errs.append("rasm nisbati noto‘g‘ri")
            if sum(ImageStat.Stat(im.convert("RGB")).stddev) / 3 < 18: errs.append("rasm deyarli bo‘sh/bir xil")
    elif kind == "animation":
        with Image.open(path) as im:
            if getattr(im, "n_frames", 1) < 8: errs.append("GIFda kadrlar kam")
    elif size < 20_000: errs.append("video fayl juda kichik (buzilgan bo‘lishi mumkin)")
    return errs

def run(post, days_left, history_texts, media_path=None, media_kind="photo", recent_designs=()):
    """post: dict(kind, text, design, for_date). days_left: shu sanadagi haqiqiy qolgan kunlar. Qaytaradi (errors, warnings)."""
    errs, warns = [], []; kind = post["kind"]; txt = post["text"]
    for p in spell.check(txt.replace("{n}", str(days_left))): errs.append("imlo: " + p)
    nums = [int(x) for x in re.findall(r"(\d+)\s*kun\b", txt)]
    if kind == "countdown" and (not nums or any(n != days_left for n in nums)): errs.append(f"sana: matndagi kun soni {nums} ≠ {days_left}")
    if kind != "countdown" and "kun qoldi" in txt.lower(): errs.append("sana: oddiy postda «kun qoldi» bo‘lmasligi kerak")
    if any(w in txt.lower() for w in BANNED): errs.append("mavzu: taqiqlangan so‘z/havola bor")
    if kind not in NO_THEME_NEEDED and not any(w in txt.lower() for w in THEME): errs.append("mavzu: matn Yangi yil/bayram mavzusiga mos emas")
    sim = most_similar(txt, history_texts) if kind != "countdown" else 0.0
    if sim >= 0.6: errs.append(f"takror: avvalgi postga {int(sim * 100)}% o‘xshash")
    elif sim >= 0.45: warns.append(f"matn avvalgi postga {int(sim * 100)}% o‘xshash")
    if post.get("design") and post["design"] in recent_designs: warns.append("dizayn yaqinda ishlatilgan")
    if media_path: errs += ["rasm: " + e for e in check_image(media_path, media_kind)]
    return errs, warns
