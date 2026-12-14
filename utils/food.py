from itertools import product
import random
import re

from utils.data import Problem

SLOTS = ["Kahvaltı", "Öğle", "Ara öğün", "Akşam"]
GROUPS = [
    "süt|sütlü|peynir altı suyu|kaşar|mozzarella|parmesan|labne|yoğurd|laktoz|yoğurt|peynir|kefir|ayran|tereyağ|kaymak|krema|whey|kazein|lor|milk|cheese|yogurt",
    "yumurta|mayonez|albümin|ovalbumin|egg",
    "gluten|buğday unu|galeta|şehriye|buğday|un |ekmek|bulgur|irmik|makarna|arpa|çavdar|yulaf|lavaş|kus kus|kuskus|wheat|pasta|bread",
    "yer fıstığı|yer fıstık ezmesi|yer fıstık|fıstık|fıstığ|peanut",
    "kuruyemiş|kabuklu yemiş|fındık|fındığ|badem|ceviz|kaju|fıstık|fıstığ|walnut|almond|hazelnut",
    "susam|tahin|sesame", "soya|tofu|edamame|soy|tempeh",
    "balık|somon|hamsi|levrek|ton balığı|tuna|salmon|fish",
    "deniz ürünleri|kabuklu deniz|karides|yengeç|ıstakoz|shrimp",
    "yumuşakça|midye|kalamar|istiridye", "kereviz|celery", "hardal|mustard",
    "sülfit|kükürt dioksit", "acı bakla|lupin",
]


def norm(text):
    text = text.lower().replace("ı", "i").replace("̇", "")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.translate(
        str.maketrans("çğöşü", "cgosu"))).split())


def blocked(text, prefs):
    hay = " " + norm(text) + " "
    terms = {norm(x) for x in prefs["dislike"] + prefs["allergy"]}
    for allergy in prefs["allergy"]:
        for line in GROUPS:
            group = [norm(x) for x in line.split("|")]
            if any(x in norm(allergy).split() or norm(allergy) in x or
                   (len(x) > 3 and x in norm(allergy)) for x in group):
                terms.update(group)
    return any((" " + t + " " in hay if len(t) <= 2 or t in ("lor","soy") else t in hay) for t in terms if t)


def goal_check(p):
    a, w, t = p["age"], p["weight_kg"], p["target_kg"]
    if p["goal"] == "lose" or t < w:
        if a < 18:
            raise Problem("18 yaş altında zayıflama hedefi kullanılamaz.")
        if min(w, t) / (p["height_cm"] / 100) ** 2 < 18.5:
            raise Problem("Düşük kilo riski nedeniyle zayıflama planı kapalı. Diyetisyene danış.")
    if {"lose": t >= w, "gain": t <= w, "maintain": t != w}[p["goal"]]:
        raise Problem("Hedef kilon seçtiğin hedefle uyumlu olmalı.")


def resting(p):
    offset = 5 if p["gender"] == "Erkek" else -161
    return round(10*p["weight_kg"] + 6.25*p["height_cm"] - 5*p["age"] + offset)


def target(p, workout):
    goal_check(p)
    if p["age"] < 18:
        raise Problem("18 yaş altında kişisel kalori planı için diyetisyene danış.")
    effort = norm(workout["intensity"])
    factor = 1.35 if norm(workout["activity"]) in ("dinlenme", "yok") else 1.5
    if any(x in effort for x in ["yogun", "yuksek", "agir"]):
        factor = 1.65
    shift = {"lose": -200, "gain": 200, "maintain": 0}[p["goal"]]
    minutes = re.search(r"\d+", workout["duration"])
    if minutes and int(minutes.group())>=60 and factor>1.35:
        factor += 0.05
    return round(resting(p)*factor + shift)


def ingredients(items):
    if not isinstance(items, list) or not 1 <= len(items) <= 35:
        raise Problem("Malzeme listesi geçersiz.")
    result = []
    for item in items:
        if not isinstance(item, dict):
            raise Problem("Malzeme biçimi geçersiz.")
        name, g = item.get("name"), item.get("grams")
        if not isinstance(name, str) or not norm(name) or len(name)>100:
            raise Problem("Malzeme adını kontrol et.")
        if type(g) not in (float, int) or not 0 < g <= 10000:
            raise Problem("Gram miktarını kontrol et.")
        result.append({"name": name.strip(), "grams": g})
    return result


def recipe(r, prefs):
    if not isinstance(r, dict):
        raise Problem("Tarif okunamadı.")
    out = {"ingredients": ingredients(r.get("ingredients"))}
    for k, limit in [("name",120), ("instructions",5000)]:
        if not isinstance(r.get(k), str) or not 0 < len(r[k].strip()) <= limit:
            raise Problem("Tarif adı veya yapılışı eksik.")
        out[k] = r[k].strip()
    for k, limit in [("minutes",1440), ("kcal",5000), ("protein_g",500)]:
        v = r.get(k)
        if type(v) not in (int,float) or not 0 <= v <= limit or (k!="protein_g" and v<1):
            raise Problem("Tarif süresi veya besin değeri geçersiz.")
        out[k] = round(v)
    if blocked(" ".join([out["name"],out["instructions"]]+[x["name"] for x in out["ingredients"]]), prefs):
        raise Problem("Bu içerik alerji veya tercih listenle çakışıyor.")
    return out


def validate(days, selected, prefs):
    if not isinstance(days,list) or len(set(selected))!=len(selected) or len(days)!=len(selected) or not 1<=len(days)<=7:
        raise Problem("Planın gün sayısı hatalı.")
    clean, seen = [], set()
    for d in days:
        if not isinstance(d,dict) or type(d.get("day"))!=int or d["day"] not in selected:
            raise Problem("Plan günü geçersiz.")
        meals = d.get("meals")
        if not isinstance(meals,list) or len(meals)!=4:
            raise Problem("Her güne dört öğün gerekli.")
        meals = [recipe(r,prefs) for r in meals]
        seen.update(norm(r["name"]) for r in meals)
        clean.append({"day":d["day"],"meals":meals})
    if {d["day"] for d in clean} != set(selected) or len(seen)!=4*len(days):
        raise Problem("Gün veya öğün tekrar ediyor. Tekrar dene.")
    return sorted(clean,key=lambda d:d["day"])


# Pişmiş tahıl ve bakliyat dahil, yaklaşık 100 gram değerleri.
FOOD = {
    "Yoğurt": (61,3.5), "Kefir": (55,3), "Lor": (100,16), "Yulaf": (380,13),
    "Muz": (89,1), "Elma": (52,0.3), "Armut": (57,0.4), "Çilek": (32,0.7),
    "Badem": (580,21), "Ceviz": (650,15), "Tahin": (590,17),
    "Haşlanmış nohut": (164,9), "Haşlanmış mercimek": (116,9),
    "Pişmiş tavuk göğsü": (165,31), "Pişmiş hindi": (150,29),
    "Pişmiş somon": (206,22), "Haşlanmış fasulye": (127,9),
    "Pişmiş bulgur": (83,3), "Pişmiş pirinç": (130,2.7),
    "Haşlanmış patates": (87,2), "Pişmiş kinoa": (120,4),
    "Domates": (18,1), "Salatalık": (15,0.7), "Havuç": (41,1), "Zeytinyağı": (884,0)
}


def food_key(s):
    key = re.sub(r"^(pismis|haslanmis|cig) ", "", norm(s))
    return {"tavuk gogsu":"tavuk","tavuk eti":"tavuk","pirinc pilavi":"pirinc",
            "pilav":"pirinc","yulaf ezmesi":"yulaf","bulgur pilavi":"bulgur",
            "kirmizi mercimek":"mercimek","yesil mercimek":"mercimek",
            "ton baligi konservesi":"ton baligi","patates haslama":"patates"}.get(key,key)


def local_meal(slot, prefs, pantry, used):
    foods = list(FOOD)
    if slot in (0,2):
        groups = [foods[:3], foods[4:8], foods[8:11]]
        fixed = {"Yulaf": 60 if slot==0 else 20}
        weights = [220,140,20]
        steps = "1. Meyveyi yıka ve doğra. 2. Diğer malzemelerle karıştır."
    else:
        groups = [foods[11:17],foods[17:21],foods[21:24]]
        fixed = {"Zeytinyağı": 12}
        weights = [170,220,130]
        steps = "1. Sebzeyi yıka ve doğra. 2. Pişmiş malzemelerle birleştir. 3. Yağı ekle."
    preferred = {food_key(i) for i in prefs["like"]}
    available = {food_key(i["name"]) for i in pantry}
    options = []
    for combo in product(*groups):
        name = " · ".join(combo)
        if norm(name) in used or blocked(name,prefs):
            continue
        score = sum(2*(food_key(i) in preferred)+(food_key(i) in available) for i in combo)
        options.append((score, random.random(), combo))
    if not options:
        raise Problem("Tercihlerine uygun yeterli farklı tarif bulunamadı.")
    combo = max(options)[2]
    amounts = dict(zip(combo,weights))
    amounts.update({k:v for k,v in fixed.items() if not blocked(k,prefs)})
    values = [round(sum(FOOD[k][i]*v/100 for k,v in amounts.items())) for i in (0,1)]
    return recipe(dict(name=" · ".join(combo), minutes=10, instructions=steps,
                       ingredients=[dict(name=k,grams=v) for k,v in amounts.items()],
                       kcal=values[0],protein_g=values[1]),prefs)

