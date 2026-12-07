"""Bepul matn banki (qo'lda yozilgan, o'zbek tilida). Apostroflar avtomatik normallashtiriladi (o' -> o‘)."""
from .spell import normalize
from .. import wishes as W

COUNTDOWN = [
 "🎄 Yangi yilgacha {n} kun qoldi!\nHar kuni bir qadam yaqinroq — kayfiyatni hozirdan bayramga sozlaymiz! ✨",
 "⏳ Sanoq davom etmoqda: {n} kun qoldi!\nYangi yil rejalaringiz tayyormi?",
 "❄️ Yana {n} kun — va 2027-yil eshigimizni qoqadi!\nArchani bezadingizmi?",
 "🎁 Yangi yilga {n} kun qoldi.\nSovg‘alarni oldindan tayyorlab qo‘ying — oxirgi kunga qoldirmang!",
 "🌟 Bayramga {n} kun!\nBugun yaqinlaringizdan biriga iliq bir so‘z yozing.",
 "🎅 Qor Bobo yo'lga chiqdi: Yangi yilga {n} kun qoldi!",
 "🕰 Soat sanoqda: {n} kun va 2027-yil boshlanadi!\nTilaklaringizni hozirdan o‘ylab qo‘ying.",
 "✨ Bayram ruhi yaqinlashmoqda — {n} kun qoldi!\nBugungi kayfiyatingiz qanday?",
 "🍊 Mandarin hidi, qor va chiroqlar...\nYangi yilga {n} kun qoldi!",
 "📅 Taqvimdan yana bir varaq tushdi: {n} kun qoldi!\nEng yaxshi lahzalarni to'plashda davom eting.",
 "🔔 Eslatma: Yangi yilgacha {n} kun!\nBayramni kimlar bilan kutib olasiz?",
 "🎄 Archa yonida o‘tadigan kechalar yaqin: {n} kun qoldi!",
 "💫 {n} kun qoldi!\nQish, qor va yaxshi niyatlar mavsumi davom etmoqda.",
 "🎆 Yangi yilga {n} kun qoldi!\nO‘tgan yilga rahmat, kelayotganiga umid bilan boqamiz.",
]
COUNTDOWN_SPECIAL = {
 7: "🎄 Yangi yilgacha roppa-rosa bir hafta — {n} kun qoldi!\nBayram tayyorgarligini boshlash vaqti keldi! 🎁",
 1: "🎆 Yangi yilgacha atigi {n} kun qoldi!\nErtaga 2027-yil boshlanadi. Hammaga omad va quvonch tilaymiz! ✨",
}
NEWYEAR = ["🎆 Yangi yil muborak, aziz obunachilar!\n2027-yil sizga sog‘lik, baxt va katta quvonchlar olib kelsin! 🎄✨"]

WISH = list(W.UZ["skip"]) + [
 "Yangi yil sizga sog'lik, xotirjamlik va quvonchli kunlar olib kelsin!",
 "Orzularingiz ushalib, har kuningiz bayramdek go'zal o'tsin.",
 "Uyingizga baraka, dilingizga tinchlik, hayotingizga omad yor bo'lsin!",
 "Yaqinlaringiz doim yoningizda, dasturxoningiz to'kin bo'lsin. Yangi yilingiz muborak!",
 "Eski yilning qiyinchiliklari ortda qolib, yangi yil faqat yaxshi xabarlar keltirsin.",
 "Qalbingiz nurga, uyingiz mehrga to'lsin. Bayramingiz muborak!",
 "Har kuningiz Yangi yil kunidek quvonchli o'tsin!",
 "2027-yil sizga muvaffaqiyat va katta imkoniyatlar yili bo'lsin!",
 "Tabassumingiz so'nmasin, yuragingizdan quvonch ketmasin. Yangi yil muborak!",
 "Yangi yilda ko'zlagan marralaringizga yetib, yoningizdagilarni ham quvontiring.",
 "Eshigingizdan faqat yaxshi mehmonlar, yaxshi xabarlar va yaxshi kunlar kirsin!",
 "Yangi yil arafasida sizga bir tilak: sog' bo'ling, baxtli bo'ling, sevib va sevilib yashang!",
 "Yangi yilda oilangiz davrasi to'la, ko'nglingiz keng, ishlaringiz oson bo'lsin!",
 "Bu yil nima orzu qilgan bo'lsangiz, kelasi yil shularning hammasi haqiqatga aylansin.",
 "Qish sovuq bo'lsa ham, qalbingiz doim iliq bo'lsin. Yangi yil bilan!",
 "Yangi yilda sizga yaxshi insonlar, yaxshi xabarlar va yaxshi imkoniyatlar yo'liqsin.",
 "Eng og'ir kunlar ortda qolsin, eng yorug' kunlar oldinda bo'lsin. Bayram muborak!",
 "Yangi yil bilan! Dilingizdagi eng ezgu niyat shu yil ro'yobga chiqsin.",
 "Yangi yil kechasi qalbingizga sokinlik, uyingizga fayz olib kirsin.",
 "Omad eshigingizni tez-tez qoqsin, qayg'u esa hech qachon yo'lingizni topmasin!",
 "Sizga salomatlik, oilangizga tinchlik, yurtimizga farovonlik tilaymiz. Yangi yil muborak!",
 "Yangi yil — yangi umidlar fasli. Hamma umidlaringiz oqlansin!",
 "Qor kabi pok niyatlar, chiroq kabi yorug' kunlar tilaymiz. Bayramingiz muborak!",
 "Bu bayram sizga kulgi, yaqinlaringizga esa sizning tabassumingizni ulashsin.",
]
FACT = [
 "Hozirgi taqvim (Grigorian taqvimi) 1582-yilda joriy etilgan. Yangi yilning 1 yanvarda nishonlanishi shu taqvimga asoslanadi.",
 "Yaponiyada Yangi yil arafasida ibodatxonalarda qo'ng'iroq 108 marta chalinadi. Har bir zarb eski yildagi tashvishlarni ortda qoldirishni anglatadi.",
 "Ispaniyada yarim tunda 12 ta uzum yeyish odati bor: soat zarbiga bittadan, yilning har oyi uchun bitta niyat.",
 "Daniyada Yangi yilga o'tar kechasi do'stlar eshigi oldida eski idishlarni sindirish odati bor. Eshik oldida idish ko'p bo'lsa, do'st ko'p degani.",
 "Yangi yil archasini bezash odati XVI asrda Germaniyada keng tarqala boshlagan, deb hisoblanadi.",
 "Yangi yilni dunyoda birinchilardan bo'lib Tinch okeanidagi Kiribati davlatining Kiritimati oroli kutib oladi.",
 "Nyu-Yorkdagi Tayms-skver maydonida Yangi yil arafasida shar tushirish an'anasi 1907-yilda boshlangan.",
 "Qor parchalari odatda olti burchakli shaklga ega, ammo ularning naqshlari juda xilma-xil bo'ladi.",
 "2027-yil kabisa yil emas, shuning uchun fevral oyi 28 kun bo'ladi. Navbatdagi kabisa yil — 2028.",
 "Braziliya va ayrim boshqa mamlakatlarda Yangi yil kechasida oq kiyim kiyish odat bo'lgan. U tinchlik va yangi boshlanish ramzi hisoblanadi.",
 "Bizda yilda ikki marta yangilanish kayfiyati bor: Yangi yil 1 yanvarda, Navro'z esa 21 martda nishonlanadi.",
 "Gollandiya va Belgiyada Yangi yil arafasida «oliebollen» — yog'da pishirilgan shirin kulchalar tayyorlash an'anasi bor.",
 "Filippinda Yangi yilda dumaloq shakldagi narsalar — mevalar va kiyimdagi dumaloq naqshlar — boylik keltiradi, deb ishonishadi.",
 "Yer Quyosh atrofini taxminan 365,25 kunda aylanib chiqadi. Kabisa yil shu farqni to'g'rilash uchun kiritilgan.",
]
QUOTE = [
 "Yangi yil — yangi sahifa. Uni chiroyli yozing.",
 "Eng yaxshi sovg'a — yaqinlaringizga ajratilgan vaqt.",
 "Qor yog'ayotgan kechalarda eng iliq so'zlar aytiladi.",
 "Bayram dasturxonda emas, yaqinlaringiz bilan kulgan lahzalarda boshlanadi.",
 "Kichik quvonchlarni sanang — yil shunda go'zal bo'ladi.",
 "Orzu qilishdan charchamang: har bir katta ish dastlab orzu bo'lgan.",
 "Eski yildan saboqlarni oling, yangi yilga esa umidlarni olib kiring.",
 "Archa chiroqlari yonganda, dil ham yorishadi.",
 "Yaxshi niyat bilan boshlangan yil yaxshi tugaydi.",
 "Tabassum — eng arzon, ammo eng qimmat bayram bezagi.",
 "Bugun kimgadir iliq so'z ayting — ertaga u sizga qaytadi.",
 "Yangi yilning eng katta mo'jizasi — yangidan boshlash imkoniyatidir.",
 "Qish kechalari sovuq, ammo yaqinlar davrasi doim issiq.",
 "Dilingizdagi eng ezgu tilakni bugunoq kimgadir aytib qo'ying.",
 "Bayram kayfiyati tashqarida emas, ichkarida: uni o'zingiz yoqasiz.",
 "Sekin boring, ammo to'xtamang: 2027-yil sizni kutmoqda.",
 "Sovg'aning qiymati narxida emas, unga qo'yilgan e'tiborda.",
]
TIP = [
 "Archani bezashda 2–3 ta asosiy rangni tanlang: shunda u ixcham va chiroyli ko'rinadi.",
 "Yangi yil dasturxoni uchun menyuni oldindan yozib, mahsulotlarni bir necha kun avval xarid qiling — oxirgi kundagi shoshilinchlikdan qutulasiz.",
 "Sovg'a tanlayotganda odamning qiziqishi haqida o'ylang: kichik, ammo o'ylab tanlangan sovg'a har doim yoqadi.",
 "Yangi yil uchun uchta aniq maqsad yozing. Ko'p emas, lekin amalga oshadigan bo'lsin.",
 "Telefoningizdagi rasmlarni saralab, yilning eng yaxshi 12 ta lahzasidan kichik albom tuzing.",
 "Tabrik yo'llashda ismni yozishni unutmang: shaxsiy murojaat oddiy tabrikni iliq xabarga aylantiradi.",
 "Uyni chiroqlar bilan bezashdan oldin ularni sinab ko'ring — bayram kuni vaqtingiz ketmaydi.",
 "Yaqinlaringiz bilan «yil xotirasi» daftari yarating: har kim eng yaxshi lahzasini yozib qo'ysin.",
 "Yangi yil oldidan kerak bo'lmagan narsalarni saralab, ehtiyojmandlarga bering — uy ham, dil ham yengillashadi.",
 "Bayram dasturxonida ham me'yorni unutmang: yengil salatlar va ko'proq suv sog'ligingizga foyda.",
 "Tabriklarni oxirgi kunga qoldirmang: bayram arafasida ko'p xabarlar o'tib ketadi.",
 "Archani isitish asboblaridan uzoqroqqa o'rnating — bu xavfsizroq.",
 "Oilangiz bilan kichik an'ana o'ylab toping: masalan, har yili Yangi yil kechasida bir xil taom yoki o'yin.",
]
QUIZ = [
 {"q": "Hozirgi Grigorian taqvimiga ko'ra, Yangi yil qaysi sanada nishonlanadi?", "o": ["1 yanvar", "21 mart", "1 sentyabr", "31 may"], "a": 0, "e": "Yangi yil 1 yanvarda, Navro'z esa 21 martda nishonlanadi."},
 {"q": "Yaponiyada Yangi yil arafasida ibodatxonalarda qo'ng'iroq necha marta chalinadi?", "o": ["12", "50", "108", "365"], "a": 2, "e": "Har bir zarb eski yildagi tashvishlarni ortda qoldirishni anglatadi."},
 {"q": "Ispaniyada Yangi yil yarim tunida odatda nechta uzum yeyiladi?", "o": ["3", "7", "12", "24"], "a": 2, "e": "Soat zarbiga bittadan — yilning har oyi uchun bitta niyat."},
 {"q": "Qor parchalari odatda qanday shaklga ega?", "o": ["To'rtburchak", "Olti burchakli", "Dumaloq", "Uchburchak"], "a": 1, "e": "Qor parchalari odatda olti burchakli, ammo naqshlari xilma-xil."},
 {"q": "Navbatdagi kabisa yil qaysi?", "o": ["2027", "2028", "2030", "2031"], "a": 1, "e": "2027-yil kabisa emas, navbatdagi kabisa yil — 2028."},
 {"q": "Yangi yilni birinchilardan bo'lib Kiritimati oroli kutib oladi. U qaysi okeanda joylashgan?", "o": ["Hind okeani", "Atlantika okeani", "Tinch okeani", "Shimoliy Muz okeani"], "a": 2, "e": "Kiritimati — Tinch okeanidagi Kiribati davlatiga qarashli orol."},
 {"q": "Yangi yil archasini bezash odati XVI asrda qaysi mamlakatda keng tarqala boshlagan, deb hisoblanadi?", "o": ["Germaniya", "Braziliya", "Yaponiya", "Misr"], "a": 0, "e": "Bu odat keyinchalik butun dunyoga tarqalgan."},
 {"q": "Daniyada Yangi yilga o'tar kechasi do'stlar eshigi oldida nima qilish odati bor?", "o": ["Eski idishlarni sindirish", "Archa yoqish", "Muz haykal yasash", "Qo'ng'iroq chalish"], "a": 0, "e": "Eshik oldida idish ko'p bo'lsa, do'st ko'p, deb hisoblanadi."},
 {"q": "Navro'z bayrami qaysi sanada nishonlanadi?", "o": ["1 yanvar", "21 mart", "1 may", "1 sentyabr"], "a": 1, "e": "Navro'z — bahor bayrami, 21 martda nishonlanadi."},
]
for _l in (COUNTDOWN, WISH, FACT, QUOTE, TIP):
    _l[:] = [normalize(x) for x in _l]
for k in list(COUNTDOWN_SPECIAL): COUNTDOWN_SPECIAL[k] = normalize(COUNTDOWN_SPECIAL[k])
NEWYEAR[:] = [normalize(x) for x in NEWYEAR]
for _q in QUIZ: _q["q"] = normalize(_q["q"]); _q["o"] = [normalize(x) for x in _q["o"]]; _q["e"] = normalize(_q["e"])

HEAD = {"wish": ("BAYRAM KAYFIYATI · 2027", ["Tabriklaymiz", "Yangi yil muborak", "Bayramingiz bilan"]), "fact": ("BILASIZMI?", ["Qiziqarli fakt", "Yangi yil haqida"]),
        "quote": ("KUN IBORASI", ["Bayram kayfiyati", "Iliq so‘zlar"]), "tip": ("MASLAHAT", ["Bayramga tayyorgarlik", "Yangi yil maslahati"]),
        "gif": ("YANGI YIL · 2027", ["Tabriklaymiz", "Bayram muborak"]), "video": ("YANGI YIL · 2027", ["Tabriklaymiz", "Bayram muborak"]), "newyear": ("2027", ["Yangi yil muborak"])}
TAGS = {"countdown": "#yangiyil2027 #sanoq #bayramkayfiyati", "newyear": "#yangiyil2027 #bayram", "wish": "#tabrik #yangiyil2027 #bayramkayfiyati", "fact": "#bilasizmi #yangiyil2027",
        "quote": "#kayfiyat #yangiyil2027", "tip": "#maslahat #yangiyil2027", "gif": "#tabrik #yangiyil2027", "video": "#tabrik #yangiyil2027", "quiz": "#viktorina #yangiyil2027"}
EMOJI = {"wish": "🎄", "fact": "💡", "quote": "✨", "tip": "🎁", "gif": "❄️", "video": "🎬"}
POOLS = {"wish": WISH, "fact": FACT, "quote": QUOTE, "tip": TIP, "gif": WISH, "video": WISH}
