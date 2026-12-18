# PawMatch — Arayüz Ekibi (UI-1 & UI-2) Entegrasyon ve Tasarım Şartnamesi

> [!IMPORTANT]
> **Bu Belge Nedir?**
> Bu doküman, SQL ekibi (`SQL-1`, `SQL-2`) ile Arayüz ekibi (`UI-1`, `UI-2`) arasındaki **resmî sözleşmedir**. Arayüz ekibi AI araçlarını kullanarak kod üretirken bu belgedeki **tablo/sütun adlarına, fonksiyon imzalarına, mimari kurallara ve tasarım sistemine %100 bağlı kalmalıdır.** Böylece akşam entegrasyonda tek bir sütun uyuşmazlığı yaşanmaz ve arayüz sıradan "varsayılan AI şablonu" gibi değil, profesyonel bir ürün gibi görünür.

---

## 1. Çalışma Akışı: Kim Ne Zaman Başlıyor?

SQL bitene kadar Arayüz ekibinin boş beklemesine gerek yoktur; **Hibrit Paralel Akış** uygulanır:

| Aşama | Süre | SQL Ekibi (`SQL-1`, `SQL-2`) | Arayüz Ekibi (`UI-1`, `UI-2`) |
| :--- | :--- | :--- | :--- |
| **1. Temel Kurulum** | İlk 60–90 dk | `01_schema.sql` + `02_seed_data.sql` dosyalarını tamamlayıp GitHub'a push eder. | **DB'yi beklemeden** `.streamlit/config.toml`, `assets/styles.css`, giriş/kayıt tasarımı ve bu belgedeki birebir aynı sütun adlarıyla sahte (mock) veri üzerinden görsel arayüzü kurar. |
| **2. İlk Bağlantı** | 90. dk | `03_views_functions_triggers.sql` (View, 3 Fonksiyon, 3 Trigger) geliştirir. | `01_schema.sql` + `02_seed_data.sql`'i kendi yerel PostgreSQL'ine yükler, `app/db.py` ile gerçek CRUD ve giriş/kayıt bağlantılarını aktif eder. |
| **3. Tam Entegrasyon** | 3–4. saat | Fonksiyon ve Trigger dosyalarını push eder, test senaryolarını doğrular. | `03_views_functions_triggers.sql`'i yükler; View, Fonksiyon, `EXCEPT`, `HAVING` ve Trigger `RAISE NOTICE` bildirimlerini ekranlara bağlar. |

---

## 2. Kilitli Mimari Kurallar (AI'a Kesinlikle Verilecek Kısıtlar)

1. **Arayüz dosyalarında (`views/*.py`) ASLA ham SQL yazılmaz.** Tüm SQL sorguları ve PostgreSQL çağrıları yalnızca **`app/db.py`** içinde toplanır.
2. **Sütun veya fonksiyon adı uydurulmaz.** Aşağıdaki sözleşmede olmayan hiçbir sütun, tablo veya fonksiyon adı kullanılmaz. Değişiklik gerekiyorsa önce SQL ekibine bildirilir.
3. **Standart Dönüş Formatı:** `app/db.py` içindeki her yazma (INSERT/UPDATE/DELETE) fonksiyonu **tek bir standart format** döndürür:
   ```python
   # Başarılı veya hatalı her yazma işlemi şu sözlüğü (dict) döndürür:
   {
       "ok": True,                # bool: işlem başarılı mı?
       "data": result_rows,       # list[dict] veya tek değer (ör. yeni ID)
       "notices": ["..."],        # list[str]: PostgreSQL Trigger RAISE NOTICE mesajları!
       "error": None              # str | None: kullanıcı dostu Türkçe hata mesajı
   }
   ```
4. **Trigger Bildirimleri Zorunludur (Madde 12):** `db.py` her sorgudan önce `conn.notices.clear()` çağırır, `commit()` sonrası `conn.notices` listesini temizleyip `notices` alanında döndürür. Arayüzde `notices` boş değilse **özel "Veritabanı Trigger Bildirimi" kutusu** gösterilir.
5. **Ham Python / PostgreSQL Hataları Ekrana Basılmaz:** `psycopg2.Error` yakalanır ve `pgcode` değerine göre kullanıcı dostu Türkçe mesaja çevrilir:
   - `23503` (Foreign Key / `ON DELETE RESTRICT`) → *"Bu kayıt ilişkili başka kayıtlar (ör. aktif başvurular veya barınaktaki hayvanlar) bulunduğu için silinemez."*
   - `23514` (`CHECK` sayı/değer kısıtı) → *"Girilen değer veritabanı kısıtlarına uygun değil (ör. yaş 0–30 aralığında, kapasite 0'dan büyük olmalıdır)."*
   - `23505` (`UNIQUE` kısıtı) → *"Bu değer (ör. e-posta veya mikroçip numarası) sistemde zaten kayıtlı."*
   - `P0001` (`RAISE EXCEPTION` — Trigger engeli) → Trigger'ın kendi Türkçe hata mesajı (`e.diag.message_primary`) doğrudan şık uyarı kutusunda gösterilir.

---

## 3. Kilitli Veritabanı Sözleşmesi (Tablolar, View, Fonksiyonlar, Trigger'lar)

### A. Tablo ve Sütun İsimleri (Birebir Aynı Kullanılacak)

| Tablo | Kilitli Sütunlar ve Değer Kümeleri |
| :--- | :--- |
| `barinaklar` | `barinak_id`, `ad`, `sehir`, `adres`, `kapasite` (`>0`), `mevcut_doluluk` (`0..kapasite`), `toplam_sahiplendirme` (`>=0`) |
| `kullanicilar` | `kullanici_id`, `ad_soyad`, `email` (UNIQUE), `sifre_hash`, `telefon`, `rol` (`'admin'` \| `'user'`), `kayit_tarihi` |
| `hayvanlar` | `hayvan_id` (`seq_hayvan_id`), `mikrocip_no` (UNIQUE, INDEX), `ad`, `tur` (INDEX), `cins`, `yas` (`0..30`), `cinsiyet` (`'E'` \| `'D'`), `saglik_durumu` (`'Saglikli'` \| `'Tedavide'` \| `'Ozel Bakim'`), `asi_durumu` (`'Tam'` \| `'Eksik'` \| `'Asisiz'`), `durum` (`'Barinakta'` \| `'Sahiplenildi'` \| `'Tedavide'`), `barinak_id`, `giris_tarihi`, `foto_url` *(opsiyonel)* |
| `asi_kayitlari` | `asi_id`, `hayvan_id`, `asi_adi`, `uygulama_tarihi`, `sonraki_tarih`, `veteriner_adi` |
| `sahiplenme_basvurulari` | `basvuru_id` (`seq_basvuru_id`), `hayvan_id`, `kullanici_id`, `basvuru_tarihi`, `basvuru_notu`, `durum` (`'Beklemede'` \| `'Onaylandi'` \| `'Reddedildi'`), `degerlendirme_tarihi` |
| `sistem_loglari` | `log_id`, `olay_tipi`, `aciklama`, `olusturma_zamani` |

> [!CAUTION]
> **Türkçe Karakter Kuralı (`CHECK` değerleri):**
> Veritabanındaki sabit durum değerleri (`'Barinakta'`, `'Sahiplenildi'`, `'Saglikli'`, `'Ozel Bakim'`, `'Asisiz'`, `'Onaylandi'`) **ASCII** tutulur; arayüzde kullanıcıya gösterilirken güzel Türkçe etiketlerle (`"Barınakta"`, `"Sağlıklı"`, `"Özel Bakım"`, `"Aşısız"`, `"Onaylandı"`) eşleştirilir! Bu sayede hem SQL `CHECK` hatası hem de Türkçe arayüz bozukluğu yaşanmaz.

### B. Kilitli View, Fonksiyon ve Trigger Çağrıları

| Nesne | Arayüzden Çağrı Şekli | Dönen Sütunlar / Etki |
| :--- | :--- | :--- |
| **VIEW** *(Madde 6)* | `SELECT * FROM vw_musait_hayvanlar_detay` | `hayvan_id`, `mikrocip_no`, `ad`, `tur`, `cins`, `yas`, `cinsiyet`, `saglik_durumu`, `asi_durumu`, `barinak_adi`, `sehir`, `toplam_asi_sayisi`, `foto_url` |
| **INDEX Arama** *(Madde 5 & 7)* | `WHERE tur = %s AND durum = 'Barinakta'` veya `WHERE mikrocip_no = %s` | İndeksli sütunlar (`idx_hayvan_tur_durum`, `idx_hayvan_mikrocip`) üzerinden hızlı filtreleme |
| **SEQUENCE Insert** *(Madde 8)* | Yeni hayvan → `nextval('seq_hayvan_id')`<br>Yeni başvuru → `nextval('seq_basvuru_id')` | Formda ID sorulmaz; kayıt sonrası atanan otomatik ID kullanıcıya gösterilir (`Başvuru No: #1013`) |
| **EXCEPT Sorgusu** *(Madde 9)* | Barınaktaki müsait hayvanlar `EXCEPT` başvurusu olan hayvanlar | *"İlgi Bekleyen Hayvanlar"* sekmesinde listelenir |
| **HAVING Sorgusu** *(Madde 10)* | Barınak/tür bazlı `COUNT`, `AVG(yas)`, `MIN(yas)`, `MAX(yas)` + `HAVING COUNT(*) >= %s` | Kullanıcıdan slider/input ile alınan minimum eşik değere göre özet tablo + bar grafik |
| **Fonksiyon 1 (RECORD + CURSOR)** *(Madde 11)* | `SELECT * FROM fn_barinak_saglik_ozeti(%s)` *(param: `barinak_id`)* | `hayvan_id`, `hayvan_adi`, `tur`, `asi_durumu`, `saglik_durumu`, `oncelik_etiketi` |
| **Fonksiyon 2** *(Madde 11)* | `SELECT * FROM fn_uygun_hayvan_ara(%s, %s)` *(params: `tur`, `max_yas`)* | `hayvan_id`, `mikrocip_no`, `ad`, `tur`, `cins`, `yas`, `asi_durumu`, `barinak_adi`, `sehir`, `foto_url` |
| **Fonksiyon 3** *(Madde 11)* | `SELECT * FROM fn_sehir_barinak_doluluk(%s)` *(param: `sehir`)* | `barinak_id`, `barinak_adi`, `kapasite`, `mevcut_doluluk`, `doluluk_yuzdesi`, `toplam_sahiplendirme`, `bekleyen_basvuru` |
| **Trigger 1** *(Madde 12)* | `UPDATE sahiplenme_basvurulari SET durum = 'Onaylandi' WHERE basvuru_id = %s` | Hayvan `'Sahiplenildi'`, barınak doluluk `-1`, toplam sahiplendirme `+1`, diğer bekleyenler `'Reddedildi'`, **`RAISE NOTICE` döner** |
| **Trigger 2** *(Madde 12)* | `INSERT INTO hayvanlar (...) VALUES (...)` | Barınak doluysa `RAISE EXCEPTION` (engel); yer varsa doluluk `+1`, **`RAISE NOTICE` döner** |
| **Trigger 3** *(Madde 12)* | `INSERT INTO asi_kayitlari (...) VALUES (...)` | Hayvanın `asi_durumu` (`'Eksik'` / `'Tam'`) otomatik güncellenir, **`RAISE NOTICE` döner** |

---

## 4. Ekran Bazlı Görev ve Fonksiyon Haritası

### `UI-1` Sorumluluğu: Giriş/Kayıt + Aday (`user`) Paneli
1. **Giriş & Kayıt Ekranı (`auth.py`):**
   - Sol tarafta PawMatch marka alanı (sıcak karşılama mesajı + canlı özet istatistik: kaç hayvan yuva bekliyor, kaç hayvan sahiplendirildi), sağ tarafta temiz sekmeli **Giriş Yap / Kayıt Ol** kartı.
   - Kayıt olan yeni kullanıcılar varsayılan olarak `'user'` rolüyle eklenir. Şifreler SHA-256 (`hashlib`) ile saklanır.
2. **Sahiplendirme Vitrini (`user_panel.py` — Sekme 1):**
   - Üstte temiz filtre çubuğu: **Tür seçimi** (INDEX), **Maksimum yaş** (`fn_uygun_hayvan_ara`), **Mikroçip ile hızlı arama** (INDEX), **Şehir filtresi**.
   - Varsayılan görünüm `vw_musait_hayvanlar_detay` VIEW'ından beslenir.
   - Hayvanlar sıkıcı tablo yerine **3 sütunlu modern kart ızgarasında** gösterilir (ad, tür/cins, yaş, cinsiyet, renkli aşı/sağlık rozetleri, barınak & şehir, **"Başvuru Yap"** butonu).
   - **"Başvuru Yap"** tıklanınca modal (`@st.dialog`) açılır; aday başvuru notunu yazar → `INSERT` çalışır → `seq_basvuru_id` ile atanan numara ekranda onay mesajıyla gösterilir!
3. **İlgi Bekleyen Hayvanlar (`user_panel.py` — Sekme 2):**
   - `EXCEPT` sorgusunu çağırır: *"Henüz hiç başvuru almamış, ilk adımı bekleyen dostlarımız"* başlığıyla kart listesi sunar.
4. **Başvurularım (`user_panel.py` — Sekme 3):**
   - Giriş yapan kullanıcının kendi başvurularını durum rozetleriyle (`Beklemede`, `Onaylandı`, `Reddedildi`) listeler.
   - Durumu `'Beklemede'` olan başvurular için **Notu Güncelle (`UPDATE`)** ve **Başvuruyu İptal Et (`DELETE`)** butonları sunar (Madde 4).

### `UI-2` Sorumluluğu: Yönetici (`admin`) Paneli + İstatistik & Raporlar
1. **Yönetici Özet Panosu (`admin_panel.py` — Üst Şerit):**
   - 4 adet şık KPI kartı: *Müsait Hayvan*, *Bekleyen Başvurular*, *Toplam Sahiplendirme*, *Ortalama Barınak Doluluğu (%)*.
2. **Başvuru Değerlendirme (`admin_panel.py` — Sekme 1):**
   - Bekleyen başvuruları aday bilgileri ve notuyla listeler.
   - **Onayla** ve **Reddet** butonları.
   - **Onayla** tıklandığında **Trigger 1** tetiklenir → Ekranda belirgin **Trigger Bildirim Kutusu** çıkar ve üstteki doluluk/sahiplendirme KPI'ları anında güncellenir!
3. **Hayvan & Aşı Yönetimi (`admin_panel.py` — Sekme 2):**
   - **Yeni Hayvan Ekle (`INSERT` + `seq_hayvan_id`):** Form gönderildiğinde **Trigger 2** tetiklenir → Kapasite doluysa uyarı verir; yer varsa yeni ID ve güncel doluluk oranını Trigger Bildirimi olarak gösterir.
   - **Hayvan Güncelle (`UPDATE`):** Sağlık durumu, aşı durumu veya barınak bilgisi güncellenebilir.
   - **Hayvan Sil (`DELETE`):** Başvurusu olan hayvan silinmeye çalışıldığında `ON DELETE RESTRICT` yakalanır ve anlaşılır Türkçe uyarı verilir; başvurusuz hayvan silinirse aşı kayıtlarının `ON DELETE CASCADE` ile temizlendiği belirtilir.
   - **Aşı Kaydı Ekle (`INSERT`):** Seçilen hayvana yeni aşı eklendiğinde **Trigger 3** tetiklenir → Hayvanın `asi_durumu` otomatik güncellenir ve Trigger Bildirimi gösterilir!
4. **Raporlar, Fonksiyonlar & Sistem Logları (`reports_panel.py`):**
   - **Barınak Sağlık & Öncelik Raporu:** Barınak seçilir → **`fn_barinak_saglik_ozeti` (RECORD + CURSOR)** çağrılır, öncelik etiketleri renkli rozetle gösterilir.
   - **Şehir Bazlı Doluluk Analizi:** Şehir seçilir → **`fn_sehir_barinak_doluluk`** çağrılır, kapasite/doluluk `%` değerleri ilerleme çubuğu (`ProgressColumn`) ve grafikle gösterilir.
   - **Aggregate + HAVING Raporu:** Kullanıcı kaydırıcı (`st.slider`) ile minimum hayvan sayısını seçer → `GROUP BY ... HAVING COUNT(*) >= X` sonucu tablo + sütun grafiğiyle gösterilir.
   - **Canlı Sistem & Trigger Logları:** `sistem_loglari` tablosu en yeniden eskiye listelenir (sunumda trigger'ların veritabanına yazdığı kanıt olarak harika görünür!).

---

## 5. Standart AI Tasarımından Kurtulma: PawMatch Tasarım Sistemi

> [!NOTE]
> **Görsel Referanslarımız:** Bu tasarım sistemi, iki gerçek ve çok başarılı Türk sahiplendirme platformunun güçlü yönlerinin sentezidir:
> - **[SemtPati (semtpati.org)](https://semtpati.org/):** Derin lacivert (`#0A284B`) + canlı turkuaz (`#1EC8D2`) + sıcak amber (`#FFC35A`) paleti, `Sora` tipografisi, yuvarlak hap filtre çubuğu (`45px` radius), sosyal kanıt etki kartı ve sıcak hikâye dili.
> - **[Şişli Belediyesi Veteriner Hizmetleri](https://veteriner.sisli.bel.tr/sahiplendirme):** Kurumsal güven veren bol beyaz boşluklu başlık (`eyebrow + koyu lacivert H1`), tam boy yuvarlatılmış (`24–30px`) fotoğraf kartları, fotoğraf üzeri okunaklı alt gradient ve sahiplenilen hayvanlarda köşe `SAHİPLENİLDİ` rozeti.

> [!WARNING]
> **AI'ın Yaptığı Klasik Hatalar (KESİNLİKLE YASAK!):**
> - Varsayılan Streamlit kırmızı (`#FF4B4B`) veya jenerik AI mor/neon mavi (`#6366F1`, `#8B5CF6`) gradient renkler
> - Her başlığa ve butona emoji yığmak (`🚀✨🔥🐾💡`) — ikonlar sade, temiz ve ölçülü kullanılacak
> - Aday (`user`) ekranında ham `st.dataframe()` döküp geçmek (sütun adları `hayvan_id`, `asi_durumu` şeklinde alt çizgili bırakmak)
> - Dar default Streamlit konteyneri, sıfır kart/boşluk hiyerarşisi, sıkışık formlar
> - Varsayılan Streamlit üst menü/footer kalabalığını gizlememek

### A. Renk Paleti (SemtPati × Şişli Veteriner Sentezi)

Projenin kök klasörüne **`.streamlit/config.toml`** dosyası aynen şu ayarlarla eklenecek:

```toml
[theme]
primaryColor = "#1EC8D2"
backgroundColor = "#F6FAFF"
secondaryBackgroundColor = "#FFFFFF"
textColor = "#0A284B"
font = "sans serif"
```

| Rol | Hex Kodu | İlham & Kullanım Alanı |
| :--- | :--- | :--- |
| **Derin Lacivert (Deep Maritime Navy)** | `#0A284B` *(ikincil `#113A83`)* | Ana başlıklar (`H1`, `H2`), üst hero/vitrin bandı, koyu kontrast şeritleri, ana metin |
| **Canlı Turkuaz (Aqua CTA)** | `#1EC8D2` *(hover `#1EA5AD`, soft `#E6FAFB`)* | Birincil butonlar ("Sahiplen / Başvuru Yap", "Onayla"), aktif filtre hapları (`45px` pill), bağlantı okları |
| **Sıcak Amber (Warm Spotlight)** | `#FFC35A` *(hover `#E9B862`, soft `#FFF6E0`)* | "İlgi Bekleyen Dostlarımız" (`EXCEPT`) vurgu bandı, `Beklemede` / `Aşı Eksik` rozetleri |
| **Kurumsal Kırmızı (Alert / Ribbon)** | `#E3111D` *(soft `#FEE2E2`)* | Üst eyebrow etiketi (`PAWMATCH BARINAK SİSTEMİ`), `SAHİPLENİLDİ` köşe şeridi, `Reddedildi` / `Aşısız` uyarısı |
| **Sayfa Zemini (Soft Ice-White)** | `#F6FAFF` | Ana sayfa arka planı (ferah, modern, gözü yormaz) |
| **Kart Yüzeyi (Pure White)** | `#FFFFFF` *(çerçeve `#DFE5EC`)* | Beyaz KPI etki kartı (*"Birlikte Neler Başardık?"*), formlar, admin panelleri |
| **İkincil / Pasif Metin** | `#5B6B7F` *(koyu zeminde `#C5CED9`)* | Alt açıklamalar, tarihler, filtre etiketleri, pasif hap çerçevesi (`#6C7E92`) |
| **Trigger Onay Yeşili** | `#16A34A` *(zemin `#ECFDF5`)* | Yalnızca PostgreSQL Trigger `RAISE NOTICE` bildirim kutusu ve `Aşısı Tam` rozeti |

### B. Tipografi, Düzen ve Özel Bileşen Kuralları (`assets/styles.css`)

`main.py` açılışında her sayfada yüklenecek özel CSS standartları:
- **Font Ailesi:** Google Fonts üzerinden **`Sora`** (weights `400, 600, 700` — SemtPati'nin modern, yumuşak geometrik ve Türkçe karakter uyumlu fontu).
- **Sayfa Düzeni:** `st.set_page_config(page_title="PawMatch | Hayvan Barınağı Sahiplendirme", layout="wide", initial_sidebar_state="expanded")`.
- **Streamlit Kalabalığını Temizleme:** `#MainMenu`, `footer`, `[data-testid="stDecoration"]` CSS ile gizlenir; üst boşluk dengelenir.
- **6 İmza Görsel Bileşen:**
  1. **Kurumsal Başlık Bandı (Şişli + SemtPati Tarzı):**
     - Üstte küçük büyük harf, aralıklı eyebrow (`PAWMATCH SAHİPLENDİRME SİSTEMİ` — `#E3111D` veya `#1EC8D2`, `12px`, `letter-spacing: 2.5px`, `font-weight: 700`).
     - Altında büyük koyu lacivert başlık (`Yeni Bir Yuva Arayan Patili Dostlarımız` — `#0A284B`, `34px`, `font-weight: 700`).
     - Altında yuvarlatılmış alt köşeli (`border-radius: 0 0 36px 36px`) ferah geçiş.
  2. **Sosyal Kanıt Etki Kartı (SemtPati Tarzı *"Birlikte Neler Başardık?"*):**
     - Beyaz `#FFFFFF` kart, `border-radius: 28px`, `border: 1px solid #DFE5EC`, hafif gölge (`0 12px 32px rgba(10, 40, 75, 0.06)`).
     - İçinde 4 canlı KPI metriği (Müsait Dostlarımız, Onaylanan Sahiplendirme, Bekleyen Başvuru, Ortalama Doluluk `%`).
  3. **Yatay Hap Filtre Çubuğu (SemtPati Tarzı):**
     - `border-radius: 45px` yuvarlatılmış filtre hapları + sağda canlı sayaç (`Yuva arayan dostlarımız: 14`).
     - Seçili filtre `#1EC8D2` dolgu + `#0A284B` kalın metin; pasif filtre şeffaf + `1px solid #C5CED9`.
  4. **Sahiplendirme Hayvan Kartı (Şişli × SemtPati Sentezi — 3 Sütunlu Grid):**
     - `border-radius: 24px`, `overflow: hidden`, `background: #FFFFFF`, `border: 1px solid #DFE5EC`, hover'da `transform: translateY(-4px)` ve `border-color: #1EC8D2`.
     - **Üst kısım (`240px` yükseklik):** `foto_url` tam boy fotoğraf (`object-fit: cover`) + alt kenarda okunaklı koyu gradient scrim (`linear-gradient(0deg, rgba(10,40,75,0.75) 0%, rgba(10,40,75,0) 60%)`) üzerinde hayvanın adı ve cinsi; sağ üstte durum rozeti (sahiplenildiyse `#E3111D` `SAHİPLENİLDİ`, müsaitse `#1EC8D2` `YUVA ARIYOR`). *(`foto_url` boşsa türe özel temiz varsayılan görsel kullanılır.)*
     - **Orta şerit (SemtPati `.specifications` tarzı):** İnce dikey ayraçlı (`1px solid #DFE5EC`) 3'lü hızlı özellik satırı: **Cinsiyet** | **Yaş** | **Aşı Durumu**.
     - **Alt kısım:** Barınak adı + şehir bilgisi ve tam yuvarlatılmış (`border-radius: 45px`) **`#1EC8D2` "Daha Yakından Tanı & Başvur"** butonu.
  5. **Özel Spotlight Bandı (`EXCEPT` — *"İlgi Bekleyen Dostlarımız"*):**
     - SemtPati'nin *"Uzun Zamandır Yuva Arayanlar"* bölümü gibi yumuşak `#FFF6E0` (amber tint) veya `#E6FAFB` (aqua tint) zeminli, `border-radius: 28px` vurgu kutusu içinde henüz hiç başvuru almamış hayvanlar sergilenir.
  6. **PostgreSQL Trigger Bildirim Kutusu (`.trigger-banner`):**
     - `#ECFDF5` zemin, `5px solid #16A34A` sol şerit, `border-radius: 14px`, üstte küçük **`POSTGRESQL TRIGGER BİLDİRİMİ`** etiketi, altında `conn.notices`'ten gelen gerçek veritabanı mesajı!
- **Admin & Rapor Tabloları (`st.dataframe`):** Tüm tablolarda `hide_index=True`, `use_container_width=True`, temiz Türkçe `column_config` başlıkları ve barınak doluluk oranı için `st.column_config.ProgressColumn("Doluluk (%)", min_value=0, max_value=100, format="%d%%")` kullanılacak.

---

## 6. Arayüz Ekibinin AI'a Kopyalayıp Vereceği Hazır Sistem Prompt'u

`UI-1` ve `UI-2` herhangi bir AI aracına kod yazdırırken, ilk mesajın başına **aşağıdaki kuralları aynen yapıştırmalıdır**:

```text
Sen PawMatch (Hayvan Barınağı Sahiplendirme Sistemi) için Python + Streamlit arayüzü geliştiren kıdemli bir UI/UX mühendisisin.

KESİN ENTEGRASYON KURALLARI:
1. SADECE bana verilen Veritabanı Sözleşmesi'ndeki tablo, sütun ve fonksiyon isimlerini kullan. Asla yeni sütun veya fonksiyon adı uydurma.
2. views/ klasöründeki arayüz dosyalarına ASLA ham SQL sorgusu yazma; tüm veritabanı işlemleri app/db.py üzerinden çağrılacak.
3. app/db.py içindeki her yazma işlemi {"ok": bool, "data": ..., "notices": list[str], "error": str|None} döndürür. "notices" listesi doluysa her mesajı özel ".trigger-banner" bileşeniyle ekranda belirgin biçimde göster.
4. "error" doluysa ham traceback yerine kullanıcı dostu Türkçe uyarı göster.

GÖRSEL TASARIM SİSTEMİ (SemtPati + Şişli Veteriner Referanslı — Varsayılan AI/Streamlit Görünümü YASAK):
5. Renk paleti: Sayfa zemini #F6FAFF, Kartlar #FFFFFF (çerçeve #DFE5EC), Ana Koyu Lacivert #0A284B, Birincil Turkuaz CTA #1EC8D2 (hover #1EA5AD), Sıcak Amber Vurgu #FFC35A, Kurumsal Kırmızı Etiket/Ribbon #E3111D, Trigger Onay #16A34A. Mor/neon veya varsayılan Streamlit kırmızısı kullanma.
6. Tipografi: Google Fonts 'Sora' (400, 600, 700). Sayfa başlıklarında küçük uppercase eyebrow + büyük #0A284B H1 kullan.
7. Aday (user) ekranında hayvanları ham tablo yerine 3 sütunlu büyük yuvarlatılmış (border-radius: 24px) fotoğraf kartlarında göster: üstte 240px fotoğraf + koyu lacivert alt gradient scrim üzerinde ad/cins + sağ üst durum rozeti; ortada dikey ayraçlı Cinsiyet | Yaş | Aşı şeridi; altta barınak/şehir + 45px pill "#1EC8D2" başvuru butonu. Başvuru formu "@st.dialog" modalında açılsın.
8. Filtre çubuğunda yuvarlak (45px) hap tasarım ve canlı sonuç sayacı ("Yuva arayan dostlarımız: X") kullan. EXCEPT ("İlgi Bekleyen Dostlarımız") sekmesini #FFF6E0 amber spotlight kutusuyla öne çıkar.
9. Admin ve rapor tablolarında st.dataframe(..., hide_index=True, use_container_width=True, column_config=...) ile temiz Türkçe başlıklar ve doluluk oranı için ProgressColumn kullan; üstte SemtPati tarzı beyaz rounded (28px) 4'lü KPI etki kartı yerleştir.
10. Başlıklara/butonlara gereksiz emoji doldurma; veritabanındaki ASCII sabitleri (Barinakta, Saglikli, Onaylandi, Asisiz vb.) arayüzde düzgün Türkçe etiketlerle göster.
```

---

## 7. Entegrasyon Öncesi Kontrol Listesi (UI Ekibi Teslim Kriteri)

UI-1 ve UI-2 işlerini bitirdiğinde şu 7 maddeye tik atmadan birleştirme yapılmayacak:
- [ ] `.env` dosyasından bağlanıyor, kod içinde sabit şifre (`hardcoded password`) yok.
- [ ] `admin` ile girince sadece admin menüleri, `user` ile girince sadece aday menüleri açılıyor; yetkisiz işlem yapılamıyor.
- [ ] 3 trigger'ın tamamı arayüzden tetiklendiğinde **`.trigger-banner`** kutusu gerçek PostgreSQL `RAISE NOTICE` mesajıyla görünüyor.
- [ ] 3 SQL fonksiyonu (`RECORD`+`CURSOR` dahil), `VIEW`, `EXCEPT`, `HAVING`, `INDEX` araması ve `SEQUENCE` otomatik ID ataması arayüzden hatasız çalışıyor.
- [ ] Kısıt ihlallerinde (dolu barınak, negatif yaş, başvurusu olan hayvanı silme) uygulama çökmüyor, temiz Türkçe uyarı çıkıyor.
- [ ] Ekranda hiçbir yerde alt çizgili ham sütun adı (`hayvan_id`, `mevcut_doluluk` vb.) veya gereksiz emoji kirliliği kalmıyor.
- [ ] Tüm sayfalarda `.streamlit/config.toml` + `assets/styles.css` ortak tasarımı tutarlı görünüyor.
