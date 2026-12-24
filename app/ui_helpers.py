"""
==============================================================================
DOSYA:   app/ui_helpers.py
SORUMLU: Ortak Arayuz Yardimcilari (UI-1 & UI-2)
==============================================================================
Tum ekranlarin kullandigi Turkce etiket eslestirmesi, HTML guvenligi,
Trigger bildirim kutusu, KPI etki karti ve 3 sutunlu hayvan karti bilesenleri.
==============================================================================
"""

import html
import inspect
from datetime import datetime
from typing import Any, Optional

import streamlit as st

# Streamlit 1.49+ (1.68 dahil) icin width="stretch", eski surumler icin use_container_width=True
STRETCH_KW: dict[str, Any] = (
    {"width": "stretch"}
    if "width" in inspect.signature(st.button).parameters
    else {"use_container_width": True}
)


# Veritabanindaki ASCII sabitleri arayuzde duzgun Turkceye ceviren ortak sozluk
TR_LABELS: dict[str, str] = {
    # Hayvan & basvuru durumlari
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
    # Cinsiyet
    "E": "Erkek",
    "D": "Dişi",
    # Turler
    "Kopek": "Köpek",
    "Kedi": "Kedi",
    "Kus": "Kuş",
    "Tavsan": "Tavşan",
    "Tumu": "Tümü",
    # Sehirler (seed verisindeki ASCII adlarin Turkce gosterimi)
    "Istanbul": "İstanbul",
    "Izmir": "İzmir",
    "Eskisehir": "Eskişehir",
    "Ankara": "Ankara",
    "Bursa": "Bursa",
    "Antalya": "Antalya",
    # Cursor fonksiyonu oncelik etiketleri
    "Acil Asi Gerekli": "Acil Aşı Gerekli",
    "Tedavi Takibinde": "Tedavi Takibinde",
    "Asi Tamamlanmali": "Aşı Tamamlanmalı",
    "Sahiplendirmeye Hazir": "Sahiplendirmeye Hazır",
    # Sistem log olay tipleri
    "BASVURU_ONAY": "Başvuru Onayı (Trigger 1)",
    "HAYVAN_EKLE": "Hayvan Girişi (Trigger 2)",
    "ASI_EKLE": "Aşı Kaydı (Trigger 3)",
    "SISTEM_KURULUM": "Sistem Kurulumu",
}

DEFAULT_PET_IMAGES: dict[str, str] = {
    "Kedi": "https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?auto=format&fit=crop&w=600&q=80",
    "Kopek": "https://images.unsplash.com/photo-1552053831-71594a27632d?auto=format&fit=crop&w=600&q=80",
    "Tavsan": "https://images.unsplash.com/photo-1585110396000-c9ffd4e4b308?auto=format&fit=crop&w=600&q=80",
    "Kus": "https://images.unsplash.com/photo-1552728089-57bdde30beb3?auto=format&fit=crop&w=600&q=80",
}


def format_tr(value: Any, fallback: str = "—") -> str:
    """Veritabanindaki ASCII degeri kullanici dostu Turkce etikete cevirir."""
    if value is None or str(value).strip() == "":
        return fallback
    key = str(value).strip()
    return TR_LABELS.get(key, key)


def escape_text(value: Any, fallback: str = "—") -> str:
    """HTML enjeksiyonunu onlemek icin metni guvenli sekilde kacirir."""
    if value is None or str(value).strip() == "":
        return fallback
    return html.escape(str(value))


def format_age(yas: Any) -> str:
    """Yasi okunakli Turkce metne cevirir."""
    if yas is None:
        return "Bilinmiyor"
    try:
        age_int = int(yas)
        if age_int == 0:
            return "Yavru (<1 yaş)"
        return f"{age_int} yaş"
    except (ValueError, TypeError):
        return str(yas)


def format_datetime(dt: Any) -> str:
    """Tarih / zaman degerlerini temiz Turkce bicimde dondurur."""
    if dt is None:
        return "—"
    if isinstance(dt, datetime):
        return dt.strftime("%d.%m.%Y %H:%M")
    text = str(dt)
    return text[:16].replace("T", " ")


def get_pet_image(foto_url: Optional[str], tur: Optional[str] = None) -> str:
    """foto_url bos ise ture ozel temiz varsayilan gorseli dondurur."""
    if foto_url and str(foto_url).strip().startswith(("http://", "https://")):
        return str(foto_url).strip()
    return DEFAULT_PET_IMAGES.get(
        str(tur or ""),
        "https://images.unsplash.com/photo-1548199973-03cce0bbc87b?auto=format&fit=crop&w=600&q=80",
    )


def status_pill_html(value: str, label: Optional[str] = None) -> str:
    """Duruma uygun renkli .status-pill HTML rozeti uretir."""
    pill_map = {
        "Tam": "pill-ok",
        "Saglikli": "pill-ok",
        "Onaylandi": "pill-ok",
        "Sahiplendirmeye Hazir": "pill-ok",
        "BASVURU_ONAY": "pill-ok",
        "Eksik": "pill-warn",
        "Ozel Bakim": "pill-warn",
        "Beklemede": "pill-warn",
        "Tedavide": "pill-warn",
        "Tedavi Takibinde": "pill-warn",
        "Asi Tamamlanmali": "pill-warn",
        "Asisiz": "pill-danger",
        "Reddedildi": "pill-danger",
        "Acil Asi Gerekli": "pill-danger",
        "Barinakta": "pill-info",
        "HAYVAN_EKLE": "pill-info",
        "ASI_EKLE": "pill-info",
        "Sahiplenildi": "pill-navy",
        "SISTEM_KURULUM": "pill-navy",
    }
    css_cls = pill_map.get(str(value), "pill-info")
    display = escape_text(label if label is not None else format_tr(value))
    return f'<span class="status-pill {css_cls}">{display}</span>'


def render_trigger_notices(notices: list[str]) -> None:
    """
    PostgreSQL Trigger RAISE NOTICE mesajlarini ozel yesil bildirim kutusunda gosterir.
    UI-1 ve UI-2 her yazma isleminden sonra db_result['notices'] icin bu fonksiyonu cagirir.
    """
    for msg in notices or []:
        safe_msg = escape_text(msg)
        st.markdown(
            f"""
            <div class="trigger-banner">
                <div class="trigger-banner-tag">PostgreSQL Trigger Bildirimi</div>
                <p class="trigger-banner-msg">{safe_msg}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def push_flash_feedback(
    notices: Optional[list[str]] = None,
    success_msg: Optional[str] = None,
    error_msg: Optional[str] = None,
) -> None:
    """st.rerun() sonrasinda da kaybolmamasi icin bildirimleri session_state'e yazar."""
    if notices:
        st.session_state["flash_notices"] = list(notices)
    if success_msg:
        st.session_state["flash_success"] = success_msg
    if error_msg:
        st.session_state["flash_error"] = error_msg


def render_flash_feedback() -> None:
    """session_state'teki tek seferlik basari, hata ve trigger bildirimlerini gosterir."""
    flash_error = st.session_state.pop("flash_error", None)
    flash_success = st.session_state.pop("flash_success", None)
    flash_notices = st.session_state.pop("flash_notices", None)

    if flash_error:
        st.error(flash_error)
    if flash_success:
        st.success(flash_success)
    if flash_notices:
        render_trigger_notices(flash_notices)


def render_kpi_impact_strip(kpi_row: dict[str, Any], title: str = "Birlikte Neler Başardık?") -> None:
    """SemtPati tarzi 4'lu beyaz KPI etki kartini ekrana basar."""
    musait = int(kpi_row.get("musait_hayvan", 0) or 0)
    bekleyen = int(kpi_row.get("bekleyen_basvuru", 0) or 0)
    sahiplenilen = int(kpi_row.get("toplam_sahiplendirme", 0) or 0)
    doluluk = float(kpi_row.get("ort_doluluk_yuzde", 0) or 0)

    st.markdown(
        f"""
        <div class="impact-panel">
            <div class="impact-panel-head">
                <h2 class="impact-panel-title">{escape_text(title)}</h2>
                <span class="impact-panel-tag">Canlı Barınak Verileri</span>
            </div>
            <div class="kpi-grid">
                <div class="kpi-card">
                    <div class="kpi-label">Müsait Dostlarımız</div>
                    <div class="kpi-value">{musait}</div>
                    <div class="kpi-caption">Yuva bekleyen hayvan</div>
                </div>
                <div class="kpi-card amber">
                    <div class="kpi-label">Bekleyen Başvuru</div>
                    <div class="kpi-value">{bekleyen}</div>
                    <div class="kpi-caption">Değerlendirme sırasındaki aday</div>
                </div>
                <div class="kpi-card green">
                    <div class="kpi-label">Toplam Sahiplendirme</div>
                    <div class="kpi-value">{sahiplenilen}</div>
                    <div class="kpi-caption">Yeni yuvasına kavuşan dost</div>
                </div>
                <div class="kpi-card navy">
                    <div class="kpi-label">Ortalama Doluluk</div>
                    <div class="kpi-value">%{doluluk:.1f}</div>
                    <div class="kpi-caption">Tüm barınaklar kapasite oranı</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_pet_card_html(pet: dict[str, Any], adopted_mode: bool = False) -> None:
    """
    Sisli x SemtPati sentezli sahiplendirme hayvan kartinin HTML gorunumunu basar.
    Kartin altina Streamlit aksiyon butonu (or. "Daha Yakindan Tani & Basvur") eklenir.
    """
    img_url = escape_text(get_pet_image(pet.get("foto_url"), pet.get("tur")))
    pet_name = escape_text(pet.get("ad"), "İsimsiz")
    tur_label = format_tr(pet.get("tur"))
    cins_text = pet.get("cins") or "Melez"
    breed_line = escape_text(f"{tur_label} • {cins_text}")

    durum_raw = pet.get("durum", "Sahiplenildi" if adopted_mode else "Barinakta")
    if durum_raw == "Sahiplenildi" or adopted_mode:
        ribbon_cls = "ribbon-adopted"
        ribbon_text = "SAHİPLENİLDİ"
    elif durum_raw == "Tedavide":
        ribbon_cls = "ribbon-treatment"
        ribbon_text = "TEDAVİDE"
    else:
        ribbon_cls = "ribbon-available"
        ribbon_text = "YUVA ARIYOR"

    cinsiyet_label = escape_text(format_tr(pet.get("cinsiyet"), "Belirtilmedi"))
    yas_label = escape_text(format_age(pet.get("yas")))
    asi_raw = pet.get("asi_durumu", "Asisiz")
    asi_label = escape_text(format_tr(asi_raw))

    barinak_adi = escape_text(pet.get("barinak_adi"), "Barınak")
    sehir_label = escape_text(format_tr(pet.get("sehir"), ""))
    mikrocip = escape_text(pet.get("mikrocip_no"), "")

    saglik_raw = pet.get("saglik_durumu")
    saglik_pill = status_pill_html(saglik_raw) if saglik_raw else status_pill_html(asi_raw)

    st.markdown(
        f"""
        <div class="pet-card">
            <div class="pet-img-wrap">
                <img src="{img_url}" alt="{pet_name}" loading="lazy" />
                <span class="ribbon-badge {ribbon_cls}">{ribbon_text}</span>
                <div class="pet-img-scrim">
                    <h3 class="pet-name">{pet_name}</h3>
                    <p class="pet-breed">{breed_line}</p>
                </div>
            </div>
            <div class="pet-specs">
                <div class="pet-spec-item">
                    <span class="pet-spec-label">Cinsiyet</span>
                    <span class="pet-spec-val">{cinsiyet_label}</span>
                </div>
                <div class="pet-spec-item">
                    <span class="pet-spec-label">Yaş</span>
                    <span class="pet-spec-val">{yas_label}</span>
                </div>
                <div class="pet-spec-item">
                    <span class="pet-spec-label">Aşı Durumu</span>
                    <span class="pet-spec-val">{asi_label}</span>
                </div>
            </div>
            <div class="pet-card-body">
                <p class="pet-shelter">{barinak_adi} • {sehir_label}</p>
                <div class="pet-meta-row">
                    <span class="pet-chip-code">Mikroçip: {mikrocip}</span>
                    {saglik_pill}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
