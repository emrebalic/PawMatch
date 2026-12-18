# PawMatch — Hayvan Barınağı Sahiplendirme Sistemi

Veritabanı Laboratuvarı Projesi (**PostgreSQL + Python + Streamlit**).

---

## Hızlı Kurulum (Tüm Ekip Üyeleri İçin)

### 1. Veritabanını Oluştur ve SQL Dosyalarını Sırayla Yükle
1. pgAdmin 4'te `pawmatch` adında boş bir veritabanı oluşturun.
2. Query Tool ile `sql/` klasöründeki dosyaları **mutlaka şu sırayla** çalıştırın:
   1. `sql/01_schema.sql` *(Tablolar, PK/FK, CHECK, ON DELETE, SEQUENCE, INDEX)*
   2. `sql/02_seed_data.sql` *(Her tabloda ≥10 tutarlı başlangıç kaydı)*
   3. `sql/03_views_functions_triggers.sql` *(View, 3 Fonksiyon, 3 Trigger)*

> **Önemli:** Trigger'lar `03` numaralı dosyada oluştuğu için önce `02_seed_data.sql`, sonra `03_views_functions_triggers.sql` çalıştırılmalıdır.

### 2. Ortam Dosyasını Hazırla (`.env`)
1. `.env.example` dosyasını kopyalayıp aynı klasörde `.env` olarak kaydedin.
2. `DB_PASSWORD` alanına kendi yerel PostgreSQL şifrenizi yazın.

### 3. Python Ortamını Kur ve Uygulamayı Başlat
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app/main.py
```

---

## Ekip Dosya Sahipliği (Sıfır Çakışma Kuralları)

| Rol | Sorumlu Olduğu Dosyalar |
| :--- | :--- |
| **SQL-1** | `sql/01_schema.sql`, `sql/02_seed_data.sql`, `docs/er_diagram.png` |
| **SQL-2** | `sql/03_views_functions_triggers.sql`, `sql/04_test_queries.sql` |
| **UI-1** | `app/db.py`, `app/auth.py`, `app/main.py`, `app/views/user_panel.py` |
| **UI-2** | `app/views/admin_panel.py`, `app/views/reports_panel.py` |

Detaylı entegrasyon sözleşmesi ve tasarım kuralları için `docs/` klasöründeki belgelere bakın:
- `docs/PROJE_PLANI.md`
- `docs/ARAYUZ_EKIBI_SARTNAMESI.md`
