import re
import time

import streamlit as st

from utils.data import Problem, start_demo
from utils.auth import AuthError, Supabase, check_settings

st.set_page_config(page_title="Kondisofra", layout="centered")
st.title("Kondisofra")
if "token" not in st.session_state and not st.session_state.get("demo"):
    st.caption("Evdeki malzemelerle antrenman günlerine uygun öğünler hazırla.")
state = st.session_state


def connection():
    try:
        url = st.secrets.get("SUPABASE_URL", "").strip().rstrip("/")
        key = st.secrets.get("SUPABASE_KEY", "").strip()
    except (FileNotFoundError, ValueError, AttributeError):
        url, key = "", ""
    if not url or not key:
        st.info("Supabase bağlantısı bekleniyor. Hesap işlemleri kurulumdan sonra açılacak.")
        return None
    problem = check_settings(url, key)
    if problem:
        st.error(problem)
        return None
    if "db" not in state or state.db.url != url or state.db.http.headers["apikey"] != key:
        state.db = Supabase(url, key)
    return state.db


def start_session(result):
    if not result.get("access_token") or not result.get("user", {}).get("id"):
        raise AuthError("Oturum açılamadı. Tekrar giriş yap.")
    state.token = result["access_token"]
    state.user_id = result["user"]["id"]
    state.expires = time.time() + int(result.get("expires_in", 3600))
    st.rerun()


def change_screen(name, message=""):
    state.screen = name
    state.notice = message
    st.rerun()


def account_form(db):
    screen = state.get("screen", "Giriş yap")
    if notice := state.pop("notice", ""):
        st.info(notice)
    st.subheader(screen)
    codes_ready = bool(db and st.secrets.get("EMAIL_CODES_READY", False))
    if screen == "Kayıt ol":
        st.caption("E-posta adresinle kendi hesabını oluştur. Profilin ve yemeklerin bu hesaba kaydedilir.")
    if screen == "Kodu doğrula":
        st.caption("E-postana kod geldiyse buraya gir. Bağlantı geldiyse açıp giriş ekranına dön.")
    if screen == "Şifreyi değiştir":
        st.caption("Kodu ve yeni şifreni aynı anda gir. Kod tek kullanımlık.")
    with st.form(screen, clear_on_submit=True):
        email = st.text_input("E-posta", value=state.get("email_hint", ""), max_chars=254).strip()
        if screen in ("Kodu doğrula", "Şifreyi değiştir"):
            code = st.text_input("E-posta kodu", max_chars=10, type="password").strip()
        if screen in ("Giriş yap", "Kayıt ol", "Şifreyi değiştir"):
            password = st.text_input("Yeni şifre" if screen == "Şifreyi değiştir" else "Şifre",
                                     type="password", max_chars=128)
        if screen in ("Kayıt ol", "Şifreyi değiştir"):
            repeat = st.text_input("Şifre tekrar", type="password", max_chars=128)
            st.caption("En az 8 karakter kullan.")
        submitted = st.form_submit_button(screen, type="primary", disabled=db is None)

    if submitted and db:
        try:
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                raise AuthError("Geçerli bir e-posta adresi gir.")
            state.email_hint = email
            if screen in ("Kayıt ol", "Şifreyi değiştir"):
                if len(password) < 8 or password != repeat:
                    raise AuthError("Şifreler aynı ve en az 8 karakter olmalı.")
            if screen in ("Kodu doğrula", "Şifreyi değiştir") and not re.fullmatch(r"[0-9]{6,10}", code):
                raise AuthError("E-postadaki sayısal kodu gir.")
            if screen == "Giriş yap":
                if not password:
                    raise AuthError("Şifreni gir.")
                start_session(db.login(email, password))
            elif screen == "Kayıt ol":
                result = db.register(email, password)
                if result.get("access_token"):
                    start_session(result)
                if not codes_ready:
                    change_screen("Giriş yap", "E-postandaki doğrulama bağlantısını açıp giriş yap. Kod geldiyse Kayıt kodum var seçeneğini kullan.")
                change_screen("Kodu doğrula", "Gelen kutunu ve spam klasörünü kontrol et.")
            elif screen == "Kodu doğrula":
                start_session(db.verify(email, code, "email"))
            elif screen == "Kod gönder":
                db.send_reset(email)
                change_screen("Şifreyi değiştir", "Adres kayıtlıysa şifre sıfırlama kodu gönderildi.")
            else:
                db.reset_password(email, code, password)
                change_screen("Giriş yap", "Şifren değişti. Yeni şifrenle giriş yap.")
        except AuthError as error:
            if screen == "Kayıt ol" and "bu adrese" in str(error).lower():
                st.error("Sunucu bu adrese doğrulama e-postası gönderemiyor. Uygulama yöneticisi e-posta ayarlarını kontrol etmeli.")
            else:
                st.error(str(error))

    if screen == "Giriş yap":
        if not db:
            st.warning("Kayıt ve giriş için Streamlit Secrets bölümüne Supabase ayarları girilmeli.")
            return
        left, right = st.columns(2)
        if left.button("Kayıt ol"):
            change_screen("Kayıt ol")
        if codes_ready and right.button("Şifremi unuttum"):
            change_screen("Kod gönder")
        if st.button("Kayıt kodum var"):
            change_screen("Kodu doğrula")
    else:
        if st.button("Girişe dön"):
            change_screen("Giriş yap")
        if screen == "Kod gönder" and st.button("Sıfırlama kodum var"):
            change_screen("Şifreyi değiştir")


def login_screen():
    account_form(db)
    if state.get("screen", "Giriş yap") == "Giriş yap":
        if st.button("Örnek verilerle dene"):
            start_demo()
            st.rerun()
        st.caption("Deneme verileri bu sekmede tutulur. Yenileyince silinir. Gemini ve diğer hesaplarla paylaşım kapalıdır.")


def logout():
    message = "Çıkış yaptın."
    if "token" in state:
        try:
            state.db.logout(state.token)
        except AuthError:
            message = "Yerel oturum kapandı. Sunucudan çıkış doğrulanamadı."
    if "db" in state:
        state.db.http.close()
    state.clear()
    state.notice = message


db = connection()
if "token" in state and time.time() >= state.expires:
    state.clear()
    change_screen("Giriş yap", "Oturum süren doldu. Tekrar giriş yap.")
if state.get("demo") or ("token" in state and db):
    if state.get("demo"):
        st.sidebar.info("Deneme hesabı · Geçici veriler")
    st.sidebar.button("Çıkış yap", key="logout", on_click=logout)
    names = {"asistan": "Asistan", "yemekler": "Yemeklerim", "dolap": "Malzemelerim", "profil": "Profil",
             "paylasim": "Paylaşım"}
    page = st.navigation([st.Page(f"pages/{file}.py", title=title) for file, title in names.items()])
else:
    page = st.navigation([st.Page(login_screen, title="Giriş")])
try:
    page.run()
except Problem as error:
    st.warning(str(error))

st.divider()
st.caption("Gemini’nin ücretsiz katmanında gönderdiğin metin ve fotoğraflar Google tarafından "
           "ürün geliştirmede kullanılabilir. Özel sağlık bilgisi veya kişisel fotoğraf paylaşma.")
st.caption("Kondisofra diyetisyen yerine geçmez.")

