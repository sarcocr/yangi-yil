"""Template-based greeting text (no AI call, deterministic). Uzbek is complete; ru/en fall back to short generic lines."""
RELATIONS = ("mother", "father", "spouse", "partner", "friend", "child", "teacher", "colleague", "other")
STYLES = ("warm", "romantic", "funny", "formal", "short", "poetic", "touching")
LENGTHS = ("short", "medium", "long")
OPEN_UZ = {"mother": "Aziz onajon", "father": "Hurmatli otajon", "spouse": "Jonajonim", "partner": "Eng yaqin insonim", "friend": "Qadrdon do‘stim",
           "child": "Mening suyukli farzandim", "teacher": "Hurmatli ustoz", "colleague": "Aziz hamkasbim", "other": "Hurmatli"}
BODY_UZ = {
 "warm": ["Yangi yil sizga quvonch va sog‘lik olib kelsin.", "Uyingizda doim iliqlik, dasturxoningizda barakat bo‘lsin.", "Yaqinlaringiz bilan o‘tadigan har lahza qadrli xotiraga aylansin."],
 "romantic": ["Siz bilan o‘tgan har kun menga sovg‘a bo‘ldi.", "Yangi yilda ham qo‘lingizni mahkam ushlab yursam, boshqa hech narsa kerak emas.", "Orzularimiz birga ushalsin, yuragimiz doim birga urib tursin."],
 "funny": ["Yangi yilda faqat maoshingiz va kayfiyatingiz ko‘paysin, vazningiz emas!", "Olivye bilan mandarin sizga rahm qilsin, uyqu esa kam bo‘lmasin.", "Va esingizda bo‘lsin: dekabrda boshlagan dietalar yanvarda tugaydi."],
 "formal": ["Yangi yil munosabati bilan sizni chin qalbimdan tabriklayman.", "Sizga mustahkam sog‘lik, oilaviy baxt va ishlaringizda yangi yutuqlar tilayman.", "Kelgusi yil barcha niyatlaringiz ro‘yobga chiqadigan yil bo‘lsin."],
 "short": ["Yangi yil muborak!", "Baxt, sog‘lik va omad yoringiz bo‘lsin!", "Orzularingiz ushalsin!"],
 "poetic": ["Qor yog‘ar, yangi yil eshik qoqar, umid bilan ochilsin qalblar.", "Yulduzlar sizga yo‘l yoritsin, har tong yangi nur bilan boshlansin.", "Yil bo‘yi ko‘ngilda bahor, ko‘zda quvonch, yo‘lda omad hamroh bo‘lsin."],
 "touching": ["Siz mening hayotimdagi eng aziz insonlardan birisiz.", "Har doim yonimda bo‘lganingiz uchun rahmat.", "Yangi yilda sizga faqat yaxshilik va tinchlik tilayman."],
}
CLOSE_UZ = "Yangi yilingiz muborak! 🎄"
GENERIC = {"ru": ("{to}, с Новым годом! Счастья, здоровья и удачи!", "{to}, с Новым годом! Пусть сбываются мечты!"),
           "en": ("{to}, Happy New Year! Wishing you joy, health and luck!", "{to}, Happy New Year! May your dreams come true!")}

def make_text(to, relation, style, length, lang="uz"):
    relation = relation if relation in RELATIONS else "other"; style = style if style in STYLES else "warm"; length = length if length in LENGTHS else "medium"
    if lang in GENERIC:
        g = GENERIC[lang]; return g[0].format(to=to) if length == "short" else g[0].format(to=to) + " " + g[1].format(to=to).split(", ", 1)[1]
    n = {"short": 1, "medium": 2, "long": 3}[length]
    body = " ".join(BODY_UZ[style][:n])
    if style == "short": return f"{to}, {body} {CLOSE_UZ}"
    return f"{OPEN_UZ[relation]} {to}! {body} {CLOSE_UZ}"
