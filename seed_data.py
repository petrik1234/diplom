import database as db
from datetime import date, timedelta


DEMO_PRODUCTS = [
    {"name": "Парацетамол 500мг №20",      "substance": "Парацетамол",   "manufacturer": "Фармстандарт",  "category": "Обезболивающие", "price": 45,   "stock": 150, "barcode": "4607034251019", "prescription": False},
    {"name": "Панадол 500мг №12",          "substance": "Парацетамол",   "manufacturer": "GSK",            "category": "Обезболивающие", "price": 95,   "stock": 60,  "barcode": "5000158040618", "prescription": False},
    {"name": "Эффералган 500мг №16",       "substance": "Парацетамол",   "manufacturer": "UPSA",           "category": "Обезболивающие", "price": 140,  "stock": 40,  "barcode": "3578830109007", "prescription": False},
    {"name": "Анальгин 500мг №10",         "substance": "Метамизол",     "manufacturer": "Биосинтез",     "category": "Обезболивающие", "price": 35,   "stock": 80,  "barcode": "4602565003463", "prescription": False},
    {"name": "Ибупрофен 200мг №20",        "substance": "Ибупрофен",     "manufacturer": "Татхимфарм",    "category": "Обезболивающие", "price": 90,   "stock": 65,  "barcode": "4670002330014", "prescription": False},
    {"name": "Нурофен Экспресс 200мг №12", "substance": "Ибупрофен",     "manufacturer": "Reckitt",       "category": "Обезболивающие", "price": 215, "stock": 40,  "barcode": "5000158104129", "prescription": False},
    {"name": "МИГ 400мг №10",              "substance": "Ибупрофен",     "manufacturer": "Berlin-Chemie", "category": "Обезболивающие", "price": 180, "stock": 35,  "barcode": "4011548013922", "prescription": False},
    {"name": "Аспирин Кардио 100мг №28",   "substance": "Ацетилсалицил. кислота", "manufacturer": "Bayer", "category": "Сердечно-сосудистые", "price": 280, "stock": 30, "barcode": "4030096613774", "prescription": False},

    {"name": "Терафлю 10 пакетиков",     "substance": "Парацетамол + фенирамин", "manufacturer": "Novartis",  "category": "Простуда", "price": 480,  "stock": 25, "barcode": "8606010812620", "prescription": False},
    {"name": "Колдрекс ХотРем 10 пак.",   "substance": "Парацетамол + фенилэфрин","manufacturer": "GSK",       "category": "Простуда", "price": 380,  "stock": 35, "barcode": "5000158031708", "prescription": False},
    {"name": "Арбидол 100мг №20",         "substance": "Умифеновир",     "manufacturer": "Отисифарм",  "category": "Противовирусные", "price": 540,  "stock": 50, "barcode": "4602228001011", "prescription": False},
    {"name": "Кагоцел №10",               "substance": "Кагоцел",        "manufacturer": "Ниармедик",  "category": "Противовирусные", "price": 480,  "stock": 60, "barcode": "4602196004080", "prescription": False},

    {"name": "Амоксициллин 500мг №16",   "substance": "Амоксициллин",   "manufacturer": "Sandoz",     "category": "Антибиотики",  "price": 110,  "stock": 40, "barcode": "8595060206020", "prescription": True},
    {"name": "Азитромицин 500мг №3",     "substance": "Азитромицин",    "manufacturer": "Вертекс",    "category": "Антибиотики",  "price": 140,  "stock": 25, "barcode": "4607013792340", "prescription": True},
    {"name": "Цефтриаксон 1г №1",         "substance": "Цефтриаксон",    "manufacturer": "Биохимик",   "category": "Антибиотики",  "price": 30,   "stock": 100,"barcode": "4607004931013", "prescription": True},

    {"name": "Омез 20мг №30",            "substance": "Омепразол",      "manufacturer": "Dr. Reddy's","category": "ЖКТ",          "price": 240,  "stock": 45, "barcode": "8901148000010", "prescription": False},
    {"name": "Смекта 10 пакетиков",      "substance": "Смектит",        "manufacturer": "Ipsen",      "category": "ЖКТ",          "price": 175,  "stock": 70, "barcode": "3582910000266", "prescription": False},
    {"name": "Мезим Форте 20 таб.",       "substance": "Панкреатин",     "manufacturer": "Berlin-Chemie","category": "ЖКТ",        "price": 95,   "stock": 80, "barcode": "4011548002544", "prescription": False},
    {"name": "Маалокс №20",               "substance": "Алгелдрат",      "manufacturer": "Sanofi",     "category": "ЖКТ",          "price": 320,  "stock": 28, "barcode": "8004520000219", "prescription": False},

    {"name": "Витамин C 500мг №20",      "substance": "Аскорбиновая кислота","manufacturer": "Эвалар", "category": "Витамины",     "price": 130,  "stock": 200,"barcode": "4602242000017", "prescription": False},
    {"name": "Витамин D3 2000МЕ №60",    "substance": "Колекальциферол","manufacturer": "Mirrolla",   "category": "Витамины",     "price": 380,  "stock": 90, "barcode": "4660018320013", "prescription": False},
    {"name": "Магне B6 №50",              "substance": "Магний + B6",    "manufacturer": "Sanofi",     "category": "Витамины",     "price": 580,  "stock": 55, "barcode": "3025930000022", "prescription": False},
    {"name": "Компливит №60",             "substance": "Поливитамины",   "manufacturer": "Фармстандарт","category": "Витамины",    "price": 240,  "stock": 100,"barcode": "4607004920066", "prescription": False},

    {"name": "Корвалол 25мл",            "substance": "Фенобарбитал",   "manufacturer": "Фармстандарт","category": "Сердечно-сосудистые","price": 30, "stock": 120, "barcode": "4602565000035", "prescription": False},
    {"name": "Валидол 60мг №10",         "substance": "Левоментол",     "manufacturer": "Фармстандарт","category": "Сердечно-сосудистые","price": 25, "stock": 90,  "barcode": "4602565000226", "prescription": False},
    {"name": "Эналаприл 10мг №20",       "substance": "Эналаприл",      "manufacturer": "Озон",       "category": "Сердечно-сосудистые","price": 45, "stock": 60,  "barcode": "4607034250258", "prescription": True},

    {"name": "Кларитин 10мг №10",        "substance": "Лоратадин",      "manufacturer": "Bayer",      "category": "Антигистамины","price": 220,  "stock": 40, "barcode": "8431221150018", "prescription": False},
    {"name": "Супрастин 25мг №20",       "substance": "Хлоропирамин",   "manufacturer": "Egis",       "category": "Антигистамины","price": 150,  "stock": 75, "barcode": "5995327000022", "prescription": False},

    {"name": "Шприц 5мл №10",            "substance": None,             "manufacturer": "SFM",        "category": "Медтехника",   "price": 60,   "stock": 200, "barcode": "4607133050015", "prescription": False},
    {"name": "Бинт стерильный 7×14",     "substance": None,             "manufacturer": "Эвтэкс",     "category": "Перевязочные", "price": 35,   "stock": 150, "barcode": "4603734001019", "prescription": False},
    {"name": "Пластырь бактерицидный №20","substance": None,           "manufacturer": "Master Uni", "category": "Перевязочные", "price": 75,   "stock": 100, "barcode": "4607020230011", "prescription": False},
    {"name": "Маска медицинская №10",    "substance": None,             "manufacturer": "Гекса",      "category": "Медтехника",   "price": 60,   "stock": 300, "barcode": "4640099210019", "prescription": False},
]


def seed():
    today = date.today()

    if db.list_products():
        print("Товары уже есть в базе, пропускаем.")
        return

    print("Заполняю демо-данные...")
    for i, p in enumerate(DEMO_PRODUCTS):
        if i % 7 == 0:
            expiry = (today + timedelta(days=20)).isoformat()
        elif i % 3 == 0:
            expiry = (today + timedelta(days=180)).isoformat()
        else:
            expiry = (today + timedelta(days=730)).isoformat()

        p["expiry_date"] = expiry
        p["description"] = f"Препарат категории «{p['category']}»"
        db.add_product(p)

    print(f"Добавлено {len(DEMO_PRODUCTS)} товаров.")

    seed_prescriptions()


def seed_prescriptions():
    today = date.today()
    products = db.list_products()
    rx_products = {p["name"]: p for p in products if p["prescription"]}

    if not rx_products:
        return

    amox = next((p for p in rx_products.values() if "моксицил" in p["name"].lower()), None)
    azitr = next((p for p in rx_products.values() if "зитромиц" in p["name"].lower()), None)
    enal  = next((p for p in rx_products.values() if "налаприл" in p["name"].lower()), None)

    demo = []

    if amox:
        demo.append({
            "series":        "148-РФ",
            "number":        "000124",
            "doctor_name":   "Петров Сергей Александрович",
            "clinic":        "ГБУЗ «Поликлиника № 5»",
            "patient_name":  "Иванов Иван Иванович",
            "patient_birth": "1985-03-15",
            "product_id":    amox["id"],
            "dosage":        "по 1 таб. 3 раза в день, 7 дней",
            "quantity":      2,
            "issue_date":    (today - timedelta(days=2)).isoformat(),
            "expiry_date":   (today + timedelta(days=58)).isoformat(),
            "notes":         "Курс антибиотикотерапии при бронхите",
        })

    if azitr:
        demo.append({
            "series":        "148-РФ",
            "number":        "000156",
            "doctor_name":   "Смирнова Елена Викторовна",
            "clinic":        "ООО «Медцентр на Ленина»",
            "patient_name":  "Кузнецова Мария Петровна",
            "patient_birth": "1992-07-22",
            "product_id":    azitr["id"],
            "dosage":        "по 1 капс. 1 раз в день, 3 дня",
            "quantity":      1,
            "issue_date":    today.isoformat(),
            "expiry_date":   (today + timedelta(days=60)).isoformat(),
            "notes":         "Острый тонзиллит",
        })

    if enal:
        demo.append({
            "series":        "107-1/у",
            "number":        "000341",
            "doctor_name":   "Захаров Игорь Николаевич",
            "clinic":        "ГБУЗ «Городская больница № 2»",
            "patient_name":  "Соколов Андрей Михайлович",
            "patient_birth": "1958-11-04",
            "product_id":    enal["id"],
            "dosage":        "по 1 таб. 2 раза в день, длительно",
            "quantity":      3,
            "issue_date":    (today - timedelta(days=5)).isoformat(),
            "expiry_date":   (today + timedelta(days=85)).isoformat(),
            "notes":         "Гипертоническая болезнь, поддерживающая терапия",
        })

    for rx in demo:
        db.add_prescription(rx)

    print(f"Добавлено {len(demo)} демо-рецептов.")


if __name__ == "__main__":
    db.init_db()
    seed()