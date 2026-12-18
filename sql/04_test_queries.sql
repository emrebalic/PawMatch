-- ============================================================================
-- DOSYA:   sql/04_test_queries.sql
-- SORUMLU: SQL-2 (Test & Rapor Sorgulari — SQL-1 ile birlikte dogrular)
-- ============================================================================
-- BU DOSYADA NELER YAPILACAK?
--   1. Madde 7 (INDEX): EXPLAIN ANALYZE ile idx_hayvan_tur_durum ve
--      idx_hayvan_mikrocip sorgularinin dogrulanmasi (PDF rapora konacak!).
--   2. Madde 9 (EXCEPT & Bonus INTERSECT):
--      - EXCEPT: Barinakta musait olup henuz HIC basvuru almayan hayvanlar
--      - INTERSECT: Asisi 'Tam' olup ayni zamanda 'Barinakta' musait hayvanlar
--   3. Madde 10 (Aggregate + HAVING):
--      - Barinak/tur bazli COUNT, AVG(yas), MIN(yas), MAX(yas) + HAVING COUNT >= X
--   4. Madde 11: 3 SQL fonksiyonunun ornek parametrelerle test cagrilari
--   5. Madde 12: 3 Trigger'in pgAdmin'de test edilip NOTICE + sistem_loglari dogrulamasi
--   6. Madde 3: ON DELETE RESTRICT ve CHECK kisitlarinin hata urettigini gosteren testler
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 0. MADDE 6 — VIEW TESTI
-- ----------------------------------------------------------------------------
SELECT * FROM vw_musait_hayvanlar_detay ORDER BY hayvan_id;

-- ----------------------------------------------------------------------------
-- 1. MADDE 7 — INDEX ARAMA VE EXPLAIN ANALYZE TESTLERI
--    Not: Tabloda 20 kayit varken PostgreSQL bazen hizli diye Seq Scan secebilir.
--    PDF raporu icin Index Scan kaniti almak istersen once SET enable_seqscan = OFF;
--    calistirip EXPLAIN ANALYZE al, sonra SET enable_seqscan = ON; ile eski haline getir.
-- ----------------------------------------------------------------------------
SET enable_seqscan = OFF;

EXPLAIN ANALYZE
SELECT hayvan_id, ad, tur, durum
FROM hayvanlar
WHERE tur = 'Kedi' AND durum = 'Barinakta';

EXPLAIN ANALYZE
SELECT hayvan_id, ad, mikrocip_no
FROM hayvanlar
WHERE mikrocip_no = 'TR-900-0101';

SET enable_seqscan = ON;

-- ----------------------------------------------------------------------------
-- 2. MADDE 9 — EXCEPT ("Ilgi Bekleyen Hayvanlar") VE INTERSECT (Lab-2 formati)
-- ----------------------------------------------------------------------------
-- EXCEPT: Barinakta musait olup henuz HIC basvuru almamis hayvanlar
SELECT hayvan_id, ad, tur, cins, yas
FROM hayvanlar
WHERE durum = 'Barinakta'
EXCEPT
SELECT h.hayvan_id, h.ad, h.tur, h.cins, h.yas
FROM hayvanlar h
JOIN sahiplenme_basvurulari sb ON h.hayvan_id = sb.hayvan_id
ORDER BY hayvan_id;

-- INTERSECT: Hem 'Barinakta' musait hem de asisi 'Tam' olan hayvanlar
SELECT hayvan_id, ad, tur, asi_durumu
FROM hayvanlar
WHERE durum = 'Barinakta'
INTERSECT
SELECT hayvan_id, ad, tur, asi_durumu
FROM hayvanlar
WHERE asi_durumu = 'Tam'
ORDER BY hayvan_id;

-- ----------------------------------------------------------------------------
-- 3. MADDE 10 — GROUP BY + AGGREGATE (COUNT, AVG, MIN, MAX) + HAVING
--    En az 2 musait hayvani bulunan barinaklarin yas ve sayi ozeti
-- ----------------------------------------------------------------------------
SELECT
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
HAVING COUNT(h.hayvan_id) >= 2
ORDER BY hayvan_sayisi DESC;

-- ----------------------------------------------------------------------------
-- 4. MADDE 11 — 3 SQL FONKSIYONUNUN TEST CAGRILARI
-- ----------------------------------------------------------------------------
-- Fonksiyon 1 (RECORD + CURSOR): Barinak saglik & oncelik raporu
SELECT * FROM fn_barinak_saglik_ozeti(1);
SELECT * FROM fn_barinak_saglik_ozeti(2);

-- Fonksiyon 2: Tur ve maksimum yasa gore uygun hayvan arama
SELECT * FROM fn_uygun_hayvan_ara('Kedi', 3);
SELECT * FROM fn_uygun_hayvan_ara('Tumu', 2);

-- Fonksiyon 3: Sehir bazli barinak doluluk ve bekleyen basvuru ozeti
SELECT * FROM fn_sehir_barinak_doluluk('Istanbul');
SELECT * FROM fn_sehir_barinak_doluluk('Tumu');

-- ----------------------------------------------------------------------------
-- 5. MADDE 12 — 3 TRIGGER TESTI (BEGIN ... ROLLBACK ile veriyi bozmadan test!)
--    Her blogu pgAdmin'de tek tek secip F5 ile calistir; Messages sekmesinde
--    RAISE NOTICE mesajlarini goreceksin!
-- ----------------------------------------------------------------------------

-- TEST 5A — Trigger 1 (trg_basvuru_onayla):
-- 1005 nolu basvuru (Pamuk #101) onaylaninca:
--   * 101 'Sahiplenildi' olur, 1006 otomatik 'Reddedildi' olur,
--   * Sisli barinagi doluluk 3->2, sahiplendirme 1->2 olur,
--   * Messages sekmesinde NOTICE yazar ve sistem_loglari'na kayit duser!
BEGIN;
    UPDATE sahiplenme_basvurulari
    SET durum = 'Onaylandi'
    WHERE basvuru_id = 1005;

    SELECT hayvan_id, ad, durum FROM hayvanlar WHERE hayvan_id = 101;
    SELECT basvuru_id, hayvan_id, durum FROM sahiplenme_basvurulari WHERE hayvan_id = 101;
    SELECT ad, mevcut_doluluk, toplam_sahiplendirme FROM barinaklar WHERE barinak_id = 1;
    SELECT * FROM sistem_loglari ORDER BY log_id DESC LIMIT 3;
ROLLBACK;

-- TEST 5B — Trigger 2 (trg_hayvan_ekle_kapasite) — YER VARSA (Basarili + NOTICE):
-- seq_hayvan_id otomatik 121 atar, Sisli dolulugu 3->4 olur!
BEGIN;
    INSERT INTO hayvanlar (mikrocip_no, ad, tur, cins, yas, cinsiyet, saglik_durumu, asi_durumu, durum, barinak_id)
    VALUES ('TR-900-9991', 'TestPati', 'Kedi', 'Tekir', 1, 'D', 'Saglikli', 'Asisiz', 'Barinakta', 1);

    SELECT ad, mevcut_doluluk, kapasite FROM barinaklar WHERE barinak_id = 1;
ROLLBACK;

-- TEST 5C — Trigger 2 (trg_hayvan_ekle_kapasite) — TAM DOLU BARINAK (Hata / Engel):
-- 10 nolu barinak (Odunpazari) 1/1 dolu -> RAISE EXCEPTION firlatmali!
-- (Bu sorguyu tek basina secip calistir; beklenen sonuc: ERROR: Barinak kapasitesi dolu!)
/*
INSERT INTO hayvanlar (mikrocip_no, ad, tur, cins, yas, cinsiyet, saglik_durumu, asi_durumu, durum, barinak_id)
VALUES ('TR-900-9992', 'KapasiteTest', 'Kopek', 'Terrier', 2, 'E', 'Saglikli', 'Asisiz', 'Barinakta', 10);
*/

-- TEST 5D — Trigger 3 (trg_asi_ekle_durum_guncelle):
-- 103 (Boncuk) su an 1 asili ('Eksik'); 2. asiyi ekleyince otomatik 'Tam' olmali!
BEGIN;
    INSERT INTO asi_kayitlari (hayvan_id, asi_adi, veteriner_adi)
    VALUES (103, 'Kuduz Asisi', 'Vet. Dr. Ayse Yilmaz');

    SELECT hayvan_id, ad, asi_durumu FROM hayvanlar WHERE hayvan_id = 103;
    SELECT * FROM sistem_loglari ORDER BY log_id DESC LIMIT 3;
ROLLBACK;

-- ----------------------------------------------------------------------------
-- 6. MADDE 3 — SILME (ON DELETE RESTRICT) VE SAYI (CHECK) KISITI HATA TESTLERI
--    Her biri bilerek hata vermelidir (rapor kaniti icin tek tek secip dene):
-- ----------------------------------------------------------------------------
/*
-- 6A: Icinde hayvan olan barinak silinemez (fk_hayvan_barinak - ON DELETE RESTRICT)
DELETE FROM barinaklar WHERE barinak_id = 1;

-- 6B: Basvurusu olan hayvan silinemez (fk_basvuru_hayvan - ON DELETE RESTRICT)
DELETE FROM hayvanlar WHERE hayvan_id = 101;

-- 6C: Yas 0..30 disinda olamaz (chk_hayvan_yas - CHECK kisiti)
INSERT INTO hayvanlar (mikrocip_no, ad, tur, cins, yas, cinsiyet, barinak_id)
VALUES ('TR-900-9999', 'YasliTest', 'Kedi', 'Tekir', 45, 'E', 1);
*/
