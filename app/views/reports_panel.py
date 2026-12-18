"""
==============================================================================
DOSYA:   app/views/reports_panel.py
SORUMLU: UI-2 (Istatistikler, 3 SQL Fonksiyonu, HAVING & Sistem Loglari)
==============================================================================
KURAL: Bu dosyada ASLA ham SQL yazilmaz; tum veriler app/db.py uzerinden cekilir.
TABLO CILASI: Tum st.dataframe cagrilarinda hide_index=True, use_container_width=True
              ve temiz Turkce column_config kullanilir (doluluk % icin ProgressColumn).
==============================================================================
"""

from typing import Any

import pandas as pd
import streamlit as st

from app.db import (
    call_fn_barinak_saglik_ozeti,
    call_fn_sehir_barinak_doluluk,
    get_barinaklar,
    get_having_istatistik,
    get_sehirler,
    get_sistem_loglari,
)
from app.ui_helpers import (
    STRETCH_KW,
    escape_text,
    format_datetime,
    format_tr,
    status_pill_html,
)


def _render_cursor_health_tab() -> None:
    """Bolum 1: fn_barinak_saglik_ozeti(barinak_id) — RECORD + CURSOR."""
    st.markdown(
        """
        <h3 class="section-heading">Barınak Sağlık & Öncelik Raporu</h3>
        <p class="section-sub">
            Seçilen barınaktaki sahiplenilmemiş hayvanları <code>fn_barinak_saglik_ozeti</code>
            fonksiyonu (RECORD + CURSOR) ile tarar ve aşı/sağlık durumuna göre öncelik etiketi üretir.
        </p>
        """,
        unsafe_allow_html=True,
    )

    barinak_res = get_barinaklar()
    if not barinak_res["ok"]:
        st.error(barinak_res["error"])
        return

    barinaklar = barinak_res["data"]
    if not barinaklar:
        st.info("Sistemde kayıtlı barınak bulunmuyor.")
        return

    b_map = {
        b["barinak_id"]: f"{b['ad']} — {format_tr(b['sehir'])} ({b['mevcut_doluluk']}/{b['kapasite']})"
        for b in barinaklar
    }
    selected_bid = st.selectbox(
        "Barınak Seçin",
        options=list(b_map.keys()),
        format_func=lambda x: b_map[x],
        key="rep_cursor_shelter",
    )

    res = call_fn_barinak_saglik_ozeti(selected_bid)
    if not res["ok"]:
        st.error(res["error"])
        return

    rows = res["data"]
    if not rows:
        st.info("Bu barınakta şu an sahiplenilmemiş hayvan bulunmuyor.")
        return

    # Oncelik ozeti sayaclari
    counts = {
        "Acil Asi Gerekli": 0,
        "Tedavi Takibinde": 0,
        "Asi Tamamlanmali": 0,
        "Sahiplendirmeye Hazir": 0,
    }
    for r in rows:
        etiket = r.get("oncelik_etiketi")
        if etiket in counts:
            counts[etiket] += 1

    st.markdown(
        f"""
        <div class="kpi-grid" style="margin: 12px 0 18px 0;">
            <div class="kpi-card" style="border-top-color:#E3111D;">
                <div class="kpi-label">Acil Aşı Gerekli</div>
                <div class="kpi-value">{counts['Acil Asi Gerekli']}</div>
            </div>
            <div class="kpi-card amber">
                <div class="kpi-label">Tedavi Takibinde</div>
                <div class="kpi-value">{counts['Tedavi Takibinde']}</div>
            </div>
            <div class="kpi-card" style="border-top-color:#1EC8D2;">
                <div class="kpi-label">Aşı Tamamlanmalı</div>
                <div class="kpi-value">{counts['Asi Tamamlanmali']}</div>
            </div>
            <div class="kpi-card green">
                <div class="kpi-label">Sahiplendirmeye Hazır</div>
                <div class="kpi-value">{counts['Sahiplendirmeye Hazir']}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Renkli rozetli ozet kartlar
    for r in rows:
        st.markdown(
            f"""
            <div class="app-card" style="padding: 14px 20px; margin-bottom: 10px;">
                <div class="app-card-top" style="margin-bottom: 0; align-items: center;">
                    <div>
                        <p class="app-card-title" style="font-size: 15px;">
                            #{r['hayvan_id']} — {escape_text(r.get('hayvan_adi'))}
                            <span style="color:#5B6B7F; font-weight:500;">({escape_text(format_tr(r.get('tur')))})</span>
                        </p>
                        <p class="app-card-meta">
                            Aşı: <strong>{escape_text(format_tr(r.get('asi_durumu')))}</strong> •
                            Sağlık: <strong>{escape_text(format_tr(r.get('saglik_durumu')))}</strong>
                        </p>
                    </div>
                    <div>{status_pill_html(r.get('oncelik_etiketi', ''))}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    df = pd.DataFrame(rows)
    df_view = pd.DataFrame(
        {
            "no": df["hayvan_id"].apply(lambda x: f"#{x}"),
            "ad": df["hayvan_adi"],
            "tur": df["tur"].apply(format_tr),
            "asi": df["asi_durumu"].apply(format_tr),
            "saglik": df["saglik_durumu"].apply(format_tr),
            "oncelik": df["oncelik_etiketi"].apply(format_tr),
        }
    )
    st.dataframe(
        df_view,
        hide_index=True,
        **STRETCH_KW,
        column_config={
            "no": st.column_config.TextColumn("Hayvan No", width="small"),
            "ad": st.column_config.TextColumn("Hayvan Adı"),
            "tur": st.column_config.TextColumn("Tür"),
            "asi": st.column_config.TextColumn("Aşı Durumu"),
            "saglik": st.column_config.TextColumn("Sağlık Durumu"),
            "oncelik": st.column_config.TextColumn("Öncelik Etiketi"),
        },
    )


def _render_city_occupancy_tab() -> None:
    """Bolum 2: fn_sehir_barinak_doluluk(sehir) + ProgressColumn + bar grafik."""
    st.markdown(
        """
        <h3 class="section-heading">Şehir Bazlı Barınak Doluluk Analizi</h3>
        <p class="section-sub">
            <code>fn_sehir_barinak_doluluk</code> fonksiyonu ile seçilen şehirdeki barınakların
            kapasite kullanımı, toplam sahiplendirme ve bekleyen başvuru sayılarını analiz edin.
        </p>
        """,
        unsafe_allow_html=True,
    )

    sehir_res = get_sehirler()
    sehir_options = ["Tumu"] + (
        [r["sehir"] for r in sehir_res["data"]] if sehir_res["ok"] and sehir_res["data"] else []
    )
    selected_sehir = st.selectbox(
        "Şehir Seçin",
        options=sehir_options,
        format_func=format_tr,
        key="rep_city_select",
    )

    res = call_fn_sehir_barinak_doluluk(selected_sehir)
    if not res["ok"]:
        st.error(res["error"])
        return

    rows = res["data"]
    if not rows:
        st.info("Seçilen şehir için barınak kaydı bulunamadı.")
        return

    df = pd.DataFrame(rows)
    df["doluluk_yuzdesi"] = df["doluluk_yuzdesi"].astype(float)

    df_view = pd.DataFrame(
        {
            "barinak": df["barinak_adi"],
            "kapasite": df["kapasite"],
            "doluluk": df["mevcut_doluluk"],
            "yuzde": df["doluluk_yuzdesi"],
            "sahiplendirme": df["toplam_sahiplendirme"],
            "bekleyen": df["bekleyen_basvuru"],
        }
    )

    st.dataframe(
        df_view,
        hide_index=True,
        **STRETCH_KW,
        column_config={
            "barinak": st.column_config.TextColumn("Barınak Adı", width="large"),
            "kapasite": st.column_config.NumberColumn("Kapasite", format="%d"),
            "doluluk": st.column_config.NumberColumn("Mevcut Doluluk", format="%d"),
            "yuzde": st.column_config.ProgressColumn(
                "Doluluk (%)",
                min_value=0,
                max_value=100,
                format="%.1f%%",
            ),
            "sahiplendirme": st.column_config.NumberColumn("Toplam Sahiplendirme", format="%d"),
            "bekleyen": st.column_config.NumberColumn("Bekleyen Başvuru", format="%d"),
        },
    )

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
    st.caption("Barınaklara Göre Doluluk Oranı (%)")
    chart_df = df[["barinak_adi", "doluluk_yuzdesi"]].set_index("barinak_adi")
    chart_df.columns = ["Doluluk (%)"]
    st.bar_chart(chart_df, color="#1EC8D2", **STRETCH_KW)


def _render_having_tab() -> None:
    """Bolum 3: GROUP BY + Aggregate (COUNT, AVG, MIN, MAX) + HAVING."""
    st.markdown(
        """
        <h3 class="section-heading">Aggregate & HAVING İstatistik Raporu</h3>
        <p class="section-sub">
            Barınak veya tür bazında <code>COUNT</code>, <code>AVG(yas)</code>, <code>MIN(yas)</code>,
            <code>MAX(yas)</code> hesaplar ve belirlediğiniz minimum hayvan sayısı eşiğine göre
            <code>HAVING COUNT(*) &gt;= X</code> ile filtreler.
        </p>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([1, 1.5], gap="large")
    with c1:
        grup_label = st.radio(
            "Gruplama Boyutu",
            options=["Barınak Bazlı", "Tür Bazlı"],
            horizontal=True,
            key="rep_having_group",
        )
    with c2:
        min_esik = st.slider(
            "Minimum Hayvan Sayısı Eşiği (HAVING)",
            min_value=1,
            max_value=10,
            value=2,
            key="rep_having_slider",
        )

    grup_tipi = "tur" if grup_label == "Tür Bazlı" else "barinak"
    res = get_having_istatistik(min_esik, grup_tipi=grup_tipi)
    if not res["ok"]:
        st.error(res["error"])
        return

    rows = res["data"]
    if not rows:
        st.info(f"En az {min_esik} hayvan barındıran kayıt bulunamadı. Eşik değerini düşürmeyi deneyin.")
        return

    df = pd.DataFrame(rows)
    if grup_tipi == "tur":
        df_view = pd.DataFrame(
            {
                "tur": df["tur"].apply(format_tr),
                "sayi": df["hayvan_sayisi"],
                "musait": df["musait_sayisi"],
                "ort_yas": df["ortalama_yas"].astype(float),
                "min_yas": df["min_yas"],
                "max_yas": df["max_yas"],
            }
        )
        st.dataframe(
            df_view,
            hide_index=True,
            **STRETCH_KW,
            column_config={
                "tur": st.column_config.TextColumn("Tür"),
                "sayi": st.column_config.NumberColumn("Toplam Hayvan", format="%d"),
                "musait": st.column_config.NumberColumn("Barınakta Müsait", format="%d"),
                "ort_yas": st.column_config.NumberColumn("Ortalama Yaş", format="%.1f"),
                "min_yas": st.column_config.NumberColumn("En Küçük Yaş", format="%d"),
                "max_yas": st.column_config.NumberColumn("En Büyük Yaş", format="%d"),
            },
        )
        chart_df = df_view[["tur", "sayi"]].set_index("tur")
        chart_df.columns = ["Hayvan Sayısı"]
        st.caption(f"En Az {min_esik} Hayvan Bulunan Türler")
        st.bar_chart(chart_df, color="#0A284B", **STRETCH_KW)
    else:
        df_view = pd.DataFrame(
            {
                "barinak": df["barinak_adi"],
                "sehir": df["sehir"].apply(format_tr),
                "sayi": df["hayvan_sayisi"],
                "ort_yas": df["ortalama_yas"].astype(float),
                "min_yas": df["min_yas"],
                "max_yas": df["max_yas"],
            }
        )
        st.dataframe(
            df_view,
            hide_index=True,
            **STRETCH_KW,
            column_config={
                "barinak": st.column_config.TextColumn("Barınak Adı", width="large"),
                "sehir": st.column_config.TextColumn("Şehir"),
                "sayi": st.column_config.NumberColumn("Hayvan Sayısı", format="%d"),
                "ort_yas": st.column_config.NumberColumn("Ortalama Yaş", format="%.1f"),
                "min_yas": st.column_config.NumberColumn("En Küçük Yaş", format="%d"),
                "max_yas": st.column_config.NumberColumn("En Büyük Yaş", format="%d"),
            },
        )
        chart_df = df_view[["barinak", "sayi"]].set_index("barinak")
        chart_df.columns = ["Hayvan Sayısı"]
        st.caption(f"En Az {min_esik} Hayvan Kayıtlı Barınaklar")
        st.bar_chart(chart_df, color="#0A284B", **STRETCH_KW)


def _render_logs_tab() -> None:
    """Bolum 4: sistem_loglari canli trigger gecmisi (en yeniden eskiye)."""
    st.markdown(
        """
        <h3 class="section-heading">Canlı Sistem & Trigger Logları</h3>
        <p class="section-sub">
            Başvuru onayı (Trigger 1), hayvan girişi (Trigger 2) ve aşı kaydı (Trigger 3) sırasında
            veritabanının <code>sistem_loglari</code> tablosuna otomatik yazdığı olay geçmişi.
        </p>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([2.5, 1])
    with c1:
        olay_filtre = st.selectbox(
            "Olay Tipi Filtresi",
            options=["Tumu", "BASVURU_ONAY", "HAYVAN_EKLE", "ASI_EKLE", "SISTEM_KURULUM"],
            format_func=format_tr,
            key="rep_log_filter",
        )
    with c2:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Logları Yenile", **STRETCH_KW):
            st.rerun()

    res = get_sistem_loglari(olay_filtre)
    if not res["ok"]:
        st.error(res["error"])
        return

    logs = res["data"]
    if not logs:
        st.info("Seçilen filtreye uygun sistem logu bulunamadı.")
        return

    # En son 3 olayi ustte hizli kartlar halinde one cikar
    st.caption("Son Gerçekleşen Veritabanı Olayları")
    for log in logs[:3]:
        st.markdown(
            f"""
            <div class="app-card" style="padding: 14px 20px; margin-bottom: 10px;">
                <div class="app-card-top" style="margin-bottom: 4px; align-items: center;">
                    <div>{status_pill_html(log.get('olay_tipi', ''))}</div>
                    <span class="app-card-meta">Kayıt #{log['log_id']} • {escape_text(format_datetime(log.get('olusturma_zamani')))}</span>
                </div>
                <p style="margin: 6px 0 0 0; font-size: 13.5px; color: #0A284B; font-weight: 500;">
                    {escape_text(log.get('aciklama'))}
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    st.caption("Tüm Log Kayıtları")
    df = pd.DataFrame(logs)
    df_view = pd.DataFrame(
        {
            "no": df["log_id"].apply(lambda x: f"#{x}"),
            "olay": df["olay_tipi"].apply(format_tr),
            "aciklama": df["aciklama"],
            "zaman": df["olusturma_zamani"].apply(format_datetime),
        }
    )
    st.dataframe(
        df_view,
        hide_index=True,
        **STRETCH_KW,
        column_config={
            "no": st.column_config.TextColumn("Log No", width="small"),
            "olay": st.column_config.TextColumn("Olay Tipi"),
            "aciklama": st.column_config.TextColumn("Açıklama", width="large"),
            "zaman": st.column_config.TextColumn("Oluşturma Zamanı"),
        },
    )


def render_reports_panel(user: dict[str, Any]) -> None:
    """Istatistik, SQL fonksiyonlari ve sistem loglari ekranini olusturur."""
    if user.get("rol") != "admin":
        st.error("Bu sayfaya erişim yetkiniz bulunmamaktadır.")
        return

    st.markdown(
        """
        <div class="paw-hero">
            <div class="paw-eyebrow">ANALİTİK & VERİTABANI RAPORLARI</div>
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
        _render_cursor_health_tab()
    with tab2:
        _render_city_occupancy_tab()
    with tab3:
        _render_having_tab()
    with tab4:
        _render_logs_tab()
