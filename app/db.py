"""
==============================================================================
DOSYA:   app/db.py
SORUMLU: UI-1 (SQL-2 ile ortak sozlesme kontrolu)
==============================================================================
Bu dosya arayuz ile PostgreSQL arasindaki TEK koprudur.
KURAL: views/*.py ve auth.py icinde ASLA ham SQL yazilmaz; tum sorgular burada olur.

STANDART DONUS FORMATI:
  {
      "ok": True | False,
      "data": list[dict] | None,
      "notices": list[str],      # Trigger RAISE NOTICE bildirimleri
      "error": str | None        # Kullanici dostu Turkce hata mesaji
  }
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
            "Bu kayıt ilişkili başka kayıtlar (ör. aktif başvurular veya barınaktaki "
            "hayvanlar) bulunduğu için silinemez (ON DELETE RESTRICT kısıtı)."
        )
    if code == "23514":
        return (
            "Girilen değer veritabanı kısıtlarına uygun değil (ör. yaş 0–30 aralığında, "
            "kapasite 0'dan büyük olmalıdır)."
        )
    if code == "23505":
        return "Bu değer (ör. e-posta adresi veya mikroçip numarası) sistemde zaten kayıtlı."
    if primary_msg:
        return f"Veritabanı hatası: {primary_msg}"
    return f"Veritabanı işlemi sırasında hata oluştu: {err}"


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
        return {
            "ok": False,
            "data": [],
            "notices": [],
            "error": f"Veritabanına bağlanılamadı. Lütfen .env ayarlarını ve PostgreSQL servisini kontrol edin. ({err})",
        }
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
        return {
            "ok": False,
            "data": None,
            "notices": [],
            "error": f"Veritabanına bağlanılamadı. Lütfen .env ayarlarını ve PostgreSQL servisini kontrol edin. ({err})",
        }
    finally:
        if conn:
            conn.close()


# ==============================================================================
# 1. KULLANICI & KIMLIK DOGRULAMA SORGULARI (Madde 13)
# ==============================================================================


def get_user_by_email(email: str) -> dict[str, Any]:
    """E-posta adresine gore kullanici kaydini getirir."""
    return run_read(
        """
        SELECT kullanici_id, ad_soyad, email, sifre_hash, telefon, rol, kayit_tarihi
        FROM kullanicilar
        WHERE LOWER(email) = LOWER(%s)
        """,
        (email.strip(),),
    )


def create_user(
    ad_soyad: str,
    email: str,
    sifre_hash: str,
    telefon: Optional[str] = None,
) -> dict[str, Any]:
    """Yeni sahiplenme adayi ('user') kaydi olusturur."""
    return run_write(
        """
        INSERT INTO kullanicilar (ad_soyad, email, sifre_hash, telefon, rol)
        VALUES (%s, %s, %s, %s, 'user')
        RETURNING kullanici_id, ad_soyad, email, rol, kayit_tarihi
        """,
        (ad_soyad.strip(), email.strip().lower(), sifre_hash, (telefon or "").strip() or None),
        returning=True,
    )


# ==============================================================================
# 2. BARINAK & OZET KPI SORGULARI
# ==============================================================================


def get_barinaklar() -> dict[str, Any]:
    """Tum barinaklari sehir ve ad sirasina gore getirir."""
    return run_read(
        """
        SELECT barinak_id, ad, sehir, adres, kapasite, mevcut_doluluk, toplam_sahiplendirme
        FROM barinaklar
        ORDER BY sehir ASC, ad ASC
        """
    )


def get_sehirler() -> dict[str, Any]:
    """Barinak bulunan benzersiz sehirleri getirir."""
    return run_read(
        """
        SELECT DISTINCT sehir
        FROM barinaklar
        ORDER BY sehir ASC
        """
    )


def get_dashboard_kpis() -> dict[str, Any]:
    """
    Ana sayfa, giris ekrani ve yonetici panosu icin canli ozet KPI degerlerini getirir.
    Donen tek satir:
      musait_hayvan, bekleyen_basvuru, toplam_sahiplendirme,
      ort_doluluk_yuzde, toplam_barinak, toplam_aday
    """
    return run_read(
        """
        SELECT
            (SELECT COUNT(*) FROM hayvanlar WHERE durum = 'Barinakta') AS musait_hayvan,
            (SELECT COUNT(*) FROM sahiplenme_basvurulari WHERE durum = 'Beklemede') AS bekleyen_basvuru,
            (SELECT COALESCE(SUM(toplam_sahiplendirme), 0) FROM barinaklar) AS toplam_sahiplendirme,
            (
                SELECT COALESCE(
                    ROUND(SUM(mevcut_doluluk) * 100.0 / NULLIF(SUM(kapasite), 0), 1),
                    0
                )
                FROM barinaklar
            ) AS ort_doluluk_yuzde,
            (SELECT COUNT(*) FROM barinaklar) AS toplam_barinak,
            (SELECT COUNT(*) FROM kullanicilar WHERE rol = 'user') AS toplam_aday
        """
    )


# ==============================================================================
# 3. HAYVAN LISTELEME, ARAMA (VIEW / INDEX / EXCEPT / INTERSECT) VE CRUD
# ==============================================================================


def get_musait_hayvanlar_view() -> dict[str, Any]:
    """Madde 6 (VIEW): Barinaktaki musait hayvanlari detayli view uzerinden getirir."""
    return run_read(
        """
        SELECT
            hayvan_id, mikrocip_no, ad, tur, cins, yas, cinsiyet,
            saglik_durumu, asi_durumu, barinak_adi, sehir,
            toplam_asi_sayisi, foto_url
        FROM vw_musait_hayvanlar_detay
        ORDER BY hayvan_id ASC
        """
    )


def get_sahiplenilen_hayvanlar() -> dict[str, Any]:
    """Yuva bulmus ('Sahiplenildi') hayvanlari sosyal kanit vitrini icin getirir."""
    return run_read(
        """
        SELECT
            h.hayvan_id, h.mikrocip_no, h.ad, h.tur, h.cins, h.yas, h.cinsiyet,
            h.saglik_durumu, h.asi_durumu, h.durum,
            b.ad AS barinak_adi, b.sehir, h.foto_url
        FROM hayvanlar h
        JOIN barinaklar b ON h.barinak_id = b.barinak_id
        WHERE h.durum = 'Sahiplenildi'
        ORDER BY h.hayvan_id DESC
        """
    )


def search_hayvan_by_mikrocip_index(mikrocip_no: str) -> dict[str, Any]:
    """Madde 7 (INDEX — idx_hayvan_mikrocip): Mikrocip numarasiyla indeksli hizli arama."""
    return run_read(
        """
        SELECT
            h.hayvan_id, h.mikrocip_no, h.ad, h.tur, h.cins, h.yas, h.cinsiyet,
            h.saglik_durumu, h.asi_durumu, h.durum,
            b.ad AS barinak_adi, b.sehir,
            COUNT(a.asi_id) AS toplam_asi_sayisi,
            h.foto_url
        FROM hayvanlar h
        JOIN barinaklar b ON h.barinak_id = b.barinak_id
        LEFT JOIN asi_kayitlari a ON h.hayvan_id = a.hayvan_id
        WHERE h.mikrocip_no = %s
        GROUP BY h.hayvan_id, b.ad, b.sehir
        """,
        (mikrocip_no.strip(),),
    )


def search_hayvan_by_tur_index(tur: str) -> dict[str, Any]:
    """Madde 7 (INDEX — idx_hayvan_tur_durum): Tur + Barinakta indeksli hizli arama."""
    return run_read(
        """
        SELECT
            h.hayvan_id, h.mikrocip_no, h.ad, h.tur, h.cins, h.yas, h.cinsiyet,
            h.saglik_durumu, h.asi_durumu,
            b.ad AS barinak_adi, b.sehir,
            COUNT(a.asi_id) AS toplam_asi_sayisi,
            h.foto_url
        FROM hayvanlar h
        JOIN barinaklar b ON h.barinak_id = b.barinak_id
        LEFT JOIN asi_kayitlari a ON h.hayvan_id = a.hayvan_id
        WHERE h.tur = %s AND h.durum = 'Barinakta'
        GROUP BY h.hayvan_id, b.ad, b.sehir
        ORDER BY h.hayvan_id ASC
        """,
        (tur,),
    )


def get_ilgi_bekleyen_hayvanlar_except() -> dict[str, Any]:
    """
    Madde 9 (EXCEPT): Barinakta musait olup henuz hic sahiplenme basvurusu
    almamis hayvanlari EXCEPT kume operatoru ile getirir.
    """
    return run_read(
        """
        SELECT v.*
        FROM vw_musait_hayvanlar_detay v
        WHERE v.hayvan_id IN (
            SELECT h.hayvan_id
            FROM hayvanlar h
            WHERE h.durum = 'Barinakta'
            EXCEPT
            SELECT sb.hayvan_id
            FROM sahiplenme_basvurulari sb
        )
        ORDER BY v.hayvan_id ASC
        """
    )


def get_asisi_tam_hazir_hayvanlar_intersect() -> dict[str, Any]:
    """
    Madde 9 Bonus (INTERSECT): Asisi 'Tam' olup ayni zamanda barinakta
    sahiplenmeye hazir olan hayvanlari INTERSECT operatoru ile getirir.
    """
    return run_read(
        """
        SELECT v.*
        FROM vw_musait_hayvanlar_detay v
        WHERE v.hayvan_id IN (
            SELECT hayvan_id FROM hayvanlar WHERE durum = 'Barinakta'
            INTERSECT
            SELECT hayvan_id FROM hayvanlar WHERE asi_durumu = 'Tam'
        )
        ORDER BY v.hayvan_id ASC
        """
    )


def get_all_hayvanlar_admin() -> dict[str, Any]:
    """Admin paneli CRUD ekranlari icin tum hayvanlari barinak ve asi/basvuru sayisiyla getirir."""
    return run_read(
        """
        SELECT
            h.hayvan_id, h.mikrocip_no, h.ad, h.tur, h.cins, h.yas, h.cinsiyet,
            h.saglik_durumu, h.asi_durumu, h.durum, h.barinak_id,
            b.ad AS barinak_adi, b.sehir, h.giris_tarihi, h.foto_url,
            (SELECT COUNT(*) FROM asi_kayitlari a WHERE a.hayvan_id = h.hayvan_id) AS asi_sayisi,
            (SELECT COUNT(*) FROM sahiplenme_basvurulari sb WHERE sb.hayvan_id = h.hayvan_id) AS basvuru_sayisi
        FROM hayvanlar h
        JOIN barinaklar b ON h.barinak_id = b.barinak_id
        ORDER BY h.hayvan_id DESC
        """
    )


def create_hayvan(
    mikrocip_no: str,
    ad: str,
    tur: str,
    cins: str,
    yas: int,
    cinsiyet: str,
    saglik_durumu: str,
    asi_durumu: str,
    durum: str,
    barinak_id: int,
    foto_url: Optional[str] = None,
) -> dict[str, Any]:
    """
    Madde 4, 8 & Trigger 2 (trg_hayvan_ekle_kapasite):
    Yeni hayvan ekler; seq_hayvan_id ile otomatik ID atar ve Trigger 2 bildirimini dondurur.
    """
    return run_write(
        """
        INSERT INTO hayvanlar (
            mikrocip_no, ad, tur, cins, yas, cinsiyet,
            saglik_durumu, asi_durumu, durum, barinak_id, foto_url
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING hayvan_id, ad, mikrocip_no
        """,
        (
            mikrocip_no.strip(),
            ad.strip(),
            tur,
            (cins or "").strip() or None,
            int(yas),
            cinsiyet,
            saglik_durumu,
            asi_durumu,
            durum,
            int(barinak_id),
            (foto_url or "").strip() or None,
        ),
        returning=True,
    )


def update_hayvan(
    hayvan_id: int,
    ad: str,
    cins: str,
    yas: int,
    saglik_durumu: str,
    asi_durumu: str,
    durum: str,
    barinak_id: int,
    foto_url: Optional[str] = None,
) -> dict[str, Any]:
    """Madde 4 (UPDATE): Mevcut hayvanin bilgilerini gunceller."""
    return run_write(
        """
        UPDATE hayvanlar
        SET ad = %s,
            cins = %s,
            yas = %s,
            saglik_durumu = %s,
            asi_durumu = %s,
            durum = %s,
            barinak_id = %s,
            foto_url = %s
        WHERE hayvan_id = %s
        RETURNING hayvan_id, ad
        """,
        (
            ad.strip(),
            (cins or "").strip() or None,
            int(yas),
            saglik_durumu,
            asi_durumu,
            durum,
            int(barinak_id),
            (foto_url or "").strip() or None,
            int(hayvan_id),
        ),
        returning=True,
    )


def delete_hayvan(hayvan_id: int) -> dict[str, Any]:
    """
    Madde 3 & 4 (DELETE + ON DELETE RESTRICT / CASCADE):
    Basvurusu olan hayvanda ON DELETE RESTRICT (23503) hatasini Turkce uyariya cevirir.
    """
    return run_write(
        """
        DELETE FROM hayvanlar
        WHERE hayvan_id = %s
        RETURNING hayvan_id, ad
        """,
        (int(hayvan_id),),
        returning=True,
    )


# ==============================================================================
# 4. ASI KAYITLARI (Trigger 3 — trg_asi_ekle_durum_guncelle)
# ==============================================================================


def get_asi_kayitlari(hayvan_id: Optional[int] = None) -> dict[str, Any]:
    """Tum asi kayitlarini veya secilen hayvanin asi gecmisini getirir."""
    if hayvan_id is not None:
        return run_read(
            """
            SELECT
                a.asi_id, a.hayvan_id, h.ad AS hayvan_adi, h.mikrocip_no,
                a.asi_adi, a.uygulama_tarihi, a.sonraki_tarih, a.veteriner_adi
            FROM asi_kayitlari a
            JOIN hayvanlar h ON a.hayvan_id = h.hayvan_id
            WHERE a.hayvan_id = %s
            ORDER BY a.uygulama_tarihi DESC, a.asi_id DESC
            """,
            (int(hayvan_id),),
        )
    return run_read(
        """
        SELECT
            a.asi_id, a.hayvan_id, h.ad AS hayvan_adi, h.mikrocip_no, h.asi_durumu,
            a.asi_adi, a.uygulama_tarihi, a.sonraki_tarih, a.veteriner_adi
        FROM asi_kayitlari a
        JOIN hayvanlar h ON a.hayvan_id = h.hayvan_id
        ORDER BY a.uygulama_tarihi DESC, a.asi_id DESC
        """
    )


def add_asi_kaydi(
    hayvan_id: int,
    asi_adi: str,
    uygulama_tarihi,
    sonraki_tarih,
    veteriner_adi: str,
) -> dict[str, Any]:
    """
    Trigger 3 (trg_asi_ekle_durum_guncelle):
    Yeni asi kaydi ekler; hayvanlar.asi_durumu otomatik guncellenir ve RAISE NOTICE doner.
    """
    return run_write(
        """
        INSERT INTO asi_kayitlari (hayvan_id, asi_adi, uygulama_tarihi, sonraki_tarih, veteriner_adi)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING asi_id, hayvan_id, asi_adi
        """,
        (
            int(hayvan_id),
            asi_adi.strip(),
            uygulama_tarihi,
            sonraki_tarih,
            (veteriner_adi or "").strip() or None,
        ),
        returning=True,
    )


# ==============================================================================
# 5. SAHIPLENME BASVURULARI (Madde 4, 8 & Trigger 1 — trg_basvuru_onayla)
# ==============================================================================


def get_user_basvurular(kullanici_id: int) -> dict[str, Any]:
    """Giris yapan adayin kendi sahiplenme basvurularini getirir."""
    return run_read(
        """
        SELECT
            sb.basvuru_id, sb.hayvan_id, sb.basvuru_tarihi, sb.basvuru_notu,
            sb.durum, sb.degerlendirme_tarihi,
            h.ad AS hayvan_adi, h.tur, h.cins, h.yas, h.mikrocip_no, h.foto_url,
            b.ad AS barinak_adi, b.sehir
        FROM sahiplenme_basvurulari sb
        JOIN hayvanlar h ON sb.hayvan_id = h.hayvan_id
        JOIN barinaklar b ON h.barinak_id = b.barinak_id
        WHERE sb.kullanici_id = %s
        ORDER BY sb.basvuru_tarihi DESC, sb.basvuru_id DESC
        """,
        (int(kullanici_id),),
    )


def has_pending_basvuru(kullanici_id: int, hayvan_id: int) -> dict[str, Any]:
    """Ayni kullanicinin ayni hayvana aktif ('Beklemede') basvurusu olup olmadigini kontrol eder."""
    return run_read(
        """
        SELECT basvuru_id
        FROM sahiplenme_basvurulari
        WHERE kullanici_id = %s AND hayvan_id = %s AND durum = 'Beklemede'
        """,
        (int(kullanici_id), int(hayvan_id)),
    )


def get_all_basvurular(durum_filtre: Optional[str] = None) -> dict[str, Any]:
    """Admin paneli icin tum veya belirli durumdaki sahiplenme basvurularini getirir."""
    if durum_filtre and durum_filtre != "Tumu":
        return run_read(
            """
            SELECT
                sb.basvuru_id, sb.hayvan_id, sb.kullanici_id,
                sb.basvuru_tarihi, sb.basvuru_notu, sb.durum, sb.degerlendirme_tarihi,
                h.ad AS hayvan_adi, h.tur, h.cins, h.mikrocip_no, h.foto_url,
                h.durum AS hayvan_durumu,
                b.ad AS barinak_adi, b.sehir,
                k.ad_soyad AS aday_adi, k.email AS aday_email, k.telefon AS aday_telefon
            FROM sahiplenme_basvurulari sb
            JOIN hayvanlar h ON sb.hayvan_id = h.hayvan_id
            JOIN barinaklar b ON h.barinak_id = b.barinak_id
            JOIN kullanicilar k ON sb.kullanici_id = k.kullanici_id
            WHERE sb.durum = %s
            ORDER BY sb.basvuru_tarihi DESC, sb.basvuru_id DESC
            """,
            (durum_filtre,),
        )
    return run_read(
        """
        SELECT
            sb.basvuru_id, sb.hayvan_id, sb.kullanici_id,
            sb.basvuru_tarihi, sb.basvuru_notu, sb.durum, sb.degerlendirme_tarihi,
            h.ad AS hayvan_adi, h.tur, h.cins, h.mikrocip_no, h.foto_url,
            h.durum AS hayvan_durumu,
            b.ad AS barinak_adi, b.sehir,
            k.ad_soyad AS aday_adi, k.email AS aday_email, k.telefon AS aday_telefon
        FROM sahiplenme_basvurulari sb
        JOIN hayvanlar h ON sb.hayvan_id = h.hayvan_id
        JOIN barinaklar b ON h.barinak_id = b.barinak_id
        JOIN kullanicilar k ON sb.kullanici_id = k.kullanici_id
        ORDER BY
            CASE sb.durum WHEN 'Beklemede' THEN 0 WHEN 'Onaylandi' THEN 1 ELSE 2 END,
            sb.basvuru_tarihi DESC,
            sb.basvuru_id DESC
        """
    )


def create_basvuru(hayvan_id: int, kullanici_id: int, basvuru_notu: str) -> dict[str, Any]:
    """
    Madde 4 & 8 (INSERT + seq_basvuru_id):
    Yeni sahiplenme basvurusu olusturur ve atanan basvuru_id degerini dondurur.
    """
    return run_write(
        """
        INSERT INTO sahiplenme_basvurulari (hayvan_id, kullanici_id, basvuru_notu)
        VALUES (%s, %s, %s)
        RETURNING basvuru_id, basvuru_tarihi
        """,
        (int(hayvan_id), int(kullanici_id), basvuru_notu.strip()),
        returning=True,
    )


def update_basvuru_notu(basvuru_id: int, kullanici_id: int, yeni_not: str) -> dict[str, Any]:
    """Madde 4 (UPDATE): Sadece kullanicinin kendi 'Beklemede' basvurusunun notunu gunceller."""
    return run_write(
        """
        UPDATE sahiplenme_basvurulari
        SET basvuru_notu = %s
        WHERE basvuru_id = %s
          AND kullanici_id = %s
          AND durum = 'Beklemede'
        RETURNING basvuru_id
        """,
        (yeni_not.strip(), int(basvuru_id), int(kullanici_id)),
        returning=True,
    )


def delete_basvuru(basvuru_id: int, kullanici_id: int) -> dict[str, Any]:
    """Madde 4 (DELETE): Sadece kullanicinin kendi 'Beklemede' basvurusunu iptal eder."""
    return run_write(
        """
        DELETE FROM sahiplenme_basvurulari
        WHERE basvuru_id = %s
          AND kullanici_id = %s
          AND durum = 'Beklemede'
        RETURNING basvuru_id
        """,
        (int(basvuru_id), int(kullanici_id)),
        returning=True,
    )


def set_basvuru_durum(basvuru_id: int, yeni_durum: str) -> dict[str, Any]:
    """
    Trigger 1 (trg_basvuru_onayla):
    'Onaylandi' yapildiginda Trigger 1 otomatik calisir, hayvan sahiplenilir,
    barinak dolulugu ve istatistikler guncellenir, diger bekleyenler reddedilir
    ve RAISE NOTICE mesaji 'notices' alaninda doner.
    """
    return run_write(
        """
        UPDATE sahiplenme_basvurulari
        SET durum = %s,
            degerlendirme_tarihi = CURRENT_TIMESTAMP
        WHERE basvuru_id = %s
        RETURNING basvuru_id, durum
        """,
        (yeni_durum, int(basvuru_id)),
        returning=True,
    )


# ==============================================================================
# 6. PARAMETRELI SQL FONKSIYONLARI, HAVING VE SISTEM LOGLARI (Madde 10, 11, 12)
# ==============================================================================


def call_fn_barinak_saglik_ozeti(barinak_id: int) -> dict[str, Any]:
    """Madde 11 — Fonksiyon 1 (RECORD + CURSOR): Barinak saglik ve oncelik ozeti."""
    return run_read(
        "SELECT * FROM fn_barinak_saglik_ozeti(%s)",
        (int(barinak_id),),
    )


def call_fn_uygun_hayvan_ara(tur: str, max_yas: int) -> dict[str, Any]:
    """Madde 11 — Fonksiyon 2: Tur ('Tumu' veya tur adi) ve max yasa gore uygun hayvan arar."""
    return run_read(
        "SELECT * FROM fn_uygun_hayvan_ara(%s, %s)",
        (tur, int(max_yas)),
    )


def call_fn_sehir_barinak_doluluk(sehir: str) -> dict[str, Any]:
    """Madde 11 — Fonksiyon 3: Sehir ('Tumu' veya sehir adi) bazli barinak doluluk analizi."""
    return run_read(
        "SELECT * FROM fn_sehir_barinak_doluluk(%s)",
        (sehir,),
    )


def get_having_istatistik(min_hayvan: int, grup_tipi: str = "barinak") -> dict[str, Any]:
    """
    Madde 10 (Aggregate + HAVING):
    Barinak veya tur bazli COUNT, AVG(yas), MIN(yas), MAX(yas) ve HAVING COUNT(*) >= %s.
    """
    if grup_tipi == "tur":
        return run_read(
            """
            SELECT
                h.tur,
                COUNT(h.hayvan_id)         AS hayvan_sayisi,
                ROUND(AVG(h.yas), 1)       AS ortalama_yas,
                MIN(h.yas)                 AS min_yas,
                MAX(h.yas)                 AS max_yas,
                COUNT(*) FILTER (WHERE h.durum = 'Barinakta') AS musait_sayisi
            FROM hayvanlar h
            GROUP BY h.tur
            HAVING COUNT(h.hayvan_id) >= %s
            ORDER BY hayvan_sayisi DESC, h.tur ASC
            """,
            (int(min_hayvan),),
        )
    return run_read(
        """
        SELECT
            b.ad                       AS barinak_adi,
            b.sehir,
            COUNT(h.hayvan_id)         AS hayvan_sayisi,
            ROUND(AVG(h.yas), 1)       AS ortalama_yas,
            MIN(h.yas)                 AS min_yas,
            MAX(h.yas)                 AS max_yas
        FROM barinaklar b
        JOIN hayvanlar h ON b.barinak_id = h.barinak_id
        GROUP BY b.barinak_id, b.ad, b.sehir
        HAVING COUNT(h.hayvan_id) >= %s
        ORDER BY hayvan_sayisi DESC, b.ad ASC
        """,
        (int(min_hayvan),),
    )


def get_sistem_loglari(olay_tipi: Optional[str] = None, limit: int = 100) -> dict[str, Any]:
    """Madde 12 Kanit Ekrani: sistem_loglari tablosunu en yeniden eskiye listeler."""
    if olay_tipi and olay_tipi != "Tumu":
        return run_read(
            """
            SELECT log_id, olay_tipi, aciklama, olusturma_zamani
            FROM sistem_loglari
            WHERE olay_tipi = %s
            ORDER BY olusturma_zamani DESC, log_id DESC
            LIMIT %s
            """,
            (olay_tipi, int(limit)),
        )
    return run_read(
        """
        SELECT log_id, olay_tipi, aciklama, olusturma_zamani
        FROM sistem_loglari
        ORDER BY olusturma_zamani DESC, log_id DESC
        LIMIT %s
        """,
        (int(limit),),
    )
