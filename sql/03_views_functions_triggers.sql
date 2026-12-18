-- ============================================================================
-- DOSYA:   sql/03_views_functions_triggers.sql
-- SORUMLU: SQL-2 (SQL Is Mantigi Uzmani — 65 Puanlik Cekirdek)
-- CALISMA SIRASI: 3 / 3  (01_schema.sql ve 02_seed_data.sql'den SONRA!)
-- ============================================================================
-- BU DOSYADA NELER YAPILACAK?
--   Proje duyurusundaki en yuksek puanli (65 puan) maddeleri karsilar:
--     * Madde 6 : En az 1 VIEW
--     * Madde 11: Arayuzden parametre alan 3 SQL FONKSIYONU
--                 (en az birinde RECORD ve CURSOR tanimi-kullanimi ZORUNLU!)
--     * Madde 12: 2+ TRIGGER (biz 3 adet yapiyoruz) + RAISE NOTICE bildirimi
--
-- KILITLI IMZALAR (Arayuz ekibi bu isim ve donus sutunlarina gore kod yazar, DEGISTIRMEYIN!):
--
-- 1) VIEW — vw_musait_hayvanlar_detay:
--    Donen sutunlar:
--      hayvan_id, mikrocip_no, ad, tur, cins, yas, cinsiyet, saglik_durumu,
--      asi_durumu, barinak_adi, sehir, toplam_asi_sayisi, foto_url
--    Kosul: h.durum = 'Barinakta'
--
-- 2) FONKSIYON 1 (RECORD + CURSOR ZORUNLU!) — fn_barinak_saglik_ozeti(p_barinak_id INT):
--    Donus: TABLE(hayvan_id INT, hayvan_adi VARCHAR, tur VARCHAR,
--                 asi_durumu VARCHAR, saglik_durumu VARCHAR, oncelik_etiketi VARCHAR)
--    Mantigi: Verilen barinaktaki hayvanlari acik CURSOR ile dolas, RECORD
--             degiskenine FETCH et; asi/saglik durumuna gore 'Acil Asi Gerekli',
--             'Tedavi Takibinde' veya 'Sahiplendirmeye Hazir' etiketi uret.
--
-- 3) FONKSIYON 2 — fn_uygun_hayvan_ara(p_tur VARCHAR, p_max_yas INT):
--    Donus: TABLE(hayvan_id INT, mikrocip_no VARCHAR, ad VARCHAR, tur VARCHAR,
--                 cins VARCHAR, yas INT, asi_durumu VARCHAR,
--                 barinak_adi VARCHAR, sehir VARCHAR, foto_url VARCHAR)
--    Mantigi: p_tur = 'Tumu' ise tum turler; aksi halde h.tur = p_tur ve
--             h.yas <= p_max_yas ve h.durum = 'Barinakta' olanlari dondur.
--
-- 4) FONKSIYON 3 — fn_sehir_barinak_doluluk(p_sehir VARCHAR):
--    Donus: TABLE(barinak_id INT, barinak_adi VARCHAR, kapasite INT,
--                 mevcut_doluluk INT, doluluk_yuzdesi NUMERIC,
--                 toplam_sahiplendirme INT, bekleyen_basvuru BIGINT)
--    Mantigi: p_sehir = 'Tumu' ise tum sehirler; aksi halde b.sehir = p_sehir.
--
-- 5) TRIGGER 1 — trg_basvuru_onayla (AFTER UPDATE OF durum ON sahiplenme_basvurulari):
--    NEW.durum = 'Onaylandi' AND OLD.durum <> 'Onaylandi' oldugunda:
--      a) hayvanlar.durum = 'Sahiplenildi' yap
--      b) barinaklar.mevcut_doluluk = mevcut_doluluk - 1, toplam_sahiplendirme + 1
--      c) Ayni hayvanin diger 'Beklemede' basvurularini 'Reddedildi' yap
--      d) sistem_loglari tablosuna kayit ekle
--      e) RAISE NOTICE ile arayuze Turkce bilgilendirme mesaji dondur!
--
-- 6) TRIGGER 2 — trg_hayvan_ekle_kapasite (BEFORE INSERT ON hayvanlar):
--    Yeni hayvan eklenirken:
--      a) Ilgili barinagin mevcut_doluluk >= kapasite ise RAISE EXCEPTION firlat!
--      b) Yer varsa barinaklar.mevcut_doluluk = mevcut_doluluk + 1 yap
--      c) sistem_loglari tablosuna kayit ekle
--      d) RAISE NOTICE ile guncel doluluk oranini arayuze dondur!
--
-- 7) TRIGGER 3 — trg_asi_ekle_durum_guncelle (AFTER INSERT ON asi_kayitlari):
--    Hayvana yeni asi kaydi eklendiginde:
--      a) Hayvanin toplam asi sayisini say (>= 2 ise 'Tam', 1 ise 'Eksik')
--      b) hayvanlar.asi_durumu alanini otomatik guncelle
--      c) sistem_loglari tablosuna kayit ekle
--      d) RAISE NOTICE ile arayuze bilgilendirme mesaji dondur!
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. VIEW: vw_musait_hayvanlar_detay (Lab-2 formati — Proje Madde 6)
--    Sadece 'Barinakta' olan hayvanlari, barinak bilgisi ve asi sayisiyla getirir.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_musait_hayvanlar_detay AS
SELECT
    h.hayvan_id,
    h.mikrocip_no,
    h.ad,
    h.tur,
    h.cins,
    h.yas,
    h.cinsiyet,
    h.saglik_durumu,
    h.asi_durumu,
    b.ad            AS barinak_adi,
    b.sehir,
    COUNT(a.asi_id) AS toplam_asi_sayisi,
    h.foto_url
FROM hayvanlar h
JOIN barinaklar b        ON h.barinak_id = b.barinak_id
LEFT JOIN asi_kayitlari a ON h.hayvan_id = a.hayvan_id
WHERE h.durum = 'Barinakta'
GROUP BY h.hayvan_id, b.ad, b.sehir;

-- ----------------------------------------------------------------------------
-- 2. FONKSIYON 1 (RECORD + CURSOR): fn_barinak_saglik_ozeti (Lab-7 formati)
--    Verilen barinaktaki hayvanlari CURSOR + RECORD ile tek tek dolasir,
--    asi ve saglik durumuna gore oncelik etiketi uretir.
-- ----------------------------------------------------------------------------
DROP TYPE IF EXISTS saglik_ozet_tipi CASCADE;
CREATE TYPE saglik_ozet_tipi AS (
    hayvan_id       int,
    hayvan_adi      varchar(50),
    tur             varchar(30),
    asi_durumu      varchar(20),
    saglik_durumu   varchar(20),
    oncelik_etiketi varchar(30)
);

CREATE OR REPLACE FUNCTION fn_barinak_saglik_ozeti(p_barinak_id int)
RETURNS SETOF saglik_ozet_tipi AS $$
DECLARE
    satir RECORD;
    sonuc saglik_ozet_tipi;
    hayvan_cur CURSOR FOR
        SELECT h.hayvan_id, h.ad, h.tur, h.asi_durumu, h.saglik_durumu
        FROM hayvanlar h
        WHERE h.barinak_id = p_barinak_id
          AND h.durum <> 'Sahiplenildi'
        ORDER BY h.hayvan_id;
BEGIN
    FOR satir IN hayvan_cur LOOP
        sonuc.hayvan_id     := satir.hayvan_id;
        sonuc.hayvan_adi    := satir.ad;
        sonuc.tur           := satir.tur;
        sonuc.asi_durumu    := satir.asi_durumu;
        sonuc.saglik_durumu := satir.saglik_durumu;

        IF satir.asi_durumu = 'Asisiz' THEN
            sonuc.oncelik_etiketi := 'Acil Asi Gerekli';
        ELSIF satir.saglik_durumu IN ('Tedavide', 'Ozel Bakim') THEN
            sonuc.oncelik_etiketi := 'Tedavi Takibinde';
        ELSIF satir.asi_durumu = 'Eksik' THEN
            sonuc.oncelik_etiketi := 'Asi Tamamlanmali';
        ELSE
            sonuc.oncelik_etiketi := 'Sahiplendirmeye Hazir';
        END IF;

        RETURN NEXT sonuc;
    END LOOP;
END;
$$ LANGUAGE 'plpgsql';

-- TODO 3: CREATE OR REPLACE FUNCTION fn_uygun_hayvan_ara(p_tur VARCHAR, p_max_yas INT)

-- TODO 4: CREATE OR REPLACE FUNCTION fn_sehir_barinak_doluluk(p_sehir VARCHAR)

-- TODO 5: Trigger 1 fonksiyonu ve CREATE TRIGGER trg_basvuru_onayla

-- TODO 6: Trigger 2 fonksiyonu ve CREATE TRIGGER trg_hayvan_ekle_kapasite

-- TODO 7: Trigger 3 fonksiyonu ve CREATE TRIGGER trg_asi_ekle_durum_guncelle
