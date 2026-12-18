"""
==============================================================================
DOSYA:   app/views/user_panel.py
SORUMLU: UI-1 (Sahiplenme Adayi / 'user' Rolu Ekranlari)
==============================================================================
BU DOSYADA NELER YAPILACAK?
  KURAL: Bu dosyada ASLA ham SQL yazilmaz; tum veriler app/db.py uzerinden cekilir.
  TASARIM: SemtPati x Sisli Veteriner referansli (docs/ARAYUZ_EKIBI_SARTNAMESI.md).

  3 ANA SEKME:
    1) Sahiplendirme Vitrini (Madde 5, 6, 7, 8, 11-Fn2):
       - Ustte yatay hap filtre cubugu: Tur (INDEX), Max Yas (fn_uygun_hayvan_ara),
         Mikrocip Arama (INDEX), Sehir + canli sayac ("Yuva arayan dostlarimiz: X").
       - Varsayilan liste: vw_musait_hayvanlar_detay (VIEW).
       - 3 sutunlu modern ".pet-card" kart izgarasi (foto_url + koyu scrim +
         dikey ayracli Cinsiyet | Yas | Asi seridi + barinak/sehir).
       - "Daha Yakindan Tani & Basvur" -> "@st.dialog" modalinda basvuru formu ->
         INSERT (seq_basvuru_id otomatik no) -> atanan basvuru no ekranda gosterilir.

    2) Ilgi Bekleyen Dostlarimiz (Madde 9 — EXCEPT):
       - ".spotlight-box" amber vurgu kutusu altinda henuz hic basvuru almamis
         musait hayvanlari kart halinde listeler.

    3) Basvurularim (Madde 4 — UPDATE & DELETE):
       - Giris yapan kullanicinin kendi basvurularini ".status-pill" rozetlerle listeler.
       - Durumu 'Beklemede' olan basvurularda:
           * Basvuru notunu guncelle (UPDATE)
           * Basvuruyu iptal et (DELETE)
==============================================================================
"""

import streamlit as st


def render_user_panel(user: dict) -> None:
    """Sahiplenme adayi ('user') ana ekranini olusturur."""
    st.markdown(
        f"""
        <div class="paw-hero">
            <div class="paw-eyebrow">SAHIPLENME ADAYI PANELI</div>
            <h1 class="paw-title">Hoş geldin, {user.get('ad_soyad', 'Aday')}</h1>
            <p class="paw-subtitle">
                Yuva arayan dostlarımızı keşfedebilir, aşı bilgilerini inceleyip başvuru yapabilirsiniz.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs([
        "Sahiplendirme Vitrini",
        "İlgi Bekleyen Dostlarımız",
        "Başvurularım",
    ])

    with tab1:
        st.info("TODO (UI-1): Filtre çubuğu + vw_musait_hayvanlar_detay + fn_uygun_hayvan_ara + 3 sütunlu .pet-card vitrini + @st.dialog başvuru modalı.")
    with tab2:
        st.info("TODO (UI-1): .spotlight-box içinde EXCEPT sorgusu ile henüz başvuru almayan müsait hayvanlar.")
    with tab3:
        st.info("TODO (UI-1): Kullanıcının kendi başvuruları + Beklemede olanlar için UPDATE (not güncelle) ve DELETE (iptal et).")
