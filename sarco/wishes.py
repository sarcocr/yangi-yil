"""Ready-made New Year wishes for the in-chat card builder. Five per page; 'Boshqa tilaklar' shows the next page.
Texts do NOT contain the recipient's name (the name is printed big on the card itself)."""

RELATIONS = ("friend", "mother", "father", "teacher", "colleague", "love", "family", "skip")

UZ = {
 "friend": [
  "Yangi yilingiz muborak, do‘stim! Sog‘lik, omad va quvonch doim yoningda bo‘lsin.",
  "Sendek do‘stim borligi uchun juda xursandman. Yangi yilda barcha orzularing ushalsin!",
  "Yangi yilda ishlaring yurishib, ko‘nglingda doim bahor bo‘lsin, qadrdonim.",
  "Do‘stligimiz yangi yilda ham mustahkam bo‘lsin. Seni chin dildan tabriklayman!",
  "Yangi yil senga kulgu, baxt va yangi marralar olib kelsin, do‘stim!",
  "Eng yaxshi do‘stimga: yil bo‘yi tabassuming so‘nmasin, yo‘ling ochiq bo‘lsin!",
  "Yangi yilda ko‘proq ko‘rishamiz, ko‘proq kulamiz. Bayraming muborak bo‘lsin!",
  "Xohlagan eshiging ochilsin, qiyin kunlaring qisqa bo‘lsin. Yangi yil muborak, do‘stim!",
  "Hayotimdagi eng yaxshi insonlardan birisan. Yangi yilda sog‘ va baxtli bo‘l!",
  "Yangi yil kayfiyatini senga ham ulashaman: omad, sog‘lik va ko‘p-ko‘p quvonch!",
 ],
 "mother": [
  "Onajonim, Yangi yilingiz muborak! Sizga sog‘lik, xotirjamlik va uzoq umr tilayman.",
  "Yangi yilda dasturxoningiz to‘kin, uyingiz fayzli, ko‘nglingiz doim tinch bo‘lsin, onajon.",
  "Sizday onam borligi uchun shukr qilaman. Yangi yilingiz sog‘lik va shodlikka to‘la bo‘lsin!",
  "Onajonim, siz bizning quyoshimizsiz. Yangi yilda ham doim nur sochib yuring!",
  "Mehringiz uchun rahmat, onajon! Yangi yilda yuzingizdan tabassum arimasin.",
  "Aziz onajonim, qo‘lingiz ko‘p dardlarga malham bo‘ldi. Endi o‘zingiz dam oling, sog‘ bo‘ling!",
  "Duolaringiz bilan yashayapman, onajon. Yangi yil sizga baxt va farovonlik olib kelsin!",
  "Yangi yilda barcha niyatlaringiz ro‘yobga chiqsin, onajon. Sizni juda yaxshi ko‘raman!",
  "Onajon, yoningizda bo‘lish eng katta baxt. Yangi yilingiz muborak bo‘lsin!",
  "Sizga mustahkam sog‘lik, bizga esa sizning bardam yuringiz kerak. Yangi yil muborak, onajon!",
 ],
 "father": [
  "Otajonim, Yangi yilingiz muborak! Sizga mustahkam sog‘lik va ishlaringizda baraka tilayman.",
  "Siz bizning tayanchimizsiz, otajon. Yangi yilda har bir kuningiz xotirjam o‘tsin!",
  "Yangi yilda dasturxoningiz to‘kin, ko‘nglingiz tinch, uyingiz obod bo‘lsin, otajon.",
  "Sizday otam borligidan faxrlanaman. Yangi yil sizga omad va uzoq umr olib kelsin!",
  "Otajon, mehnatlaringiz uchun rahmat. Yangi yilda orzularingiz ushalsin!",
  "Siz mening birinchi ustozim va tayanchimsiz, otajon. Yangi yilingiz muborak bo‘lsin!",
  "Doim sog‘ va baquvvat bo‘ling, otajon. Yangi yilda xursandchilik ko‘p bo‘lsin!",
  "Otajonim, yo‘lingiz ochiq, ishlaringiz yurishgan bo‘lsin. Sizni hurmat qilaman!",
  "Yangi yilda biz sizni ko‘proq quvontiramiz, otajon. Bayramingiz muborak!",
  "Hurmatli otajon, Yangi yil sizga tinchlik, sog‘lik va baxt keltirsin!",
 ],
 "teacher": [
  "Hurmatli ustoz, Yangi yilingiz muborak! Sizga sog‘lik, sabr va shogirdlaringizdan quvonch tilayman.",
  "Bergan bilimlaringiz uchun rahmat, ustoz! Yangi yilda orzularingiz ushalsin.",
  "Siz kabi ustozga shogird bo‘lish baxt. Yangi yilingiz yorug‘ va fayzli bo‘lsin!",
  "Aziz ustoz, ilmingiz ziyo bo‘lib yuraveradi. Yangi yilda sog‘ va baxtli bo‘ling!",
  "Yangi yil sizga yangi muvaffaqiyatlar va yaxshi shogirdlar olib kelsin, ustoz!",
  "Ustoz, bergan har bir darsingiz hayotimda yo‘l ko‘rsatdi. Bayramingiz muborak!",
  "Mehnatingiz qadrlansin, uyingiz tinch bo‘lsin. Yangi yil muborak, hurmatli ustoz!",
  "Sizga uzoq umr, mustahkam sog‘lik va oilaviy baxt tilayman, ustozim!",
  "Yangi yilda ham ilm chirog‘ingiz so‘nmasin, hurmatli ustoz!",
  "Ustozim, sizni hech qachon unutmayman. Yangi yilingiz quvonchga boy bo‘lsin!",
 ],
 "colleague": [
  "Hurmatli hamkasb, Yangi yilingiz muborak! Ishlaringizda yutuq va oilangizda baxt tilayman.",
  "Birga ishlash yoqimli, hamkasb! Yangi yilda barcha rejalaringiz amalga oshsin.",
  "Yangi yil sizga yangi imkoniyatlar, katta natijalar va xotirjamlik olib kelsin!",
  "Jamoamizning yaxshi insoni sifatida sizga sog‘lik va omad tilayman. Bayram muborak!",
  "Yangi yilda ishlaringiz yurishib, ish kunlaringiz yengil o‘tsin, hamkasbim!",
  "Hamkorligimiz yangi yilda ham samarali bo‘lsin. Sizni chin dildan tabriklayman!",
  "Yangi yilda maoshingiz ham, kayfiyatingiz ham ko‘paysin, hamkasb!",
  "Mehnatingiz qadrlanadigan, orzularingiz ro‘yobga chiqadigan yil bo‘lsin!",
  "Yangi yil sizga tinchlik, sog‘lik va oilaviy farovonlik olib kelsin, hurmatli hamkasb!",
  "Birga yana ko‘p marralarni zabt etamiz. Yangi yilingiz muborak!",
 ],
 "love": [
  "Jonim, siz bilan o‘tgan har kun menga sovg‘a. Yangi yilda ham yonimda bo‘ling!",
  "Yangi yilda ham qo‘lingizni mahkam ushlab yursam, boshqa hech narsa kerak emas, sevgilim.",
  "Siz mening eng go‘zal orzuimsiz. Yangi yil bizga faqat baxt olib kelsin!",
  "Yuragim faqat siz uchun uradi. Yangi yilingiz muborak, jonim!",
  "Orzularimiz birga ushalsin, yuragimiz doim birga urib tursin. Sizni sevaman!",
  "Sizsiz yil to‘la bo‘lmasdi. Yangi yilda ham doim yonma-yon bo‘laylik, azizim!",
  "Kulgingiz mening eng sevimli ovozim. Yangi yilda u hech so‘nmasin, jonim!",
  "Yangi yilda sizga eng yaxshi narsalarni tilayman, sevgilim. Siz buning arziysiz!",
  "Siz bilan har bir yangi yil — yangi baxt. Bayramingiz muborak bo‘lsin, jonim!",
  "Sevgimiz yangi yilda ham yosharib, kuchayib borsin. Sizni chin dildan sevaman!",
 ],
 "family": [
  "Aziz oilam, Yangi yilimiz muborak! Uyimizda doim tinchlik, iliqlik va kulgu bo‘lsin.",
  "Hammamizga sog‘lik, baraka va birgalikdagi quvonchli kunlar tilayman. Yangi yil muborak!",
  "Oilam — mening eng katta boyligim. Yangi yilda hammamiz sog‘ va baxtli bo‘laylik!",
  "Yangi yilda dasturxonimiz to‘kin, uyimiz fayzli, dillarimiz bir bo‘lsin!",
  "Yaqinlarim, sizlar bilan bu yil ham, kelgusi yil ham eng baxtli. Bayramimiz muborak!",
  "Yangi yilda barcha orzularimiz birga ushalsin, azizlarim!",
  "Uyimizdan hech qachon kulgu arimasin. Yangi yil hammamizga omad keltirsin!",
  "Birga o‘tgan har lahza qadrli. Yangi yilda ham doim birga bo‘laylik!",
  "Aziz oilam, sizlarni juda yaxshi ko‘raman. Yangi yil baxt va sog‘lik olib kelsin!",
  "Yangi yilda dasturxon atrofida ko‘proq yig‘ilaylik. Hammamizga omad tilayman!",
 ],
 "skip": [
  "Yangi yilingiz muborak! Sizga sog‘lik, baxt va omad tilayman.",
  "Yangi yilda barcha orzularingiz ushalsin, uyingizda tinchlik va baraka bo‘lsin!",
  "Yangi yil sizga quvonch, yangi imkoniyatlar va yaxshi kayfiyat olib kelsin!",
  "Baxt, sog‘lik va omad yoringiz bo‘lsin. Bayramingiz muborak!",
  "Yangi yilda ko‘nglingiz tinch, dasturxoningiz to‘kin, yo‘lingiz ochiq bo‘lsin!",
  "Yangi yil sizga faqat yaxshi xabarlar olib kelsin. Chin dildan tabriklayman!",
  "Yil bo‘yi ko‘ngilda bahor, ko‘zda quvonch, yo‘lda omad hamroh bo‘lsin!",
  "Yangi yilda barcha niyatlaringiz ro‘yobga chiqsin. Bayramingiz bilan!",
  "Qor yog‘ar, yangi yil eshik qoqar. Umid bilan ochilsin qalblar!",
  "Yangi yilda yaqinlaringiz bilan ko‘proq vaqt o‘tkazing. Bayram muborak!",
 ],
}

RU = [
 "С Новым годом! Желаю здоровья, счастья и больших радостей.",
 "Пусть в новом году сбываются все мечты, а рядом всегда будут близкие люди!",
 "Мира, тепла и удачи в каждом дне нового года!",
 "Пусть год принесёт новые возможности, добрые вести и хорошее настроение!",
 "Спасибо, что ты есть. С Новым годом, пусть всё задуманное исполнится!",
]
EN = [
 "Happy New Year! Wishing you health, happiness and plenty of joy.",
 "May all your dreams come true in the new year, with loved ones always by your side!",
 "Peace, warmth and good luck in every day of the new year!",
 "May this year bring new opportunities, good news and great moods!",
 "Thank you for being you. Happy New Year, and may everything you hope for come true!",
]

PAGE = 5

def wishes_for(lang: str, relation: str, page: int):
    """Returns (items, page_index) — five wishes, wrapping around after the last page."""
    pool = UZ.get(relation if relation in UZ else "skip") if lang == "uz" else (RU if lang == "ru" else EN)
    pages = max(1, len(pool) // PAGE); page = page % pages
    return pool[page * PAGE:(page + 1) * PAGE], page
