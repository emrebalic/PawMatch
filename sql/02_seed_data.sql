-- ============================================================================
-- DOSYA:   sql/02_seed_data.sql
-- SORUMLU: SQL-1 (Veritabani Mimari)
-- CALISMA SIRASI: 2 / 3  (01_schema.sql'den SONRA, 03'ten ONCE calistirilir!)
-- ============================================================================
-- BU DOSYADA NELER YAPILACAK?
--   Proje duyurusundaki Madde 1 geregi HER TABLODA EN AZ 10 KAYIT bulunmalidir!
--   Bu dosya 6 tablonun tamamina gercekci, tutarli Turkce test verisi ekler.
--
-- HEDEF KAYIT SAYILARI VE TEST SENARYOSU IPUCLARI:
--   1. barinaklar (>= 10 kayit):
--      - Farkli sehirlerde (Istanbul, Ankara, Izmir vb.) barinaklar olsun.
--      - En az 1 barinagin mevcut_doluluk degeri kapasitesine ESIT olsun
--        (Trigger 2 kapasite engeli testinde kullanilacak!).
--      - Diger barinaklarin mevcut_doluluk ve toplam_sahiplendirme degerleri,
--        hayvanlar ve sahiplenme_basvurulari tablolariyla BIREBIR TUTARLI olsun!
--   2. kullanicilar (>= 12 kayit):
--      - En az 2 'admin', 10 'user' olsun.
--      - sifre_hash degerleri Python hashlib.sha256 ile uyumlu olsun
--        (Ornek: '123456' -> '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92').
--   3. hayvanlar (>= 20 kayit):
--      - Kedi, Kopek, Tavsan, Kus gibi cesitli turler; farkli yas ve asi durumlari.
--      - durum = 'Barinakta', 'Sahiplenildi', 'Tedavide' karisik olsun.
--      - Bazi hayvanlara HIC basvuru yapilmamis olsun (EXCEPT sorgusu icin!).
--      - Bazi hayvanlarin HIC basvurusu olmasin (Admin DELETE testi icin!).
--      - foto_url alanina temiz, acik erisimli evcil hayvan gorsel URL'leri ekleyin.
--   4. asi_kayitlari (>= 20 kayit):
--      - Bazi hayvanlarin 0, bazilarinin 1 ('Eksik'), bazilarinin 2+ ('Tam') asisi olsun
--        (Trigger 3 testi icin 1 asili hayvana 2. asiyi ekleyince 'Tam'a donecek!).
--   5. sahiplenme_basvurulari (>= 12 kayit):
--      - 'Beklemede', 'Onaylandi', 'Reddedildi' durumlari karisik olsun.
--      - AYNI hayvana ait EN AZ 2 adet 'Beklemede' basvuru olsun
--        (Trigger 1 testinde biri onaylaninca digeri otomatik 'Reddedildi' olacak!).
--   6. sistem_loglari (>= 10 kayit):
--      - Baslangic sistem olay kayitlari.
--
-- ONEMLI: Bu dosya 03_views_functions_triggers.sql'den ONCE calistirilmalidir
--         ki trigger'lar seed sirasinda mevcut_doluluk sayilarini cift artirmasin.
-- ============================================================================

-- TODO 1: barinaklar INSERT (en az 10 kayit)

-- TODO 2: kullanicilar INSERT (en az 12 kayit: 2 admin, 10 user)

-- TODO 3: hayvanlar INSERT (en az 20 kayit — seq_hayvan_id ile veya sequence'i guncelleyerek)

-- TODO 4: asi_kayitlari INSERT (en az 20 kayit)

-- TODO 5: sahiplenme_basvurulari INSERT (en az 12 kayit — seq_basvuru_id ile)

-- TODO 6: sistem_loglari INSERT (en az 10 kayit)

-- TODO 7: Son kontrol sorgusu — her tablonun kayit sayisinin >= 10 oldugunu dogrula
