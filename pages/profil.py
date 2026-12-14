import streamlit as st
from utils.plan import render_plan
from utils.data import example_data, profile, preferences, save, remove, Problem
from utils.food import norm, goal_check, resting

p = profile()
st.subheader("Profil")
if p:
    section = st.radio("Profil bölümü",["Bilgilerim","Besin tercihlerim","Planım"],horizontal=True,label_visibility="collapsed")
    if section == "Planım":
        render_plan(p)
        st.caption("Kondisofra diyetisyen yerine geçmez.")
        st.stop()
else:
    section = "Bilgilerim"
if not p and st.button("Örnek profil ve malzemeleri yükle"):
    example_data()
    st.rerun()
if section == "Bilgilerim":
    goals = {"maintain":"Kilomu korumak", "lose":"Kilo vermek", "gain":"Kilo almak"}
    with st.form("profil"):
        nickname = st.text_input("Takma ad", p.get("nickname",""), max_chars=30)
        a,b,c = st.columns(3)
        age = a.number_input("Yaş", 1, 120, p.get("age",20))
        gender = b.selectbox("Cinsiyet", ["Kadın","Erkek"], index=int(p.get("gender")=="Erkek"))
        height = c.number_input("Boy (cm)", 50.,270.,float(p.get("height_cm",170)),step=1.)
        weight = a.number_input("Kilo (kg)",10.,600.,float(p.get("weight_kg",65)),step=0.5)
        target = b.number_input("Hedef kilo (kg)",10.,600.,float(p.get("target_kg",65)),step=0.5)
        goal = c.selectbox("Hedef",list(goals),index=list(goals).index(p.get("goal","maintain")),format_func=goals.get)
        if st.form_submit_button("Profili kaydet",type="primary"):
            if len(nickname.strip())<2:
                raise Problem("En az iki karakterli takma ad yaz.")
            p = dict(nickname=nickname.strip(), age=age, gender=gender, height_cm=height,
                     weight_kg=weight, target_kg=target, goal=goal)
            goal_check(p)
            save("profiles", **p)
            st.session_state.profile_saved = True
            st.rerun()
    if p and p["age"]>=18:
        st.caption(f"Tahmini dinlenme enerjisi · {resting(p)} kcal/gün (Mifflin-St Jeor). Günlük hedefin ayrıca hesaplanır.")

    if st.session_state.pop("profile_saved",False):
        st.success("Profil kaydedildi.")
    if p:
        st.page_link("pages/asistan.py",label="Asistan’a git")
    st.stop()

prefs = preferences()
st.subheader("Besin tercihleri")
st.caption("Her seferinde bir besin yaz. Alerji filtresi tüm türevleri tanıyamaz. Etiketleri kontrol et.")
for col,(kind,title) in zip(st.columns(3),[("like","Sevdiklerim"),("dislike","Sevmediklerim"),("allergy","Alerjilerim")]):
    with col:
        with st.form(kind, clear_on_submit=True):
            name = st.text_input(title,max_chars=100).strip()
            if st.form_submit_button("Ekle"):
                if not norm(name) or norm(name) in [norm(v) for v in prefs[kind]]:
                    raise Problem("Boş veya tekrarlanan besin.")
                save("preferences",kind=kind,name=name)
                st.rerun()
        for item in prefs[kind]:
            if st.button("Sil · "+item,key=kind+item):
                remove("preferences",kind=kind,name=item)
                st.rerun()

