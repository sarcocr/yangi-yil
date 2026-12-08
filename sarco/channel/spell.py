"""O'zbek (lotin) matni uchun QOIDALARGA asoslangan tekshiruv. Bu to'liq lug'atli imlo tekshiruvchi EMAS (oflayn o'zbek lug'ati yo'q):
u belgilar, tinish belgilari, harf-xatolari ro'yxati va takrorlarni ushlaydi. Tayyor matn banki qo'lda tekshirilgan; bu tekshiruv xato kiritilishidan saqlaydi."""
import re

def normalize(t: str) -> str:
    """Avtomatik tuzatish: o‘/g‘ apostrofi, tutuq belgisi, ortiqcha bo'shliqlar."""
    t = re.sub(r"([oOgG])['`´ʻʼ’]", lambda m: m.group(1) + "‘", t)           # o' -> o‘, g' -> g‘
    t = re.sub(r"([aeiuAEIU])['`´ʻʼ‘]", lambda m: m.group(1) + "’", t)        # ma'no -> ma’no
    t = re.sub(r"[ \t]{2,}", " ", t); t = re.sub(r" +([,.!?;:])", r"\1", t)
    return "\n".join(l.strip() for l in t.strip().split("\n"))

CYR, LAT = re.compile("[\u0400-\u04FF]"), re.compile("[A-Za-z]")
TYPOS = {"tabriklaymz": "tabriklaymiz", "tabrikliman": "tabriklayman", "bayrom": "bayram", "bayramngiz": "bayramingiz", "orzularngiz": "orzularingiz", "sogliq": "sog‘liq", "sovga": "sovg‘a", "sovgalar": "sovg‘alar",
         "dostlar": "do‘stlar", "dost": "do‘st", "mojiza": "mo‘jiza", "hursandchilik": "xursandchilik", "muvafaqiyat": "muvaffaqiyat", "muvaffaqqiyat": "muvaffaqiyat", "yahshi": "yaxshi", "yilngiz": "yilingiz",
         "yangiyil": "Yangi yil", "yangi-yil": "Yangi yil", "omadli": "omadli", "tinchlk": "tinchlik", "quvonchl": "quvonchli", "baxtl": "baxtli", "qutlayman": "qutlayman", "o‘zbekiston": "O‘zbekiston", "ozbek": "o‘zbek", "kuhsh": "kuch"}
TYPOS = {k: v for k, v in TYPOS.items() if k != v}
WORD = re.compile(r"[^\W\d_]+(?:[‘’'\-][^\W\d_]+)*", re.U)      # defisli so'z («tez-tez») bitta so'z

def check(text: str) -> list[str]:
    """Muammolar ro'yxati (bo'sh = toza)."""
    p = []; t = re.sub(r"</?(?:b|i|u|s|blockquote|code)>", "", text)       # Telegram HTML teglari tekshiruvga xalaqit bermasin
    if re.search(r"([oOgG])['`´ʻʼ’]", t): p.append("o‘/g‘ apostrofi noto‘g‘ri belgi bilan yozilgan")
    if re.search(r"[ \t]{2,}", t): p.append("ortiqcha bo‘shliq")
    if re.search(r" [,.!?;:](?!\.)", t): p.append("tinish belgisidan oldin bo‘shliq")
    if re.search(r"[,;:!?][^\W\d_]", t.replace("@", " ").replace("#", " ")) or re.search(r"(?<![\d.])\.[^\W\d_\s.](?!\w*\.)", re.sub(r"https?://\S+|@\w+|#\w+|\w+\.[a-z]{2,}\b", " ", t)): p.append("tinish belgisidan keyin bo‘shliq yo‘q")
    if re.search(r"([!?,;:])\1", t) or re.search(r"(?<!\.)\.\.(?!\.)", t) or re.search(r"\.{4,}", t): p.append("takrorlangan tinish belgisi")
    for w in WORD.findall(t):
        if CYR.search(w) and LAT.search(w): p.append(f"kirill va lotin harflari aralashgan: «{w}»")
    low = [w.lower() for w in WORD.findall(t)]
    for a, b in zip(low, low[1:]):
        if a == b and len(a) > 2: p.append(f"so‘z takrorlangan: «{a}»")
    for w in WORD.findall(t):
        if w.lower() in TYPOS and not (w.lower() == "yangiyil"): p.append(f"imlo: «{w}» → «{TYPOS[w.lower()]}»")
    if re.search(r"(?<![@#\w])[Yy]angiyil(?!\w)", t): p.append("«Yangi yil» ikki so‘z bo‘lib yoziladi")
    for pair in ("()", "«»", "“”"):
        if t.count(pair[0]) != t.count(pair[1]): p.append(f"qavs/qo‘shtirnoq juftlanmagan {pair}")
    for ln in re.split(r"(?<=[.!?])\s+|\n", t):
        m = re.search(r"[^\W_]", ln)            # birinchi harf yoki raqam (emoji o'tkaziladi); raqam bilan boshlangan gap xato emas
        if m and m.group(0).isalpha() and m.group(0).islower() and not re.match(r"^\W*(?:@|#|https?:)", ln): p.append(f"gap kichik harf bilan boshlangan: «{ln[:25]}…»"); break
    if re.search(r"\d\s+(?:kunlar|kunlari)\b", t): p.append("sondan keyin «kun» birlikda yoziladi")
    return p
