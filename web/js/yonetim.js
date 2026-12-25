// Yönetim paneli — Canlı PostgreSQL API (Trigger 1, 2, 3 + RECORD/CURSOR + HAVING + CRUD).
const GORUNUM = {
  genel: ["squares-four", "Genel bakış"],
  basvurular: ["clipboard-text", "Başvurular"],
  hayvanlar: ["paw-print", "Hayvanlar"],
  asilar: ["syringe", "Aşı takvimi"],
  barinaklar: ["house-line", "Barınaklar"],
  raporlar: ["chart-bar", "Raporlar"],
  kayitlar: ["list-checks", "Sistem kayıtları"],
};

const basHarf = ad => String(ad || "YN").split(" ").map(s => s[0]).join("").slice(0, 2).toUpperCase();
const bekleyen = () => SAHIPLENME_BASVURULARI.filter(b => b.durum === "Beklemede");
const kullaniciBul = id => KULLANICILAR.find(k => k.kullanici_id === Number(id)) || { ad_soyad: `Kullanıcı #${id}`, email: "", telefon: "" };

let basvuruSekme = "Beklemede", hayvanSekme = "", aranan = "";
let raporBarinakId = 1, raporSehir = "Tumu", raporMinSayi = 2;
let raporSaglik = [], raporDoluluk = [], raporHaving = [];

const levha = (baslik, ic, bag = "") => `<section class="levha"><div class="levha-bas"><h2>${baslik}</h2>${bag}</div>${ic}</section>`;
const sekme = (ad, liste, secili) => `<div class="sekmeler" data-sekme="${ad}">${liste.map(([d, a, n]) => `<button type="button" data-d="${d}" aria-pressed="${d === secili}">${a} <small>${n}</small></button>`).join("")}</div>`;

const basvuruListe = l => l.length ? `<ul class="satirlar">${l.map(b => {
  const h = hayvanBul(b.hayvan_id) || { hayvan_id: b.hayvan_id, ad: `Hayvan #${b.hayvan_id}` };
  const k = kullaniciBul(b.kullanici_id);
  return `<li><img src="${gorsel(h, 160, 190)}" alt="${e(h.ad)}"><div><h3>${e(k.ad_soyad)}, ${e(h.ad)} için</h3><small>Başvuru #${b.basvuru_id}, ${saat(b.basvuru_tarihi)}, ${e(k.telefon || k.email)}</small><p>${e(b.basvuru_notu)}</p></div>
    ${b.durum === "Beklemede" ? `<div class="islem"><button type="button" class="dugme" data-karar="Onaylandi" data-id="${b.basvuru_id}">Onayla</button><button type="button" class="dugme cizgili" data-karar="Reddedildi" data-id="${b.basvuru_id}">Reddet</button></div>` : durumRozeti(b.durum)}</li>`;
}).join("")}</ul>` : `<p class="yok">Bu listede başvuru yok.</p>`;

const dolulukListe = () => `<ul class="doluluklar">${BARINAKLAR.slice(0, 6).map(b => `<li><div class="cubuk-yazi"><span>${e(b.ad)}</span><span>%${oran(b)}</span></div>${cubuk(b)}<small class="${oran(b) >= 90 ? "uyari" : ""}">${b.mevcut_doluluk} / ${b.kapasite}, ${yerYazisi(b).toLocaleLowerCase("tr")}</small></li>`).join("")}</ul>`;

const asiListe = n => {
  const l = [...ASI_KAYITLARI].sort((a, b) => String(a.sonraki_tarih || "9999").localeCompare(String(b.sonraki_tarih || "9999"))).slice(0, n || ASI_KAYITLARI.length);
  return l.length ? `<ul class="kayitlar">${l.map(a => {
    const h = hayvanBul(a.hayvan_id) || { ad: `Hayvan #${a.hayvan_id}`, barinak_id: 1 };
    const g = a.sonraki_tarih ? gunFarki(a.sonraki_tarih) : null;
    const rozetHtml = g === null
      ? `<span class="rozet gecerli">Tamamlandı</span>`
      : `<span class="rozet ${g < 0 ? "gecmis" : g <= 30 ? "yaklasan" : "gecerli"}">${g < 0 ? "Tarihi geçti" : g ? `${g} gün kaldı` : "Bugün"}</span>`;
    return `<li>${ikon("syringe")}<div><b>${e(h.ad)}, ${e(a.asi_adi)}</b><small>${tarih(a.uygulama_tarihi)}${a.veteriner_adi ? `, ${e(a.veteriner_adi)}` : ""} · ${e(barinakBul(h).ad)}</small></div>${rozetHtml}</li>`;
  }).join("")}</ul>` : `<p class="yok">Kayıtlı aşı bulunmuyor.</p>`;
};

const LOG_IKON = { ASI_EKLE: "syringe", ASI_KAYDI: "syringe", YENI_BASVURU: "paper-plane-tilt", HAYVAN_EKLE: "paw-print", HAYVAN_GIRISI: "paw-print", BASVURU_ONAY: "check-circle", BASVURU_RED: "x-circle", SISTEM_KURULUM: "database" };
const logListe = n => `<ul class="kayitlar">${SISTEM_LOGLARI.slice(0, n || SISTEM_LOGLARI.length).map(l => `<li>${ikon(LOG_IKON[l.olay_tipi] ?? "info")}<div><b>${e(l.aciklama)}</b><small>${e(l.olay_tipi)} · ${saat(l.olusturma_zamani)}</small></div></li>`).join("")}</ul>`;
const nokta = (v, dikkat) => `<span class="nokta-durum${dikkat ? " dikkat" : ""}">${ikon(ETIKET[v]?.[1] ?? "circle")}${e(etiket(v))}</span>`;

const oncelikRozeti = etiketStr => {
  const cls = etiketStr.includes("Acil") ? "gecmis" : etiketStr.includes("Tedavi") || etiketStr.includes("Eksik") || etiketStr.includes("Tamamlan") ? "beklemede" : "onaylandi";
  return `<span class="rozet ${cls}">${e(etiketStr)}</span>`;
};

const CIZ = {
  genel() {
    const dolu = topla("mevcut_doluluk"), kap = topla("kapasite");
    const yakin = ASI_KAYITLARI.filter(a => a.sonraki_tarih && gunFarki(a.sonraki_tarih) <= 30).length;
    const g = [
      ["clipboard-text", bekleyen().length, "bekleyen başvuru", "Barınak kararını bekliyor", "vurgu"],
      ["paw-print", say(dolu), "barınaktaki hayvan", `${say(kap)} kapasitenin %${kap ? Math.round(dolu / kap * 100) : 0} kadarı dolu`],
      ["syringe", yakin, "yaklaşan aşı", "Önümüzdeki 30 gün içinde"],
      ["heart", say(topla("toplam_sahiplendirme")), "toplam sahiplendirme", `${BARINAKLAR.length} barınağın toplamı`],
    ];
    return `<div class="gostergeler">${g.map(([i, s, a, n, v = ""]) => `<div class="levha gosterge ${v}">${ikon(i)}<b>${s}</b><span>${a}</span><small>${n}</small></div>`).join("")}</div>
      <div class="ikili">${levha("Karar bekleyen başvurular", basvuruListe(bekleyen()), `<a href="#basvurular">Tümü</a>`)}${levha("Barınak dolulukları", dolulukListe(), `<a href="#barinaklar">Tümü</a>`)}</div>
      <div class="ikili">${levha("Aşı kayıtları", asiListe(4), `<a href="#asilar">Takvim</a>`)}${levha("Son sistem ve trigger kayıtları", logListe(5), `<a href="#kayitlar">Tümü</a>`)}</div>`;
  },

  basvurular() {
    const n = d => SAHIPLENME_BASVURULARI.filter(b => !d || b.durum === d).length;
    return `<section class="levha">${sekme("basvuru", [["Beklemede"], ["Onaylandi"], ["Reddedildi"], ["", "Tümü"]].map(([d, a]) => [d, a ?? etiket(d), n(d)]), basvuruSekme)}${basvuruListe(SAHIPLENME_BASVURULARI.filter(b => !basvuruSekme || b.durum === basvuruSekme))}</section>`;
  },

  hayvanlar() {
    const uyar = h => [h.ad, h.cins, h.tur, turAdi(h.tur), h.mikrocip_no].join(" ").toLocaleLowerCase("tr").includes(aranan.toLocaleLowerCase("tr"));
    const hepsi = HAYVANLAR.filter(uyar), n = d => hepsi.filter(h => !d || h.durum === d).length;
    const l = hepsi.filter(h => !hayvanSekme || h.durum === hayvanSekme).sort(enYeni);
    return `<section class="levha">${sekme("hayvan", [["", "Tümü"], ["Barinakta"], ["Tedavide"], ["Sahiplenildi"]].map(([d, a]) => [d, a ?? etiket(d), n(d)]), hayvanSekme)}
      ${l.length ? `<div class="tablo" tabindex="0" role="region" aria-label="Hayvan listesi"><table><thead><tr><th>Hayvan</th><th>Cins ve yaş</th><th>Barınak</th><th>Sağlık</th><th>Aşı</th><th>Durum</th><th>İşlem</th></tr></thead><tbody>${l.map(h => `<tr>
        <td><a class="hucre" href="hayvan.html?id=${h.hayvan_id}"><img src="${gorsel(h, 120, 140)}" alt="" loading="lazy"><span><b>${e(h.ad)}</b><small>#${h.hayvan_id} · ${e(h.mikrocip_no)}</small></span></a></td>
        <td>${e(h.cins || turAdi(h.tur))}<br><small>${yas(h)}</small></td>
        <td>${e(barinakBul(h).ad)}</td>
        <td>${nokta(h.saglik_durumu, h.saglik_durumu !== "Saglikli")}</td>
        <td>${nokta(h.asi_durumu, h.asi_durumu !== "Tam")}</td>
        <td>${durumRozeti(h.durum)}</td>
        <td><div class="tablo-eylem"><button type="button" data-duzenle="${h.hayvan_id}">Düzenle</button><button type="button" class="sil" data-sil="${h.hayvan_id}">Sil</button></div></td>
      </tr>`).join("")}</tbody></table></div>` : `<p class="yok">“${e(aranan)}” için sonuç yok.</p>`}</section>`;
  },

  asilar: () => levha("Aşı kayıtları (Yeni aşı Trigger 3 ile aşı durumunu otomatik günceller)", asiListe(), `<button type="button" class="dugme mini" data-asi-tetik>${ikon("plus", "bold")}Yeni aşı ekle</button>`),

  barinaklar: () => `<section class="levha"><div class="tablo" tabindex="0" role="region" aria-label="Barınak listesi"><table><thead><tr><th>Barınak</th><th>Şehir</th><th>Adres</th><th style="min-width:240px">Doluluk</th><th>Bekleyen</th><th>Sahiplendirme</th></tr></thead><tbody>${BARINAKLAR.map(b => `<tr><td><b>${e(b.ad)}</b></td><td>${e(sehirAdi(b.sehir))}</td><td>${e(b.adres)}</td><td>${cubuk(b)}<small>${b.mevcut_doluluk} / ${b.kapasite}, ${yerYazisi(b).toLocaleLowerCase("tr")}</small></td><td>${say(b.bekleyen_basvuru)}</td><td>${say(b.toplam_sahiplendirme)}</td></tr>`).join("")}</tbody></table></div></section>`,

  raporlar() {
    const barinakSec = BARINAKLAR.map(b => `<option value="${b.barinak_id}" ${Number(raporBarinakId) === b.barinak_id ? "selected" : ""}>${e(b.ad)} (${e(sehirAdi(b.sehir))})</option>`).join("");
    const sehirSec = [`<option value="Tumu" ${raporSehir === "Tumu" ? "selected" : ""}>Tüm şehirler</option>`,
      ...[...new Set(BARINAKLAR.map(b => b.sehir))].map(s => `<option value="${e(s)}" ${raporSehir === s ? "selected" : ""}>${e(sehirAdi(s))}</option>`)].join("");

    const r1 = levha(
      "Barınak Sağlık & Öncelik Özeti (fn_barinak_saglik_ozeti — RECORD + CURSOR)",
      `<div class="rapor-filtre"><label class="alan">Barınak seçin<select id="r-barinak">${barinakSec}</select></label></div>
      ${raporSaglik.length ? `<div class="tablo"><table><thead><tr><th>ID</th><th>Hayvan</th><th>Tür</th><th>Aşı Durumu</th><th>Sağlık</th><th>Öncelik Etiketi</th></tr></thead><tbody>${raporSaglik.map(x => `<tr><td>#${x.hayvan_id}</td><td><b>${e(x.hayvan_adi)}</b></td><td>${e(turAdi(x.tur))}</td><td>${etiket(x.asi_durumu)}</td><td>${etiket(x.saglik_durumu)}</td><td>${oncelikRozeti(x.oncelik_etiketi)}</td></tr>`).join("")}</tbody></table></div>` : `<p class="yok">Bu barınakta sahiplenilmemiş hayvan yok.</p>`}`
    );

    const r2 = levha(
      "Şehir Bazlı Barınak Doluluk Analizi (fn_sehir_barinak_doluluk)",
      `<div class="rapor-filtre"><label class="alan">Şehir seçin<select id="r-sehir">${sehirSec}</select></label></div>
      <div class="tablo"><table><thead><tr><th>Barınak</th><th>Kapasite</th><th>Doluluk</th><th>Doluluk %</th><th>Sahiplendirme</th><th>Bekleyen Başvuru</th></tr></thead><tbody>${raporDoluluk.map(x => `<tr><td><b>${e(x.barinak_adi)}</b></td><td>${x.kapasite}</td><td>${x.mevcut_doluluk}</td><td><b>%${x.doluluk_yuzdesi}</b></td><td>${x.toplam_sahiplendirme}</td><td>${x.bekleyen_basvuru}</td></tr>`).join("")}</tbody></table></div>`
    );

    const r3 = levha(
      "Aggregate + HAVING Analizi (Minimum Müsait Hayvan Sayısı)",
      `<div class="rapor-filtre"><label class="alan">En az kaç müsait hayvan? (HAVING COUNT >= X)<input id="r-min" type="number" min="1" max="20" value="${raporMinSayi}"></label></div>
      ${raporHaving.length ? `<div class="tablo"><table><thead><tr><th>Barınak</th><th>Şehir</th><th>Müsait Hayvan</th><th>Ortalama Yaş</th><th>En Genç</th><th>En Yaşlı</th></tr></thead><tbody>${raporHaving.map(x => `<tr><td><b>${e(x.barinak_adi)}</b></td><td>${e(sehirAdi(x.sehir))}</td><td><b>${x.hayvan_sayisi}</b></td><td>${x.ortalama_yas}</td><td>${x.en_genc}</td><td>${x.en_yasli}</td></tr>`).join("")}</tbody></table></div>` : `<p class="yok">Bu eşik değerine uyan barınak bulunamadı.</p>`}`
    );

    return `${r1}${r2}${r3}`;
  },

  kayitlar: () => levha("Canlı PostgreSQL Sistem & Trigger Kayıtları (sistem_loglari)", logListe()),
};

async function raporlariYukle() {
  const [s1, s2, s3] = await Promise.all([
    api(`/api/admin/raporlar/saglik?barinak_id=${raporBarinakId}`),
    api(`/api/admin/raporlar/doluluk?sehir=${encodeURIComponent(raporSehir)}`),
    api(`/api/admin/raporlar/having?min_sayi=${raporMinSayi}`),
  ]);
  raporSaglik = s1.ok ? s1.data : [];
  raporDoluluk = s2.ok ? s2.data : [];
  raporHaving = s3.ok ? s3.data : [];
}

function formListeleriniDoldur() {
  koy("#barinak_id", BARINAKLAR.map(b => `<option value="${b.barinak_id}">${e(b.ad)} (${b.mevcut_doluluk}/${b.kapasite}), ${e(sehirAdi(b.sehir))}</option>`).join(""));
  koy("#turler", [...new Set(["Kopek", "Kedi", "Tavsan", "Kus", ...HAYVANLAR.map(h => h.tur)])].map(t => `<option value="${e(t)}">`).join(""));
  koy("#asi_hayvan_id", HAYVANLAR.map(h => `<option value="${h.hayvan_id}">#${h.hayvan_id} ${e(h.ad)} (${e(turAdi(h.tur))} · ${etiket(h.asi_durumu)})</option>`).join(""));
  const bugun = new Date().toISOString().slice(0, 10);
  if ($("#uygulama_tarihi") && !$("#uygulama_tarihi").value) $("#uygulama_tarihi").value = bugun;
}

async function ciz() {
  if (!OTURUM || OTURUM.rol !== "admin") {
    koy(".panel", `<div class="levha yetki-engel" style="grid-column:1/-1"><p class="ust-yazi">Yetki Gerekli (Madde 13)</p><h2>Bu alan yalnızca barınak yöneticilerine açıktır</h2><p>Yönetim paneline erişmek için yönetici hesabıyla (<b>admin@pawmatch.com / admin123</b>) giriş yapın.</p><div class="slayt-dugme"><a class="dugme" href="giris.html">Yönetici girişi</a><a class="dugme cizgili" href="index.html">Ana sayfaya dön</a></div></div>`);
    return;
  }

  const g = GORUNUM[location.hash.slice(1)] ? location.hash.slice(1) : "genel";
  if (g === "raporlar") await raporlariYukle();

  koy("#yan", `${logoBagi}<nav aria-label="Yönetim">${Object.entries(GORUNUM).map(([k, [i, a]]) => `<a class="oge" href="#${k}" ${k === g ? 'aria-current="page"' : ""}>${ikon(i)}${a}${k === "basvurular" && bekleyen().length ? `<span class="adet">${bekleyen().length}</span>` : ""}</a>`).join("")}</nav>
    <div class="alt-kisim"><a class="oge" href="index.html">${ikon("arrow-square-out")}Siteye dön</a><a class="oge" href="#cikis" id="yan-cikis">${ikon("sign-out")}Çıkış yap</a><div class="kisi"><span class="bas-harf">${e(basHarf(OTURUM.ad_soyad))}</span><span>${e(OTURUM.ad_soyad)}<small>Yönetici</small></span></div></div>`);
  $("#yan-cikis")?.addEventListener("click", o => { o.preventDefault(); cikisYap(); });

  koy("#gorunum-adi", GORUNUM[g][1]);
  koy("#gorunum", CIZ[g]());
  document.title = `${GORUNUM[g][1]} | PawMatch yönetim`;

  if (g === "raporlar") {
    $("#r-barinak")?.addEventListener("change", async o => { raporBarinakId = Number(o.target.value); await ciz(); });
    $("#r-sehir")?.addEventListener("change", async o => { raporSehir = o.target.value; await ciz(); });
    $("#r-min")?.addEventListener("change", async o => { raporMinSayi = Math.max(1, Number(o.target.value) || 1); await ciz(); });
  }
}

addEventListener("hashchange", () => { ciz(); scrollTo(0, 0); });

$("#gorunum").addEventListener("click", async o => {
  const s = o.target.closest("[data-sekme] button");
  if (s) { if (s.parentElement.dataset.sekme === "basvuru") basvuruSekme = s.dataset.d; else hayvanSekme = s.dataset.d; ciz(); return; }

  const k = o.target.closest("[data-karar]");
  if (k) {
    const id = Number(k.dataset.id), durum = k.dataset.karar;
    const res = await api(`/api/admin/basvurular/${id}/karar`, { method: "POST", body: { durum } });
    if (!res.ok) { bildir(res.error, "hata"); return; }
    await veriYukle(); formListeleriniDoldur(); await ciz();
    if (res.notices?.length) bildir(`Trigger Bildirimi: ${res.notices.join(" | ")}`, "trigger");
    else bildir(`Başvuru #${id} ${durum === "Onaylandi" ? "onaylandı" : "reddedildi"}.`);
    return;
  }

  const duz = o.target.closest("[data-duzenle]");
  if (duz) {
    const h = hayvanBul(duz.dataset.duzenle);
    if (!h) return;
    $("#duz_id").value = h.hayvan_id;
    $("#duz_ad").value = h.ad || "";
    $("#duz_tur").value = h.tur || "";
    $("#duz_cins").value = h.cins || "";
    $("#duz_yas").value = h.yas ?? 0;
    $("#duz_cinsiyet").value = h.cinsiyet || "D";
    $("#duz_saglik").value = h.saglik_durumu || "Saglikli";
    $("#duz_asi").value = h.asi_durumu || "Asisiz";
    $("#duz_durum").value = h.durum || "Barinakta";
    $("#duz_foto").value = h.foto_url || "";
    $("#duzenle").showModal();
    return;
  }

  const sil = o.target.closest("[data-sil]");
  if (sil) {
    const id = Number(sil.dataset.sil), h = hayvanBul(id);
    if (!confirm(`#${id} (${h?.ad || ""}) kaydını silmek istediğinize emin misiniz?`)) return;
    const res = await api(`/api/admin/hayvanlar/${id}`, { method: "DELETE" });
    if (!res.ok) { bildir(res.error, "hata"); return; }
    await veriYukle(); formListeleriniDoldur(); await ciz();
    bildir(res.notices?.[0] || "Hayvan silindi.", "trigger");
    return;
  }

  if (o.target.closest("[data-asi-tetik]")) {
    formListeleriniDoldur();
    $("#asi-ekle").showModal();
  }
});

$("#ara")?.addEventListener("input", o => { aranan = o.target.value.trim(); if (location.hash !== "#hayvanlar") location.hash = "hayvanlar"; else ciz(); });

// 1) Hayvan Ekle Modal (Trigger 2 + seq_hayvan_id)
const pencere = $("#ekle"), form = $("#ekle-form");
const formdan = () => { const d = Object.fromEntries(new FormData(form)); return { ...d, yas: Number(d.yas) || 0, barinak_id: Number(d.barinak_id), cins: d.cins || null, durum: "Barinakta" }; };
const onizle = () => koy("#onizleme", kart({ ...formdan(), ad: $("#ad").value || "Yeni dost" }, { etiketAdi: "div" }));
form?.addEventListener("input", onizle);
$("#ekle-ac")?.addEventListener("click", () => { formListeleriniDoldur(); onizle(); pencere.showModal(); });
for (const id of ["#ekle-kapat", "#ekle-vazgec"]) $(id)?.addEventListener("click", () => pencere.close());
form?.addEventListener("submit", async o => {
  o.preventDefault();
  const res = await api("/api/admin/hayvanlar", { method: "POST", body: formdan() });
  if (!res.ok) { bildir(res.error, "hata"); return; }
  form.reset(); pencere.close();
  await veriYukle(); formListeleriniDoldur();
  location.hash = "hayvanlar"; await ciz();
  if (res.notices?.length) bildir(`Trigger Bildirimi: ${res.notices.join(" | ")}`, "trigger");
  else bildir(`#${res.data.hayvan_id} ${res.data.ad} eklendi.`);
});

// 2) Aşı Ekle Modal (Trigger 3)
const asiPencere = $("#asi-ekle"), asiForm = $("#asi-form");
$("#asi-ac")?.addEventListener("click", () => { formListeleriniDoldur(); asiPencere.showModal(); });
for (const id of ["#asi-kapat", "#asi-vazgec"]) $(id)?.addEventListener("click", () => asiPencere.close());
asiForm?.addEventListener("submit", async o => {
  o.preventDefault();
  const d = Object.fromEntries(new FormData(asiForm));
  const res = await api("/api/admin/asilar", { method: "POST", body: { ...d, hayvan_id: Number(d.hayvan_id) } });
  if (!res.ok) { bildir(res.error, "hata"); return; }
  asiForm.reset(); asiPencere.close();
  await veriYukle(); formListeleriniDoldur(); await ciz();
  if (res.notices?.length) bildir(`Trigger Bildirimi: ${res.notices.join(" | ")}`, "trigger");
  else bildir("Aşı kaydı eklendi.");
});

// 3) Hayvan Düzenle Modal (UPDATE)
const duzPencere = $("#duzenle"), duzForm = $("#duz-form");
for (const id of ["#duz-kapat", "#duz-vazgec"]) $(id)?.addEventListener("click", () => duzPencere.close());
duzForm?.addEventListener("submit", async o => {
  o.preventDefault();
  const d = Object.fromEntries(new FormData(duzForm));
  const id = Number(d.hayvan_id);
  const res = await api(`/api/admin/hayvanlar/${id}`, { method: "PUT", body: { ...d, yas: Number(d.yas) || 0 } });
  if (!res.ok) { bildir(res.error, "hata"); return; }
  duzPencere.close();
  await veriYukle(); formListeleriniDoldur(); await ciz();
  bildir(`#${id} (${d.ad}) güncellendi.`);
});

veriYukle().then(async () => {
  if (BARINAKLAR.length) raporBarinakId = BARINAKLAR[0].barinak_id;
  formListeleriniDoldur();
  await ciz();
});
