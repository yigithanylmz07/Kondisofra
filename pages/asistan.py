import streamlit as st
from utils.ai import chat, program
from utils.data import preferences, profile, request, save, Problem
from utils.food import recipe, SLOTS, goal_check
from utils.suggestions import schedule
from utils.views import show_meal, add_to_plan, save_program

st.subheader("Asistan")
s = st.session_state
p = profile()
prefs = preferences()
pantry = request("pantry")
if not p:
    st.info("Önce profilini kaydet.")
    st.page_link("pages/profil.py",label="Profil oluştur")
    st.stop()
if p["age"]<18:
    raise Problem("Kişisel beslenme asistanı yalnızca yetişkin hesaplarında açık.")
messages = s.setdefault("messages",[])
if notice := s.pop("flash",""):
    st.success(notice)
ready = not s.get("demo") and bool(st.secrets.get("GEMINI_API_KEY"))
goal_check(p)
section = st.radio("Asistan",["Program hazırla","Sohbet"],horizontal=True,label_visibility="collapsed")
if section=="Program hazırla":
    workouts = {w["day_no"]:w for w in request("workouts")}
    goal = {"lose":"Kilo verme","gain":"Kilo alma","maintain":"Kilo koruma"}[p["goal"]]
    st.caption(f"{goal} · {len(pantry)} malzeme")
    a,b = st.columns([1,2])
    count = a.selectbox("Kaç günlük?",range(1,8),format_func=lambda n:f"{n} gün")
    meals = b.multiselect("Hangi öğünler?",SLOTS,default=[SLOTS[1]])
    slots = [i for i,label in enumerate(SLOTS) if label in meals]
    st.caption(" · ".join(f"{d}. gün {workouts.get(d,{}).get('activity','Dinlenme')}" for d in range(1,count+1)))
    if not pantry:
        st.info("Malzeme eklemediğin için tüm ürünler eksik görünür.")
    use_ai = ready and st.checkbox("Gemini ile hazırla")
    if use_ai:
        st.caption("Hedef, öğün kalorileri, antrenmanlar, tercihler, alerjiler ve malzemeler Google’a gönderilir.")
    if st.button("Program oluştur",type="primary",disabled=not slots):
        if use_ai:
            entries = program(p,prefs,pantry,workouts,slots,count)
        else:
            entries = schedule(p,prefs,pantry,workouts,slots,range(1,count+1))
        label = "Tam gün" if len(slots)==4 else " + ".join(SLOTS[i] for i in slots)
        save_program(f"{count} günlük · {label}",entries,redirect=True)
    st.caption("Programın otomatik olarak Yemeklerim’e kaydedilir. Gramı yazılmayan ürünler yeterli sayılır.")
    a,b = st.columns(2)
    a.page_link("pages/dolap.py",label="Malzemelerimi düzenle")
    b.page_link("pages/profil.py",label="Profil ve antrenmanlar")
else:
    if ready:
        st.caption("Sohbet, fotoğraf, tercihler, alerjiler ve ürün adları Gemini'ye gönderilir. Özel bilgi paylaşma.")
    else:
        st.caption("Program hazırlamak için Gemini gerekmez. Sohbet ve fotoğraf analizi için Gemini bağlantılı bir hesap gerekir.")
    for role,text in messages:
        with st.chat_message(role):
            st.text(text)
    photo = st.file_uploader("Yemek fotoğrafı",type=["png","jpg","jpeg","webp"]) if ready else None
    if ready:
        st.caption("Sohbette aldığın tarifler Yemeklerim → Geçmiş tarifler bölümüne kaydedilir.")
    if ready and (q := st.chat_input("Bir soru sor veya tarif iste",max_chars=800)):
        text,r = chat(q,messages[-6:],prefs,[x["name"] for x in pantry],photo)
        messages.extend([("user",q),("assistant",text)])
        s.last_recipe = r
        if r:
            save("programs",title="Sohbet tarifi",entries=[dict(day=1,slot=None,meal=r)])
        st.rerun()
    if s.get("last_recipe"):
        r = recipe(s.last_recipe,prefs)
        st.subheader(r["name"])
        show_meal(r)
        if st.button("Yemeklerime ekle · Favoriler"):
            save("recipes",**r)
            st.success("Yemek kaydedildi.")
        add_to_plan(r,p,prefs)
    if messages and st.button("Sohbeti temizle"):
        s.messages = []
        s.last_recipe = None
        st.rerun()
    