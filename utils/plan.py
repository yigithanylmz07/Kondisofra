import streamlit as st
from utils import ai
from utils.data import preferences, request, remove, save, Problem
from utils.food import SLOTS, food_key, norm, target, validate
from utils.suggestions import suggest, missing, stock_left
from utils.views import current, show_meal, store_plan, favorite, save_program

def render_plan(p):
    prefs = preferences()
    pantry = request("pantry")
    workouts = {w["day_no"]:w for w in request("workouts")}
    plan = current()
    if notice := st.session_state.pop("flash",""):
        st.success(notice)
    st.caption("Tam günlük plan için günlerini seç. Her gün dört öğün içerir.")
    selected = [d for d,col in enumerate(st.columns(7),1) if col.checkbox(str(d),value=d in workouts or (not workouts and d==1),key=f"day{d}")]
    inputs = []
    with st.expander("Antrenmanlarım",expanded=not bool(plan)):
        for d in selected:
            row = workouts.get(d,{})
            a,b,c = st.columns([2,1,1])
            activity = a.text_input(f"{d}. gün · Antrenman",row.get("activity","Dinlenme"),max_chars=300)
            duration = b.text_input("Süre",row.get("duration","0 dk"),key=f"dur{d}",max_chars=60)
            intensity = c.text_input("Yoğunluk",row.get("intensity","Düşük"),key=f"int{d}",max_chars=60)
            inputs.append(dict(day_no=d,activity=activity.strip(),duration=duration,intensity=intensity))
        if st.button("Antrenmanları kaydet"):
            if not inputs or any(not w["activity"] for w in inputs):
                raise Problem("Antrenman veya dinlenme günü seç.")
            for w in inputs:
                save("workouts",**w)
            for d in set(workouts)-set(selected):
                remove("workouts",day_no=d)
            st.success("Öneriler bu antrenmanlara göre hazırlanacak.")
    mode = "Yerel tarifler"
    if not st.session_state.get("demo") and st.secrets.get("GEMINI_API_KEY"):
        mode = st.radio("Plan kaynağı",["Yerel tarifler","Gemini"],horizontal=True)
    st.caption("Kalori ve protein tahminidir. Süreyi dakika cinsinden yaz. Örnek 45 dk. Dinlenme gününe Dinlenme yaz.")
    if mode=="Gemini":
        st.caption("Antrenman, kalori hedefi, tercihler, alerjiler ve malzeme listesi Google'a gönderilir.")
    targets = {w["day_no"]:target(p,w) for w in inputs}
    context = dict(workouts=inputs,kcal=targets,goal=p["goal"],preferences=prefs,
                   pantry=[{"name":i["name"],"grams":i["grams"]} for i in pantry])


    def make(slot, day, used, remaining):
        if mode=="Gemini":
            return ai.one(dict(context,day=day,meal=SLOTS[slot],avoid=list(used)),prefs)
        workout = next(w for w in inputs if w["day_no"] == day)
        available = {food_key(i["name"]) for i in pantry}
        return suggest(p,prefs,remaining,workout,slot,used,available)[1]


    if st.button("Plan oluştur ve kaydet",type="primary",disabled=not selected):
        if any(not w["activity"] for w in inputs):
            raise Problem("Her güne antrenman veya dinlenme yaz.")
        if mode=="Gemini":
            days = ai.generate(context,selected,prefs)
        else:
            days,used = [],set()
            remaining = pantry
            for d in selected:
                meals = []
                for slot in range(4):
                    r = make(slot,d,used,remaining)
                    remaining = stock_left(remaining,[r])
                    meals.append(r)
                    used.add(norm(r["name"]))
                days.append(dict(day=d,meals=meals))
        for day in days:
            total = sum(m["kcal"] for m in day["meals"])
            if not 0.75 <= total/targets[day["day"]] <= 1.25:
                raise Problem("Günlük toplam tahmini hedefe uzak. Başka bir plan dene.")
        for w in inputs:
            save("workouts",**w)
        for d in set(workouts)-set(selected):
            remove("workouts",day_no=d)
        store_plan(days,p,prefs,plan)

    if plan:
        if st.button("Kaydedilen planı sil",key="reset_plan"):
            st.session_state.confirm_delete = True
        if st.session_state.get("confirm_delete"):
            if st.button("Evet, planı sil"):
                remove("plans",id=plan["id"])
                st.session_state.confirm_delete=False
                st.rerun()
            if st.button("Vazgeç"):
                st.session_state.confirm_delete=False
                st.rerun()
        days = validate(plan["days"],[d["day"] for d in plan["days"]],prefs)
        favorites = request("recipes")
        if st.button("Programlarıma kaydet"):
            entries = [dict(day=d["day"],slot=j,meal=r) for d in days for j,r in enumerate(d["meals"])]
            save_program(f"{len(days)} günlük tam plan",entries)
        tabs = st.tabs([f"{d['day']}. gün" for d in days])
        used = {norm(r["name"]) for d in days for r in d["meals"]}
        meals = []
        for tab,d in zip(tabs,days):
            day = d["day"]
            with tab:
                total = sum(r["kcal"] for r in d["meals"])
                protein = sum(r["protein_g"] for r in d["meals"])
                st.write(f"Tahmini {total} kcal · {protein} g protein")
                if day in targets:
                    st.caption(f"Günlük tahmini hedef {targets[day]} kcal")
                for j,r in enumerate(d["meals"]):
                    meals.append(r)
                    with st.expander(SLOTS[j]+" · "+r["name"]):
                        show_meal(r)
                        favorite(r,favorites,f'fav{day}-{j}')
                        if st.button("Bu öğünü yenile",key=f"renew{day}-{j}",disabled=day not in selected):
                            others = [m for item in days for m in item["meals"] if m is not r]
                            d["meals"][j] = make(j,day,used,stock_left(pantry,others))
                            store_plan(days,p,prefs,plan)
        st.subheader("Eksik malzemeler")
        needs = missing(meals,pantry)
        st.text("\n".join(needs) or "Eksik görünmüyor.")
        st.caption("Gramı belirtilmeyen ürünler yeterli kabul edilir. Pişmiş ve çiğ miktarlar farklı olabilir.")
