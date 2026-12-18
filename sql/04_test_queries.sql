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

-- TODO 1: Madde 7 — INDEX arama ve EXPLAIN ANALYZE testleri

-- TODO 2: Madde 9 — EXCEPT ("Ilgi Bekleyen Hayvanlar") ve INTERSECT sorgulari

-- TODO 3: Madde 10 — GROUP BY + Aggregate (COUNT, AVG, MIN, MAX) + HAVING sorgusu

-- TODO 4: Madde 11 — 3 SQL fonksiyonunun ornek test cagrilari

-- TODO 5: Madde 12 — Trigger test senaryolari (Transaction / ROLLBACK icinde guvenle test edilebilir)
