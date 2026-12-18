"""
==============================================================================
DOSYA:   app/views/reports_panel.py
SORUMLU: UI-2 (Istatistikler, 3 SQL Fonksiyonu, HAVING & Sistem Loglari)
==============================================================================
BU DOSYADA NELER YAPILACAK?
  KURAL: Bu dosyada ASLA ham SQL yazilmaz; tum veriler app/db.py uzerinden cekilir.
  TABLO CILASI: Tum st.dataframe cagrilarinda hide_index=True, use_container_width=True
                ve temiz Turkce column_config kullanilir (doluluk % icin ProgressColumn!).

  4 RAPOR BOLUMU:
    1) Barinak Saglik & Oncelik Raporu (Madde 11 — Fonksiyon 1: RECORD + CURSOR):
       - Barinak secim kutusu -> fn_barinak_saglik_ozeti(barinak_id) cagrilir.
       - Cursor ile uretilen 'Acil Asi Gerekli', 'Tedavi Takibinde',
         'Sahiplendirmeye Hazir' oncelik etiketleri vurgulu sekilde gosterilir.

    2) Sehir Bazli Barinak Doluluk Analizi (Madde 11 — Fonksiyon 3):
       - Sehir secimi ('Tumu' veya sehir adi) -> fn_sehir_barinak_doluluk(sehir).
       - Doluluk yuzdesi ProgressColumn ve grafikle sunulur.

    3) Barinak / Tur Istatistikleri (Madde 10 — Aggregate + HAVING):
       - Kullanici st.slider ile minimum hayvan sayisi esigini secer.
       - GROUP BY ... HAVING COUNT(h.hayvan_id) >= esik sonucu tablo + bar grafik.

    4) Canli Sistem & Trigger Loglari (Madde 12 Kanit Ekrani):
       - sistem_loglari tablosu en yeniden eskiye listelenir (sunumda trigger'larin
         veritabanina yazdigi canli kanit olarak gosterilir).
==============================================================================
"""

import streamlit as st


def render_reports_panel(user: dict) -> None:
    """Istatistik, SQL fonksiyonlari ve sistem loglari ekranini olusturur."""
    st.markdown(
        """
        <div class="paw-hero">
            <div class="paw-eyebrow">ANALITIK & VERITABANI RAPORLARI</div>
            <h1 class="paw-title">İstatistikler, SQL Fonksiyonları ve Loglar</h1>
            <p class="paw-subtitle">
                Barınak doluluk oranları, cursor tabanlı sağlık öncelikleri, HAVING analizleri ve canlı trigger kayıtları.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Sağlık Önceliği (Cursor)",
        "Şehir Doluluk Analizi",
        "HAVING İstatistikleri",
        "Sistem & Trigger Logları",
    ])

    with tab1:
        st.info("TODO (UI-2): Barınak seçimi -> fn_barinak_saglik_ozeti(barinak_id) [RECORD + CURSOR].")
    with tab2:
        st.info("TODO (UI-2): Şehir seçimi -> fn_sehir_barinak_doluluk(sehir) + ProgressColumn doluluk çubuğu.")
    with tab3:
        st.info("TODO (UI-2): Minimum sayı slider'ı -> GROUP BY + COUNT/AVG/MIN/MAX + HAVING raporu + grafik.")
    with tab4:
        st.info("TODO (UI-2): sistem_loglari tablosu (en yeniden eskiye canlı trigger geçmişi).")
