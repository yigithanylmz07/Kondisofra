import streamlit as st
from utils.data import profile, save, remove, request, Problem
from utils.food import norm, food_key
from utils.ai import scan

st.subheader("Malzemelerim")
s = st.session_state
rows = request("pantry")
known = {food_key(r["name"]):r["name"] for r in rows}


def add(text, grams=0):
    names = [x.strip() for x in text.replace(",", "\n").splitlines() if x.strip()]
    if not 1<=len(names)<=60 or any(not norm(n) or len(n)>100 for n in names):
        raise Problem("Malzemeleri kontrol et. Bir seferde en fazla 60 ürün eklenir.")
    if grams and len(names)>1:
        raise Problem("Gram girmek için tek bir ürün yaz.")
    for n in names:
        k = food_key(n)
        if k not in known or grams:
            save("pantry",name=known.get(k,n),grams=grams or None)
            known[k] = n
    s.pop("scan_text",None)
    st.rerun()


manual, camera = st.tabs(["Yazarak ekle","Fotoğraftan ekle"])
with manual:
    with st.form("food",clear_on_submit=True):
        name = st.text_input("Virgülle ayırarak birkaç ürün ekleyebilirsin",placeholder="Tavuk, pirinç, yoğurt")
        with st.expander("Gram belirt (isteğe bağlı)"):
            grams = st.number_input("Tek ürün için gram",0,100000,0)
        if st.form_submit_button("Ekle",type="primary"):
            add(name,grams)
with camera:
    source = st.radio("Kaynak",["Galeri","Kamera"],horizontal=True)
    pic = st.camera_input("Fotoğraf çek") if source=="Kamera" else st.file_uploader("Fotoğraf seç",type=["jpg","jpeg","webp","png"])
    photo_id = pic.file_id if pic else None
    if s.get("photo_id") != photo_id:
        s.photo_id = photo_id
        s.pop("scan_text",None)
        s.review_id = s.get("review_id",0)+1
    if pic and source=="Galeri":
        st.image(pic,width=230)
    ready = not s.get("demo") and bool(s.get("db")) and bool(st.secrets.get("GEMINI_API_KEY"))
    if ready:
        st.caption("Yalnızca yiyecekleri çek. Analiz için Google'a gönderilir.")
        if st.button("Malzemeleri bul",disabled=not pic):
            if profile().get("age",0)<18:
                raise Problem("Fotoğraf analizi için yetişkin profili gerekiyor.")
            s.scan_text = "\n".join(scan(pic))
            s.review_id = s.get("review_id",0)+1
    else:
        st.caption("Otomatik tanıma için gerçek hesap ve Gemini anahtarı gerekiyor. Fotoğrafa bakarak listeyi yazabilirsin.")
    if pic or "scan_text" in s:
        if s.get("scan_text"):
            st.success(f"{len(s.scan_text.splitlines())} ürün bulundu. Listeyi kontrol edip kaydet.")
        with st.form("confirm",clear_on_submit=True):
            text = st.text_area("Ürünleri kontrol et",value=s.get("scan_text",""),key=f"review_{s.get('review_id',0)}")
            if st.form_submit_button("Onayla ve kaydet"):
                add(text)
if rows:
    st.page_link("pages/asistan.py",label="Bunlarla ne yapabilirim?")
    st.caption("Gramı olmayan ürünler yeterli kabul edilir.")
for row in sorted(rows,key=lambda r:norm(r["name"])):
    a,b = st.columns([4,1])
    a.text(row["name"] + (f" · {row['grams']} g" if row["grams"] else ""))
    if b.button("Sil",key="del"+row["name"]):
        remove("pantry",name=row["name"])
        st.rerun()

