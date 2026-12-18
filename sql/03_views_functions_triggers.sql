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
LEFT JOIN asi_kayitlari a ON h.hayvan_id = a.hayvan_id -- aşı sayıları 0 olanları da kattık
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
    oncelik_etiketi varchar(30) -- BU TABLODA YOK FONKSYONDA HESAPLIYOZ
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

-- ----------------------------------------------------------------------------
-- 3. FONKSIYON 2: fn_uygun_hayvan_ara (Arayuzden tur ve max yas filtresi)
--    p_tur = 'Tumu' verilirse tum turler, aksi halde sadece o tur gelir.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_uygun_hayvan_ara(p_tur varchar, p_max_yas int)
RETURNS TABLE (
    hayvan_id   int,
    mikrocip_no varchar,
    ad          varchar,
    tur         varchar,
    cins        varchar,
    yas         int,
    asi_durumu  varchar,
    barinak_adi varchar,
    sehir       varchar,
    foto_url    varchar
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        h.hayvan_id,
        h.mikrocip_no,
        h.ad,
        h.tur,
        h.cins,
        h.yas,
        h.asi_durumu,
        b.ad AS barinak_adi,
        b.sehir,
        h.foto_url
    FROM hayvanlar h
    JOIN barinaklar b ON h.barinak_id = b.barinak_id
    WHERE h.durum = 'Barinakta'
      AND h.yas <= p_max_yas
      AND (p_tur = 'Tumu' OR h.tur = p_tur)
    ORDER BY h.yas ASC, h.hayvan_id ASC;
END;
$$ LANGUAGE 'plpgsql';

-- ----------------------------------------------------------------------------
-- 4. FONKSIYON 3: fn_sehir_barinak_doluluk (Sehir bazli doluluk & basvuru ozeti)
--    p_sehir = 'Tumu' verilirse tum sehirler, aksi halde sadece o sehir gelir.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_sehir_barinak_doluluk(p_sehir varchar)
RETURNS TABLE (
    barinak_id           int,
    barinak_adi          varchar,
    kapasite             int,
    mevcut_doluluk       int,
    doluluk_yuzdesi      numeric,
    toplam_sahiplendirme int,
    bekleyen_basvuru     bigint
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        b.barinak_id,
        b.ad AS barinak_adi,
        b.kapasite,
        b.mevcut_doluluk,
        ROUND((b.mevcut_doluluk * 100.0) / b.kapasite, 1) AS doluluk_yuzdesi,
        b.toplam_sahiplendirme,
        COUNT(sb.basvuru_id) AS bekleyen_basvuru
    FROM barinaklar b
    LEFT JOIN hayvanlar h
        ON h.barinak_id = b.barinak_id
    LEFT JOIN sahiplenme_basvurulari sb
        ON sb.hayvan_id = h.hayvan_id
       AND sb.durum = 'Beklemede'
    WHERE (p_sehir = 'Tumu' OR b.sehir = p_sehir) --Tumu şeklinde filtre girildiginde where 1 olur tümünü listeler
    GROUP BY b.barinak_id
    ORDER BY doluluk_yuzdesi DESC, b.barinak_id ASC;
END;
$$ LANGUAGE 'plpgsql';

-- ----------------------------------------------------------------------------
-- 5. TRIGGER 1: trg_basvuru_onayla (Lab-7 formati — Proje Madde 12)
--    Bir basvuru 'Onaylandi' yapildiginda:
--      1) Hayvanin durumunu 'Sahiplenildi' yapar
--      2) Barinagin dolulugunu -1, toplam sahiplendirmesini +1 gunceller
--      3) Ayni hayvana ait diger 'Beklemede' basvurulari 'Reddedildi' yapar
--      4) sistem_loglari tablosuna kayit atar ve RAISE NOTICE bildirimi verir
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trig_fonk_basvuru_onayla()
RETURNS TRIGGER AS $$
DECLARE
    v_barinak_id   int;
    v_hayvan_ad    varchar(50);
    v_hayvan_durum varchar(20);
    v_red_sayisi   int;
BEGIN
    IF NEW.durum = 'Onaylandi' AND OLD.durum <> 'Onaylandi' THEN
        SELECT barinak_id, ad, durum
        INTO v_barinak_id, v_hayvan_ad, v_hayvan_durum
        FROM hayvanlar
        WHERE hayvan_id = NEW.hayvan_id;

        IF v_hayvan_durum = 'Sahiplenildi' THEN
            RAISE EXCEPTION 'Bu hayvan (%) zaten sahiplenilmis!', v_hayvan_ad;
        END IF;

        -- 1) Hayvani sahiplenildi yap
        UPDATE hayvanlar
        SET durum = 'Sahiplenildi'
        WHERE hayvan_id = NEW.hayvan_id;

        -- 2) Barinak dolulugunu azalt, toplam sahiplendirmeyi artir
        UPDATE barinaklar
        SET mevcut_doluluk       = mevcut_doluluk - 1,
            toplam_sahiplendirme = toplam_sahiplendirme + 1
        WHERE barinak_id = v_barinak_id;

        -- 3) Onaylanan basvurunun degerlendirme tarihini yaz
        UPDATE sahiplenme_basvurulari
        SET degerlendirme_tarihi = CURRENT_TIMESTAMP
        WHERE basvuru_id = NEW.basvuru_id
          AND degerlendirme_tarihi IS NULL;

        -- 4) Ayni hayvanin diger bekleyen basvurularini reddet
        SELECT COUNT(*) INTO v_red_sayisi
        FROM sahiplenme_basvurulari
        WHERE hayvan_id = NEW.hayvan_id
          AND basvuru_id <> NEW.basvuru_id
          AND durum = 'Beklemede';

        UPDATE sahiplenme_basvurulari
        SET durum                = 'Reddedildi',
            degerlendirme_tarihi = CURRENT_TIMESTAMP
        WHERE hayvan_id = NEW.hayvan_id
          AND basvuru_id <> NEW.basvuru_id
          AND durum = 'Beklemede';

        -- 5) Sistem logu ekle
        INSERT INTO sistem_loglari (olay_tipi, aciklama)
        VALUES (
            'BASVURU_ONAY',
            NEW.basvuru_id || ' nolu basvuru onaylandi, ' || NEW.hayvan_id ||
            ' nolu hayvan (' || v_hayvan_ad || ') sahiplenildi.'
        );

        -- 6) Arayuze Trigger bildirimi dondur
        RAISE NOTICE 'Basvuru #% onaylandi! % sahiplenildi, barinak dolulugu guncellendi (% diger bekleyen basvuru otomatik reddedildi).',
            NEW.basvuru_id, v_hayvan_ad, v_red_sayisi;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE 'plpgsql';

DROP TRIGGER IF EXISTS trg_basvuru_onayla ON sahiplenme_basvurulari;
CREATE TRIGGER trg_basvuru_onayla
AFTER UPDATE OF durum
ON sahiplenme_basvurulari
FOR EACH ROW EXECUTE PROCEDURE trig_fonk_basvuru_onayla();

-- ----------------------------------------------------------------------------
-- 6. TRIGGER 2: trg_hayvan_ekle_kapasite (Lab-7 formati — Proje Madde 12)
--    Yeni hayvan eklenirken barinak doluysa RAISE EXCEPTION ile engeller;
--    yer varsa mevcut_doluluk +1 yapar, log atar ve RAISE NOTICE dondurur.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trig_fonk_hayvan_ekle_kapasite()
RETURNS TRIGGER AS $$
DECLARE
    v_barinak_ad varchar(100);
    v_kapasite   int;
    v_doluluk    int;
BEGIN
    IF NEW.durum <> 'Sahiplenildi' THEN
        SELECT ad, kapasite, mevcut_doluluk
        INTO v_barinak_ad, v_kapasite, v_doluluk
        FROM barinaklar
        WHERE barinak_id = NEW.barinak_id;

        IF v_doluluk >= v_kapasite THEN
            RAISE EXCEPTION 'Barinak kapasitesi dolu! % (% / %)',
                v_barinak_ad, v_doluluk, v_kapasite;
        END IF;

        UPDATE barinaklar
        SET mevcut_doluluk = mevcut_doluluk + 1
        WHERE barinak_id = NEW.barinak_id;

        INSERT INTO sistem_loglari (olay_tipi, aciklama)
        VALUES (
            'HAYVAN_EKLE',
            NEW.hayvan_id || ' nolu hayvan (' || NEW.ad || ') ' ||
            v_barinak_ad || ' barinagina eklendi.'
        );

        RAISE NOTICE '% (#%) % barinagina eklendi! Guncel doluluk: % / %',
            NEW.ad, NEW.hayvan_id, v_barinak_ad, v_doluluk + 1, v_kapasite;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE 'plpgsql';

DROP TRIGGER IF EXISTS trg_hayvan_ekle_kapasite ON hayvanlar;
CREATE TRIGGER trg_hayvan_ekle_kapasite
BEFORE INSERT
ON hayvanlar
FOR EACH ROW EXECUTE PROCEDURE trig_fonk_hayvan_ekle_kapasite();

-- ----------------------------------------------------------------------------
-- 7. TRIGGER 3: trg_asi_ekle_durum_guncelle (Lab-7 formati — Proje Madde 12)
--    Yeni asi kaydi eklendiginde hayvanin toplam asisini sayar:
--      >= 2 asi -> 'Tam', 1 asi -> 'Eksik' yapar, log atar ve RAISE NOTICE verir.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trig_fonk_asi_ekle_durum_guncelle()
RETURNS TRIGGER AS $$
DECLARE
    v_asi_sayisi int;
    v_hayvan_ad  varchar(50);
    v_yeni_durum varchar(20);
BEGIN
    SELECT COUNT(*) INTO v_asi_sayisi
    FROM asi_kayitlari
    WHERE hayvan_id = NEW.hayvan_id;

    SELECT ad INTO v_hayvan_ad
    FROM hayvanlar
    WHERE hayvan_id = NEW.hayvan_id;

    IF v_asi_sayisi >= 2 THEN
        v_yeni_durum := 'Tam';
    ELSE
        v_yeni_durum := 'Eksik';
    END IF;

    UPDATE hayvanlar
    SET asi_durumu = v_yeni_durum
    WHERE hayvan_id = NEW.hayvan_id;

    INSERT INTO sistem_loglari (olay_tipi, aciklama)
    VALUES (
        'ASI_EKLE',
        NEW.hayvan_id || ' nolu hayvan (' || v_hayvan_ad || ') icin ' ||
        NEW.asi_adi || ' yapildi, asi durumu ' || v_yeni_durum || ' oldu.'
    );

    RAISE NOTICE '% icin % kaydedildi! Toplam asi: %, yeni asi durumu: %',
        v_hayvan_ad, NEW.asi_adi, v_asi_sayisi, v_yeni_durum;

    RETURN NEW;
END;
$$ LANGUAGE 'plpgsql';

DROP TRIGGER IF EXISTS trg_asi_ekle_durum_guncelle ON asi_kayitlari;
CREATE TRIGGER trg_asi_ekle_durum_guncelle
AFTER INSERT
ON asi_kayitlari
FOR EACH ROW EXECUTE PROCEDURE trig_fonk_asi_ekle_durum_guncelle();
