"""
==============================================================================
DOSYA:   app/db.py
SORUMLU: UI-1 (SQL-2 ile ortak sozlesme kontrolu)
==============================================================================
BU DOSYADA NELER YAPILACAK?
  Bu dosya arayuz ile PostgreSQL arasindaki TEK koprudur!
  KURAL: views/*.py icinde ASLA ham SQL yazilmaz; tum sorgular burada olur.

  HAZIR VERILEN ALTYAPI:
    - get_connection()      : .env bilgilerinden PostgreSQL baglantisi acar.
    - translate_pg_error()  : PostgreSQL kisit hatalarini (23503, 23514, 23505, P0001)
                              kullanici dostu Turkce uyarilara cevirir.
    - run_read(sql, params) : SELECT / VIEW / FONKSIYON cagrilari icin standart okuyucu.
    - run_write(sql, params): INSERT / UPDATE / DELETE icin standart yazici;
                              PostgreSQL Trigger RAISE NOTICE mesajlarini conn.notices
                              uzerinden otomatik yakalayip "notices" listesinde dondurur!

  STANDART DONUS FORMATI (UI-1 ve UI-2 buna guvenir, DEGISTIRMEYIN):
    {
        "ok": True | False,
        "data": list[dict] | None,
        "notices": list[str],      # Trigger RAISE NOTICE bildirimleri!
        "error": str | None        # Kullanici dostu Turkce hata mesaji
    }

  UI-1 + SQL-2'NIN EKLEYECEGI FONKSIYONLAR (Asagidaki TODO bolumu):
    - Kullanici: get_user_by_email, create_user
    - Hayvanlar: get_musait_hayvanlar_view, search_hayvan_by_index,
                 get_ilgi_bekleyen_hayvanlar_except, create_hayvan,
                 update_hayvan, delete_hayvan
    - Asilar   : get_asi_kayitlari, add_asi_kaydi
    - Basvuru  : get_user_basvurular, get_all_basvurular, create_basvuru,
                 update_basvuru_notu, delete_basvuru, set_basvuru_durum
    - Raporlar : call_fn_barinak_saglik_ozeti, call_fn_uygun_hayvan_ara,
                 call_fn_sehir_barinak_doluluk, get_having_istatistik,
                 get_sistem_loglari, get_barinaklar, get_dashboard_kpis
==============================================================================
"""

import os
from typing import Any, Optional

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Yerel PostgreSQL veritabanina .env ayarlarindan baglanir."""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "pawmatch"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def translate_pg_error(err: psycopg2.Error) -> str:
    """PostgreSQL kisit ve trigger hatalarini anlasilir Turkce mesaja cevirir."""
    code = getattr(err, "pgcode", None)
    primary_msg = getattr(getattr(err, "diag", None), "message_primary", None)

    if code == "P0001" and primary_msg:
        # Trigger icinden RAISE EXCEPTION ile firlatilan ozel is kurali hatasi
        return primary_msg
    if code == "23503":
        return (
            "Bu kayit iliskili baska kayitlar (or. aktif basvurular veya barinaktaki "
            "hayvanlar) bulundugu icin silinemez (ON DELETE RESTRICT kisiti)."
        )
    if code == "23514":
        return (
            "Girilen deger veritabani kisitlarina uygun degil (or. yas 0-30 araliginda, "
            "kapasite 0'dan buyuk olmalidir)."
        )
    if code == "23505":
        return "Bu kayit (or. e-posta adresi veya mikrocip numarasi) sistemde zaten mevcut."
    if primary_msg:
        return f"Veritabani hatasi: {primary_msg}"
    return f"Veritabani islemi sirasinda hata olustu: {err}"


def _clean_notices(raw_notices: list[str]) -> list[str]:
    """'NOTICE:  ...' onekini temizleyip okunakli mesaj listesi dondurur."""
    cleaned = []
    for item in raw_notices:
        text = item.strip()
        if text.upper().startswith("NOTICE:"):
            text = text[len("NOTICE:"):].strip()
        if text:
            cleaned.append(text)
    return cleaned


def run_read(sql: str, params: Optional[tuple[Any, ...]] = None) -> dict[str, Any]:
    """SELECT, VIEW ve tablo donduren SQL fonksiyonlari icin ortak calistirici."""
    conn = None
    try:
        conn = get_connection()
        conn.notices.clear()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = [dict(row) for row in cur.fetchall()]
        notices = _clean_notices(list(conn.notices))
        return {"ok": True, "data": rows, "notices": notices, "error": None}
    except psycopg2.Error as err:
        return {"ok": False, "data": [], "notices": [], "error": translate_pg_error(err)}
    except Exception as err:
        return {"ok": False, "data": [], "notices": [], "error": f"Baglanti hatasi: {err}"}
    finally:
        if conn:
            conn.close()


def run_write(
    sql: str,
    params: Optional[tuple[Any, ...]] = None,
    returning: bool = False,
) -> dict[str, Any]:
    """
    INSERT / UPDATE / DELETE islemleri icin ortak calistirici.
    Trigger RAISE NOTICE mesajlarini yakalayip 'notices' icinde dondurur.
    """
    conn = None
    try:
        conn = get_connection()
        conn.notices.clear()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = [dict(row) for row in cur.fetchall()] if returning else []
        conn.commit()
        notices = _clean_notices(list(conn.notices))
        return {"ok": True, "data": rows, "notices": notices, "error": None}
    except psycopg2.Error as err:
        if conn:
            conn.rollback()
        return {"ok": False, "data": None, "notices": [], "error": translate_pg_error(err)}
    except Exception as err:
        if conn:
            conn.rollback()
        return {"ok": False, "data": None, "notices": [], "error": f"Baglanti hatasi: {err}"}
    finally:
        if conn:
            conn.close()


# ==============================================================================
# TODO: ASAGIDAKI IS KATMANI FONKSIYONLARINI SOZLESMEYE GORE DOLDURUN (UI-1)
# ==============================================================================
# Her fonksiyon sadece run_read(...) veya run_write(...) cagirir.
# Ornek:
#
# def get_musait_hayvanlar_view() -> dict[str, Any]:
#     return run_read("SELECT * FROM vw_musait_hayvanlar_detay ORDER BY hayvan_id DESC")
#
# def call_fn_barinak_saglik_ozeti(barinak_id: int) -> dict[str, Any]:
#     return run_read("SELECT * FROM fn_barinak_saglik_ozeti(%s)", (barinak_id,))
#
# def create_basvuru(hayvan_id: int, kullanici_id: int, notu: str) -> dict[str, Any]:
#     return run_write(
#         """
#         INSERT INTO sahiplenme_basvurulari (hayvan_id, kullanici_id, basvuru_notu)
#         VALUES (%s, %s, %s)
#         RETURNING basvuru_id
#         """,
#         (hayvan_id, kullanici_id, notu),
#         returning=True,
#     )
