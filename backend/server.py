r"""
PawMatch Web API + Statik Sunucu (Starlette + Uvicorn + PostgreSQL)
==================================================================
Entegrasyon & Backend: Ilke Asan
Calistirma:
    .\.venv\Scripts\python.exe backend/server.py
    -> http://127.0.0.1:8000

Aciklama:
    Bu dosya web/ (PawMatch HTML/CSS/JS arayuzu) ile yerel PostgreSQL (pawmatch)
    veritabani arasindaki API koprusudur.
    - Baglanti havuzu (ThreadedConnectionPool) ile hizli sorgu calistirir.
    - Proje duyurusundaki 13 zorunlu maddenin tamamini (VIEW, INDEX, SEQUENCE,
      EXCEPT, Aggregate + HAVING, 3 SQL Fonksiyonu [RECORD+CURSOR dahil],
      3 Trigger + RAISE NOTICE bildirimleri, admin/user rol yetkilendirmesi)
      canli PostgreSQL uzerinden arayuze sunar.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
import hashlib
import hmac
import json
import os
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from itsdangerous import BadSignature, URLSafeSerializer
import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
import uvicorn

ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT_DIR / "web"
load_dotenv(ROOT_DIR / ".env")

SESSION_COOKIE = "pawmatch_session"
_SIGNER = URLSafeSerializer(os.getenv("SESSION_SECRET", "pawmatch-ytu-db-2026-secret"))


# ----------------------------------------------------------------------------
# JSON & Veritabani Yardimcilari
# ----------------------------------------------------------------------------
def _json_default(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat(timespec="minutes")
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    return str(obj)


def json_response(payload: dict[str, Any], status_code: int = 200) -> Response:
    body = json.dumps(payload, default=_json_default, ensure_ascii=False)
    return Response(content=body, status_code=status_code, media_type="application/json; charset=utf-8")


def hash_password(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


_POOL: Optional[ThreadedConnectionPool] = None


def _get_pool() -> ThreadedConnectionPool:
    global _POOL
    if _POOL is None:
        _POOL = ThreadedConnectionPool(
            minconn=1,
            maxconn=10,
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "pawmatch"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
            connect_timeout=5,
        )
    return _POOL


def get_connection():
    return _get_pool().getconn()


def release_connection(conn, broken: bool = False) -> None:
    if conn is None:
        return
    try:
        _get_pool().putconn(conn, close=broken)
    except Exception:
        try:
            conn.close()
        except Exception:
            pass


def translate_pg_error(err: psycopg2.Error) -> str:
    code = getattr(err, "pgcode", None)
    primary = getattr(getattr(err, "diag", None), "message_primary", None)
    if code == "P0001" and primary:
        return primary
    if code == "23503":
        return (
            "Bu kayıt ilişkili başka kayıtlar (ör. sahiplenme başvuruları veya barınaktaki "
            "hayvanlar) bulunduğu için silinemez (ON DELETE RESTRICT kısıtı)."
        )
    if code == "23514":
        return (
            "Girilen değer veritabanı kısıtlarına uygun değil (ör. yaş 0–30 aralığında, "
            "kapasite 0'dan büyük olmalıdır)."
        )
    if code == "23505":
        return "Bu değer (e-posta adresi veya mikroçip numarası) sistemde zaten kayıtlı."
    if primary:
        return f"Veritabanı hatası: {primary}"
    return f"Veritabanı hatası: {err}"


def clean_notices(raw_notices: list[str]) -> list[str]:
    cleaned = []
    for item in raw_notices:
        text = item.strip()
        if text.upper().startswith("NOTICE:"):
            text = text[len("NOTICE:"):].strip()
        if text:
            cleaned.append(text)
    return cleaned


def run_read(sql: str, params: Optional[tuple[Any, ...]] = None) -> dict[str, Any]:
    conn = None
    broken = False
    try:
        conn = get_connection()
        conn.notices.clear()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = [dict(r) for r in cur.fetchall()]
        return {"ok": True, "data": rows, "notices": clean_notices(list(conn.notices)), "error": None}
    except psycopg2.Error as err:
        broken = conn is not None and conn.closed != 0
        if conn and not broken:
            conn.rollback()
        return {"ok": False, "data": [], "notices": [], "error": translate_pg_error(err)}
    except Exception as err:
        broken = True
        return {"ok": False, "data": [], "notices": [], "error": f"Bağlantı hatası: {err}"}
    finally:
        release_connection(conn, broken=broken)


def run_write(sql: str, params: Optional[tuple[Any, ...]] = None, returning: bool = False) -> dict[str, Any]:
    conn = None
    broken = False
    try:
        conn = get_connection()
        conn.notices.clear()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = [dict(r) for r in cur.fetchall()] if returning else []
        conn.commit()
        return {"ok": True, "data": rows, "notices": clean_notices(list(conn.notices)), "error": None}
    except psycopg2.Error as err:
        broken = conn is not None and conn.closed != 0
        if conn and not broken:
            conn.rollback()
        return {"ok": False, "data": None, "notices": [], "error": translate_pg_error(err)}
    except Exception as err:
        broken = True
        return {"ok": False, "data": None, "notices": [], "error": f"Bağlantı hatası: {err}"}
    finally:
        release_connection(conn, broken=broken)


# ----------------------------------------------------------------------------
# Oturum (Session Cookie) Yardimcilari — Madde 13 (admin / user rolleri)
# ----------------------------------------------------------------------------
def get_current_user(request: Request) -> Optional[dict[str, Any]]:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    try:
        data = _SIGNER.loads(token)
        uid = int(data.get("kullanici_id"))
    except (BadSignature, ValueError, TypeError):
        return None
    res = run_read(
        "SELECT kullanici_id, ad_soyad, email, telefon, rol, kayit_tarihi "
        "FROM kullanicilar WHERE kullanici_id = %s",
        (uid,),
    )
    if res["ok"] and res["data"]:
        return res["data"][0]
    return None


def require_user(request: Request) -> tuple[Optional[dict[str, Any]], Optional[Response]]:
    user = get_current_user(request)
    if not user:
        return None, json_response({"ok": False, "error": "Bu işlem için giriş yapmalısınız."}, 401)
    return user, None


def require_admin(request: Request) -> tuple[Optional[dict[str, Any]], Optional[Response]]:
    user = get_current_user(request)
    if not user:
        return None, json_response({"ok": False, "error": "Yönetim paneli için giriş yapmalısınız."}, 401)
    if user.get("rol") != "admin":
        return None, json_response({"ok": False, "error": "Bu alan yalnızca barınak yöneticilerine açıktır."}, 403)
    return user, None


def set_session_cookie(resp: Response, user: dict[str, Any]) -> Response:
    token = _SIGNER.dumps({"kullanici_id": user["kullanici_id"], "rol": user["rol"]})
    resp.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
        path="/",
    )
    return resp


# ----------------------------------------------------------------------------
# 1. AUTH ENDPOINTLERI (Madde 13)
# ----------------------------------------------------------------------------
async def api_me(request: Request) -> Response:
    return json_response({"ok": True, "user": get_current_user(request)})


async def api_login(request: Request) -> Response:
    body = await request.json()
    email = str(body.get("email", "")).strip().lower()
    sifre = str(body.get("sifre", ""))
    if not email or not sifre:
        return json_response({"ok": False, "error": "E-posta ve şifre zorunludur."}, 400)

    res = run_read(
        "SELECT kullanici_id, ad_soyad, email, sifre_hash, telefon, rol, kayit_tarihi "
        "FROM kullanicilar WHERE LOWER(email) = %s",
        (email,),
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 500)
    if not res["data"]:
        return json_response({"ok": False, "error": "E-posta veya şifre hatalı."}, 401)

    row = res["data"][0]
    if not hmac.compare_digest(row["sifre_hash"], hash_password(sifre)):
        return json_response({"ok": False, "error": "E-posta veya şifre hatalı."}, 401)

    user = {k: v for k, v in row.items() if k != "sifre_hash"}
    resp = json_response({"ok": True, "user": user})
    return set_session_cookie(resp, user)


async def api_register(request: Request) -> Response:
    body = await request.json()
    ad_soyad = str(body.get("ad_soyad", "")).strip()
    email = str(body.get("email", "")).strip().lower()
    telefon = str(body.get("telefon", "")).strip() or None
    sifre = str(body.get("sifre", ""))

    if not ad_soyad or not email or len(sifre) < 4:
        return json_response({"ok": False, "error": "Ad soyad, geçerli e-posta ve en az 4 karakterli şifre girin."}, 400)

    res = run_write(
        """
        INSERT INTO kullanicilar (ad_soyad, email, sifre_hash, telefon, rol)
        VALUES (%s, %s, %s, %s, 'user')
        RETURNING kullanici_id, ad_soyad, email, telefon, rol, kayit_tarihi
        """,
        (ad_soyad, email, hash_password(sifre), telefon),
        returning=True,
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 400)

    user = res["data"][0]
    resp = json_response({"ok": True, "user": user, "notices": res["notices"]}, 201)
    return set_session_cookie(resp, user)


async def api_logout(request: Request) -> Response:
    resp = json_response({"ok": True})
    resp.delete_cookie(SESSION_COOKIE, path="/")
    return resp


# ----------------------------------------------------------------------------
# 2. GENEL VERI & ARAMA ENDPOINTLERI (VIEW, INDEX, EXCEPT, Fonksiyon 2 & 3)
# ----------------------------------------------------------------------------
async def api_bootstrap(request: Request) -> Response:
    """Tum baslangic verilerini TEK havuz baglantisi uzerinden ~1-2 ms'de ceker."""
    token = request.cookies.get(SESSION_COOKIE)
    uid = None
    if token:
        try:
            uid = int(_SIGNER.loads(token).get("kullanici_id"))
        except (BadSignature, ValueError, TypeError):
            uid = None

    conn = None
    broken = False
    try:
        conn = get_connection()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            user = None
            if uid is not None:
                cur.execute(
                    "SELECT kullanici_id, ad_soyad, email, telefon, rol, kayit_tarihi "
                    "FROM kullanicilar WHERE kullanici_id = %s",
                    (uid,),
                )
                row = cur.fetchone()
                user = dict(row) if row else None

            # Barinaklar + Fonksiyon 3 (fn_sehir_barinak_doluluk)
            cur.execute(
                """
                SELECT b.barinak_id, b.ad, b.sehir, b.adres, b.kapasite,
                       b.mevcut_doluluk, b.toplam_sahiplendirme,
                       f.doluluk_yuzdesi, f.bekleyen_basvuru
                FROM barinaklar b
                LEFT JOIN fn_sehir_barinak_doluluk('Tumu') f ON f.barinak_id = b.barinak_id
                ORDER BY b.barinak_id
                """
            )
            barinaklar = [dict(r) for r in cur.fetchall()]

            # VIEW (Madde 6): vw_musait_hayvanlar_detay
            cur.execute("SELECT * FROM vw_musait_hayvanlar_detay ORDER BY hayvan_id DESC")
            musait_hayvanlar = [dict(r) for r in cur.fetchall()]

            # Tum hayvanlar
            cur.execute(
                """
                SELECT h.hayvan_id, h.mikrocip_no, h.ad, h.tur, h.cins, h.yas, h.cinsiyet,
                       h.saglik_durumu, h.asi_durumu, h.durum, h.barinak_id, h.giris_tarihi, h.foto_url,
                       b.ad AS barinak_adi, b.sehir,
                       (SELECT COUNT(*) FROM asi_kayitlari a WHERE a.hayvan_id = h.hayvan_id) AS toplam_asi_sayisi
                FROM hayvanlar h
                JOIN barinaklar b ON b.barinak_id = h.barinak_id
                ORDER BY h.giris_tarihi DESC, h.hayvan_id DESC
                """
            )
            hayvanlar = [dict(r) for r in cur.fetchall()]

            # EXCEPT (Madde 9)
            cur.execute(
                """
                SELECT hayvan_id FROM hayvanlar WHERE durum = 'Barinakta'
                EXCEPT
                SELECT hayvan_id FROM sahiplenme_basvurulari
                ORDER BY hayvan_id
                """
            )
            basvurusuz_ids = [r["hayvan_id"] for r in cur.fetchall()]

            cur.execute(
                """
                SELECT asi_id, hayvan_id, asi_adi, uygulama_tarihi, sonraki_tarih, veteriner_adi
                FROM asi_kayitlari
                ORDER BY uygulama_tarihi DESC, asi_id DESC
                """
            )
            asi_kayitlari = [dict(r) for r in cur.fetchall()]

            payload: dict[str, Any] = {
                "ok": True,
                "user": user,
                "barinaklar": barinaklar,
                "musait_hayvanlar": musait_hayvanlar,
                "hayvanlar": hayvanlar,
                "basvurusuz_ids": basvurusuz_ids,
                "asi_kayitlari": asi_kayitlari,
                "basvurularim": [],
            }

            if user:
                cur.execute(
                    """
                    SELECT basvuru_id, hayvan_id, kullanici_id, basvuru_tarihi,
                           basvuru_notu, durum, degerlendirme_tarihi
                    FROM sahiplenme_basvurulari
                    WHERE kullanici_id = %s
                    ORDER BY basvuru_tarihi DESC, basvuru_id DESC
                    """,
                    (user["kullanici_id"],),
                )
                payload["basvurularim"] = [dict(r) for r in cur.fetchall()]

                if user["rol"] == "admin":
                    cur.execute(
                        "SELECT kullanici_id, ad_soyad, email, telefon, rol, kayit_tarihi "
                        "FROM kullanicilar ORDER BY kullanici_id"
                    )
                    payload["kullanicilar"] = [dict(r) for r in cur.fetchall()]

                    cur.execute(
                        """
                        SELECT basvuru_id, hayvan_id, kullanici_id, basvuru_tarihi,
                               basvuru_notu, durum, degerlendirme_tarihi
                        FROM sahiplenme_basvurulari
                        ORDER BY basvuru_tarihi DESC, basvuru_id DESC
                        """
                    )
                    payload["sahiplenme_basvurulari"] = [dict(r) for r in cur.fetchall()]

                    cur.execute(
                        "SELECT log_id, olay_tipi, aciklama, olusturma_zamani "
                        "FROM sistem_loglari ORDER BY olusturma_zamani DESC, log_id DESC LIMIT 100"
                    )
                    payload["sistem_loglari"] = [dict(r) for r in cur.fetchall()]

        return json_response(payload)
    except psycopg2.Error as err:
        broken = conn is not None and conn.closed != 0
        if conn and not broken:
            conn.rollback()
        return json_response({"ok": False, "error": translate_pg_error(err)}, 500)
    except Exception as err:
        broken = True
        return json_response({"ok": False, "error": f"Bağlantı hatası: {err}"}, 500)
    finally:
        release_connection(conn, broken=broken)


async def api_hayvan_ara(request: Request) -> Response:
    """
    Madde 5 (parametreli arama), Madde 7 (INDEX: idx_hayvan_tur_durum & idx_hayvan_mikrocip),
    Madde 9 (EXCEPT), Madde 11 (fn_uygun_hayvan_ara) destekli canli arama ucu.
    """
    q = request.query_params
    tur = (q.get("tur") or "").strip()
    sehir = (q.get("sehir") or "").strip()
    cinsiyet = (q.get("cinsiyet") or "").strip()
    mikrocip = (q.get("mikrocip") or "").strip()
    min_yas = int(q.get("min_yas", "0") or 0)
    max_yas = int(q.get("max_yas", "30") or 30)
    sadece_basvurusuz = q.get("basvurusuz") == "1"
    sahipli_dahil = q.get("sahipli") == "1"

    # 1) Mikroçip no ile INDEX aramasi (idx_hayvan_mikrocip)
    if mikrocip:
        res = run_read(
            """
            SELECT h.*, b.ad AS barinak_adi, b.sehir
            FROM hayvanlar h
            JOIN barinaklar b ON b.barinak_id = h.barinak_id
            WHERE h.mikrocip_no = %s OR h.mikrocip_no ILIKE %s
            ORDER BY h.hayvan_id DESC
            """,
            (mikrocip, f"%{mikrocip}%"),
        )
        return json_response({"ok": res["ok"], "data": res["data"], "kaynak": "INDEX (idx_hayvan_mikrocip)", "error": res["error"]})

    # 2) EXCEPT sorgusu (Madde 9): Henuz hic basvuru almamis musait hayvanlar
    if sadece_basvurusuz:
        res = run_read(
            """
            WITH basvurusuz AS (
                SELECT hayvan_id FROM hayvanlar WHERE durum = 'Barinakta'
                EXCEPT
                SELECT hayvan_id FROM sahiplenme_basvurulari
            )
            SELECT h.*, b.ad AS barinak_adi, b.sehir
            FROM basvurusuz x
            JOIN hayvanlar h ON h.hayvan_id = x.hayvan_id
            JOIN barinaklar b ON b.barinak_id = h.barinak_id
            WHERE (%s = '' OR h.tur = %s)
              AND (%s = '' OR b.sehir = %s)
              AND (%s = '' OR h.cinsiyet = %s)
              AND h.yas BETWEEN %s AND %s
            ORDER BY h.giris_tarihi DESC, h.hayvan_id DESC
            """,
            (tur, tur, sehir, sehir, cinsiyet, cinsiyet, min_yas, max_yas),
        )
        return json_response({"ok": res["ok"], "data": res["data"], "kaynak": "EXCEPT", "error": res["error"]})

    # 3) Fonksiyon 2 (fn_uygun_hayvan_ara) + INDEX (idx_hayvan_tur_durum)
    if not sahipli_dahil:
        p_tur = tur if tur else "Tumu"
        res = run_read(
            """
            SELECT h.*, f.barinak_adi, f.sehir
            FROM fn_uygun_hayvan_ara(%s, %s) f
            JOIN hayvanlar h ON h.hayvan_id = f.hayvan_id
            WHERE (%s = '' OR f.sehir = %s)
              AND (%s = '' OR h.cinsiyet = %s)
              AND h.yas >= %s
            ORDER BY h.giris_tarihi DESC, h.hayvan_id DESC
            """,
            (p_tur, max_yas, sehir, sehir, cinsiyet, cinsiyet, min_yas),
        )
        return json_response({"ok": res["ok"], "data": res["data"], "kaynak": "fn_uygun_hayvan_ara + INDEX", "error": res["error"]})

    # 4) Sahiplenilenler dahil filtreleme
    res = run_read(
        """
        SELECT h.*, b.ad AS barinak_adi, b.sehir
        FROM hayvanlar h
        JOIN barinaklar b ON b.barinak_id = h.barinak_id
        WHERE (%s = '' OR h.tur = %s)
          AND (%s = '' OR b.sehir = %s)
          AND (%s = '' OR h.cinsiyet = %s)
          AND h.yas BETWEEN %s AND %s
        ORDER BY (h.durum = 'Barinakta') DESC, h.giris_tarihi DESC, h.hayvan_id DESC
        """,
        (tur, tur, sehir, sehir, cinsiyet, cinsiyet, min_yas, max_yas),
    )
    return json_response({"ok": res["ok"], "data": res["data"], "kaynak": "INDEX (idx_hayvan_tur_durum)", "error": res["error"]})


async def api_basvuru_sorgula(request: Request) -> Response:
    no_raw = (request.query_params.get("no") or "").strip()
    if not no_raw.isdigit():
        return json_response({"ok": False, "error": "Geçerli bir başvuru numarası girin."}, 400)
    res = run_read(
        """
        SELECT sb.basvuru_id, sb.hayvan_id, sb.basvuru_tarihi, sb.durum, sb.degerlendirme_tarihi,
               h.ad AS hayvan_adi, h.foto_url, b.ad AS barinak_adi, b.sehir
        FROM sahiplenme_basvurulari sb
        JOIN hayvanlar h ON h.hayvan_id = sb.hayvan_id
        JOIN barinaklar b ON b.barinak_id = h.barinak_id
        WHERE sb.basvuru_id = %s
        """,
        (int(no_raw),),
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 500)
    return json_response({"ok": True, "data": res["data"][0] if res["data"] else None})


# ----------------------------------------------------------------------------
# 3. ADAY BASVURU ISLEMLERI (Madde 4 INSERT/UPDATE/DELETE + Madde 8 SEQUENCE)
# ----------------------------------------------------------------------------
async def api_create_basvuru(request: Request) -> Response:
    user, err_resp = require_user(request)
    if err_resp:
        return err_resp

    body = await request.json()
    hayvan_id = int(body.get("hayvan_id", 0))
    basvuru_notu = str(body.get("basvuru_notu", "")).strip()
    if hayvan_id <= 0 or not basvuru_notu:
        return json_response({"ok": False, "error": "Hayvan ve başvuru notu zorunludur."}, 400)

    # Ayni kullanicinin ayni hayvana aktif basvurusu varsa engelle
    dup = run_read(
        """
        SELECT basvuru_id FROM sahiplenme_basvurulari
        WHERE hayvan_id = %s AND kullanici_id = %s AND durum = 'Beklemede'
        """,
        (hayvan_id, user["kullanici_id"]),
    )
    if dup["ok"] and dup["data"]:
        return json_response(
            {"ok": False, "error": f"Bu dost için zaten #{dup['data'][0]['basvuru_id']} numaralı bekleyen başvurunuz var."},
            400,
        )

    res = run_write(
        """
        INSERT INTO sahiplenme_basvurulari (hayvan_id, kullanici_id, basvuru_notu)
        VALUES (%s, %s, %s)
        RETURNING basvuru_id, hayvan_id, kullanici_id, basvuru_tarihi, basvuru_notu, durum
        """,
        (hayvan_id, user["kullanici_id"], basvuru_notu),
        returning=True,
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 400)
    return json_response({"ok": True, "data": res["data"][0], "notices": res["notices"]}, 201)


async def api_update_basvuru(request: Request) -> Response:
    user, err_resp = require_user(request)
    if err_resp:
        return err_resp

    basvuru_id = int(request.path_params["basvuru_id"])
    body = await request.json()
    yeni_not = str(body.get("basvuru_notu", "")).strip()
    if not yeni_not:
        return json_response({"ok": False, "error": "Başvuru notu boş olamaz."}, 400)

    res = run_write(
        """
        UPDATE sahiplenme_basvurulari
        SET basvuru_notu = %s
        WHERE basvuru_id = %s AND kullanici_id = %s AND durum = 'Beklemede'
        RETURNING basvuru_id, basvuru_notu
        """,
        (yeni_not, basvuru_id, user["kullanici_id"]),
        returning=True,
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 400)
    if not res["data"]:
        return json_response({"ok": False, "error": "Yalnızca size ait ve beklemedeki başvurular düzenlenebilir."}, 404)
    return json_response({"ok": True, "data": res["data"][0], "notices": res["notices"]})


async def api_delete_basvuru(request: Request) -> Response:
    user, err_resp = require_user(request)
    if err_resp:
        return err_resp

    basvuru_id = int(request.path_params["basvuru_id"])
    res = run_write(
        """
        DELETE FROM sahiplenme_basvurulari
        WHERE basvuru_id = %s AND kullanici_id = %s AND durum = 'Beklemede'
        RETURNING basvuru_id
        """,
        (basvuru_id, user["kullanici_id"]),
        returning=True,
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 400)
    if not res["data"]:
        return json_response({"ok": False, "error": "Yalnızca size ait ve beklemedeki başvurular iptal edilebilir."}, 404)
    return json_response({"ok": True, "data": res["data"][0], "notices": res["notices"]})


# ----------------------------------------------------------------------------
# 4. YONETICI ISLEMLERI (Triggers 1, 2, 3 + CRUD + Raporlar)
# ----------------------------------------------------------------------------
async def api_admin_basvuru_karar(request: Request) -> Response:
    """Trigger 1 (trg_basvuru_onayla) tetikler ve RAISE NOTICE mesaji dondurur."""
    _, err_resp = require_admin(request)
    if err_resp:
        return err_resp

    basvuru_id = int(request.path_params["basvuru_id"])
    body = await request.json()
    durum = str(body.get("durum", "")).strip()
    if durum not in ("Onaylandi", "Reddedildi"):
        return json_response({"ok": False, "error": "Geçersiz karar durumu."}, 400)

    res = run_write(
        """
        UPDATE sahiplenme_basvurulari
        SET durum = %s, degerlendirme_tarihi = CURRENT_TIMESTAMP
        WHERE basvuru_id = %s
        RETURNING basvuru_id, hayvan_id, durum, degerlendirme_tarihi
        """,
        (durum, basvuru_id),
        returning=True,
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 400)
    if not res["data"]:
        return json_response({"ok": False, "error": "Başvuru bulunamadı."}, 404)
    return json_response({"ok": True, "data": res["data"][0], "notices": res["notices"]})


async def api_admin_create_hayvan(request: Request) -> Response:
    """Madde 8 (seq_hayvan_id) + Trigger 2 (trg_hayvan_ekle_kapasite) tetikler."""
    _, err_resp = require_admin(request)
    if err_resp:
        return err_resp

    body = await request.json()
    mikrocip_no = str(body.get("mikrocip_no", "")).strip()
    ad = str(body.get("ad", "")).strip()
    tur = str(body.get("tur", "")).strip()
    cins = str(body.get("cins", "")).strip() or None
    yas = int(body.get("yas", 0))
    cinsiyet = str(body.get("cinsiyet", "D")).strip()
    saglik_durumu = str(body.get("saglik_durumu", "Saglikli")).strip()
    asi_durumu = str(body.get("asi_durumu", "Asisiz")).strip()
    durum = str(body.get("durum", "Barinakta")).strip()
    barinak_id = int(body.get("barinak_id", 0))
    foto_url = str(body.get("foto_url", "")).strip() or None

    if not mikrocip_no or not ad or not tur or barinak_id <= 0:
        return json_response({"ok": False, "error": "Ad, mikroçip, tür ve barınak zorunludur."}, 400)

    res = run_write(
        """
        INSERT INTO hayvanlar
            (mikrocip_no, ad, tur, cins, yas, cinsiyet, saglik_durumu, asi_durumu, durum, barinak_id, foto_url)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING hayvan_id, mikrocip_no, ad, tur, durum, barinak_id
        """,
        (mikrocip_no, ad, tur, cins, yas, cinsiyet, saglik_durumu, asi_durumu, durum, barinak_id, foto_url),
        returning=True,
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 400)
    return json_response({"ok": True, "data": res["data"][0], "notices": res["notices"]}, 201)


async def api_admin_update_hayvan(request: Request) -> Response:
    """Madde 4 (UPDATE) — Hayvan bilgilerini gunceller."""
    _, err_resp = require_admin(request)
    if err_resp:
        return err_resp

    hayvan_id = int(request.path_params["hayvan_id"])
    body = await request.json()
    res = run_write(
        """
        UPDATE hayvanlar
        SET ad = %s,
            tur = %s,
            cins = %s,
            yas = %s,
            cinsiyet = %s,
            saglik_durumu = %s,
            asi_durumu = %s,
            durum = %s,
            foto_url = %s
        WHERE hayvan_id = %s
        RETURNING hayvan_id, ad, saglik_durumu, asi_durumu, durum
        """,
        (
            str(body.get("ad", "")).strip(),
            str(body.get("tur", "")).strip(),
            str(body.get("cins", "")).strip() or None,
            int(body.get("yas", 0)),
            str(body.get("cinsiyet", "D")).strip(),
            str(body.get("saglik_durumu", "Saglikli")).strip(),
            str(body.get("asi_durumu", "Asisiz")).strip(),
            str(body.get("durum", "Barinakta")).strip(),
            str(body.get("foto_url", "")).strip() or None,
            hayvan_id,
        ),
        returning=True,
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 400)
    if not res["data"]:
        return json_response({"ok": False, "error": "Hayvan bulunamadı."}, 404)
    return json_response({"ok": True, "data": res["data"][0], "notices": res["notices"]})


async def api_admin_delete_hayvan(request: Request) -> Response:
    """Madde 4 (DELETE) + Madde 3 (ON DELETE RESTRICT / CASCADE testi)."""
    _, err_resp = require_admin(request)
    if err_resp:
        return err_resp

    hayvan_id = int(request.path_params["hayvan_id"])
    conn = None
    try:
        conn = get_connection()
        conn.notices.clear()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT hayvan_id, ad, durum, barinak_id FROM hayvanlar WHERE hayvan_id = %s", (hayvan_id,))
            row = cur.fetchone()
            if not row:
                return json_response({"ok": False, "error": "Hayvan bulunamadı."}, 404)

            cur.execute("DELETE FROM hayvanlar WHERE hayvan_id = %s", (hayvan_id,))
            if row["durum"] != "Sahiplenildi":
                cur.execute(
                    "UPDATE barinaklar SET mevcut_doluluk = GREATEST(0, mevcut_doluluk - 1) WHERE barinak_id = %s",
                    (row["barinak_id"],),
                )
        conn.commit()
        return json_response(
            {
                "ok": True,
                "data": {"hayvan_id": hayvan_id, "ad": row["ad"]},
                "notices": [f"{row['ad']} (#{hayvan_id}) kaydı silindi (bağlı aşı kayıtları ON DELETE CASCADE ile temizlendi)."],
            }
        )
    except psycopg2.Error as err:
        broken = conn is not None and conn.closed != 0
        if conn and not broken:
            conn.rollback()
        return json_response({"ok": False, "error": translate_pg_error(err)}, 400)
    finally:
        release_connection(conn, broken=False)


async def api_admin_create_asi(request: Request) -> Response:
    """Trigger 3 (trg_asi_ekle_durum_guncelle) tetikler ve RAISE NOTICE dondurur."""
    _, err_resp = require_admin(request)
    if err_resp:
        return err_resp

    body = await request.json()
    hayvan_id = int(body.get("hayvan_id", 0))
    asi_adi = str(body.get("asi_adi", "")).strip()
    uygulama_tarihi = str(body.get("uygulama_tarihi", "")).strip() or date.today().isoformat()
    sonraki_tarih = str(body.get("sonraki_tarih", "")).strip() or None
    veteriner_adi = str(body.get("veteriner_adi", "")).strip() or None

    if hayvan_id <= 0 or not asi_adi:
        return json_response({"ok": False, "error": "Hayvan ve aşı adı zorunludur."}, 400)

    res = run_write(
        """
        INSERT INTO asi_kayitlari (hayvan_id, asi_adi, uygulama_tarihi, sonraki_tarih, veteriner_adi)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING asi_id, hayvan_id, asi_adi, uygulama_tarihi, sonraki_tarih, veteriner_adi
        """,
        (hayvan_id, asi_adi, uygulama_tarihi, sonraki_tarih, veteriner_adi),
        returning=True,
    )
    if not res["ok"]:
        return json_response({"ok": False, "error": res["error"]}, 400)
    return json_response({"ok": True, "data": res["data"][0], "notices": res["notices"]}, 201)


async def api_admin_rapor_saglik(request: Request) -> Response:
    """Madde 11 — Fonksiyon 1 (RECORD + CURSOR): fn_barinak_saglik_ozeti(p_barinak_id)."""
    _, err_resp = require_admin(request)
    if err_resp:
        return err_resp

    barinak_id = int(request.query_params.get("barinak_id", "1") or 1)
    res = run_read("SELECT * FROM fn_barinak_saglik_ozeti(%s)", (barinak_id,))
    return json_response(res, 200 if res["ok"] else 500)


async def api_admin_rapor_doluluk(request: Request) -> Response:
    """Madde 11 — Fonksiyon 3: fn_sehir_barinak_doluluk(p_sehir)."""
    _, err_resp = require_admin(request)
    if err_resp:
        return err_resp

    sehir = (request.query_params.get("sehir") or "Tumu").strip() or "Tumu"
    res = run_read("SELECT * FROM fn_sehir_barinak_doluluk(%s)", (sehir,))
    return json_response(res, 200 if res["ok"] else 500)


async def api_admin_rapor_having(request: Request) -> Response:
    """Madde 10 — GROUP BY + Aggregate (COUNT, AVG, MIN, MAX) + HAVING."""
    _, err_resp = require_admin(request)
    if err_resp:
        return err_resp

    min_sayi = int(request.query_params.get("min_sayi", "1") or 1)
    res = run_read(
        """
        SELECT
            b.barinak_id,
            b.ad                 AS barinak_adi,
            b.sehir,
            COUNT(h.hayvan_id)   AS hayvan_sayisi,
            ROUND(AVG(h.yas), 1) AS ortalama_yas,
            MIN(h.yas)           AS en_genc,
            MAX(h.yas)           AS en_yasli
        FROM barinaklar b
        JOIN hayvanlar h ON b.barinak_id = h.barinak_id
        WHERE h.durum = 'Barinakta'
        GROUP BY b.barinak_id, b.ad, b.sehir
        HAVING COUNT(h.hayvan_id) >= %s
        ORDER BY hayvan_sayisi DESC, b.barinak_id ASC
        """,
        (min_sayi,),
    )
    return json_response(res, 200 if res["ok"] else 500)


routes = [
    Route("/api/me", api_me, methods=["GET"]),
    Route("/api/auth/login", api_login, methods=["POST"]),
    Route("/api/auth/register", api_register, methods=["POST"]),
    Route("/api/auth/logout", api_logout, methods=["POST"]),
    Route("/api/bootstrap", api_bootstrap, methods=["GET"]),
    Route("/api/hayvanlar/ara", api_hayvan_ara, methods=["GET"]),
    Route("/api/basvuru/sorgula", api_basvuru_sorgula, methods=["GET"]),
    Route("/api/basvurular", api_create_basvuru, methods=["POST"]),
    Route("/api/basvurular/{basvuru_id:int}", api_update_basvuru, methods=["PUT"]),
    Route("/api/basvurular/{basvuru_id:int}", api_delete_basvuru, methods=["DELETE"]),
    Route("/api/admin/basvurular/{basvuru_id:int}/karar", api_admin_basvuru_karar, methods=["POST"]),
    Route("/api/admin/hayvanlar", api_admin_create_hayvan, methods=["POST"]),
    Route("/api/admin/hayvanlar/{hayvan_id:int}", api_admin_update_hayvan, methods=["PUT"]),
    Route("/api/admin/hayvanlar/{hayvan_id:int}", api_admin_delete_hayvan, methods=["DELETE"]),
    Route("/api/admin/asilar", api_admin_create_asi, methods=["POST"]),
    Route("/api/admin/raporlar/saglik", api_admin_rapor_saglik, methods=["GET"]),
    Route("/api/admin/raporlar/doluluk", api_admin_rapor_doluluk, methods=["GET"]),
    Route("/api/admin/raporlar/having", api_admin_rapor_having, methods=["GET"]),
    Mount("/", app=StaticFiles(directory=str(WEB_DIR), html=True), name="static"),
]

app = Starlette(routes=routes)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
