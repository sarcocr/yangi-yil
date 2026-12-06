"""Builds data/questions.json from compact source. Format per line:
 question_uz ~ question_ru ~ question_en || opt1_uz/opt1_ru/opt1_en ; opt2... (4 options)
Uzbek and Russian copy needs native review before launch."""
import json, pathlib
SRC = """
Yangi yil dasturxonida eng sevimli taomingiz? ~ Любимое блюдо на новогоднем столе? ~ Favorite dish on the New Year table? || Olivye/Оливье/Olivier salad ; Palov/Плов/Plov ; Mandarin/Мандарины/Tangerines ; Tort va shirinliklar/Торт и сладости/Cake and sweets
Yangi yilni qayerda kutib olishni yoqtirasiz? ~ Где вы любите встречать Новый год? ~ Where do you like to celebrate New Year? || Uyda oila bilan/Дома с семьёй/At home with family ; Do'stlar bilan/С друзьями/With friends ; Restoran yoki sayohatda/В ресторане или в поездке/At a restaurant or on a trip ; Ishda yoki uxlab/На работе или во сне/Working or asleep
Yangi yil kechasi soat nechagacha uxlamaysiz? ~ До скольки вы не спите в новогоднюю ночь? ~ How late do you stay up on New Year's Eve? || Soat 00:00 gacha/До полуночи/Until midnight ; Ertalabgacha/До утра/Until morning ; Oldin uxlab qolaman/Засыпаю раньше/I fall asleep early ; Qanday kayfiyat bo'lsa/Как получится/Depends on the mood
Qishda eng sevimli ichimlik? ~ Любимый зимний напиток? ~ Favorite winter drink? || Issiq choy/Горячий чай/Hot tea ; Issiq shokolad/Горячий шоколад/Hot chocolate ; Kompot/Компот/Fruit compote ; Sharbat/Сок/Juice
Eng orzu qilgan sovg'angiz? ~ Самый желанный подарок? ~ Dream gift? || Telefon yoki gadjet/Телефон или гаджет/Phone or gadget ; Kiyim/Одежда/Clothes ; Sayohat/Путешествие/A trip ; Pul/Деньги/Money
Qishda nima qilishni yaxshi ko'rasiz? ~ Чем вы любите заниматься зимой? ~ What do you like doing in winter? || Chang'i yoki konki/Лыжи или коньки/Skiing or skating ; Qorbobo yasash/Лепить снеговика/Building a snowman ; Uyda kino/Кино дома/Movies at home ; Qorda sayr/Прогулка по снегу/A walk in the snow
Bayramda qanday film tomosha qilasiz? ~ Какой фильм смотрите на праздник? ~ What kind of movie do you watch on the holiday? || Komediya/Комедию/Comedy ; Multfilm/Мультфильм/Cartoon ; Ertak/Сказку/A fairy tale ; Drama/Драму/Drama
Yangi yilda eng ko'p nimani tilaysiz? ~ Чего вы больше всего желаете в Новом году? ~ What do you wish for most in the New Year? || Sog'liq/Здоровья/Health ; Boylik/Богатства/Wealth ; Sevgi/Любви/Love ; Muvaffaqiyat/Успеха/Success
Archani kim bilan bezaysiz? ~ С кем вы наряжаете ёлку? ~ Who do you decorate the tree with? || Yolg'iz/Один/Alone ; Oila bilan/С семьёй/With family ; Do'stlar bilan/С друзьями/With friends ; Archa qo'ymayman/Не ставлю ёлку/I don't set up a tree
Qanday archa yoqadi? ~ Какая ёлка вам нравится? ~ Which tree do you like? || Haqiqiy/Живая/Real ; Sun'iy/Искусственная/Artificial ; Katta va baland/Большая и высокая/Big and tall ; Kichkina stol usti/Маленькая настольная/Small tabletop
Archa uchun eng sevimli o'yinchoq rangi? ~ Любимый цвет ёлочных игрушек? ~ Favorite ornament color? || Oltin/Золотой/Gold ; Qizil/Красный/Red ; Kumush/Серебряный/Silver ; Ko'k/Синий/Blue
Qaysi faslni ko'proq yaxshi ko'rasiz? ~ Какое время года вы любите больше? ~ Which season do you like most? || Qish/Зиму/Winter ; Yoz/Лето/Summer ; Kuz/Осень/Autumn ; Bahor/Весну/Spring
Yarim kechada birinchi nima qilasiz? ~ Что вы делаете первым делом в полночь? ~ What do you do first at midnight? || Tilak tilayman/Загадываю желание/Make a wish ; Yaqinlarga qo'ng'iroq/Звоню близким/Call loved ones ; Suratga tushaman/Фотографируюсь/Take photos ; Salyutni tomosha qilaman/Смотрю салют/Watch fireworks
Yangi yilda asosiy maqsadingiz? ~ Главная цель на Новый год? ~ Main goal for the new year? || Ko'proq o'qish/Больше учиться/Study more ; Sport/Спорт/Sports ; Pul yig'ish/Копить деньги/Save money ; Sayohat qilish/Путешествовать/Travel
Yangi yilning eng yaxshi tomoni nima? ~ Что лучшее в Новом годе? ~ What is the best part of New Year? || Sovg'alar/Подарки/Gifts ; Taomlar/Еда/Food ; Davra/Компания/Company ; Bayram kayfiyati/Праздничная атмосфера/The atmosphere
Sovg'ani qanday ochasiz? ~ Как вы открываете подарки? ~ How do you open gifts? || Darhol/Сразу/Right away ; Ertalab/Утром/In the morning ; Avval taxmin qilaman/Сначала угадываю/Guess first ; Olgandan berganni yoqtiraman/Люблю дарить больше/I prefer giving
Bayramda eng sevimli yeguligingiz? ~ Любимая праздничная закуска? ~ Favorite holiday snack? || Mandarin/Мандарины/Tangerines ; Yong'oq/Орехи/Nuts ; Shokolad/Шоколад/Chocolate ; Mevalar/Фрукты/Fruit
Bolaligingizda Qorboboga ishonganmisiz? ~ Верили ли вы в Деда Мороза в детстве? ~ Did you believe in Santa as a child? || Doim/Всегда/Always ; Erta to'xtadim/Перестал(а) рано/Stopped early ; Hech qachon/Никогда/Never ; Hali ham/До сих пор/Still do
Qishki eng sevimli kiyim? ~ Любимая зимняя одежда? ~ Favorite winter clothing? || Sviter/Свитер/Sweater ; Kurtka/Куртка/Coat ; Shapka/Шапка/Hat ; Sharf/Шарф/Scarf
O'tgan Yangi yil qanday o'tdi? ~ Как прошёл прошлый Новый год? ~ How was last New Year? || Eng yaxshi/Лучше всех/The best ; Sokin/Тихо/Quiet ; Shov-shuvli/Шумно/Busy and loud ; Zerikarli/Скучно/Boring
Qanday bayram yoqadi? ~ Какой праздник вам по душе? ~ What kind of party do you prefer? || Katta shovqinli/Большой и шумный/Big and loud ; Kichik davra/Небольшая компания/Small gathering ; Tinch kecha/Тихий вечер/Quiet evening ; Sayohat/Поездка/A trip
Yangi yilda qanday musiqa chalinadi? ~ Какая музыка звучит в Новый год? ~ What music plays at New Year? || O'zbek estrada/Узбекская эстрада/Uzbek pop ; Rus estradasi/Русская эстрада/Russian pop ; Xalqaro hitlar/Мировые хиты/International hits ; Klassik va xalq/Классика и народная/Classical and folk
1-yanvar ertalab nima qilasiz? ~ Что вы делаете утром 1 января? ~ What do you do on the morning of 1 January? || Uxlayman/Сплю/Sleep ; Qolgan taomni yeyman/Доедаю праздничное/Eat the leftovers ; Qarindoshlarnikiga boraman/Иду в гости/Visit relatives ; Sayrga chiqaman/Иду гулять/Go for a walk
Qish hidlaridan qaysi biri yoqadi? ~ Какой зимний аромат вам нравится? ~ Which winter smell do you like? || Mandarin/Мандарин/Tangerine ; Qarag'ay/Хвоя/Pine ; Doljin/Корица/Cinnamon ; Yangi qor/Свежий снег/Fresh snow
Bayramda qanday kiyinasiz? ~ Как вы одеваетесь на праздник? ~ How do you dress for the holiday? || Chiroyli kiyim/Нарядно/Festive and elegant ; Qulay va issiq/Тепло и удобно/Cozy and comfy ; Kostyum/В костюме/In costume ; Oddiy/Просто/Casual
Bayramda nimadan ko'proq xavotirlanasiz? ~ Чего вы больше всего боитесь в праздник? ~ What worries you most at the holiday? || Taom yetmay qolishi/Что не хватит еды/Running out of food ; Kech qolish/Опоздать/Being late ; Zerikish/Скуки/Boredom ; Sovuq/Холода/Cold weather
Salyutga munosabatingiz? ~ Как вы относитесь к салютам? ~ How do you feel about fireworks? || Yaxshi ko'raman/Обожаю/Love them ; Yoqtirmayman/Не люблю/Dislike them ; Derazadan qarayman/Смотрю из окна/Watch from the window ; O'zim otaman/Запускаю сам(а)/Launch my own
Bayram dasturxonini kim tayyorlaydi? ~ Кто готовит праздничный стол? ~ Who cooks the festive dinner? || Onam/Мама/Mom ; Men/Я/Me ; Hamma birga/Все вместе/Everyone together ; Buyurtma beramiz/Заказываем/We order in
Qaysi joyda Yangi yilni kutib olishni orzu qilasiz? ~ Где мечтаете встретить Новый год? ~ Where would you dream of spending New Year? || Tog'larda/В горах/In the mountains ; Katta shaharda/В большом городе/In a big city ; Issiq dengiz bo'yida/У тёплого моря/By a warm sea ; Qishloqda/В деревне/In a village
Yangi yil va'dalarini bajarasizmi? ~ Выполняете ли новогодние обещания? ~ Do you keep resolutions? || Butun yil/Весь год/All year ; Bir hafta/Неделю/For a week ; Unutaman/Забываю/I forget ; Va'da bermayman/Не даю/I don't make any
Qorbobodan nimani so'rardingiz? ~ О чём бы вы попросили Деда Мороза? ~ What would you ask Santa for? || Sog'liq oilaga/Здоровья семье/Health for family ; Sayohat/Путешествие/A trip ; Yangi uy yoki mashina/Новый дом или машину/A new home or car ; Mo'jiza/Чудо/A miracle
Eng yaxshi bayram an'anasi? ~ Лучшая праздничная традиция? ~ Best holiday tradition? || Archa bezash/Наряжать ёлку/Decorating the tree ; Tilak aytish/Загадывать желание/Making wishes ; Sovg'a berish/Дарить подарки/Giving gifts ; Birga ovqatlanish/Есть вместе/Eating together
"""
out = []
for i, line in enumerate(l for l in SRC.strip().splitlines() if l.strip()):
    q, o = line.split("||")
    qu, qr, qe = [s.strip() for s in q.split("~")]
    opts = [dict(zip(("uz", "ru", "en"), [x.strip() for x in opt.split("/")])) for opt in o.split(";")]
    assert len(opts) == 4 and all(len(x) == 3 for x in opts), (i, line)
    out.append({"id": f"q{i+1:02d}", "text": {"uz": qu, "ru": qr, "en": qe}, "options": opts})
pathlib.Path(__file__).resolve().parent.parent.joinpath("data", "questions.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "questions written")
