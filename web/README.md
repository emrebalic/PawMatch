# PawMatch Web Arayüzü + PostgreSQL API Entegrasyonu

**Entegrasyon & Açıklama:** İlke Asan  
**Branch:** `ui/pawmatch-web`

Bu klasör (`web/`) ve arka uç köprüsü (`backend/server.py`), özel HTML/CSS/JS tabanlı **PawMatch** arayüzünü görsel tasarımı %100 korunarak doğrudan yerel **PostgreSQL (`pawmatch`)** veritabanına bağlar.

## Nasıl Çalıştırılır?
1. PostgreSQL üzerinde sırasıyla `sql/01_schema.sql`, `sql/02_seed_data.sql` ve `sql/03_views_functions_triggers.sql` dosyalarını çalıştırın.
2. Kök klasörde `.env` dosyasını oluşturup `DB_PASSWORD` alanına kendi PostgreSQL şifrenizi yazın.
3. Bağımlılıkları kurup sunucuyu başlatın:
   ```bash
   pip install -r requirements.txt
   python backend/server.py
   ```
4. Tarayıcıda açın: `http://127.0.0.1:8000`

## Demo Hesaplar
- **Sahiplenme Adayı (`user`):** `user@pawmatch.com` / `123456`
- **Barınak Yöneticisi (`admin`):** `admin@pawmatch.com` / `admin123`

## Karşılanan Proje Maddeleri (13 / 13)
- **Madde 1–3:** 6 tablo (her biri ≥10 kayıt), PK/FK, `ON DELETE RESTRICT` / `CASCADE` ve `CHECK` kısıtları (`sql/01_schema.sql`, `sql/02_seed_data.sql`).
- **Madde 4 (CRUD):** Yeni başvuru/hayvan/aşı (`INSERT`), başvuru notu & hayvan güncelleme (`UPDATE`), başvuru iptal & hayvan silme (`DELETE`).
- **Madde 5 & 7 (INDEX Arama):** Tür/durum ve mikroçip no ile `idx_hayvan_tur_durum` / `idx_hayvan_mikrocip` üzerinden canlı arama.
- **Madde 6 (VIEW):** `vw_musait_hayvanlar_detay` üzerinden vitrin listeleme.
- **Madde 8 (SEQUENCE):** `seq_hayvan_id` ve `seq_basvuru_id` ile otomatik ID ataması.
- **Madde 9 (`EXCEPT`):** `hayvanlar.html` üzerinde *"İlgi bekleyenler (Başvurusuz)"* filtresi.
- **Madde 10 (`HAVING`):** `yonetim.html#raporlar` üzerinde dinamik `GROUP BY ... HAVING COUNT(*) >= X` raporu.
- **Madde 11 (3 Fonksiyon):** `fn_barinak_saglik_ozeti` (`RECORD + CURSOR`), `fn_uygun_hayvan_ara`, `fn_sehir_barinak_doluluk`.
- **Madde 12 (3 Trigger + `RAISE NOTICE`):** Başvuru onayı (`trg_basvuru_onayla`), kapasite kontrolü (`trg_hayvan_ekle_kapasite`), aşı ekleme (`trg_asi_ekle_durum_guncelle`) — gerçek PostgreSQL `RAISE NOTICE` mesajları bildirim olarak gösterilir ve `sistem_loglari`'na kaydedilir.
- **Madde 13 (2 Rol):** İmzalı oturum çereziyle `admin` ve `user` yetki ayrımı (`user` yönetim paneline erişemez).
