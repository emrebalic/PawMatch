# PawMatch — 4 Kişilik Ekip İçin Nihai Proje Planı

> [!IMPORTANT]
> **Kesinleşen Proje Kararları**
> - **Ekip Yapısı:** 4 kişi → **2 kişi SQL + ER** (`SQL-1`, `SQL-2`) + **2 kişi Arayüz** (`UI-1`, `UI-2`)
> - **Teknoloji:** Python + **Streamlit** + `psycopg2-binary` + **PostgreSQL**
> - **Ortak Çalışma:** Herkes kendi bilgisayarında yerel PostgreSQL (`pawmatch` DB) + GitHub üzerinden ortak `.sql` dosyaları
> - **Veritabanı Kapsamı:** Dengeli **6 tablo** (her tabloda ≥ 10 kayıt)
> - **Roller:** 2 rol (**`admin`**, **`user`**) — gerçek giriş ve kayıt ekranı ile
> - **Trigger Senaryoları (3 adet):** Başvuru onayı + Hayvan ekleme kapasite kontrolü + Aşı eklenince aşı durumu güncelleme

---

## 1. İki Ekip Arası Sözleşme (Kilitli Yapı)

4 kişinin birbirini beklemeden ve çakışmadan çalışabilmesi için **aşağıdaki klasör, tablo, sütun ve fonksiyon imzaları en baştan kilitlenir.**

### Klasör & Dosya Sahipliği (Sıfır Merge Conflict)

```text
pawmatch/
├── .env.example                     # DB bağlantı şablonu (gerçek .env .gitignore'da!)
├── .gitignore
├── requirements.txt                 # streamlit, psycopg2-binary, python-dotenv, pandas
├── sql/
│   ├── 01_schema.sql                # [SQL-1] Tablolar, PK/FK, CHECK, ON DELETE, SEQUENCE, INDEX
│   ├── 02_seed_data.sql             # [SQL-1] Her tabloda >=10 tutarlı kayıt
│   ├── 03_views_functions_triggers.sql  # [SQL-2] View, 3 Fonksiyon, 3 Trigger
│   └── 04_test_queries.sql          # [SQL-2] EXCEPT, HAVING ve test senaryoları
├── app/
│   ├── db.py                        # [UI-1 + SQL-2 ortak kontrol] Bağlantı + conn.notices yakalama
│   ├── auth.py                      # [UI-1] Giriş & Kayıt (admin / user)
│   ├── main.py                      # [UI-1] Ana yönlendirme ve rol bazlı menü
│   └── views/
│       ├── user_panel.py            # [UI-1] Aday ekranları
│       ├── admin_panel.py           # [UI-2] Admin CRUD, Aşı & Başvuru Onay ekranları
│       └── reports_panel.py         # [UI-2] İstatistik, Fonksiyonlar, EXCEPT & Sistem Logları
└── docs/
    ├── er_diagram.png               # [SQL-1] ER Diyagramı
    └── screenshots/                 # [UI-1 & UI-2] Rapor ekran görüntüleri
```

> [!WARNING]
> **Önemli SQL Çalıştırma Sırası:**
> Herkes yerel veritabanını kurarken dosyaları **mutlaka sırayla** çalıştırmalıdır:
> 1. `01_schema.sql` → 2. `02_seed_data.sql` → 3. `03_views_functions_triggers.sql`
>
> *Neden?* Trigger'lar `03` numaralı dosyada oluştuğu için, `02_seed_data.sql` yüklenirken `mevcut_doluluk` sayıları iki kez artmaz. Teslimde tek `.sql` dosya oluştururken de bu sıra korunur.

---

## 2. Veritabanı Şeması ve ER Diyagramı (6 Tablo)

```mermaid
erDiagram
    BARINAKLAR ||--o{ HAYVANLAR : "barindirir (ON DELETE RESTRICT)"
    HAYVANLAR ||--o{ ASI_KAYITLARI : "sahiptir (ON DELETE CASCADE)"
    HAYVANLAR ||--o{ SAHIPLENME_BASVURULARI : "basvurulur (ON DELETE RESTRICT)"
    KULLANICILAR ||--o{ SAHIPLENME_BASVURULARI : "basvurur (ON DELETE CASCADE)"

    BARINAKLAR {
        int barinak_id PK
        varchar ad
        varchar sehir
        text adres
        int kapasite "CHECK > 0"
        int mevcut_doluluk "CHECK 0..kapasite"
        int toplam_sahiplendirme "CHECK >= 0"
    }

    KULLANICILAR {
        int kullanici_id PK
        varchar ad_soyad
        varchar email UK
        varchar sifre_hash
        varchar telefon
        varchar rol "admin | user"
        date kayit_tarihi
    }

    HAYVANLAR {
        int hayvan_id PK "seq_hayvan_id"
        varchar mikrocip_no UK "INDEX"
        varchar ad
        varchar tur "INDEX (tur, durum)"
        varchar cins
        int yas "CHECK 0..30"
        char cinsiyet "E | D"
        varchar saglik_durumu "Saglikli | Tedavide | Ozel Bakim"
        varchar asi_durumu "Tam | Eksik | Asisiz"
        varchar durum "Barinakta | Sahiplenildi | Tedavide"
        int barinak_id FK
        date giris_tarihi
        varchar foto_url "opsiyonel gorsel URL"
    }

    ASI_KAYITLARI {
        int asi_id PK
        int hayvan_id FK
        varchar asi_adi
        date uygulama_tarihi
        date sonraki_tarih
        varchar veteriner_adi
    }

    SAHIPLENME_BASVURULARI {
        int basvuru_id PK "seq_basvuru_id"
        int hayvan_id FK
        int kullanici_id FK
        timestamp basvuru_tarihi
        text basvuru_notu
        varchar durum "Beklemede | Onaylandi | Reddedildi"
        timestamp degerlendirme_tarihi
    }

    SISTEM_LOGLARI {
        int log_id PK
        varchar olay_tipi
        text aciklama
        timestamp olusturma_zamani
    }
```

### Hedef Kayıt Sayıları (`02_seed_data.sql` — Her Tabloda ≥ 10 Kayıt)
| Tablo | Minimum Kayıt | Not |
| :--- | :---: | :--- |
| `barinaklar` | **10** | Farklı şehir/ilçeler; en az 1 barınak kapasite sınırına yakın olsun (Trigger 2 testi için!) |
| `kullanicilar` | **12** | 2 `admin`, 10 `user` (şifreler SHA-256 hash veya net standartla) |
| `hayvanlar` | **20** | Kedi, Köpek, Tavşan, Kuş; `mevcut_doluluk` sayılarıyla birebir tutarlı! |
| `asi_kayitlari` | **20** | Bazı hayvanların 0, bazılarının 1, bazılarının 2+ aşısı olsun (Trigger 3 testi için!) |
| `sahiplenme_basvurulari` | **12** | Beklemede, Onaylandi, Reddedildi; aynı hayvana 2 bekleyen başvuru olsun (Trigger 1 testi için!) |
| `sistem_loglari` | **10** | Başlangıç sistem olay kayıtları |

---

## 3. 13 Zorunlu Maddenin Kilitli SQL Tasarımı

### Temel Yapılar (`01_schema.sql` — SQL-1)
- **Madde 1 & 2:** 6 tablo, her tabloda ≥ 10 kayıt, tüm PK ve FK tanımları.
- **Madde 3 (Silme + Sayı Kısıtı):**
  - *Silme kısıtı:* `hayvanlar.barinak_id → ON DELETE RESTRICT`, `sahiplenme_basvurulari.hayvan_id → ON DELETE RESTRICT`, `asi_kayitlari.hayvan_id → ON DELETE CASCADE`.
  - *Sayı kısıtı:* `CHECK (yas >= 0 AND yas <= 30)`, `CHECK (kapasite > 0)`, `CHECK (mevcut_doluluk >= 0 AND mevcut_doluluk <= kapasite)`.
- **Madde 7 (`INDEX`):**
  - `CREATE INDEX idx_hayvan_tur_durum ON hayvanlar (tur, durum);`
  - `CREATE INDEX idx_hayvan_mikrocip ON hayvanlar (mikrocip_no);`
  - Arayüzdeki tür + durum araması ve mikroçip araması doğrudan bu indeks sütunlarını `WHERE` içinde kullanır.
- **Madde 8 (`SEQUENCE`):**
  - `CREATE SEQUENCE seq_hayvan_id START 101 INCREMENT 1;`
  - `CREATE SEQUENCE seq_basvuru_id START 1001 INCREMENT 1;`
  - Arayüzden yeni hayvan / başvuru eklenirken `nextval('seq_hayvan_id')` ve `nextval('seq_basvuru_id')` otomatik atanır.

### View, Küme ve Aggregate Sorgular (`03` & `04` — SQL-2)
- **Madde 6 (`VIEW`):** `vw_musait_hayvanlar_detay` — `durum = 'Barinakta'` olan hayvanları barınak adı, şehri ve toplam aşı sayısıyla birleştirir. (User paneli ana listesi bu view'dan okur!)
- **Madde 9 (`EXCEPT` + Bonus `INTERSECT`):**
  - **`EXCEPT`:** *"İlgi Bekleyen Hayvanlar"* — Barınakta müsait olup henüz hiç sahiplenme başvurusu almamış hayvanlar.
  - **`INTERSECT` (Bonus):** Aşısı `'Tam'` olup aynı zamanda barınakta sahiplenmeye hazır olan hayvanlar.
- **Madde 10 (Aggregate + `HAVING`):**
  - Barınak/tür bazlı `COUNT`, `AVG(yas)`, `MIN(yas)`, `MAX(yas)` hesaplayıp arayüzden girilen minimum hayvan sayısına göre `HAVING COUNT(h.hayvan_id) >= %s` ile filtreleyen istatistik sorgusu.

### 3 Parametreli SQL Fonksiyonu (Madde 11 — SQL-2)
Arayüz ekibinin doğrudan çağıracağı kilitli fonksiyon imzaları:

1. **`fn_barinak_saglik_ozeti(p_barinak_id INT)`** *(**`RECORD` + `CURSOR`** kullanımı burada!)*
   - **Dönüş:** `TABLE(hayvan_id INT, hayvan_adi VARCHAR, tur VARCHAR, asi_durumu VARCHAR, saglik_durumu VARCHAR, oncelik_etiketi VARCHAR)`
   - **Mantık:** Verilen barınaktaki hayvanları açık `CURSOR` ile dolaşır, her satırı `RECORD` değişkenine `FETCH` eder; aşı ve sağlık durumuna göre `'Acil Asi Gerekli'`, `'Tedavi Takibinde'` veya `'Sahiplendirmeye Hazir'` etiketi üreterek satır satır döndürür.
2. **`fn_uygun_hayvan_ara(p_tur VARCHAR, p_max_yas INT)`**
   - **Dönüş:** `TABLE(hayvan_id INT, mikrocip_no VARCHAR, ad VARCHAR, tur VARCHAR, cins VARCHAR, yas INT, asi_durumu VARCHAR, barinak_adi VARCHAR, sehir VARCHAR)`
   - **Mantık:** Adayın seçtiği tür (veya `'Tumu'`) ve maksimum yaşa göre müsait hayvanları filtreler.
3. **`fn_sehir_barinak_doluluk(p_sehir VARCHAR)`**
   - **Dönüş:** `TABLE(barinak_id INT, barinak_adi VARCHAR, kapasite INT, mevcut_doluluk INT, doluluk_yuzdesi NUMERIC, toplam_sahiplendirme INT, bekleyen_basvuru BIGINT)`
   - **Mantık:** Seçilen şehirdeki barınakların doluluk yüzdesini ve başvuru/sahiplendirme performansını hesaplar.

### 3 Trigger + Arayüze Bildirim (Madde 12 — SQL-2)
*(Zorunlu sayı 2; 3 mantıklı senaryonun hepsi `RAISE NOTICE` döndürür ve `sistem_loglari` tablosuna yazar!)*

1. **`trg_basvuru_onayla`** — `AFTER UPDATE OF durum ON sahiplenme_basvurulari`
   - Tetikleme: Admin bir başvuruyu `'Onaylandi'` yaptığında.
   - Aksiyon: Hayvanın `durum`unu `'Sahiplenildi'` yapar; barınağın `mevcut_doluluk` değerini `-1`, `toplam_sahiplendirme` değerini `+1` günceller; aynı hayvana ait diğer `'Beklemede'` başvuruları `'Reddedildi'` yapar; `sistem_loglari`'na yazar.
   - Mesaj: `RAISE NOTICE 'Trigger calisti (Basvuru Onay): Hayvan sahiplenildi, barinak dolulugu ve istatistikler guncellendi, diger bekleyen basvurular reddedildi.';`
2. **`trg_hayvan_ekle_kapasite`** — `BEFORE INSERT ON hayvanlar`
   - Tetikleme: Admin yeni hayvan eklediğinde.
   - Aksiyon: Barınağın `mevcut_doluluk >= kapasite` ise `RAISE EXCEPTION 'Barinak kapasitesi dolu! Yeni hayvan eklenemez.';` fırlatır; yer varsa `barinaklar.mevcut_doluluk` değerini `+1` artırır ve log atar.
   - Mesaj: `RAISE NOTICE 'Trigger calisti (Kapasite Kontrol): Hayvan eklendi, barinak yeni dolulugu: %/%', v_yeni_doluluk, v_kapasite;`
3. **`trg_asi_ekle_durum_guncelle`** — `AFTER INSERT ON asi_kayitlari`
   - Tetikleme: Admin bir hayvana yeni aşı kaydı eklediğinde.
   - Aksiyon: Hayvanın toplam aşı sayısını kontrol eder; 2 veya daha fazla aşısı olduysa `hayvanlar.asi_durumu = 'Tam'`, 1 aşısı varsa `'Eksik'` olarak otomatik günceller ve log atar.
   - Mesaj: `RAISE NOTICE 'Trigger calisti (Asi Takibi): Hayvanin asi durumu otomatik olarak % olarak guncellendi.', v_yeni_durum;`

> [!TIP]
> **Arayüzde Trigger Mesajı Gösterimi (`app/db.py`):**
> `psycopg2` bağlantısında sorguyu çalıştırmadan önce `conn.notices.clear()` yapın, `commit()` sonrasında `list(conn.notices)` döndürün. Streamlit tarafında dönen her mesajı `st.info(msg)` veya `st.toast(msg)` ile doğrudan ekrana basın!

---

## 4. 4 Kişilik Detaylı İş Bölümü

| Rol | Sorumlu Alanlar | Teslim Edeceği Dosyalar |
| :--- | :--- | :--- |
| **SQL-1** *(Şema, Veri & ER)* | 6 tablo, PK/FK, `ON DELETE`, `CHECK`, `SEQUENCE`, `INDEX`, her tabloda ≥10 tutarlı veri, ER diyagramı | `sql/01_schema.sql`, `sql/02_seed_data.sql`, `docs/er_diagram.png` |
| **SQL-2** *(Fonksiyon, Trigger & Sorgu)* | `VIEW`, `EXCEPT`/`INTERSECT`, `HAVING`, 3 SQL fonksiyonu (`RECORD`+`CURSOR` dahil), 3 trigger (`RAISE NOTICE`), test sorguları | `sql/03_views_functions_triggers.sql`, `sql/04_test_queries.sql` |
| **UI-1** *(Altyapı, Auth & User Paneli)* | `db.py` (bağlantı + `notices` yakalama), `auth.py` (gerçek giriş/kayıt), `main.py` (rol bazlı yönlendirme), Aday/User ekranları (hayvan arama/filtreleme, başvuru yapma/güncelleme/iptal etme, ilgi bekleyenler) | `app/db.py`, `app/auth.py`, `app/main.py`, `app/views/user_panel.py` |
| **UI-2** *(Admin Paneli & Rapor/Grafik)* | Admin ekranları (hayvan ekle/güncelle/sil, aşı ekle, başvuru onayla/reddet + trigger bildirimleri), İstatistik & Rapor ekranları (3 SQL fonksiyonu arayüzü, `HAVING` raporu, `sistem_loglari`) | `app/views/admin_panel.py`, `app/views/reports_panel.py` |

---

## 5. Bugünkü Saatlik Sprint Planı (12:45 – 21:00)

```mermaid
flowchart LR
    P1["12:45-13:30\nRepo, .env &\nSözleşme Kilidi"] --> P2["13:30-15:00\nŞema + Veri &\nUI İskeletleri"]
    P2 --> P3["15:00-15:30\nDB Senkronizasyon\n(Herkes Yükler)"]
    P3 --> P4["15:30-18:00\nFonksiyon/Trigger &\nGerçek DB Bağlantısı"]
    P4 --> P5["18:00-19:45\nTam Entegrasyon &\nTrigger/Kısıt Testleri"]
    P5 --> P6["19:45-21:00\n13 Madde Denetimi &\nTek .sql Birleştirme"]
```

### Faz 1: Kurulum ve Sözleşme Kilidi (12:45 – 13:30) — *4 Kişi Birlikte*
- [ ] GitHub reposunu açın, `.gitignore` (`.env`, `__pycache__/`, `.venv/`) ve `requirements.txt` ekleyin.
- [ ] Herkes kendi bilgisayarında PostgreSQL'de boş `pawmatch` veritabanı açsın ve `.env` dosyasına kendi şifresini yazsın.
- [ ] Python sanal ortamı (`.venv`) + `pip install -r requirements.txt` tüm bilgisayarlarda doğrulansın.
- [ ] Yukarıdaki tablo/sütun adları ve 3 fonksiyon imzası üzerinde el sıkışın.

### Faz 2: Paralel Temel İnşa (13:30 – 15:00)
- **SQL-1:** `01_schema.sql` ve `02_seed_data.sql` dosyalarını bitirir, yerel `pawmatch` DB'de sıfırdan hatasız çalıştırıp push eder.
- **SQL-2:** `03_views_functions_triggers.sql` içinde `VIEW` + 3 fonksiyon + 3 trigger taslaklarını yazar (SQL-1'in push'unu beklemeden kilitli şemaya göre kodlar).
- **UI-1:** `app/db.py`, `app/auth.py` (kayıt ol + giriş yap) ve `app/main.py` (rol bazlı menü) iskeletini kurar.
- **UI-2:** `admin_panel.py` ve `reports_panel.py` ekran düzenlerini (formlar, sekmeler, metrik kartları) hazırlar.

### Faz 3: İlk Senkronizasyon (15:00 – 15:30) — *4 Kişi Birlikte*
- [ ] Herkes `git pull` alır.
- [ ] Tüm ekip `01_schema.sql` ve `02_seed_data.sql` dosyalarını kendi pgAdmin'inde çalıştırır → 6 tablo ve ≥10 kayıt doğrulanır.
- [ ] UI-1'in `db.py` + `auth.py` giriş/kayıt akışı gerçek DB'ye karşı test edilir.

### Faz 4: 65 Puanlık Çekirdek & Ekran Bağlantıları (15:30 – 18:00)
- **SQL-2:** `03_views_functions_triggers.sql` ve `04_test_queries.sql` dosyalarını kendi DB'sinde tek tek test edip push eder.
- **SQL-1:** ER diyagramını (`dbdiagram.io` / `draw.io`) çizer; SQL-2 push ettikçe tüm fonksiyon & trigger'ları pgAdmin'de bağımsız test eder ve rapor için SQL kod bloklarını toplamaya başlar.
- **UI-1:** `user_panel.py` tamamlanır (View üzerinden hayvan listesi, Index sütunlarından arama, `fn_uygun_hayvan_ara`, `EXCEPT` ile ilgi bekleyenler, başvuru INSERT/UPDATE/DELETE).
- **UI-2:** `admin_panel.py` ve `reports_panel.py` tamamlanır (Hayvan INSERT/UPDATE/DELETE, Aşı INSERT, Başvuru Onay/Red, `HAVING` raporu, `fn_barinak_saglik_ozeti`, `fn_sehir_barinak_doluluk`, `sistem_loglari`).

### Faz 5: Entegrasyon & Trigger/Kısıt Testleri (18:00 – 19:45) — *4 Kişi Birlikte*
- [ ] Herkes `03_views_functions_triggers.sql` dosyasını yerel DB'sine yükler.
- [ ] Arayüzden 3 trigger'ın da tetiklendiği ve `RAISE NOTICE` mesajlarının ekranda net göründüğü doğrulanır:
  1. Dolu barınağa hayvan ekle → Kapasite hatası görünmeli; boş barınağa ekle → Trigger 2 `NOTICE` görünmeli.
  2. Hayvana aşı ekle → Trigger 3 `NOTICE` görünmeli ve hayvanın `asi_durumu` güncellenmeli.
  3. Admin başvuruyu onayla → Trigger 1 `NOTICE` görünmeli, hayvan `'Sahiplenildi'` olmalı, doluluk `-1`, toplam sahiplendirme `+1` olmalı ve diğer bekleyen başvurular reddedilmeli.
- [ ] Kısıt testleri: Başvurusu olan hayvanı silme (`ON DELETE RESTRICT`), yaşı `-5` girme (`CHECK`) → kullanıcı dostu uyarı görünmeli.

### Faz 6: Akşam Kapanışı & 13 Madde Denetimi (19:45 – 21:00)
- [ ] Tüm dosyalar birleştirilip tek parça `sql/pawmatch_full.sql` oluşturulur ve sıfır bir veritabanında baştan sona çalıştırılıp test edilir.
- [ ] Duyurudaki 13 madde tek tek arayüzden çalıştırılarak kontrol edilir.

---

## 6. Rapor ve 15 Dakikalık Zoom Sunumu Bölüşümü (Teslim: 3 Ocak 2027)

- **Rapor Hazırlığı (PDF):**
  - **SQL-1:** ER diyagramı + tablo ekran görüntüleri + Madde 1, 2, 3, 7, 8 SQL blokları.
  - **SQL-2:** Madde 6, 9, 10, 11, 12 SQL kod blokları + `EXPLAIN` / test çıktıları.
  - **UI-1 & UI-2:** Madde 4, 5, 13 açıklamaları ve tüm arayüz/trigger bildirim ekran görüntüleri.
- **15 Dakikalık Zoom Sunumu (4 Kişi):**
  - **SQL-1 (3 dk):** ER diyagramı, 6 tablo, PK/FK, `ON DELETE` & `CHECK` kısıtları, `SEQUENCE` & `INDEX`.
  - **SQL-2 (4 dk):** `VIEW`, `EXCEPT`, `HAVING`, 3 SQL fonksiyonu (`RECORD` + `CURSOR` vurgusu) ve 3 trigger mimarisi.
  - **UI-1 (4 dk):** Canlı demo — Gerçek kayıt/giriş (`user`), müsait hayvan arama, ilgi bekleyenler (`EXCEPT`), başvuru oluşturma/güncelleme/iptal.
  - **UI-2 (4 dk):** Canlı demo — `admin` girişi, hayvan ekleme + aşı ekleme + başvuru onaylama sırasında canlı trigger mesajları, doluluk değişimi ve istatistik/rapor ekranları.
