"""
==============================================================================
DOSYA:   app/auth.py
SORUMLU: UI-1 (Giris, Kayit & Rol Yonetimi — Madde 13)
==============================================================================
BU DOSYADA NELER YAPILACAK?
  1. Gercek Giris / Kayit ekrani (render_auth_screen):
     - Sol sutunda PawMatch marka tanitimi + canli ozet sayilar (SemtPati tarzi).
     - Sag sutunda sekmeli "Giris Yap" ve "Kayit Ol" formlari.
  2. Giris Yap:
     - email + sifre alinir -> hash_password(sifre) ile SHA-256 hashlenir.
     - app.db uzerinden kullanicilar tablosundan kontrol edilir.
     - Basariliysa st.session_state["user"] icine:
       {"kullanici_id": ..., "ad_soyad": ..., "email": ..., "rol": "admin" | "user"}
       kaydedilir ve st.rerun() cagrilir.
  3. Kayit Ol:
     - ad_soyad, email, telefon, sifre alinir -> varsayilan rol = 'user' ile eklenir.
     - Ayni email varsa db.py'nin 23505 Turkce uyarisi gosterilir.
  4. Cikis Yap (logout):
     - st.session_state["user"] temizlenir ve st.rerun() cagrilir.
==============================================================================
"""

import hashlib
import streamlit as st


def hash_password(raw_password: str) -> str:
    """Sifreyi SHA-256 ile ozetler (02_seed_data.sql ile ayni standart!)."""
    return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()


def logout() -> None:
    """Aktif kullanici oturumunu kapatir."""
    st.session_state.pop("user", None)
    st.rerun()


def render_auth_screen() -> None:
    """
    TODO (UI-1):
      - Sol tarafta PawMatch hos geldiniz & canli etki ozeti karti
      - Sag tarafta Giris Yap / Kayit Ol sekmeleri
      - Giris sonrasi st.session_state['user'] set edilip st.rerun() cagrilir.
    """
    st.markdown(
        """
        <div class="paw-hero">
            <div class="paw-eyebrow">PAWMATCH BARINAK SAHIPLENDIRME SISTEMI</div>
            <h1 class="paw-title">Yeni Bir Yuva Arayan Patili Dostlarimiz</h1>
            <p class="paw-subtitle">
                Devam etmek icin giris yapin veya sahiplenme adayi olarak kayit olun.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info("TODO (UI-1): app/auth.py icindeki gercek Giris Yap / Kayit Ol formlari buraya eklenecek.")
