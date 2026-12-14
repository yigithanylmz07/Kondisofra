from utils.food import FOOD, food_key, norm, blocked, recipe, target, local_meal
from utils.data import Problem

# Miktarlar gram, tahıl ve bakliyat ölçüleri pişmiş ağırlıktır.
VALUES = {**FOOD, "Yumurta":(143,13), "Tam buğday ekmeği":(250,10),
          "Beyaz peynir":(265,14), "Süt":(61,3.2), "Pişmiş makarna":(158,5.8),
          "Ton balığı":(120,25), "Biber":(26,1), "Soğan":(40,1.1),
          "Salça":(82,4), "Ispanak":(23,3), "Avokado":(160,2)}

# Öğün numaraları sırasıyla kahvaltı, öğle, ara öğün ve akşam.
MENU = [
    ("13","Yoğurtlu tavuk salatası",8,{"Pişmiş tavuk göğsü":180,"Yoğurt":150,"Salatalık":100},
     "Didiklenmiş, pişmiş tavuğu yoğurtla karıştır. Küp salatalığı ekle."),
    ("13","Domatesli tavuk pilavı",12,{"Pişmiş tavuk göğsü":140,"Pişmiş pirinç":220,"Domates":160},
     "Domatesi rendeleyip suyunu çektir. Didiklenmiş pişmiş tavukla karıştır, pilavın üzerine koy."),
    ("13","Tavuklu patates salatası",10,{"Pişmiş tavuk göğsü":150,"Haşlanmış patates":240,"Yoğurt":120},
     "Haşlanmış patates ve pişmiş tavuğu küp doğra. Yoğurtla karıştır."),
    ("13","Yumurtalı pilav",10,{"Yumurta":150,"Pişmiş pirinç":210,"Zeytinyağı":8},
     "Çırpılmış yumurtayı yağda tamamen pişir. Pilavla birlikte tavada çevir."),
    ("13","Tavuklu nohut sote",10,{"Pişmiş tavuk göğsü":150,"Haşlanmış nohut":170,"Domates":100},
     "Domatesi tavada yumuşat. Pişmiş tavuk ve nohudu ekle, birlikte ısıt."),
    ("13","Mercimekli pirinç salatası",8,{"Haşlanmış mercimek":200,"Pişmiş pirinç":170,"Yoğurt":100},
     "Süzülmüş mercimeği pirinçle harmanla. Üzerine yoğurt gezdir."),
    ("02","Muzlu kefir",4,{"Muz":120,"Kefir":240,"Yulaf":35},
     "Muzu soy. Kefir ve yulafla birlikte blenderdan geçir."),
    ("02","Armutlu badem kasesi",4,{"Armut":150,"Badem":25,"Yoğurt":150},
     "Armudu doğra. Yoğurtla karıştırıp üzerine badem kır."),
    ("02","Çilekli yulaf",6,{"Çilek":160,"Yulaf":60,"Yoğurt":180},
     "Çileği yıkayıp dilimle. Yulaf ve yoğurtla karıştır."),

    ("02","Muzlu yulaf kasesi",5,{"Yoğurt":180,"Muz":120,"Yulaf":55},
     "Muzu dilimle. Yoğurt ve yulafla karıştırıp birkaç dakika dinlendir."),
    ("02","Elmalı sütlü yulaf",10,{"Elma":140,"Yulaf":60,"Süt":200},
     "Yulafı sütle koyulaşana kadar pişir. Elmayı rendeleyip ekle."),
    ("02","Muzlu süt",3,{"Muz":140,"Süt":250},"Muzu soy ve sütle blenderdan geçir."),
    ("02","Cevizli yoğurt",3,{"Yoğurt":180,"Ceviz":25},"Cevizi iri kırıp yoğurda karıştır."),
    ("02","Peynirli tost",7,{"Tam buğday ekmeği":90,"Beyaz peynir":60},
     "Peyniri ekmeklerin arasına koy. Tost makinesinde iki tarafını kızart."),
    ("013","Menemen",15,{"Yumurta":150,"Domates":200,"Biber":70,"Zeytinyağı":10},
     "Biberi ve domatesi doğrayıp yağda yumuşat. Yumurtaları kır, tamamen pişene kadar karıştır."),
    ("013","Patatesli yumurta",12,{"Haşlanmış patates":250,"Yumurta":150,"Zeytinyağı":10},
     "Haşlanmış patatesi küp doğrayıp tavada çevir. Yumurtayı ekle ve tamamen pişir."),
    ("013","Ispanaklı omlet",12,{"Ispanak":120,"Yumurta":150,"Beyaz peynir":50},
     "Ispanağı yıkayıp tavada söndür. Çırpılmış yumurta ve peyniri ekle, iki yüzünü tamamen pişir."),
    ("13","Tavuklu pilav",10,{"Pişmiş tavuk göğsü":160,"Pişmiş pirinç":240},
     "Tam pişmiş tavuğu didikle. Sıcak pilavın üstüne yay ve servis et."),
    ("13","Tavuklu bulgur kasesi",10,{"Pişmiş tavuk göğsü":160,"Pişmiş bulgur":230,"Yoğurt":120},
     "Pişmiş tavuğu dilimle. Bulguru kâseye al, üzerine tavuğu ve yanına yoğurdu koy."),
    ("13","Tavuklu makarna",12,{"Pişmiş tavuk göğsü":150,"Pişmiş makarna":200,"Domates":130},
     "Domatesi rendeleyip tavada koyulaştır. Pişmiş tavuk ve makarnayla harmanla."),
    ("13","Yoğurtlu nohut salatası",7,{"Haşlanmış nohut":220,"Yoğurt":160,"Salatalık":120},
     "Salatalığı doğra. Süzülmüş nohutla karıştır ve yoğurt ekle."),
    ("13","Nohutlu pilav",8,{"Haşlanmış nohut":170,"Pişmiş pirinç":210},
     "Haşlanmış nohudu süz. Sıcak pilavla karıştır ve kapağı kapalı dinlendir."),
    ("13","Mercimekli bulgur pilavı",12,{"Haşlanmış mercimek":200,"Pişmiş bulgur":220,"Zeytinyağı":12},
     "Mercimeği süz. Bulgura ekleyip yağla karıştır ve ısıt."),
    ("13","Ton balıklı makarna",5,{"Ton balığı":130,"Pişmiş makarna":240,"Domates":130},
     "Ton balığını süz. Küp doğranmış domates ve makarnayla karıştır."),
    ("13","Fasulyeli pirinç kasesi",10,{"Haşlanmış fasulye":200,"Pişmiş pirinç":180,"Salça":20},
     "Salçayı az suyla açıp fasulyeyle ısıt. Pilavın üzerine ekle."),
    ("13","Hindi ve patates tabağı",10,{"Pişmiş hindi":180,"Haşlanmış patates":250,"Yoğurt":100},
     "Patatesi ezip yoğurtla karıştır. Yanında dilimlenmiş pişmiş hindi ile servis et."),
    ("13","Somonlu kinoa",8,{"Pişmiş somon":160,"Pişmiş kinoa":180,"Salatalık":100},
     "Somonu küçük parçalara ayır. Kinoanın üstüne alıp doğranmış salatalığı ekle."),
    ("13","Yoğurtlu makarna",6,{"Pişmiş makarna":260,"Yoğurt":180},
     "Makarnayı ılıt. Çırpılmış yoğurt ile harmanla."),
    ("13","Bulgurlu nohut salatası",8,{"Pişmiş bulgur":200,"Haşlanmış nohut":190,"Domates":120},
     "Domatesi küp doğra. Bulguru, domatesi ve süzülmüş nohudu karıştır.")
]


def stock_left(pantry, meals):
    stock = {food_key(i["name"]):i["grams"] for i in pantry}
    for meal in meals:
        for item in meal["ingredients"]:
            key = food_key(item["name"])
            if stock.get(key) is not None:
                stock[key] = max(0,stock[key]-item["grams"])
    return [dict(name=i["name"],grams=stock[food_key(i["name"])]) for i in pantry
            if stock[food_key(i["name"])] != 0]


def missing(meals, pantry):
    stock = {food_key(i["name"]):i["grams"] for i in pantry}
    needed = {}
    for r in meals:
        for i in r["ingredients"]:
            k = food_key(i["name"])
            needed[k] = (i["name"],needed.get(k,("",0))[1]+i["grams"])
    return [f"{name} {round(g-stock.get(k,0),1):g} g" for k,(name,g) in needed.items()
            if stock.get(k,0) is not None and stock.get(k,0)<g]


def portion(r, slot, p, workout):
    ratio = target(p,workout)*[0.25,0.30,0.15,0.30][slot]/r["kcal"]
    ratio = max(0.65,min(1.65,ratio))
    for i in r["ingredients"]:
        i["grams"] = max(1,round(i["grams"]*ratio))
    for k in ("kcal","protein_g"):
        r[k] = round(r[k]*ratio)
    return r


def suggest(p,prefs,pantry,work,slot,used,planned):
    preferred = {food_key(x) for x in prefs["like"]}
    sport = norm(work["activity"])
    strength = any(x in sport for x in ("agirlik","kuvvet","fitness","vucut","direnc","gym"))
    cardio = any(x in sport for x in ("kosu","bisiklet","yuzme","kardiyo","futbol"))
    options = []
    for slots,name,minutes,amounts,steps in MENU:
        if norm(name) in used or (slot is not None and str(slot) not in slots):
            continue
        if blocked(" ".join([name,steps,*amounts]),prefs):
            continue
        kind = int(slots[0]) if slot is None else slot
        values = [round(sum(VALUES[k][j]*v/100 for k,v in amounts.items())) for j in (0,1)]
        r = dict(name=name,minutes=minutes,instructions=steps,kcal=values[0],protein_g=values[1],
                 ingredients=[dict(name=k,grams=v) for k,v in amounts.items()])
        portion(r,kind,p,work)
        expected = target(p,work)*[0.25,0.30,0.15,0.30][kind]
        if not 0.76 <= r["kcal"]/expected <= 1.24:
            continue
        absent = len(missing([r],pantry))
        new_items = sum(food_key(k) not in planned for k in amounts)
        score = 3*sum(food_key(k) in preferred for k in amounts)
        score += min(5,r["protein_g"]/10) if strength or p["goal"]=="gain" else 0
        if cardio and any(food_key(k) in ("pirinc","bulgur","yulaf","makarna","patates") for k in amounts):
            score += 4
        if p["goal"]=="lose":
            score += r["protein_g"]*40/r["kcal"]
        options.append((absent>0,new_items,absent,-score,-len(amounts),minutes,kind,r))
    if options:
        best = min(options,key=lambda x:x[:6])
        return best[6],recipe(best[7],prefs)
    kind = 1 if slot is None else slot
    return kind,portion(local_meal(kind,prefs,pantry,used),kind,p,work)


def schedule(p,prefs,pantry,workouts,slot,days,avoid=None):
    used = set(avoid or [])
    result = []
    planned = {food_key(x["name"]) for x in pantry}
    remaining = pantry
    for d in days:
        w = workouts.get(d,dict(activity="Dinlenme",duration="0 dk",intensity="Düşük"))
        for choice in (slot if isinstance(slot,list) else [slot]):
            kind,r = suggest(p,prefs,remaining,w,choice,used,planned)
            remaining = stock_left(remaining,[r])
            planned.update(food_key(x["name"]) for x in r["ingredients"])
            used.add(norm(r["name"]))
            result.append(dict(day=d,slot=kind,meal=r))
    return result

