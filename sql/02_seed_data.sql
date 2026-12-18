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

-- ----------------------------------------------------------------------------
-- 1. BARINAKLAR (10 kayit)
--    Not: 10 numarali barinak (Odunpazari) TAM DOLU (kapasite=1, doluluk=1)
--         Trigger 2 kapasite engeli testinde kullanilacak!
-- ----------------------------------------------------------------------------
INSERT INTO barinaklar (ad, sehir, adres, kapasite, mevcut_doluluk, toplam_sahiplendirme) VALUES
    ('Sisli Pati Evi',                    'Istanbul',  'Halaskargazi Cad. No:45 Sisli',        10, 3, 1),
    ('Kadikoy Can Dostlar Barinagi',      'Istanbul',  'Bagdat Cad. No:112 Kadikoy',             8, 2, 1),
    ('Besiktas Sokak Hayvanlari Merkezi', 'Istanbul',  'Ihlamurdere Cad. No:28 Besiktas',        6, 2, 0),
    ('Cankaya Sevgi Barinagi',            'Ankara',    'Tunalihilmi Cad. No:88 Cankaya',        12, 2, 1),
    ('Yenimahalle Umut Barinagi',         'Ankara',    'Ivedik Cad. No:54 Yenimahalle',          8, 1, 0),
    ('Karsiyaka Pati Yuvasi',             'Izmir',     'Cemal Gursel Cad. No:33 Karsiyaka',     10, 2, 1),
    ('Bornova Hayvan Bakimevi',           'Izmir',     'Kazimdirik Mah. No:19 Bornova',          6, 1, 0),
    ('Nilufer Dostlar Barinagi',          'Bursa',     'Fatih Sultan Mehmet Bulv. No:70',        8, 1, 0),
    ('Muratpasa Gunisigi Barinagi',       'Antalya',   'Lara Cad. No:91 Muratpasa',              6, 1, 0),
    ('Odunpazari Kucuk Patiler',          'Eskisehir', 'Ataturk Bulv. No:12 Odunpazari',         1, 1, 0);

-- ----------------------------------------------------------------------------
-- 2. KULLANICILAR (12 kayit: 2 admin, 10 user)
--    Demo giris bilgileri:
--      Admin: admin@pawmatch.com / admin123
--      User:  user@pawmatch.com  / 123456
-- ----------------------------------------------------------------------------
INSERT INTO kullanicilar (ad_soyad, email, sifre_hash, telefon, rol) VALUES
    ('Ilke Asan',     'admin@pawmatch.com',      '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', '0532 100 00 01', 'admin'),
    ('Emre Balic',    'emre.admin@pawmatch.com', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', '0532 100 00 02', 'admin'),
    ('Zeynep Yilmaz', 'user@pawmatch.com',       '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0533 201 11 01', 'user'),
    ('Ahmet Kaya',    'ahmet.kaya@mail.com',     '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0534 202 22 02', 'user'),
    ('Elif Demir',    'elif.demir@mail.com',     '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0535 203 33 03', 'user'),
    ('Burak Celik',   'burak.celik@mail.com',    '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0536 204 44 04', 'user'),
    ('Selin Arslan',  'selin.arslan@mail.com',   '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0537 205 55 05', 'user'),
    ('Mert Ozkan',    'mert.ozkan@mail.com',     '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0538 206 66 06', 'user'),
    ('Deniz Sahin',   'deniz.sahin@mail.com',    '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0539 207 77 07', 'user'),
    ('Ceren Aydin',   'ceren.aydin@mail.com',    '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0541 208 88 08', 'user'),
    ('Kaan Koc',      'kaan.koc@mail.com',       '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0542 209 99 09', 'user'),
    ('Nazli Kurt',    'nazli.kurt@mail.com',     '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '0543 210 10 10', 'user');

-- ----------------------------------------------------------------------------
-- 3. HAYVANLAR (20 kayit -> seq_hayvan_id otomatik 101..120 atar)
--    Dagilim: 14 'Barinakta', 2 'Tedavide' (107, 114), 4 'Sahiplenildi' (117..120)
--    Barinak mevcut_doluluk ve toplam_sahiplendirme sayilariyla %100 tutarlidir!
-- ----------------------------------------------------------------------------
INSERT INTO hayvanlar (mikrocip_no, ad, tur, cins, yas, cinsiyet, saglik_durumu, asi_durumu, durum, barinak_id, giris_tarihi, foto_url) VALUES
    ('TR-900-0101', 'Pamuk',   'Kedi',   'Van Kedisi',        2, 'D', 'Saglikli',   'Tam',    'Barinakta',    1, '2026-10-05', 'https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0102', 'Karabas', 'Kopek',  'Golden Retriever',  3, 'E', 'Saglikli',   'Tam',    'Barinakta',    1, '2026-10-12', 'https://images.unsplash.com/photo-1552053831-71594a27632d?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0103', 'Boncuk',  'Kedi',   'Tekir',             1, 'D', 'Saglikli',   'Eksik',  'Barinakta',    1, '2026-11-01', 'https://images.unsplash.com/photo-1573865526739-10659fec78a5?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0104', 'Pasa',    'Kopek',  'Labrador',          4, 'E', 'Saglikli',   'Tam',    'Barinakta',    2, '2026-10-18', 'https://images.unsplash.com/photo-1587300003388-59208cc962cb?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0105', 'Minik',   'Kedi',   'Sarman',            0, 'E', 'Ozel Bakim', 'Asisiz', 'Barinakta',    2, '2026-11-20', 'https://images.unsplash.com/photo-1495360010541-f48722b34f7d?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0106', 'Mavi',    'Kus',    'Muhabbet Kusu',     1, 'E', 'Saglikli',   'Asisiz', 'Barinakta',    3, '2026-11-05', 'https://images.unsplash.com/photo-1552728089-57bdde30beb3?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0107', 'Duman',   'Kedi',   'Tekir',             5, 'E', 'Tedavide',   'Eksik',  'Tedavide',     3, '2026-11-10', 'https://images.unsplash.com/photo-1533738363-b7f9aef128ce?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0108', 'Karamel', 'Kopek',  'Beagle',            2, 'D', 'Saglikli',   'Tam',    'Barinakta',    4, '2026-10-25', 'https://images.unsplash.com/photo-1505628346881-b72b27e84530?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0109', 'Kartopu', 'Tavsan', 'Hollanda Lop',      1, 'D', 'Saglikli',   'Eksik',  'Barinakta',    4, '2026-11-14', 'https://images.unsplash.com/photo-1585110396000-c9ffd4e4b308?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0110', 'Kont',    'Kopek',  'Kangal Melezi',     6, 'E', 'Saglikli',   'Tam',    'Barinakta',    5, '2026-10-28', 'https://images.unsplash.com/photo-1543466835-00a7907e9de1?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0111', 'Loki',    'Kedi',   'Scottish Fold',     2, 'E', 'Saglikli',   'Tam',    'Barinakta',    6, '2026-11-02', 'https://images.unsplash.com/photo-1574158622682-e40e69881006?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0112', 'Cakil',   'Kopek',  'Terrier',           7, 'D', 'Ozel Bakim', 'Eksik',  'Barinakta',    6, '2026-11-08', 'https://images.unsplash.com/photo-1517849845537-4d257902454a?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0113', 'Tarcin',  'Kedi',   'Calico',            3, 'D', 'Saglikli',   'Eksik',  'Barinakta',    7, '2026-11-12', 'https://images.unsplash.com/photo-1519052537078-e6302a4968d4?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0114', 'Bobi',    'Kopek',  'Cocker',            4, 'E', 'Tedavide',   'Asisiz', 'Tedavide',     8, '2026-11-18', 'https://images.unsplash.com/photo-1583511655857-d19b40a7a54e?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0115', 'Limon',   'Kus',    'Sultan Papagani',   2, 'D', 'Saglikli',   'Asisiz', 'Barinakta',    9, '2026-11-22', 'https://images.unsplash.com/photo-1522926193341-e9ffd686c60f?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0116', 'Poyraz',  'Kopek',  'Husky',             3, 'E', 'Saglikli',   'Tam',    'Barinakta',   10, '2026-11-25', 'https://images.unsplash.com/photo-1605568427561-40dd23c2acea?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0117', 'Badem',   'Kedi',   'British Shorthair', 2, 'D', 'Saglikli',   'Tam',    'Sahiplenildi', 1, '2026-08-15', 'https://images.unsplash.com/photo-1592194996308-7b43878e84a6?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0118', 'Rex',     'Kopek',  'Alman Kurdu',       3, 'E', 'Saglikli',   'Tam',    'Sahiplenildi', 2, '2026-08-22', 'https://images.unsplash.com/photo-1589941013453-ec89f33b5e95?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0119', 'Zeytin',  'Kedi',   'Bombay',            1, 'D', 'Saglikli',   'Tam',    'Sahiplenildi', 4, '2026-09-01', 'https://images.unsplash.com/photo-1526336024174-e58f5cdd8e13?auto=format&fit=crop&w=600&q=80'),
    ('TR-900-0120', 'Findik',  'Tavsan', 'Ankara Tavsani',    1, 'E', 'Saglikli',   'Tam',    'Sahiplenildi', 6, '2026-09-10', 'https://images.unsplash.com/photo-1535241749838-299277b6305f?auto=format&fit=crop&w=600&q=80');

-- ----------------------------------------------------------------------------
-- 4. ASI KAYITLARI (27 kayit)
--    Kural: 0 asi = 'Asisiz', 1 asi = 'Eksik', 2+ asi = 'Tam'
--    Not: 103 (Boncuk) su an 1 asili ('Eksik') -> Trigger 3 testi icin hazir!
-- ----------------------------------------------------------------------------
INSERT INTO asi_kayitlari (hayvan_id, asi_adi, uygulama_tarihi, sonraki_tarih, veteriner_adi) VALUES
    (101, 'Karma Asi',      '2026-10-08', '2027-10-08', 'Vet. Dr. Ayse Yilmaz'),
    (101, 'Kuduz Asisi',    '2026-10-22', '2027-10-22', 'Vet. Dr. Ayse Yilmaz'),
    (102, 'Karma Asi',      '2026-10-15', '2027-10-15', 'Vet. Dr. Ayse Yilmaz'),
    (102, 'Kuduz Asisi',    '2026-10-29', '2027-10-29', 'Vet. Dr. Ayse Yilmaz'),
    (103, 'Karma Asi',      '2026-11-03', '2027-11-03', 'Vet. Dr. Ayse Yilmaz'),
    (104, 'Karma Asi',      '2026-10-20', '2027-10-20', 'Vet. Dr. Mehmet Kaya'),
    (104, 'Kuduz Asisi',    '2026-11-04', '2027-11-04', 'Vet. Dr. Mehmet Kaya'),
    (107, 'Karma Asi',      '2026-11-12', '2027-11-12', 'Vet. Dr. Selin Demir'),
    (108, 'Karma Asi',      '2026-10-27', '2027-10-27', 'Vet. Dr. Caner Oz'),
    (108, 'Kuduz Asisi',    '2026-11-10', '2027-11-10', 'Vet. Dr. Caner Oz'),
    (109, 'Parazit Asisi',  '2026-11-16', '2027-05-16', 'Vet. Dr. Caner Oz'),
    (110, 'Karma Asi',      '2026-10-30', '2027-10-30', 'Vet. Dr. Caner Oz'),
    (110, 'Kuduz Asisi',    '2026-11-14', '2027-11-14', 'Vet. Dr. Caner Oz'),
    (111, 'Karma Asi',      '2026-11-05', '2027-11-05', 'Vet. Dr. Ece Arslan'),
    (111, 'Kuduz Asisi',    '2026-11-19', '2027-11-19', 'Vet. Dr. Ece Arslan'),
    (112, 'Kuduz Asisi',    '2026-11-11', '2027-11-11', 'Vet. Dr. Ece Arslan'),
    (113, 'Karma Asi',      '2026-11-15', '2027-11-15', 'Vet. Dr. Ece Arslan'),
    (116, 'Karma Asi',      '2026-11-26', '2027-11-26', 'Vet. Dr. Burak Sahin'),
    (116, 'Kuduz Asisi',    '2026-12-05', '2027-12-05', 'Vet. Dr. Burak Sahin'),
    (117, 'Karma Asi',      '2026-08-18', '2027-08-18', 'Vet. Dr. Ayse Yilmaz'),
    (117, 'Kuduz Asisi',    '2026-09-01', '2027-09-01', 'Vet. Dr. Ayse Yilmaz'),
    (118, 'Karma Asi',      '2026-08-25', '2027-08-25', 'Vet. Dr. Mehmet Kaya'),
    (118, 'Kuduz Asisi',    '2026-09-08', '2027-09-08', 'Vet. Dr. Mehmet Kaya'),
    (119, 'Karma Asi',      '2026-09-03', '2027-09-03', 'Vet. Dr. Caner Oz'),
    (119, 'Kuduz Asisi',    '2026-09-17', '2027-09-17', 'Vet. Dr. Caner Oz'),
    (120, 'Karma Asi',      '2026-09-12', '2027-09-12', 'Vet. Dr. Ece Arslan'),
    (120, 'Parazit Asisi',  '2026-09-26', '2027-03-26', 'Vet. Dr. Ece Arslan');

-- ----------------------------------------------------------------------------
-- 5. SAHIPLENME BASVURULARI (14 kayit -> seq_basvuru_id otomatik 1001..1014 atar)
--    Not: 101 (Pamuk) ve 102 (Karabas) icin 2'ser 'Beklemede' basvuru var ->
--         Trigger 1 testinde biri onaylaninca digeri otomatik 'Reddedildi' olacak!
--    Not: 103, 105, 106, 109, 110, 112, 113, 115, 116 HIC basvuru almadi ->
--         EXCEPT ("Ilgi Bekleyen Hayvanlar") sorgusu icin hazir!
-- ----------------------------------------------------------------------------
INSERT INTO sahiplenme_basvurulari (hayvan_id, kullanici_id, basvuru_tarihi, basvuru_notu, durum, degerlendirme_tarihi) VALUES
    (117,  4, '2026-09-05 10:15:00', 'Evimde daha once kedi baktim, tum ekipmanlarim hazir.',        'Onaylandi',  '2026-09-07 14:30:00'),
    (118,  5, '2026-09-10 11:20:00', 'Bahceli mustakil evimiz var, gunluk yuruyus yapabiliriz.',      'Onaylandi',  '2026-09-12 16:00:00'),
    (119,  6, '2026-09-20 09:45:00', 'Evden calisiyorum, Zeytin ile surekli ilgilenebilirim.',        'Onaylandi',  '2026-09-22 13:10:00'),
    (120,  7, '2026-09-28 15:00:00', 'Tavsan bakimi konusunda deneyimliyim, genis alanimiz var.',     'Onaylandi',  '2026-09-30 11:00:00'),
    (101,  3, '2026-12-01 10:00:00', 'Pamuk cok sevimli, balkonlarimiz fileli ve guvenli.',           'Beklemede',  NULL),
    (101,  8, '2026-12-02 14:20:00', 'Ailece kedi sahiplenmek istiyoruz, veterinerimiz yakin.',       'Beklemede',  NULL),
    (102,  3, '2026-12-03 16:40:00', 'Karabas ile her sabah sahilde yuruyus yapabilirim.',            'Beklemede',  NULL),
    (102,  9, '2026-12-04 09:30:00', 'Buyuk bahceli evimiz var, kopek bakimi tecrubemiz mevcut.',     'Beklemede',  NULL),
    (104, 10, '2026-12-05 13:15:00', 'Pasa cok uysal gorunuyor, sicak bir yuva sunmak istiyorum.',    'Beklemede',  NULL),
    (108, 11, '2026-12-06 17:05:00', 'Karamel icin Ankara ici hemen teslim alabilirim.',              'Beklemede',  NULL),
    (111, 12, '2026-12-07 11:50:00', 'Loki ile ilgilenmek icin bol vaktim var.',                      'Beklemede',  NULL),
    (117,  9, '2026-09-06 12:00:00', 'Badem icin basvurmak istiyorum.',                               'Reddedildi', '2026-09-07 14:30:00'),
    (118, 10, '2026-09-11 18:10:00', 'Rex cok tatli, sahiplenmek isterim.',                           'Reddedildi', '2026-09-12 16:00:00'),
    (104, 12, '2026-11-28 08:45:00', 'Kisa sureli misafir etmek istiyorum.',                          'Reddedildi', '2026-11-29 10:00:00');

-- ----------------------------------------------------------------------------
-- 6. SISTEM LOGLARI (10 kayit)
-- ----------------------------------------------------------------------------
INSERT INTO sistem_loglari (olay_tipi, aciklama, olusturma_zamani) VALUES
    ('SISTEM_KURULUM', 'PawMatch veritabani baslangic verileri yuklendi.',                        '2026-08-15 09:00:00'),
    ('HAYVAN_EKLE',    '117 nolu hayvan (Badem) Sisli Pati Evi barinagina kaydedildi.',           '2026-08-15 10:00:00'),
    ('HAYVAN_EKLE',    '118 nolu hayvan (Rex) Kadikoy Can Dostlar Barinagina kaydedildi.',        '2026-08-22 11:30:00'),
    ('BASVURU_ONAY',   '1001 nolu basvuru onaylandi, 117 nolu hayvan (Badem) sahiplenildi.',      '2026-09-07 14:30:00'),
    ('BASVURU_ONAY',   '1002 nolu basvuru onaylandi, 118 nolu hayvan (Rex) sahiplenildi.',        '2026-09-12 16:00:00'),
    ('BASVURU_ONAY',   '1003 nolu basvuru onaylandi, 119 nolu hayvan (Zeytin) sahiplenildi.',     '2026-09-22 13:10:00'),
    ('BASVURU_ONAY',   '1004 nolu basvuru onaylandi, 120 nolu hayvan (Findik) sahiplenildi.',     '2026-09-30 11:00:00'),
    ('ASI_EKLE',       '101 nolu hayvan (Pamuk) Kuduz Asisi tamamlandi, asi durumu Tam oldu.',    '2026-10-22 15:20:00'),
    ('ASI_EKLE',       '103 nolu hayvan (Boncuk) ilk Karma Asisi yapildi, asi durumu Eksik oldu.','2026-11-03 12:10:00'),
    ('HAYVAN_EKLE',    '116 nolu hayvan (Poyraz) Odunpazari barinagina eklendi (kapasite doldu).','2026-11-25 16:45:00');

-- ----------------------------------------------------------------------------
-- 7. KONTROL SORGUSU (Her tabloda >= 10 kayit oldugunu tek bakista dogrula)
-- ----------------------------------------------------------------------------
SELECT 'barinaklar'             AS tablo, COUNT(*) AS kayit_sayisi FROM barinaklar
UNION ALL
SELECT 'kullanicilar'           AS tablo, COUNT(*) AS kayit_sayisi FROM kullanicilar
UNION ALL
SELECT 'hayvanlar'              AS tablo, COUNT(*) AS kayit_sayisi FROM hayvanlar
UNION ALL
SELECT 'asi_kayitlari'          AS tablo, COUNT(*) AS kayit_sayisi FROM asi_kayitlari
UNION ALL
SELECT 'sahiplenme_basvurulari' AS tablo, COUNT(*) AS kayit_sayisi FROM sahiplenme_basvurulari
UNION ALL
SELECT 'sistem_loglari'         AS tablo, COUNT(*) AS kayit_sayisi FROM sistem_loglari;
