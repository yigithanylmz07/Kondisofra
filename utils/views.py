import streamlit as st
from utils.food import SLOTS, validate, goal_check
from utils.data import save, request, Problem


def show_meal(r):
    st.caption(f"{r['minutes']} dk · Tahmini {r['kcal']} kcal · {r['protein_g']} g protein")
    st.text(", ".join(f"{i['name']} {i['grams']:g} g" for i in r["ingredients"]))
    st.text(r["instructions"])


def current():
    rows = request("plans")
    return max(rows,key=lambda x:x.get("created_at",""),default={})


def store_plan(days, p, prefs, plan):
    goal_check(p)
    if p["age"]<18:
        raise Problem("18 yaş altında plan kaydı kapalı.")
    clean = validate(days,range_days(days),prefs)
    extra = {"id":plan["id"]} if plan else {}
    save("plans",days=clean,**extra)
    st.session_state.flash = "Plan kaydedildi."
    st.rerun()


def range_days(days):
    if not isinstance(days,list) or not all(isinstance(d,dict) and type(d.get("day"))==int and 1<=d["day"]<=7 for d in days):
        raise Problem("Geçersiz plan.")
    return [d["day"] for d in days]


def add_to_plan(r,p,prefs):
    plan = current()
    if not plan:
        st.caption("Önce Profil → Planım bölümünden dört öğünlük bir gün oluştur.")
        return
    with st.form("replace"):
        day = st.selectbox("Gün", range_days(plan["days"]))
        slot = st.selectbox("Değişecek öğün", SLOTS)
        if st.form_submit_button("Plana ekle"):
            for d in plan["days"]:
                if d["day"]==day:
                    d["meals"][SLOTS.index(slot)] = r
            store_plan(plan["days"],p,prefs,plan)



def favorite(r, favorites, key):
    from utils.food import norm
    exists = any(norm(x["name"]) == norm(r["name"]) for x in favorites)
    if st.button("Favorilerde" if exists else "Favorilere ekle",disabled=exists,key=key):
        save("recipes",**r)
        st.session_state.flash = "Favorilere eklendi."
        st.rerun()


def save_program(title,entries,redirect=False):
    from datetime import datetime, timezone, timedelta
    rows = request("programs")
    from uuid import uuid4
    existing = next((r for r in rows if r["entries"] == entries),None)
    if existing:
        ident = existing["id"]
        message = "Aynı programı daha önce kaydetmişsin. Buradan inceleyebilirsin."
    else:
        ident = str(uuid4())
        date = datetime.now(timezone(timedelta(hours=3))).strftime("%d.%m · %H.%M")
        save("programs",id=ident,title=title+" · "+date,entries=entries)
        message = "Program Yemeklerim’e kaydedildi."
    if redirect:
        st.session_state.open_program = ident
        st.session_state.flash = message
        st.switch_page("pages/yemekler.py")
    st.success(message)
