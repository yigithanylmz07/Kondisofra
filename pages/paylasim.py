import streamlit as st
from utils.data import request, profile, preferences, save, remove, Problem
from utils.food import SLOTS, validate
from utils.views import current, range_days, show_meal, store_plan

st.subheader("Paylaşım")
s = st.session_state
p = profile()
prefs = preferences()
plan = current()
if notice := s.pop("flash",""):
    st.success(notice)
if not p or p["age"]<18:
    st.info("Paylaşım için yetişkin profili gerekiyor.")
    st.stop()
st.caption("Yalnızca takma ad ve planın kopyası görünür. Tarif metinlerini paylaşmadan önce kontrol et.")
if st.button("Planımı paylaş",disabled=not plan):
    days = validate(plan["days"],range_days(plan["days"]),prefs)
    if s.get("demo"):
        save("shares",nickname=p["nickname"],days=days)
    else:
        request("rpc/share_plan","POST",{"plan_id":plan["id"]})
    st.success("Paylaşıldı.")
rows = request("shares")
if not rows:
    st.caption("Henüz paylaşım yok.")
for row in rows:
    uid = row["id"]
    with st.expander(" ".join(row["nickname"].split())[:30]):
        try:
            days = validate(row["days"],range_days(row["days"]),prefs)
        except Problem:
            days = []
            st.warning("Plan tercihlerinle çakışıyor veya içeriği geçersiz.")
        for d in days:
            st.write(f"{d['day']}. gün")
            for slot,r in zip(SLOTS,d["meals"]):
                st.text(slot+" · "+r["name"])
                show_meal(r)
        if days and st.button("Kopyala ve mevcut planın yerine kaydet",key="copy"+uid):
            store_plan(days,p,prefs,plan)
        with st.form("report"+uid):
            reason = st.text_input("Şikayet nedeni",max_chars=500)
            if st.form_submit_button("Şikayet et") and reason.strip():
                if s.get("demo"):
                    st.info("Deneme modunda şikayet gönderilmez.")
                else:
                    request("reports","POST",{"share_id":uid,"reason":reason.strip()})
                    st.success("Şikayet kaydedildi.")
        if st.button("Kendi paylaşımımı sil",key="delete"+uid):
            remove("shares",id=uid)
            if any(x["id"]==uid for x in request("shares")):
                st.warning("Yalnızca kendi paylaşımını silebilirsin.")
            else:
                st.rerun()

