"""
==============================================================================
DOSYA:   app/views/user_panel.py
SORUMLU: UI-1 (Sahiplenme Adayi / 'user' Rolu Ekranlari)
==============================================================================
KURAL: Bu dosyada ASLA ham SQL yazilmaz; tum veriler app/db.py uzerinden cekilir.
TASARIM: SemtPati x Sisli Veteriner referansli (docs/ARAYUZ_EKIBI_SARTNAMESI.md).
==============================================================================
"""

from typing import Any

import pandas as pd
import streamlit as st

from app.db import (
    call_fn_uygun_hayvan_ara,
    create_basvuru,
    delete_basvuru,
    get_asi_kayitlari,
    get_asisi_tam_hazir_hayvanlar_intersect,
    get_ilgi_bekleyen_hayvanlar_except,
    get_musait_hayvanlar_view,
    get_sahiplenilen_hayvanlar,
    get_sehirler,
    get_user_basvurular,
    has_pending_basvuru,
    search_hayvan_by_mikrocip_index,
    search_hayvan_by_tur_index,
    update_basvuru_notu,
)
from app.ui_helpers import (
    STRETCH_KW,
    escape_text,
    format_age,
    format_datetime,
    format_tr,
    get_pet_image,
    push_flash_feedback,
    render_flash_feedback,
    render_pet_card_html,
    status_pill_html,
)


SPECIES_OPTIONS = ["Tumu", "Kedi", "Kopek", "Tavsan", "Kus"]


@st.dialog("Dostumuzu Yakından Tanı & Başvur", width="large")
def _open_application_dialog(pet: dict[str, Any], user: dict[str, Any]) -> None:
    """Hayvan detaylari, asi gecmisi ve sahiplenme basvuru formu modali."""
    img_url = escape_text(get_pet_image(pet.get("foto_url"), pet.get("tur")))
    pet_name = escape_text(pet.get("ad"), "İsimsiz")
    tur_lbl = format_tr(pet.get("tur"))
    cins_lbl = pet.get("cins") or "Melez"
    barinak_lbl = escape_text(pet.get("barinak_adi"), "Barınak")
    sehir_lbl = escape_text(format_tr(pet.get("sehir"), ""))
    mikrocip_lbl = escape_text(pet.get("mikrocip_no"), "—")

    saglik_pill = status_pill_html(pet.get("saglik_durumu", "Saglikli"))
    asi_pill = status_pill_html(pet.get("asi_durumu", "Asisiz"))

    st.markdown(
        f"""
        <div class="modal-pet-banner">
            <img class="modal-pet-thumb" src="{img_url}" alt="{pet_name}" />
            <div class="modal-pet-info">
                <h4>{pet_name}</h4>
                <p>{escape_text(tur_lbl)} • {escape_text(cins_lbl)} • {escape_text(format_age(pet.get('yas')))} • {escape_text(format_tr(pet.get('cinsiyet'), 'Belirtilmedi'))}</p>
                <p>{barinak_lbl} ({sehir_lbl}) • Mikroçip: {mikrocip_lbl}</p>
                <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:6px;">
                    {saglik_pill} {asi_pill}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Hayvanin asi gecmisini goster
    asi_res = get_asi_kayitlari(pet["hayvan_id"])
    if asi_res["ok"] and asi_res["data"]:
        st.caption("Kayıtlı Aşı Geçmişi")
        asi_df = pd.DataFrame(asi_res["data"])[
            ["asi_adi", "uygulama_tarihi", "sonraki_tarih", "veteriner_adi"]
        ]
        st.dataframe(
            asi_df,
            hide_index=True,
            **STRETCH_KW,
            column_config={
                "asi_adi": st.column_config.TextColumn("Aşı Adı"),
                "uygulama_tarihi": st.column_config.DateColumn("Uygulama Tarihi", format="DD.MM.YYYY"),
                "sonraki_tarih": st.column_config.DateColumn("Sonraki Tarih", format="DD.MM.YYYY"),
                "veteriner_adi": st.column_config.TextColumn("Veteriner Hekim"),
            },
        )
    else:
        st.caption("Bu dostumuz için henüz kayıtlı aşı geçmişi bulunmamaktadır.")

    st.divider()

    # Ayni hayvana halihazirda bekleyen basvuru var mi kontrol et
    pending_res = has_pending_basvuru(user["kullanici_id"], pet["hayvan_id"])
    if pending_res["ok"] and pending_res["data"]:
        existing_id = pending_res["data"][0]["basvuru_id"]
        st.info(
            f"Bu dostumuz için zaten değerlendirme bekleyen bir başvurunuz bulunuyor (Başvuru No: #{existing_id}). "
            "Notunuzu 'Başvurularım' sekmesinden güncelleyebilirsiniz."
        )
        return

    with st.form(f"apply_form_{pet['hayvan_id']}"):
        basvuru_notu = st.text_area(
            "Sahiplenme Başvuru Notunuz",
            placeholder="Yaşam koşullarınız, daha önceki evcil hayvan deneyiminiz ve bu dostumuza nasıl bir yuva sunacağınızdan bahsedin...",
            height=120,
        )
        submitted = st.form_submit_button(
            "Başvuruyu Gönder",
            type="primary",
            **STRETCH_KW,
        )

    if submitted:
        if len(basvuru_notu.strip()) < 10:
            st.warning("Lütfen barınak yöneticisinin değerlendirebilmesi için en az 10 karakterlik bir başvuru notu yazın.")
            return

        res = create_basvuru(
            hayvan_id=pet["hayvan_id"],
            kullanici_id=user["kullanici_id"],
            basvuru_notu=basvuru_notu,
        )
        if not res["ok"]:
            st.error(res["error"])
            return

        new_id = res["data"][0]["basvuru_id"] if res["data"] else "—"
        push_flash_feedback(
            notices=res["notices"],
            success_msg=(
                f"Başvurunuz başarıyla alındı! Otomatik atanan Başvuru No: #{new_id} — "
                f"{pet.get('ad')} için sürecinizi 'Başvurularım' sekmesinden takip edebilirsiniz."
            ),
        )
        st.rerun()


def _render_pet_grid(
    pets: list[dict[str, Any]],
    user: dict[str, Any],
    key_prefix: str,
    adopted_mode: bool = False,
) -> None:
    """Hayvan listesini 3 sutunlu modern .pet-card izgarasinda gosterir."""
    if not pets:
        st.info("Seçtiğiniz filtrelere uygun dostumuz bulunamadı. Filtreleri genişleterek tekrar deneyebilirsiniz.")
        return

    for idx in range(0, len(pets), 3):
        cols = st.columns(3, gap="medium")
        for col, pet in zip(cols, pets[idx : idx + 3]):
            with col:
                render_pet_card_html(pet, adopted_mode=adopted_mode)
                durum = pet.get("durum", "Sahiplenildi" if adopted_mode else "Barinakta")
                if not adopted_mode and durum == "Barinakta":
                    if st.button(
                        "Daha Yakından Tanı & Başvur",
                        key=f"{key_prefix}_apply_{pet['hayvan_id']}",
                        type="primary",
                        **STRETCH_KW,
                    ):
                        _open_application_dialog(pet, user)
                elif not adopted_mode and durum == "Tedavide":
                    st.button(
                        "Tedavi Sürecinde",
                        key=f"{key_prefix}_treat_{pet['hayvan_id']}",
                        disabled=True,
                        **STRETCH_KW,
                    )


def _render_vitrin_tab(user: dict[str, Any]) -> None:
    """Sekme 1: Filtre cubugu, vw_musait_hayvanlar_detay, INDEX, fn_uygun_hayvan_ara ve INTERSECT."""
    sehir_res = get_sehirler()
    sehir_options = ["Tumu"] + (
        [row["sehir"] for row in sehir_res["data"]] if sehir_res["ok"] and sehir_res["data"] else []
    )

    # Tum musait hayvanlari view'dan cek (hem varsayilan kaynak hem fn_uygun_hayvan_ara zenginlestirmesi icin)
    view_res = get_musait_hayvanlar_view()
    view_map: dict[int, dict[str, Any]] = {}
    if view_res["ok"]:
        view_map = {row["hayvan_id"]: row for row in view_res["data"]}

    with st.container(border=True):
        st.markdown('<div class="filter-title">Dostlarımızı Filtrele</div>', unsafe_allow_html=True)

        # SemtPati tarzi yatay hap tur filtresi (Streamlit 1.40+ pills, 1.39 fallback)
        if hasattr(st, "pills"):
            selected_tur = st.pills(
                "Tür Seçimi",
                options=SPECIES_OPTIONS,
                default="Tumu",
                format_func=lambda x: format_tr(x),
                label_visibility="collapsed",
            )
            if not selected_tur:
                selected_tur = "Tumu"
        else:
            selected_tur = st.radio(
                "Tür Seçimi",
                options=SPECIES_OPTIONS,
                horizontal=True,
                format_func=lambda x: format_tr(x),
                label_visibility="collapsed",
            )

        c1, c2, c3, c4 = st.columns([1.2, 1.1, 1.3, 1.1], gap="medium")
        with c1:
            max_yas = st.slider(
                "Maksimum Yaş",
                min_value=0,
                max_value=15,
                value=15,
                help="15'in altına çekildiğinde fn_uygun_hayvan_ara SQL fonksiyonu çalışır.",
            )
        with c2:
            selected_sehir = st.selectbox(
                "Şehir",
                options=sehir_options,
                format_func=lambda x: format_tr(x),
            )
        with c3:
            mikrocip_query = st.text_input(
                "Mikroçip ile Hızlı Arama",
                placeholder="Örn. TR-900-0101",
            )
        with c4:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            only_full_vax = st.checkbox(
                "Sadece Aşısı Tam Olanlar",
                help="INTERSECT sorgusu ile aşısı tam ve barınakta hazır dostlarımızı listeler.",
            )

    # Aktif filtreye gore dogru SQL kaynagini sec
    source_note = "Kaynak: Müsait Hayvanlar Görünümü (vw_musait_hayvanlar_detay)"
    if mikrocip_query.strip():
        res = search_hayvan_by_mikrocip_index(mikrocip_query)
        source_note = "Kaynak: Mikroçip İndeksli Hızlı Arama (idx_hayvan_mikrocip)"
    elif only_full_vax:
        res = get_asisi_tam_hazir_hayvanlar_intersect()
        source_note = "Kaynak: Aşısı Tam & Hazır Küme Kesişimi (INTERSECT)"
    elif max_yas < 15:
        res = call_fn_uygun_hayvan_ara(selected_tur, max_yas)
        source_note = f"Kaynak: Parametreli SQL Fonksiyonu — fn_uygun_hayvan_ara('{selected_tur}', {max_yas})"
    elif selected_tur != "Tumu":
        res = search_hayvan_by_tur_index(selected_tur)
        source_note = f"Kaynak: Tür & Durum İndeksli Arama (idx_hayvan_tur_durum — {format_tr(selected_tur)})"
    else:
        res = view_res

    if not res["ok"]:
        st.error(res["error"])
        return

    pets: list[dict[str, Any]] = []
    for row in res["data"]:
        enriched = dict(row)
        # fn_uygun_hayvan_ara sonucunu cinsiyet/saglik bilgisiyle zenginlestir
        if enriched["hayvan_id"] in view_map:
            ref = view_map[enriched["hayvan_id"]]
            enriched.setdefault("cinsiyet", ref.get("cinsiyet"))
            enriched.setdefault("saglik_durumu", ref.get("saglik_durumu"))
            enriched.setdefault("toplam_asi_sayisi", ref.get("toplam_asi_sayisi"))
        pets.append(enriched)

    # Ek filtreler (INTERSECT seciliyse tur/yas, her durumda sehir filtresi)
    if not mikrocip_query.strip():
        if only_full_vax:
            if selected_tur != "Tumu":
                pets = [p for p in pets if p.get("tur") == selected_tur]
            if max_yas < 15:
                pets = [p for p in pets if int(p.get("yas", 0)) <= max_yas]
        if selected_sehir != "Tumu":
            pets = [p for p in pets if p.get("sehir") == selected_sehir]

    st.markdown(
        f"""
        <div class="filter-header-row" style="margin-bottom: 14px;">
            <span class="source-chip" style="margin-bottom: 0;">{escape_text(source_note)}</span>
            <span class="result-counter">Yuva arayan dostlarımız: <strong>{len(pets)}</strong></span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _render_pet_grid(pets, user, key_prefix="vitrin")

    # Sisli Veteriner referansli: Yuva Bulan Dostlarimiz (SAHIPLENILDI rozetli sosyal kanit)
    adopted_res = get_sahiplenilen_hayvanlar()
    if adopted_res["ok"] and adopted_res["data"]:
        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
        with st.expander(f"Mutlu Sonlar — Yeni Yuvasına Kavuşan Dostlarımız ({len(adopted_res['data'])})"):
            st.caption("Barınaklarımızdan sıcak yuvalarına uğurladığımız patili dostlarımız.")
            _render_pet_grid(adopted_res["data"], user, key_prefix="adopted", adopted_mode=True)


def _render_ilgi_bekleyen_tab(user: dict[str, Any]) -> None:
    """Sekme 2: EXCEPT sorgusu ile henuz hic basvuru almamis musait hayvanlar."""
    res = get_ilgi_bekleyen_hayvanlar_except()
    if not res["ok"]:
        st.error(res["error"])
        return

    pets = res["data"]
    st.markdown(
        f"""
        <div class="spotlight-box">
            <div>
                <span class="spotlight-tag">İLK ADIMI BEKLEYENLER • EXCEPT SORGUSU</span>
                <h3>Henüz Hiç Başvuru Almamış Dostlarımız</h3>
                <p>
                    Barınaklarımızda sahiplenmeye hazır olan ancak bugüne kadar hiç başvuru
                    almamış dostlarımızla ilk tanışan siz olabilirsiniz.
                </p>
            </div>
            <div class="spotlight-count">
                <strong>{len(pets)}</strong>
                <span>İlgi Bekleyen</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _render_pet_grid(pets, user, key_prefix="except")


def _render_basvurularim_tab(user: dict[str, Any]) -> None:
    """Sekme 3: Kullanicinin kendi basvurulari + Beklemede olanlar icin UPDATE / DELETE."""
    res = get_user_basvurular(user["kullanici_id"])
    if not res["ok"]:
        st.error(res["error"])
        return

    apps = res["data"]
    st.markdown(
        """
        <h3 class="section-heading">Sahiplenme Başvurularım</h3>
        <p class="section-sub">
            Yaptığınız başvuruların güncel durumunu izleyebilir; beklemedeki başvurularınızın notunu
            güncelleyebilir veya başvurunuzu iptal edebilirsiniz.
        </p>
        """,
        unsafe_allow_html=True,
    )

    if not apps:
        st.info("Henüz bir sahiplenme başvurunuz bulunmuyor. Sahiplendirme Vitrininden dostlarımızı inceleyebilirsiniz.")
        return

    for app_row in apps:
        bid = app_row["basvuru_id"]
        durum = app_row["durum"]
        hayvan_adi = escape_text(app_row.get("hayvan_adi"))
        tur_cins = escape_text(f"{format_tr(app_row.get('tur'))} • {app_row.get('cins') or 'Melez'}")
        barinak_sehir = escape_text(
            f"{app_row.get('barinak_adi', '')} ({format_tr(app_row.get('sehir', ''))})"
        )
        tarih = escape_text(format_datetime(app_row.get("basvuru_tarihi")))
        deg_tarih = app_row.get("degerlendirme_tarihi")
        deg_html = (
            f" • Değerlendirme: {escape_text(format_datetime(deg_tarih))}" if deg_tarih else ""
        )
        notu = escape_text(app_row.get("basvuru_notu"), "Başvuru notu eklenmemiş.")

        st.markdown(
            f"""
            <div class="app-card">
                <div class="app-card-top">
                    <div>
                        <p class="app-card-title">Başvuru #{bid} — {hayvan_adi}</p>
                        <p class="app-card-meta">
                            {tur_cins} • {barinak_sehir} • Başvuru Tarihi: {tarih}{deg_html}
                        </p>
                    </div>
                    <div>{status_pill_html(durum)}</div>
                </div>
                <div class="app-note-box"><strong>Başvuru Notunuz:</strong> {notu}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if durum == "Beklemede":
            col_edit, col_del = st.columns([3, 1], gap="small")
            with col_edit:
                with st.expander(f"Başvuru #{bid} Notunu Güncelle"):
                    with st.form(f"edit_note_form_{bid}"):
                        yeni_not = st.text_area(
                            "Yeni Başvuru Notu",
                            value=app_row.get("basvuru_notu") or "",
                            key=f"note_txt_{bid}",
                            height=95,
                        )
                        save_btn = st.form_submit_button("Notu Kaydet", type="primary")
                    if save_btn:
                        if len(yeni_not.strip()) < 10:
                            st.warning("Lütfen en az 10 karakterlik bir başvuru notu girin.")
                        else:
                            upd = update_basvuru_notu(bid, user["kullanici_id"], yeni_not)
                            if not upd["ok"]:
                                st.error(upd["error"])
                            else:
                                push_flash_feedback(
                                    notices=upd["notices"],
                                    success_msg=f"Başvuru #{bid} notunuz başarıyla güncellendi.",
                                )
                                st.rerun()
            with col_del:
                if st.button(
                    "Başvuruyu İptal Et",
                    key=f"cancel_btn_{bid}",
                    **STRETCH_KW,
                ):
                    del_res = delete_basvuru(bid, user["kullanici_id"])
                    if not del_res["ok"]:
                        st.error(del_res["error"])
                    else:
                        push_flash_feedback(
                            notices=del_res["notices"],
                            success_msg=f"Başvuru #{bid} iptal edildi.",
                        )
                        st.rerun()


def render_user_panel(user: dict[str, Any]) -> None:
    """Sahiplenme adayi ('user') ana ekranini olusturur."""
    st.markdown(
        f"""
        <div class="paw-hero">
            <div class="paw-eyebrow">PAWMATCH SAHİPLENDİRME SİSTEMİ</div>
            <h1 class="paw-title">Yeni Bir Yuva Arayan Patili Dostlarımız</h1>
            <p class="paw-subtitle">
                Hoş geldiniz, <strong>{escape_text(user.get('ad_soyad', 'Aday'))}</strong>.
                Barınaklarımızdaki dostlarımızı inceleyebilir, aşı geçmişlerini görüntüleyip güvenle başvuru yapabilirsiniz.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_flash_feedback()

    tab1, tab2, tab3 = st.tabs([
        "Sahiplendirme Vitrini",
        "İlgi Bekleyen Dostlarımız",
        "Başvurularım",
    ])

    with tab1:
        _render_vitrin_tab(user)
    with tab2:
        _render_ilgi_bekleyen_tab(user)
    with tab3:
        _render_basvurularim_tab(user)
