"""
==============================================================================
DOSYA:   app/main.py
SORUMLU: UI-1 (Ana Giris Noktasi, CSS Yukleyici & Rol Yonlendirme)
==============================================================================
BU DOSYADA NELER YAPILACAK?
  - Uygulamayi baslatir: `streamlit run app/main.py`
  - .streamlit/config.toml + assets/styles.css tasarim sistemini her sayfaya yukler.
  - Kullanici giris yapmamissa app/auth.py ekranini gosterir.
  - Giris yapan kullanicinin rolune gore (Madde 13):
      * rol == 'user'  -> app/views/user_panel.py ekranlarini acar.
      * rol == 'admin' -> app/views/admin_panel.py ve app/views/reports_panel.py
                          ekranlari arasinda sidebar navigasyonu sunar.
  - Ayrica tum ekranlarin ortak kullanacagi yardimci UI fonksiyonlarini
    (render_trigger_notices, format_turkish_label) saglar.
==============================================================================
"""

from pathlib import Path
import sys
import streamlit as st

# `streamlit run app/main.py` calistirildiginda `from app...` importlarinin her ortamda calismasi icin:
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.auth import logout, render_auth_screen
from app.views.user_panel import render_user_panel
from app.views.admin_panel import render_admin_panel
from app.views.reports_panel import render_reports_panel


# Veritabanindaki ASCII sabitleri arayuzde duzgun Turkceye ceviren ortak sozluk
TR_LABELS = {
    "Barinakta": "Barınakta",
    "Sahiplenildi": "Sahiplenildi",
    "Tedavide": "Tedavide",
    "Saglikli": "Sağlıklı",
    "Ozel Bakim": "Özel Bakım",
    "Tam": "Aşısı Tam",
    "Eksik": "Aşısı Eksik",
    "Asisiz": "Aşısız",
    "Beklemede": "Beklemede",
    "Onaylandi": "Onaylandı",
    "Reddedildi": "Reddedildi",
    "E": "Erkek",
    "D": "Dişi",
    "Kopek": "Köpek",
    "Kedi": "Kedi",
    "Kus": "Kuş",
    "Tavsan": "Tavşan",
}


def load_custom_css() -> None:
    """assets/styles.css dosyasini Streamlit uygulamasina enjekte eder."""
    css_path = Path(__file__).resolve().parent.parent / "assets" / "styles.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_trigger_notices(notices: list[str]) -> None:
    """
    PostgreSQL Trigger RAISE NOTICE mesajlarini ozel yesil bildirim kutusunda gosterir.
    UI-1 ve UI-2 her yazma isleminden sonra db_result['notices'] icin bu fonksiyonu cagirir!
    """
    for msg in notices:
        st.markdown(
            f"""
            <div class="trigger-banner">
                <div class="trigger-banner-tag">PostgreSQL Trigger Bildirimi</div>
                <p class="trigger-banner-msg">{msg}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def main() -> None:
    st.set_page_config(
        page_title="PawMatch | Hayvan Barınağı Sahiplendirme",
        page_icon="🐾",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    load_custom_css()

    user = st.session_state.get("user")
    if not user:
        render_auth_screen()
        return

    # Sidebar — Aktif Kullanici & Rol Bazli Menu (Madde 13)
    with st.sidebar:
        st.markdown("### PawMatch")
        role_text = "Barınak Yöneticisi (Admin)" if user["rol"] == "admin" else "Sahiplenme Adayı"
        st.caption(f"{user['ad_soyad']} • {role_text}")
        st.divider()

        if user["rol"] == "admin":
            page = st.radio(
                "Yönetim Menüsü",
                ["Yönetim Paneli", "İstatistikler & Raporlar"],
                label_visibility="collapsed",
            )
        else:
            page = "Aday Paneli"

        st.divider()
        if st.button("Çıkış Yap", use_container_width=True):
            logout()

    if user["rol"] == "admin":
        if page == "Yönetim Paneli":
            render_admin_panel(user)
        else:
            render_reports_panel(user)
    else:
        render_user_panel(user)


if __name__ == "__main__":
    main()
