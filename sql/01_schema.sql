-- ============================================================================
-- DOSYA:   sql/01_schema.sql
-- SORUMLU: SQL-1 (Veritabani Mimari)
-- CALISMA SIRASI: 1 / 3  (Once bu dosya, sonra 02_seed_data.sql, sonra 03)
-- ============================================================================
-- BU DOSYADA NELER YAPILACAK?
--   Bu dosya PawMatch veritabaninin tum temel yapisini olusturur.
--   Proje duyurusundaki su zorunlu maddeleri karsilar:
--     * Madde 1: En az 4 tablo -> Bizde 6 dengeli tablo olacak
--     * Madde 2: PRIMARY KEY ve FOREIGN KEY kisitlari
--     * Madde 3: Silme kisiti (ON DELETE RESTRICT / CASCADE) ve
--                Sayi kisiti (CHECK: yas 0..30, kapasite > 0, doluluk 0..kapasite)
--     * Madde 7: En az 1 INDEX (arayuz aramasinda kullanilacak!)
--     * Madde 8: En az 1 acik SEQUENCE (arayuzden INSERT'te otomatik ID!)
--
-- KILITLI TABLO VE SUTUN ISIMLERI (Arayuz ekibi bunlara baglidir, DEGISTIRMEYIN!):
--   1. barinaklar (barinak_id PK, ad, sehir, adres, kapasite CHECK>0,
--                  mevcut_doluluk DEFAULT 0 CHECK 0..kapasite,
--                  toplam_sahiplendirme DEFAULT 0 CHECK>=0)
--   2. kullanicilar (kullanici_id PK, ad_soyad, email UNIQUE, sifre_hash,
--                    telefon, rol CHECK ('admin','user'), kayit_tarihi DEFAULT CURRENT_DATE)
--   3. hayvanlar (hayvan_id PK DEFAULT nextval('seq_hayvan_id'),
--                 mikrocip_no UNIQUE, ad, tur, cins, yas CHECK 0..30,
--                 cinsiyet CHECK ('E','D'),
--                 saglik_durumu CHECK ('Saglikli','Tedavide','Ozel Bakim'),
--                 asi_durumu CHECK ('Tam','Eksik','Asisiz'),
--                 durum DEFAULT 'Barinakta' CHECK ('Barinakta','Sahiplenildi','Tedavide'),
--                 barinak_id FK -> barinaklar(barinak_id) ON DELETE RESTRICT,
--                 giris_tarihi DEFAULT CURRENT_DATE,
--                 foto_url VARCHAR(500))
--   4. asi_kayitlari (asi_id PK,
--                     hayvan_id FK -> hayvanlar(hayvan_id) ON DELETE CASCADE,
--                     asi_adi, uygulama_tarihi, sonraki_tarih, veteriner_adi)
--   5. sahiplenme_basvurulari (basvuru_id PK DEFAULT nextval('seq_basvuru_id'),
--                              hayvan_id FK -> hayvanlar(hayvan_id) ON DELETE RESTRICT,
--                              kullanici_id FK -> kullanicilar(kullanici_id) ON DELETE CASCADE,
--                              basvuru_tarihi DEFAULT CURRENT_TIMESTAMP,
--                              basvuru_notu,
--                              durum DEFAULT 'Beklemede' CHECK ('Beklemede','Onaylandi','Reddedildi'),
--                              degerlendirme_tarihi)
--   6. sistem_loglari (log_id PK, olay_tipi, aciklama, olusturma_zamani DEFAULT CURRENT_TIMESTAMP)
--
-- KILITLI SEQUENCE & INDEX ISIMLERI:
--   - SEQUENCE: seq_hayvan_id (START 101), seq_basvuru_id (START 1001)
--   - INDEX:    idx_hayvan_tur_durum ON hayvanlar(tur, durum)
--   - INDEX:    idx_hayvan_mikrocip  ON hayvanlar(mikrocip_no)
--
-- NOT: Sabit metin degerleri (Barinakta, Saglikli, Onaylandi vb.) ASCII tutulur;
--      arayuz bunlari kullaniciya duzgun Turkce etiketle gosterir.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 0. TEMIZLIK (Tekrar calistirinca "zaten var" hatasi almamak icin)
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS sistem_loglari CASCADE;
DROP TABLE IF EXISTS sahiplenme_basvurulari CASCADE;
DROP TABLE IF EXISTS asi_kayitlari CASCADE;
DROP TABLE IF EXISTS hayvanlar CASCADE;
DROP TABLE IF EXISTS kullanicilar CASCADE;
DROP TABLE IF EXISTS barinaklar CASCADE;
DROP SEQUENCE IF EXISTS seq_hayvan_id CASCADE;
DROP SEQUENCE IF EXISTS seq_basvuru_id CASCADE;

-- ----------------------------------------------------------------------------
-- 1. SEQUENCE TANIMLARI (Lab-2 formati)
-- ----------------------------------------------------------------------------
CREATE SEQUENCE seq_hayvan_id
    INCREMENT BY 1
    START WITH 101;

CREATE SEQUENCE seq_basvuru_id
    INCREMENT BY 1
    START WITH 1001;

-- ----------------------------------------------------------------------------
-- 2. TABLOLAR (Lab-1 ve Lab-2 CONSTRAINT formati)
-- ----------------------------------------------------------------------------

-- Tablo 1: barinaklar
CREATE TABLE barinaklar (
    barinak_id           serial,
    ad                   varchar(100) NOT NULL,
    sehir                varchar(50)  NOT NULL,
    adres                varchar(255),
    kapasite             int          NOT NULL,
    mevcut_doluluk       int          NOT NULL DEFAULT 0,
    toplam_sahiplendirme int          NOT NULL DEFAULT 0,

    CONSTRAINT pk_barinaklar PRIMARY KEY (barinak_id),
    CONSTRAINT chk_barinak_kapasite CHECK (kapasite > 0),
    CONSTRAINT chk_barinak_doluluk CHECK (mevcut_doluluk >= 0 AND mevcut_doluluk <= kapasite),
    CONSTRAINT chk_barinak_sahiplendirme CHECK (toplam_sahiplendirme >= 0)
);

-- Tablo 2: kullanicilar
CREATE TABLE kullanicilar (
    kullanici_id serial,
    ad_soyad     varchar(100) NOT NULL,
    email        varchar(100) NOT NULL UNIQUE,
    sifre_hash   varchar(255) NOT NULL,
    telefon      varchar(20),
    rol          varchar(20)  NOT NULL DEFAULT 'user',
    kayit_tarihi date         DEFAULT CURRENT_DATE,

    CONSTRAINT pk_kullanicilar PRIMARY KEY (kullanici_id),
    CONSTRAINT chk_kullanici_rol CHECK (rol IN ('admin', 'user'))
);

-- Tablo 3: hayvanlar
CREATE TABLE hayvanlar (
    hayvan_id     int          DEFAULT nextval('seq_hayvan_id'),
    mikrocip_no   varchar(30)  NOT NULL UNIQUE,
    ad            varchar(50)  NOT NULL,
    tur           varchar(30)  NOT NULL,
    cins          varchar(50),
    yas           int          NOT NULL,
    cinsiyet      char(1)      NOT NULL,
    saglik_durumu varchar(20)  NOT NULL DEFAULT 'Saglikli',
    asi_durumu    varchar(20)  NOT NULL DEFAULT 'Asisiz',
    durum         varchar(20)  NOT NULL DEFAULT 'Barinakta',
    barinak_id    int          NOT NULL,
    giris_tarihi  date         DEFAULT CURRENT_DATE,
    foto_url      varchar(500),

    CONSTRAINT pk_hayvanlar PRIMARY KEY (hayvan_id),
    CONSTRAINT fk_hayvan_barinak FOREIGN KEY (barinak_id)
        REFERENCES barinaklar (barinak_id) ON DELETE RESTRICT,
    CONSTRAINT chk_hayvan_yas CHECK (yas >= 0 AND yas <= 30),
    CONSTRAINT chk_hayvan_cinsiyet CHECK (cinsiyet IN ('E', 'D')),
    CONSTRAINT chk_hayvan_saglik CHECK (saglik_durumu IN ('Saglikli', 'Tedavide', 'Ozel Bakim')),
    CONSTRAINT chk_hayvan_asi CHECK (asi_durumu IN ('Tam', 'Eksik', 'Asisiz')),
    CONSTRAINT chk_hayvan_durum CHECK (durum IN ('Barinakta', 'Sahiplenildi', 'Tedavide'))
);

-- Tablo 4: asi_kayitlari
CREATE TABLE asi_kayitlari (
    asi_id          serial,
    hayvan_id       int          NOT NULL,
    asi_adi         varchar(100) NOT NULL,
    uygulama_tarihi date         NOT NULL DEFAULT CURRENT_DATE,
    sonraki_tarih   date,
    veteriner_adi   varchar(100),

    CONSTRAINT pk_asi_kayitlari PRIMARY KEY (asi_id),
    CONSTRAINT fk_asi_hayvan FOREIGN KEY (hayvan_id)
        REFERENCES hayvanlar (hayvan_id) ON DELETE CASCADE
);

-- Tablo 5: sahiplenme_basvurulari
CREATE TABLE sahiplenme_basvurulari (
    basvuru_id           int         DEFAULT nextval('seq_basvuru_id'),
    hayvan_id            int         NOT NULL,
    kullanici_id         int         NOT NULL,
    basvuru_tarihi       timestamp   DEFAULT CURRENT_TIMESTAMP,
    basvuru_notu         text,
    durum                varchar(20) NOT NULL DEFAULT 'Beklemede',
    degerlendirme_tarihi timestamp,

    CONSTRAINT pk_sahiplenme_basvurulari PRIMARY KEY (basvuru_id),
    CONSTRAINT fk_basvuru_hayvan FOREIGN KEY (hayvan_id)
        REFERENCES hayvanlar (hayvan_id) ON DELETE RESTRICT,
    CONSTRAINT fk_basvuru_kullanici FOREIGN KEY (kullanici_id)
        REFERENCES kullanicilar (kullanici_id) ON DELETE CASCADE,
    CONSTRAINT chk_basvuru_durum CHECK (durum IN ('Beklemede', 'Onaylandi', 'Reddedildi'))
);

-- Tablo 6: sistem_loglari
CREATE TABLE sistem_loglari (
    log_id           serial,
    olay_tipi        varchar(50) NOT NULL,
    aciklama         text        NOT NULL,
    olusturma_zamani timestamp   DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_sistem_loglari PRIMARY KEY (log_id)
);

-- ----------------------------------------------------------------------------
-- 3. INDEX TANIMLARI (Arayuz aramalari icin - Proje Madde 7)
-- ----------------------------------------------------------------------------
CREATE INDEX idx_hayvan_tur_durum ON hayvanlar (tur, durum);
CREATE INDEX idx_hayvan_mikrocip  ON hayvanlar (mikrocip_no);
