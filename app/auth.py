"""
==============================================================================
DOSYA:   app/auth.py
SORUMLU: UI-1 (Giris, Kayit & Rol Yonetimi — Madde 13)
==============================================================================
- Sol sutunda PawMatch marka tanitimi + canli ozet sayilar (SemtPati tarzi).
- Sag sutunda sekmeli "Giris Yap" ve "Kayit Ol" formlari.
- Tum veritabani islemleri yalnizca app/db.py uzerinden yapilir.
==============================================================================
"""

import hashlib
import hmac

import streamlit as st

from app.db import create_user, get_dashboard_kpis, get_user_by_email
from app.ui_helpers import STRETCH_KW


def hash_password(raw_password: str) -> str:
    """Sifreyi SHA-256 ile ozetler (02_seed_data.sql ile birebir ayni standart)."""
    return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()


def logout() -> None:
    """Aktif kullanici oturumunu ve gecici durumlari temizler."""
    for key in ("user", "flash_notices", "flash_success", "flash_error", "selected_pet"):
        st.session_state.pop(key, None)
    st.rerun()


def render_auth_screen() -> None:
    """SemtPati x Sisli Veteriner referansli iki sutunlu Giris & Kayit ekrani."""
    kpi_res = get_dashboard_kpis()
    kpi = kpi_res["data"][0] if kpi_res["ok"] and kpi_res["data"] else {}

    musait = int(kpi.get("musait_hayvan", 0) or 0)
    sahiplenilen = int(kpi.get("toplam_sahiplendirme", 0) or 0)
    barinak_sayisi = int(kpi.get("toplam_barinak", 0) or 0)

    if not kpi_res["ok"]:
        st.warning(
            "Veritabanı bağlantısı şu an kurulamıyor. Lütfen kök klasördeki `.env` "
            "dosyasını ve PostgreSQL servisini kontrol edin."
        )

    left_col, right_col = st.columns([1.2, 1.0], gap="large")

    with left_col:
        st.markdown(
            f"""
            <div class="auth-brand-card">
                <span class="auth-eyebrow">PAWMATCH BARINAK SAHİPLENDİRME SİSTEMİ</span>
                <h1 class="auth-headline">
                    Bir Patili Dosta <span>Yeni Bir Yuva</span> Olun
                </h1>
                <p class="auth-desc">
                    Türkiye genelindeki barınaklarda sıcak bir yuva bekleyen dostlarımızı
                    sağlık ve aşı kayıtlarıyla şeffaf biçimde inceleyin, güvenle sahiplenme
                    başvurusu oluşturun.
                </p>
                <div class="auth-impact-box">
                    <p class="auth-impact-title">Birlikte Neler Başardık?</p>
                    <div class="auth-stat-grid">
                        <div class="auth-stat-item">
                            <div class="auth-stat-num aqua">{musait}</div>
                            <div class="auth-stat-label">Yuva Bekleyen</div>
                        </div>
                        <div class="auth-stat-item">
                            <div class="auth-stat-num amber">{sahiplenilen}</div>
                            <div class="auth-stat-label">Yuva Bulan</div>
                        </div>
                        <div class="auth-stat-item">
                            <div class="auth-stat-num">{barinak_sayisi}</div>
                            <div class="auth-stat-label">Aktif Barınak</div>
                        </div>
                    </div>
                </div>
                <ul class="auth-feature-list">
                    <li><span class="auth-dot"></span>Güncel aşı ve sağlık durumu şeffaflığı</li>
                    <li><span class="auth-dot"></span>Mikroçip, tür, yaş ve şehir bazlı hızlı keşif</li>
                    <li><span class="auth-dot"></span>Canlı başvuru takibi ve barınak yönetim paneli</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right_col:
        with st.container(border=True):
            st.markdown(
                """
                <div class="auth-form-header">
                    <h2 class="auth-form-title">Hesabınıza Erişin</h2>
                    <p class="auth-form-sub">
                        Sahiplenme adayı veya barınak yöneticisi hesabınızla giriş yapın ya da yeni hesap oluşturun.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            tab_login, tab_register = st.tabs(["Giriş Yap", "Kayıt Ol"])

            with tab_login:
                with st.form("login_form", clear_on_submit=False):
                    login_email = st.text_input(
                        "E-posta Adresi",
                        placeholder="ornek@pawmatch.com",
                    )
                    login_password = st.text_input(
                        "Şifre",
                        type="password",
                        placeholder="Şifrenizi girin",
                    )
                    login_submit = st.form_submit_button(
                        "Giriş Yap",
                        type="primary",
                        **STRETCH_KW,
                    )

                if login_submit:
                    if not login_email.strip() or not login_password:
                        st.warning("Lütfen e-posta adresinizi ve şifrenizi eksiksiz girin.")
                    else:
                        user_res = get_user_by_email(login_email)
                        if not user_res["ok"]:
                            st.error(user_res["error"])
                        elif not user_res["data"]:
                            st.error("E-posta adresi veya şifre hatalı.")
                        else:
                            record = user_res["data"][0]
                            entered_hash = hash_password(login_password)
                            stored_hash = str(record.get("sifre_hash", ""))
                            if hmac.compare_digest(entered_hash, stored_hash):
                                st.session_state["user"] = {
                                    "kullanici_id": record["kullanici_id"],
                                    "ad_soyad": record["ad_soyad"],
                                    "email": record["email"],
                                    "telefon": record.get("telefon"),
                                    "rol": record["rol"],
                                }
                                st.rerun()
                            else:
                                st.error("E-posta adresi veya şifre hatalı.")

                st.caption(
                    "Sahiplenme adayı olarak yeni hesap açabilir veya kayıtlı yönetici/aday hesabınızla devam edebilirsiniz."
                )

            with tab_register:
                with st.form("register_form", clear_on_submit=False):
                    reg_name = st.text_input(
                        "Ad Soyad",
                        placeholder="Örn. Ayşe Yılmaz",
                    )
                    reg_email = st.text_input(
                        "E-posta Adresi",
                        placeholder="ayse.yilmaz@mail.com",
                    )
                    reg_phone = st.text_input(
                        "Telefon Numarası (Opsiyonel)",
                        placeholder="05XX XXX XX XX",
                    )
                    reg_pass = st.text_input(
                        "Şifre",
                        type="password",
                        placeholder="En az 6 karakter",
                    )
                    reg_pass_confirm = st.text_input(
                        "Şifre (Tekrar)",
                        type="password",
                        placeholder="Şifrenizi tekrar girin",
                    )
                    reg_submit = st.form_submit_button(
                        "Aday Hesabı Oluştur",
                        type="primary",
                        **STRETCH_KW,
                    )

                if reg_submit:
                    if not reg_name.strip() or not reg_email.strip() or not reg_pass:
                        st.warning("Lütfen ad soyad, e-posta ve şifre alanlarını doldurun.")
                    elif "@" not in reg_email or "." not in reg_email.split("@")[-1]:
                        st.warning("Lütfen geçerli bir e-posta adresi girin.")
                    elif len(reg_pass) < 6:
                        st.warning("Şifre en az 6 karakter uzunluğunda olmalıdır.")
                    elif reg_pass != reg_pass_confirm:
                        st.warning("Girdiğiniz şifreler birbiriyle eşleşmiyor.")
                    else:
                        create_res = create_user(
                            ad_soyad=reg_name,
                            email=reg_email,
                            sifre_hash=hash_password(reg_pass),
                            telefon=reg_phone,
                        )
                        if not create_res["ok"]:
                            st.error(create_res["error"])
                        else:
                            new_user = create_res["data"][0]
                            st.session_state["user"] = {
                                "kullanici_id": new_user["kullanici_id"],
                                "ad_soyad": new_user["ad_soyad"],
                                "email": new_user["email"],
                                "telefon": reg_phone.strip() or None,
                                "rol": new_user["rol"],
                            }
                            st.rerun()
