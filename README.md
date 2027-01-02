# PawMatch — Hayvan Barınağı Sahiplendirme Sistemi

YTÜ Veritabanı Yönetimi Laboratuvarı Projesi (**PostgreSQL + Python + HTML/CSS/JS**).

---

## Proje Yapısı

```text
pawmatch/
├── sql/
│   ├── 01_schema.sql                   # 6 tablo, PK/FK, CHECK, ON DELETE, 2 SEQUENCE, 2 INDEX
│   ├── 02_seed_data.sql                # Her tabloda >=10 tutarlı örnek kayıt
│   ├── 03_views_functions_triggers.sql # 1 VIEW, 3 Fonksiyon (RECORD+CURSOR dahil), 3 Trigger
│   └── 04_test_queries.sql             # Doğrulama ve rapor sorguları
├── backend/
│   └── server.py                       # PostgreSQL API köprüsü + statik web sunucusu (Starlette/Uvicorn)
├── web/                                # PawMatch çok sayfalı web arayüzü (HTML / CSS / JS)
├── .env.example                        # Veritabanı bağlantı ayarları şablonu
└── requirements.txt                    # Python bağımlılıkları
```

---

## Kurulum ve Çalıştırma

### 1. PostgreSQL Veritabanını Kurun
1. pgAdmin 4'te `pawmatch` adında boş bir veritabanı oluşturun.
2. Query Tool üzerinden `sql/` dosyalarını **şu sırayla** çalıştırın:
   1. `sql/01_schema.sql`
   2. `sql/02_seed_data.sql`
   3. `sql/03_views_functions_triggers.sql`

> **Not:** Trigger'lar `03` numaralı dosyada oluşturulduğu için `02_seed_data.sql` mutlaka `03`'ten önce çalıştırılmalıdır.

### 2. Ortam Dosyasını Hazırlayın (`.env`)
1. `.env.example` dosyasını kopyalayıp aynı klasörde `.env` adıyla kaydedin.
2. `DB_PASSWORD` alanına yerel PostgreSQL (`postgres`) şifrenizi yazın.

### 3. Bağımlılıkları Kurun ve Uygulamayı Başlatın
```powershell
pip install -r requirements.txt
py backend/server.py
```
Tarayıcıda açın: **http://127.0.0.1:8000**

---

## Demo Giriş Bilgileri

| Rol | E-posta | Şifre | Erişim |
| :--- | :--- | :--- | :--- |
| **Barınak Yöneticisi (`admin`)** | `admin@pawmatch.com` | `admin123` | Yönetim paneli, başvuru onay/red, hayvan/aşı CRUD, SQL raporları ve sistem logları |
| **Sahiplenme Adayı (`user`)** | `user@pawmatch.com` | `123456` | Hayvan vitrini, filtreleme, ilgi bekleyenler (`EXCEPT`), başvuru oluşturma/düzenleme/iptal |

---

## Karşılanan Proje Gereksinimleri (13 / 13)
1. **6 Tablo (≥10 kayıt):** `barinaklar` (10), `kullanicilar` (12), `hayvanlar` (20), `asi_kayitlari` (27), `sahiplenme_basvurulari` (14), `sistem_loglari` (10).
2. **Primary Key & Foreign Key:** Tüm tablolarda `CONSTRAINT pk_...` ve `fk_...`.
3. **Silme & Sayı Kısıtları:** `ON DELETE RESTRICT`, `ON DELETE CASCADE` ve `CHECK` (`yas 0..30`, `kapasite > 0`, `mevcut_doluluk 0..kapasite`).
4. **Arayüz CRUD:** Yeni başvuru/hayvan/aşı (`INSERT`), not/hayvan güncelleme (`UPDATE`), başvuru iptal & hayvan silme (`DELETE`).
5. **Parametreli Arama:** Tür, şehir, yaş, cinsiyet ve mikroçip no ile canlı filtreleme.
6. **VIEW:** `vw_musait_hayvanlar_detay` arayüzden çağrılır.
7. **INDEX:** `idx_hayvan_tur_durum` ve `idx_hayvan_mikrocip` arayüz aramalarında kullanılır.
8. **SEQUENCE:** `seq_hayvan_id` (101+) ve `seq_basvuru_id` (1001+) kayıt eklerken otomatik ID atar.
9. **Küme İşlemi (`EXCEPT`):** *"İlgi bekleyenler (Başvurusuz)"* filtresi `EXCEPT` sorgusunu çalıştırır.
10. **Aggregate + `HAVING`:** Yönetim → Raporlar ekranında dinamik `GROUP BY ... HAVING COUNT(*) >= X`.
11. **3 SQL Fonksiyonu:** `fn_barinak_saglik_ozeti` (**`RECORD` + `CURSOR`**), `fn_uygun_hayvan_ara`, `fn_sehir_barinak_doluluk`.
12. **3 Trigger + `RAISE NOTICE`:** `trg_basvuru_onayla`, `trg_hayvan_ekle_kapasite`, `trg_asi_ekle_durum_guncelle` (bildirimler ekranda gösterilir ve `sistem_loglari`'na işlenir).
13. **2 Kullanıcı Rolü:** Oturum bazlı `admin` ve `user` yetki ayrımı.
