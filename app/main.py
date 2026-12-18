"""
==============================================================================
DOSYA:   app/main.py
SORUMLU: UI-1 (Ana Giris Noktasi, CSS Yukleyici & Rol Yonlendirme)
==============================================================================
- Uygulamayi baslatir: `streamlit run app/main.py`
- .streamlit/config.toml + assets/styles.css tasarim sistemini her sayfaya yukler.
- Kullanici giris yapmamissa app/auth.py ekranini gosterir.
- Giris yapan kullanicinin rolune gore (Madde 13):
    * rol == 'user'  -> app/views/user_panel.py ekranlarini acar.
    * rol == 'admin' -> app/views/admin_panel.py ve app/views/reports_panel.py
                        ekranlari arasinda sidebar navigasyonu sunar.
==============================================================================
"""

from pathlib import Path
import sys

import streamlit as st

# `streamlit run app/main.py` calistirildiginda `from app...` importlarinin her ortamda calismasi icin:
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.ui_helpers import (  # noqa: E402, F401
    STRETCH_KW,
    TR_LABELS,
    escape_text,
    format_tr,
    render_trigger_notices,
)
from app.auth import logout, render_auth_screen  # noqa: E402
from app.views.user_panel import render_user_panel  # noqa: E402
from app.views.admin_panel import render_admin_panel  # noqa: E402
from app.views.reports_panel import render_reports_panel  # noqa: E402


def load_custom_css() -> None:
    """assets/styles.css dosyasini Streamlit uygulamasina enjekte eder."""
    css_path = ROOT_DIR / "assets" / "styles.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def _initials(full_name: str) -> str:
    parts = [p for p in str(full_name or "PM").strip().split() if p]
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    return (parts[0][:2] if parts else "PM").upper()


def main() -> None:
    st.set_page_config(
        page_title="PawMatch | Hayvan Barınağı Sahiplendirme",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    load_custom_css()

    user = st.session_state.get("user")
    if not user:
        render_auth_screen()
        return

    is_admin = user.get("rol") == "admin"
    role_text = "Barınak Yöneticisi" if is_admin else "Sahiplenme Adayı"
    role_cls = "admin" if is_admin else ""
    initials = escape_text(_initials(user.get("ad_soyad", "")))

    # Sidebar — Aktif Kullanici & Rol Bazli Menu (Madde 13)
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <p class="sidebar-brand-mark">Paw<span>Match</span></p>
                <p class="sidebar-brand-sub">Barınak Sahiplendirme Sistemi</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            f"""
            <div class="sidebar-user-card">
                <div class="sidebar-user-row">
                    <div class="sidebar-avatar">{initials}</div>
                    <div>
                        <p class="sidebar-user-name">{escape_text(user.get('ad_soyad', 'Kullanıcı'))}</p>
                        <p class="sidebar-user-email">{escape_text(user.get('email', ''))}</p>
                    </div>
                </div>
                <span class="sidebar-role-badge {role_cls}">{role_text}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if is_admin:
            st.caption("YÖNETİM MENÜSÜ")
            page = st.radio(
                "Yönetim Menüsü",
                ["Yönetim Paneli", "İstatistikler & Raporlar"],
                label_visibility="collapsed",
            )
        else:
            st.caption("ADAY MENÜSÜ")
            st.markdown(
                """
                <div style="font-size:13px; color:#5B6B7F; line-height:1.6; margin-bottom:12px;">
                    Sahiplendirme vitrinini inceleyebilir, ilgi bekleyen dostlarımızı keşfedebilir
                    ve başvurularınızı yönetebilirsiniz.
                </div>
                """,
                unsafe_allow_html=True,
            )
            page = "Aday Paneli"

        st.divider()
        if st.button("Çıkış Yap", **STRETCH_KW):
            logout()

    # Siki rol yonlendirmesi: user kesinlikle admin ekranlarina erisemez
    if is_admin:
        if page == "Yönetim Paneli":
            render_admin_panel(user)
        else:
            render_reports_panel(user)
    else:
        render_user_panel(user)


if __name__ == "__main__":
    main()
