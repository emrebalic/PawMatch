"""
==============================================================================
DOSYA:   app/views/admin_panel.py
SORUMLU: UI-2 (Barinak Yoneticisi / 'admin' Rolu Ekranlari)
==============================================================================
KURAL: Bu dosyada ASLA ham SQL yazilmaz; tum islemler app/db.py uzerinden yapilir.
ONEMLI: Her yazma isleminden sonra db_result["notices"] varsa mutlaka
        ".trigger-banner" ile ekranda gosterilir (Madde 12).
==============================================================================
"""

from datetime import date, timedelta
from typing import Any

import pandas as pd
import streamlit as st

from app.db import (
    add_asi_kaydi,
    create_hayvan,
    delete_hayvan,
    get_all_basvurular,
    get_all_hayvanlar_admin,
    get_asi_kayitlari,
    get_barinaklar,
    get_dashboard_kpis,
    set_basvuru_durum,
    update_hayvan,
)
from app.ui_helpers import (
    STRETCH_KW,
    escape_text,
    format_datetime,
    format_tr,
    push_flash_feedback,
    render_flash_feedback,
    render_kpi_impact_strip,
    status_pill_html,
)


SPECIES_VALUES = ["Kedi", "Kopek", "Tavsan", "Kus"]
GENDER_VALUES = ["E", "D"]
HEALTH_VALUES = ["Saglikli", "Tedavide", "Ozel Bakim"]
VAX_VALUES = ["Asisiz", "Eksik", "Tam"]
STATUS_VALUES = ["Barinakta", "Tedavide", "Sahiplenildi"]
COMMON_VACCINES = [
    "Karma Aşı",
    "Kuduz Aşısı",
    "Parazit Aşısı",
    "Lösemi Aşısı",
    "Bronşit Aşısı",
    "Diğer (Manuel Giriş)",
]


def _render_basvuru_tab() -> None:
    """Sekme 1: Basvuru Degerlendirme (Trigger 1 — trg_basvuru_onayla)."""
    st.markdown(
        """
        <h3 class="section-heading">Sahiplenme Başvurularını Değerlendir</h3>
        <p class="section-sub">
            Bir başvuruyu onayladığınızda PostgreSQL Trigger 1 otomatik olarak devreye girer;
            hayvan sahiplenilir, barınak doluluğu güncellenir ve aynı hayvana ait diğer bekleyen başvurular reddedilir.
        </p>
        """,
        unsafe_allow_html=True,
    )

    durum_secim = st.radio(
        "Başvuru Durumu Filtresi",
        options=["Beklemede", "Onaylandi", "Reddedildi", "Tumu"],
        horizontal=True,
        format_func=lambda x: format_tr(x),
        key="admin_app_filter",
    )

    res = get_all_basvurular(durum_secim)
    if not res["ok"]:
        st.error(res["error"])
        return

    apps = res["data"]
    if not apps:
        st.info(f"'{format_tr(durum_secim)}' durumunda başvuru bulunmuyor.")
        return

    # Beklemede olan basvurular icin aksiyon kartlari (Onayla -> Trigger 1 / Reddet)
    pending_apps = [a for a in apps if a["durum"] == "Beklemede"]
    if pending_apps and durum_secim in ("Beklemede", "Tumu"):
        for app_row in pending_apps:
            bid = app_row["basvuru_id"]
            hayvan_adi = escape_text(app_row.get("hayvan_adi"))
            mikrocip = escape_text(app_row.get("mikrocip_no"))
            tur_cins = escape_text(f"{format_tr(app_row.get('tur'))} • {app_row.get('cins') or 'Melez'}")
            barinak = escape_text(f"{app_row.get('barinak_adi')} ({format_tr(app_row.get('sehir'))})")
            aday = escape_text(app_row.get("aday_adi"))
            aday_email = escape_text(app_row.get("aday_email"))
            aday_tel = escape_text(app_row.get("aday_telefon"), "Belirtilmedi")
            tarih = escape_text(format_datetime(app_row.get("basvuru_tarihi")))
            notu = escape_text(app_row.get("basvuru_notu"), "Not girilmemiş.")

            st.markdown(
                f"""
                <div class="app-card">
                    <div class="app-card-top">
                        <div>
                            <p class="app-card-title">
                                Başvuru #{bid} — {hayvan_adi} ({mikrocip})
                            </p>
                            <p class="app-card-meta">
                                {tur_cins} • {barinak} • Tarih: {tarih}
                            </p>
                            <p class="app-card-meta">
                                <strong>Aday:</strong> {aday} • {aday_email} • Tel: {aday_tel}
                            </p>
                        </div>
                        <div>{status_pill_html(app_row['durum'])}</div>
                    </div>
                    <div class="app-note-box"><strong>Aday Notu:</strong> {notu}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            col_ok, col_rej, _ = st.columns([1.2, 1.2, 3.6], gap="small")
            with col_ok:
                if st.button(
                    "Sahiplendir",
                    key=f"approve_app_{bid}",
                    type="primary",
                    **STRETCH_KW,
                ):
                    upd = set_basvuru_durum(bid, "Onaylandi")
                    if not upd["ok"]:
                        st.error(upd["error"])
                    else:
                        push_flash_feedback(
                            notices=upd["notices"],
                            success_msg=f"Başvuru #{bid} onaylandı.",
                        )
                        st.rerun()
            with col_rej:
                if st.button(
                    "Reddet",
                    key=f"reject_app_{bid}",
                    **STRETCH_KW,
                ):
                    upd = set_basvuru_durum(bid, "Reddedildi")
                    if not upd["ok"]:
                        st.error(upd["error"])
                    else:
                        push_flash_feedback(
                            notices=upd["notices"],
                            success_msg=f"Başvuru #{bid} reddedildi.",
                        )
                        st.rerun()

    # Diger durumlar (veya Tumu ozeti) icin temiz Turkce dataframe
    non_pending = [a for a in apps if a["durum"] != "Beklemede"] if durum_secim == "Tumu" else (
        apps if durum_secim != "Beklemede" else []
    )
    if non_pending:
        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        st.caption("Değerlendirilmiş Başvurular")
        df = pd.DataFrame(non_pending)
        df_view = pd.DataFrame(
            {
                "basvuru_no": df["basvuru_id"].apply(lambda x: f"#{x}"),
                "hayvan": df["hayvan_adi"],
                "barinak": df.apply(lambda r: f"{r['barinak_adi']} ({format_tr(r['sehir'])})", axis=1),
                "aday": df["aday_adi"],
                "durum": df["durum"].apply(format_tr),
                "basvuru_tarihi": df["basvuru_tarihi"].apply(format_datetime),
                "degerlendirme": df["degerlendirme_tarihi"].apply(format_datetime),
                "notu": df["basvuru_notu"].fillna("—"),
            }
        )
        st.dataframe(
            df_view,
            hide_index=True,
            **STRETCH_KW,
            column_config={
                "basvuru_no": st.column_config.TextColumn("Başvuru No", width="small"),
                "hayvan": st.column_config.TextColumn("Hayvan"),
                "barinak": st.column_config.TextColumn("Barınak"),
                "aday": st.column_config.TextColumn("Aday"),
                "durum": st.column_config.TextColumn("Durum"),
                "basvuru_tarihi": st.column_config.TextColumn("Başvuru Tarihi"),
                "degerlendirme": st.column_config.TextColumn("Değerlendirme Tarihi"),
                "notu": st.column_config.TextColumn("Başvuru Notu", width="large"),
            },
        )


def _render_hayvan_crud_tab() -> None:
    """Sekme 2: Hayvan Yonetimi — INSERT (Trigger 2 + Sequence), UPDATE, DELETE (RESTRICT/CASCADE)."""
    barinak_res = get_barinaklar()
    hayvan_res = get_all_hayvanlar_admin()

    if not barinak_res["ok"]:
        st.error(barinak_res["error"])
        return
    if not hayvan_res["ok"]:
        st.error(hayvan_res["error"])
        return

    barinaklar = barinak_res["data"]
    hayvanlar = hayvan_res["data"]

    barinak_options = {
        b["barinak_id"]: (
            f"{b['ad']} — {format_tr(b['sehir'])} "
            f"(Doluluk: {b['mevcut_doluluk']}/{b['kapasite']}"
            + (" • DOLU" if b["mevcut_doluluk"] >= b["kapasite"] else "")
            + ")"
        )
        for b in barinaklar
    }

    action = st.radio(
        "İşlem Seçin",
        options=["Yeni Hayvan Ekle", "Hayvan Güncelle", "Hayvan Sil"],
        horizontal=True,
        key="admin_crud_mode",
    )

    if action == "Yeni Hayvan Ekle":
        with st.container(border=True):
            st.markdown(
                """
                <h4 class="section-heading">Yeni Hayvan Kaydı Oluştur</h4>
                <p class="section-sub">
                    Hayvan numarası <code>seq_hayvan_id</code> dizisiyle otomatik atanır.
                    Seçilen barınak doluysa Trigger 2 işlemi engeller; yer varsa doluluk +1 güncellenir.
                </p>
                """,
                unsafe_allow_html=True,
            )
            with st.form("create_pet_form", clear_on_submit=False):
                c1, c2, c3 = st.columns(3)
                with c1:
                    mikrocip_no = st.text_input("Mikroçip Numarası *", placeholder="Örn. TR-900-0201")
                    ad = st.text_input("Hayvan Adı *", placeholder="Örn. Bulut")
                    tur = st.selectbox("Tür *", options=SPECIES_VALUES, format_func=format_tr)
                with c2:
                    cins = st.text_input("Cins", placeholder="Örn. Tekir, Golden Retriever")
                    yas = st.number_input(
                        "Yaş (0–30 aralığında)",
                        value=1,
                        step=1,
                        help="PostgreSQL CHECK kısıtını test etmek için aralık dışı değer girilebilir.",
                    )
                    cinsiyet = st.selectbox("Cinsiyet *", options=GENDER_VALUES, format_func=format_tr)
                with c3:
                    saglik_durumu = st.selectbox(
                        "Sağlık Durumu",
                        options=HEALTH_VALUES,
                        format_func=format_tr,
                    )
                    asi_durumu = st.selectbox(
                        "Aşı Durumu",
                        options=VAX_VALUES,
                        format_func=format_tr,
                    )
                    durum = st.selectbox(
                        "Barınak Durumu",
                        options=["Barinakta", "Tedavide"],
                        format_func=format_tr,
                    )

                c4, c5 = st.columns([1.3, 1.0])
                with c4:
                    barinak_id = st.selectbox(
                        "Barınak *",
                        options=list(barinak_options.keys()),
                        format_func=lambda x: barinak_options[x],
                    )
                with c5:
                    foto_url = st.text_input(
                        "Fotoğraf URL (Opsiyonel)",
                        placeholder="https://... (boş bırakılırsa türe özel varsayılan görsel kullanılır)",
                    )

                submit_add = st.form_submit_button(
                    "Hayvanı Kaydet",
                    type="primary",
                    **STRETCH_KW,
                )

            if submit_add:
                if not mikrocip_no.strip() or not ad.strip():
                    st.warning("Mikroçip numarası ve hayvan adı zorunludur.")
                else:
                    ins = create_hayvan(
                        mikrocip_no=mikrocip_no,
                        ad=ad,
                        tur=tur,
                        cins=cins,
                        yas=int(yas),
                        cinsiyet=cinsiyet,
                        saglik_durumu=saglik_durumu,
                        asi_durumu=asi_durumu,
                        durum=durum,
                        barinak_id=barinak_id,
                        foto_url=foto_url,
                    )
                    if not ins["ok"]:
                        st.error(ins["error"])
                    else:
                        new_row = ins["data"][0] if ins["data"] else {}
                        push_flash_feedback(
                            notices=ins["notices"],
                            success_msg=(
                                f"Yeni hayvan kaydedildi! Otomatik atanan ID: #{new_row.get('hayvan_id', '—')} "
                                f"({new_row.get('ad', ad)} • {new_row.get('mikrocip_no', mikrocip_no)})."
                            ),
                        )
                        st.rerun()

    elif action == "Hayvan Güncelle":
        if not hayvanlar:
            st.info("Güncellenecek hayvan kaydı bulunmuyor.")
        else:
            with st.container(border=True):
                st.markdown(
                    """
                    <h4 class="section-heading">Mevcut Hayvan Bilgisini Güncelle</h4>
                    <p class="section-sub">
                        Hayvanın sağlık durumu, aşı durumu, barınak durumu veya fotoğraf bilgilerini düzenleyin.
                    </p>
                    """,
                    unsafe_allow_html=True,
                )
                pet_map = {h["hayvan_id"]: h for h in hayvanlar}
                selected_id = st.selectbox(
                    "Güncellenecek Hayvanı Seçin",
                    options=list(pet_map.keys()),
                    format_func=lambda hid: (
                        f"#{hid} — {pet_map[hid]['ad']} ({pet_map[hid]['mikrocip_no']} • "
                        f"{format_tr(pet_map[hid]['durum'])})"
                    ),
                    key="update_pet_select",
                )
                pet = pet_map[selected_id]

                with st.form(f"update_pet_form_{selected_id}"):
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        u_ad = st.text_input("Hayvan Adı", value=pet.get("ad") or "")
                        u_cins = st.text_input("Cins", value=pet.get("cins") or "")
                    with c2:
                        u_yas = st.number_input("Yaş (0–30)", value=int(pet.get("yas", 1)), step=1)
                        u_saglik = st.selectbox(
                            "Sağlık Durumu",
                            options=HEALTH_VALUES,
                            index=HEALTH_VALUES.index(pet["saglik_durumu"]) if pet.get("saglik_durumu") in HEALTH_VALUES else 0,
                            format_func=format_tr,
                        )
                    with c3:
                        u_asi = st.selectbox(
                            "Aşı Durumu",
                            options=VAX_VALUES,
                            index=VAX_VALUES.index(pet["asi_durumu"]) if pet.get("asi_durumu") in VAX_VALUES else 0,
                            format_func=format_tr,
                        )
                        u_durum = st.selectbox(
                            "Durum",
                            options=STATUS_VALUES,
                            index=STATUS_VALUES.index(pet["durum"]) if pet.get("durum") in STATUS_VALUES else 0,
                            format_func=format_tr,
                        )

                    c4, c5 = st.columns([1.3, 1.0])
                    with c4:
                        barinak_keys = list(barinak_options.keys())
                        b_idx = barinak_keys.index(pet["barinak_id"]) if pet.get("barinak_id") in barinak_keys else 0
                        u_barinak = st.selectbox(
                            "Barınak",
                            options=barinak_keys,
                            index=b_idx,
                            format_func=lambda x: barinak_options[x],
                        )
                    with c5:
                        u_foto = st.text_input("Fotoğraf URL", value=pet.get("foto_url") or "")

                    submit_upd = st.form_submit_button(
                        "Değişiklikleri Kaydet",
                        type="primary",
                        **STRETCH_KW,
                    )

                if submit_upd:
                    if not u_ad.strip():
                        st.warning("Hayvan adı boş bırakılamaz.")
                    else:
                        upd = update_hayvan(
                            hayvan_id=selected_id,
                            ad=u_ad,
                            cins=u_cins,
                            yas=int(u_yas),
                            saglik_durumu=u_saglik,
                            asi_durumu=u_asi,
                            durum=u_durum,
                            barinak_id=u_barinak,
                            foto_url=u_foto,
                        )
                        if not upd["ok"]:
                            st.error(upd["error"])
                        else:
                            push_flash_feedback(
                                notices=upd["notices"],
                                success_msg=f"#{selected_id} ({u_ad.strip()}) başarıyla güncellendi.",
                            )
                            st.rerun()

    else:
        # Hayvan Sil (ON DELETE RESTRICT / CASCADE)
        if not hayvanlar:
            st.info("Silinecek hayvan kaydı bulunmuyor.")
        else:
            with st.container(border=True):
                st.markdown(
                    """
                    <h4 class="section-heading">Hayvan Kaydını Sil</h4>
                    <p class="section-sub">
                        Başvuru geçmişi bulunan hayvanlar <code>ON DELETE RESTRICT</code> kısıtı ile korunur.
                        Başvurusu bulunmayan hayvan silindiğinde ilişkili aşı kayıtları <code>ON DELETE CASCADE</code> ile otomatik temizlenir.
                    </p>
                    """,
                    unsafe_allow_html=True,
                )
                pet_map = {h["hayvan_id"]: h for h in hayvanlar}
                del_id = st.selectbox(
                    "Silinecek Hayvanı Seçin",
                    options=list(pet_map.keys()),
                    format_func=lambda hid: (
                        f"#{hid} — {pet_map[hid]['ad']} ({pet_map[hid]['mikrocip_no']} • "
                        f"{pet_map[hid]['basvuru_sayisi']} başvuru, {pet_map[hid]['asi_sayisi']} aşı)"
                    ),
                    key="delete_pet_select",
                )
                chosen = pet_map[del_id]
                if int(chosen.get("basvuru_sayisi", 0)) > 0:
                    st.info(
                        f"{chosen['ad']} için sistemde {chosen['basvuru_sayisi']} başvuru kaydı bulunuyor. "
                        "Silme işlemi denendiğinde PostgreSQL ON DELETE RESTRICT kısıtı kullanıcı dostu uyarı gösterecektir."
                    )
                else:
                    st.caption(
                        f"{chosen['ad']} için başvuru kaydı yok ({chosen['asi_sayisi']} aşı kaydı silme sırasında CASCADE ile temizlenir)."
                    )

                if st.button("Seçili Hayvanı Sil", type="primary", key=f"confirm_del_pet_{del_id}"):
                    d_res = delete_hayvan(del_id)
                    if not d_res["ok"]:
                        st.error(d_res["error"])
                    else:
                        push_flash_feedback(
                            notices=d_res["notices"],
                            success_msg=(
                                f"#{del_id} ({chosen['ad']}) kaydı silindi "
                                "(ilişkili aşı kayıtları ON DELETE CASCADE ile temizlendi)."
                            ),
                        )
                        st.rerun()

    # Alt bolumde tum hayvanlarin temiz Turkce tablosu
    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    st.markdown('<h4 class="section-heading">Kayıtlı Tüm Hayvanlar</h4>', unsafe_allow_html=True)
    if hayvanlar:
        df = pd.DataFrame(hayvanlar)
        df_view = pd.DataFrame(
            {
                "id": df["hayvan_id"].apply(lambda x: f"#{x}"),
                "mikrocip": df["mikrocip_no"],
                "ad": df["ad"],
                "tur": df["tur"].apply(format_tr),
                "cins": df["cins"].fillna("—"),
                "yas": df["yas"],
                "cinsiyet": df["cinsiyet"].apply(format_tr),
                "saglik": df["saglik_durumu"].apply(format_tr),
                "asi": df["asi_durumu"].apply(format_tr),
                "durum": df["durum"].apply(format_tr),
                "barinak": df.apply(lambda r: f"{r['barinak_adi']} ({format_tr(r['sehir'])})", axis=1),
                "asi_sayisi": df["asi_sayisi"],
                "basvuru_sayisi": df["basvuru_sayisi"],
            }
        )
        st.dataframe(
            df_view,
            hide_index=True,
            **STRETCH_KW,
            column_config={
                "id": st.column_config.TextColumn("No", width="small"),
                "mikrocip": st.column_config.TextColumn("Mikroçip"),
                "ad": st.column_config.TextColumn("Ad"),
                "tur": st.column_config.TextColumn("Tür"),
                "cins": st.column_config.TextColumn("Cins"),
                "yas": st.column_config.NumberColumn("Yaş", format="%d"),
                "cinsiyet": st.column_config.TextColumn("Cinsiyet"),
                "saglik": st.column_config.TextColumn("Sağlık Durumu"),
                "asi": st.column_config.TextColumn("Aşı Durumu"),
                "durum": st.column_config.TextColumn("Barınak Durumu"),
                "barinak": st.column_config.TextColumn("Barınak"),
                "asi_sayisi": st.column_config.NumberColumn("Aşı Sayısı", format="%d"),
                "basvuru_sayisi": st.column_config.NumberColumn("Başvuru", format="%d"),
            },
        )


def _render_asi_tab() -> None:
    """Sekme 3: Asi Kaydi Yonetimi (Trigger 3 — trg_asi_ekle_durum_guncelle)."""
    hayvan_res = get_all_hayvanlar_admin()
    if not hayvan_res["ok"]:
        st.error(hayvan_res["error"])
        return

    hayvanlar = hayvan_res["data"]
    if not hayvanlar:
        st.info("Önce hayvan kaydı eklemelisiniz.")
        return

    pet_map = {h["hayvan_id"]: h for h in hayvanlar}

    with st.container(border=True):
        st.markdown(
            """
            <h3 class="section-heading">Yeni Aşı Kaydı Ekle</h3>
            <p class="section-sub">
                Aşı kaydı eklendiğinde PostgreSQL Trigger 3 hayvanın toplam aşısını hesaplar ve
                aşı durumunu otomatik olarak <strong>Aşısı Eksik</strong> (1 aşı) veya
                <strong>Aşısı Tam</strong> (2+ aşı) şeklinde günceller.
            </p>
            """,
            unsafe_allow_html=True,
        )

        selected_pet_id = st.selectbox(
            "Hayvan Seçin",
            options=list(pet_map.keys()),
            format_func=lambda hid: (
                f"#{hid} — {pet_map[hid]['ad']} ({format_tr(pet_map[hid]['tur'])} • "
                f"{format_tr(pet_map[hid]['asi_durumu'])} • {pet_map[hid]['asi_sayisi']} aşı)"
            ),
            key="vax_pet_select",
        )

        with st.form("add_vax_form", clear_on_submit=False):
            c1, c2 = st.columns(2)
            with c1:
                secilen_asi = st.selectbox("Aşı Türü", options=COMMON_VACCINES)
                ozel_asi = st.text_input(
                    "Diğer Aşı Adı (yalnızca 'Diğer' seçildiyse)",
                    placeholder="Örn. İç-Dış Parazit",
                )
                veteriner_adi = st.text_input(
                    "Veteriner Hekim",
                    placeholder="Örn. Vet. Dr. Ayşe Yılmaz",
                )
            with c2:
                uygulama_tarihi = st.date_input("Uygulama Tarihi", value=date.today())
                sonraki_tarih = st.date_input(
                    "Sonraki Hatırlatma Tarihi",
                    value=date.today() + timedelta(days=365),
                )

            submit_vax = st.form_submit_button(
                "Aşı Kaydını Ekle",
                type="primary",
                **STRETCH_KW,
            )

        if submit_vax:
            asi_adi = ozel_asi.strip() if secilen_asi == "Diğer (Manuel Giriş)" else secilen_asi
            if not asi_adi:
                st.warning("Lütfen aşı adını belirtin.")
            else:
                res = add_asi_kaydi(
                    hayvan_id=selected_pet_id,
                    asi_adi=asi_adi,
                    uygulama_tarihi=uygulama_tarihi,
                    sonraki_tarih=sonraki_tarih,
                    veteriner_adi=veteriner_adi,
                )
                if not res["ok"]:
                    st.error(res["error"])
                else:
                    push_flash_feedback(
                        notices=res["notices"],
                        success_msg=(
                            f"#{selected_pet_id} ({pet_map[selected_pet_id]['ad']}) için "
                            f"{asi_adi} kaydı eklendi."
                        ),
                    )
                    st.rerun()

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
    col_head, col_flt = st.columns([2, 1])
    with col_head:
        st.markdown('<h4 class="section-heading">Kayıtlı Aşı Geçmişi</h4>', unsafe_allow_html=True)
    with col_flt:
        filter_options = [0] + list(pet_map.keys())
        filter_pet_id = st.selectbox(
            "Hayvana Göre Filtrele",
            options=filter_options,
            format_func=lambda hid: "Tüm Hayvanlar" if hid == 0 else f"#{hid} — {pet_map[hid]['ad']}",
            label_visibility="collapsed",
        )

    asi_res = get_asi_kayitlari(None if filter_pet_id == 0 else filter_pet_id)
    if not asi_res["ok"]:
        st.error(asi_res["error"])
        return

    if not asi_res["data"]:
        st.info("Gösterilecek aşı kaydı bulunamadı.")
        return

    df = pd.DataFrame(asi_res["data"])
    df_view = pd.DataFrame(
        {
            "asi_no": df["asi_id"].apply(lambda x: f"#{x}"),
            "hayvan": df.apply(lambda r: f"#{r['hayvan_id']} {r['hayvan_adi']}", axis=1),
            "mikrocip": df["mikrocip_no"],
            "asi_adi": df["asi_adi"],
            "uygulama": df["uygulama_tarihi"],
            "sonraki": df["sonraki_tarih"],
            "veteriner": df["veteriner_adi"].fillna("—"),
        }
    )
    st.dataframe(
        df_view,
        hide_index=True,
        **STRETCH_KW,
        column_config={
            "asi_no": st.column_config.TextColumn("Kayıt No", width="small"),
            "hayvan": st.column_config.TextColumn("Hayvan"),
            "mikrocip": st.column_config.TextColumn("Mikroçip"),
            "asi_adi": st.column_config.TextColumn("Aşı Adı"),
            "uygulama": st.column_config.DateColumn("Uygulama Tarihi", format="DD.MM.YYYY"),
            "sonraki": st.column_config.DateColumn("Sonraki Tarih", format="DD.MM.YYYY"),
            "veteriner": st.column_config.TextColumn("Veteriner Hekim"),
        },
    )


def render_admin_panel(user: dict[str, Any]) -> None:
    """Barinak yoneticisi ('admin') ana yonetim ekranini olusturur."""
    if user.get("rol") != "admin":
        st.error("Bu sayfaya erişim yetkiniz bulunmamaktadır.")
        return

    st.markdown(
        f"""
        <div class="paw-hero">
            <div class="paw-eyebrow">BARINAK YÖNETİM MERKEZİ</div>
            <h1 class="paw-title">Yönetim Paneli</h1>
            <p class="paw-subtitle">
                Aktif Yönetici: <strong>{escape_text(user.get('ad_soyad', 'Admin'))}</strong> —
                Başvuruları değerlendirin, hayvan ve aşı kayıtlarını canlı veritabanı kurallarıyla yönetin.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    kpi_res = get_dashboard_kpis()
    if kpi_res["ok"] and kpi_res["data"]:
        render_kpi_impact_strip(kpi_res["data"][0], title="Barınak Ağı Canlı Özet")
    elif not kpi_res["ok"]:
        st.error(kpi_res["error"])

    # Trigger RAISE NOTICE ve islem geri bildirimlerini KPI'larin hemen altinda belirgin goster
    render_flash_feedback()

    tab1, tab2, tab3 = st.tabs([
        "Başvuru Değerlendirme",
        "Hayvan Yönetimi (CRUD)",
        "Aşı Kayıtları",
    ])

    with tab1:
        _render_basvuru_tab()
    with tab2:
        _render_hayvan_crud_tab()
    with tab3:
        _render_asi_tab()
