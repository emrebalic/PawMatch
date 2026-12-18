"""
==============================================================================
DOSYA:   app/views/admin_panel.py
SORUMLU: UI-2 (Barinak Yoneticisi / 'admin' Rolu Ekranlari)
==============================================================================
BU DOSYADA NELER YAPILACAK?
  KURAL: Bu dosyada ASLA ham SQL yazilmaz; tum islemler app/db.py uzerinden yapilir.
  ONEMLI: Her yazma isleminden sonra db_result["notices"] varsa mutlaka
          `render_trigger_notices(db_result["notices"])` cagrilir (Madde 12)!

  UST SERIT (SemtPati Tarzi 4'lu Beyaz KPI Etki Karti — ".kpi-card"):
    - Musait Hayvan | Bekleyen Basvurular | Toplam Sahiplendirme | Ort. Doluluk (%)

  3 ANA SEKME:
    1) Basvuru Degerlendirme (Trigger 1 — trg_basvuru_onayla):
       - Bekleyen basvurulari aday, hayvan ve basvuru notuyla listele.
       - "Onayla" butonu -> UPDATE durum = 'Onaylandi' ->
         TRIGGER 1 tetiklenir! Ekranda ".trigger-banner" cikar, hayvan sahiplenilir,
         doluluk -1, toplam sahiplendirme +1 ve diger bekleyenler otomatik reddedilir.
       - "Reddet" butonu -> UPDATE durum = 'Reddedildi'.

    2) Hayvan Yonetimi — INSERT / UPDATE / DELETE (Madde 3, 4, 8 & Trigger 2):
       - Yeni Hayvan Ekle (INSERT + seq_hayvan_id):
         TRIGGER 2 tetiklenir -> Barinak doluysa RAISE EXCEPTION uyarisi, yer varsa
         yeni hayvan ID ve guncel doluluk orani ".trigger-banner" ile gosterilir!
       - Hayvan Guncelle (UPDATE): saglik_durumu, asi_durumu, durum, barinak_id, foto_url.
       - Hayvan Sil (DELETE): Basvurusu olan hayvanda ON DELETE RESTRICT uyarisi
         kullanici dostu Turkce mesajla gosterilir (uygulama cokmez!).

    3) Asi Kaydi Yonetimi (Trigger 3 — trg_asi_ekle_durum_guncelle):
       - Secilen hayvana yeni asi kaydi ekleme formu (asi_adi, uygulama_tarihi,
         sonraki_tarih, veteriner_adi).
       - INSERT sonrasi TRIGGER 3 tetiklenir -> Hayvanin asi_durumu otomatik
         'Eksik' / 'Tam' olarak guncellenir ve ".trigger-banner" ile bildirilir!
==============================================================================
"""

import streamlit as st


def render_admin_panel(user: dict) -> None:
    """Barinak yoneticisi ('admin') ana yonetim ekranini olusturur."""
    st.markdown(
        f"""
        <div class="paw-hero">
            <div class="paw-eyebrow">BARINAK YONETIM MERKEZI</div>
            <h1 class="paw-title">Yönetim Paneli</h1>
            <p class="paw-subtitle">
                Aktif Yönetici: {user.get('ad_soyad', 'Admin')} — Başvuruları değerlendirin, hayvan ve aşı kayıtlarını yönetin.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs([
        "Başvuru Değerlendirme",
        "Hayvan Yönetimi (CRUD)",
        "Aşı Kayıtları",
    ])

    with tab1:
        st.info("TODO (UI-2): Bekleyen başvurular + Onayla (Trigger 1 + .trigger-banner) / Reddet işlemleri.")
    with tab2:
        st.info("TODO (UI-2): Hayvan Ekle (seq_hayvan_id + Trigger 2), Güncelle (UPDATE) ve Sil (ON DELETE RESTRICT yakalama).")
    with tab3:
        st.info("TODO (UI-2): Hayvana yeni aşı kaydı ekleme formu (Trigger 3 + otomatik asi_durumu güncelleme bildirimi).")
