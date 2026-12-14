import streamlit as st
from utils.data import save, preferences, profile, request, remove, Problem
from utils.food import SLOTS, norm, recipe, blocked
from utils.views import show_meal, add_to_plan, favorite, save_program
from utils.suggestions import missing, schedule, stock_left

s = st.session_state
p = profile()
if not p:
    st.info("Öneri almak için profilini bir kez doldur.")
    st.page_link("pages/profil.py",label="Profilimi oluştur")
    st.stop()
prefs = preferences()
pantry = request("pantry")
favorites = request("recipes")
workouts = {x["day_no"]:x for x in request("workouts")}
st.subheader("Yemeklerim")
if "open_program" in s:
    s.archive_tab = "Programlar"
    s.current_program = s.pop("open_program")
section = st.radio("Arşiv",["Programlar","Favoriler","Geçmiş tarifler"],horizontal=True,key="archive_tab",label_visibility="collapsed")
if notice := s.pop("flash",""):
    st.success(notice)
rows = sorted(reversed(request("programs")),key=lambda r:r.get("created_at",""),reverse=True)
# Favori işaretleri programın kimliğini tutar. Tarifler ikinci kez kopyalanmaz.
stars = {r["title"][7:]:r["id"] for r in rows if r["title"].startswith("Favori:")}
archive = [r for r in rows if not r["title"].startswith("Favori:")]
programs = [r for r in archive if r["title"]!="Sohbet tarifi"]

def shopping(entries,key="current"):
    need = missing([e["meal"] for e in entries],pantry)
    if need:
        st.warning("Eksik malzemeler · " + " · ".join(need))
        st.download_button("Eksik listesini indir","\n".join(need),"malzemeler.txt",key="list"+key)
    else:
        st.success("Tüm malzemeler sende var.")


def safe_entries(row):
    entries = row["entries"]
    if not isinstance(entries,list) or not entries or p["age"]<18:
        raise Problem("Bu program açılamıyor.")
    for e in entries:
        if not isinstance(e,dict) or type(e.get("day"))!=int or not 1<=e["day"]<=7:
            raise Problem("Geçersiz gün.")
        if row["title"]!="Sohbet tarifi" and (type(e.get("slot"))!=int or not 0<=e["slot"]<4):
            raise Problem("Geçersiz öğün.")
        recipe(e.get("meal"),prefs)
    return entries


def show_program(row):
    ident = row["id"]
    try:
        entries = safe_entries(row)
    except Problem:
        st.warning("Bu program açılamıyor veya güncel tercihlerinle çakışıyor.")
    else:
        starred = ident in stars
        if st.button("Programı favorilerden çıkar" if starred else "Programı favorilere ekle",key="star"+ident):
            if starred:
                remove("programs",id=stars[ident])
            else:
                save("programs",title="Favori:"+ident,entries=[{"program_id":ident}])
            st.rerun()
        shopping(entries,ident)
        remaining = pantry
        for j,e in enumerate(entries):
            r = e["meal"]
            need = missing([r],remaining)
            remaining = stock_left(remaining,[r])
            tag = f"{len(need)} eksik" if need else "Hazır"
            with st.expander(f"{e['day']}. gün · {SLOTS[e['slot']]} · {r['name']} · {tag}",expanded=len(entries)==1):
                show_meal(r)
                if need:
                    st.caption("Eksik malzemeler · "+", ".join(need))
                favorite(r,favorites,f"meal{ident}{j}")
                if st.button("Başka öner",key=f"other{ident}{j}"):
                    others = [x["meal"] for i,x in enumerate(entries) if i!=j]
                    avoid = {norm(x["meal"]["name"]) for x in entries}
                    stock = stock_left(pantry,others)
                    new = schedule(p,prefs,stock,workouts,e["slot"],[e["day"]],avoid)
                    entries[j] = new[0]
                    save_program(row["title"].split(" · ")[0]+" · Alternatif",entries,redirect=True)
        if len(entries)==1:
            with st.expander("Toplu hazırlık"):
                servings = st.number_input("Kaç porsiyon?",1,14,2,key="portion"+ident)
                r = entries[0]["meal"]
                st.text("\n".join(f"{i['name']} · {i['grams']*servings:g} g" for i in r["ingredients"]))
                need = missing([r]*servings,pantry)
                if need:
                    st.caption("Eksik · "+", ".join(need))

    if st.button("Programı sil",key="remove"+ident):
        if ident in stars:
            remove("programs",id=stars[ident])
        remove("programs",id=ident)
        st.rerun()


if section=="Programlar":
    if not programs:
        st.info("Henüz programın yok.")
        st.page_link("pages/asistan.py",label="Asistan’da program oluştur")
    else:
        by_id = {r["id"]:r for r in programs}
        ids = list(by_id)
        current = s.get("current_program")
        if len(ids)==1:
            st.write(programs[0]["title"])
            selected = ids[0]
        else:
            selected = st.selectbox("Kayıtlı programlar",ids,index=ids.index(current) if current in ids else 0,
                                    format_func=lambda i:by_id[i]["title"])
        s.current_program = selected
        show_program(by_id[selected])
elif section=="Geçmiş tarifler":
    seen = set()
    for row in archive:
        try:
            entries = safe_entries(row)
        except Problem:
            continue
        for e in entries:
            r = e["meal"]
            if norm(r["name"]) in seen:
                continue
            seen.add(norm(r["name"]))
            with st.expander(r["name"]):
                st.caption(row["title"])
                show_meal(r)
                favorite(r,favorites,f"past{len(seen)}")
                if row["title"]=="Sohbet tarifi" and st.button("Geçmişten sil",key="chat"+row["id"]):
                    remove("programs",id=row["id"])
                    st.rerun()
    if not seen:
        st.caption("Programlarındaki ve sohbette aldığın tarifler burada görünür.")
else:
    st.subheader("Favori programlar")
    if not stars:
        st.caption("Programlar’dan beğendiğin programı favorilere ekleyebilirsin.")
    for row in programs:
        if row["id"] in stars:
            with st.expander(row["title"]):
                show_program(row)
    st.subheader("Favori öğünler")
    if not favorites:
        st.caption("Beğendiğin bir öğünde Favorilere ekle düğmesine bas.")
    eligible = {}
    for r in favorites:
        with st.expander(r["name"]):
            if not blocked(str(r),prefs):
                show_meal(r)
                if r.get("kcal") and r.get("protein_g") is not None:
                    eligible[r["id"]] = r
            else:
                st.warning("Bu tarif güncel tercihlerinle çakışıyor.")
            if st.button("Favorilerden çıkar",key="rm"+r["id"]):
                remove("recipes",id=r["id"])
                st.rerun()
    if eligible:
        with st.expander("Favorilerimden plana ekle"):
            choice = st.selectbox("Tarif",list(eligible),format_func=lambda x:eligible[x]["name"])
            add_to_plan(recipe(eligible[choice],prefs),p,prefs)
