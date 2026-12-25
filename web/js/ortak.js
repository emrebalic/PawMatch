// Her sayfada ortak olan parçalar: üst menü, alt bölüm, hayvan kartı, yardımcılar.
const $ = (s, k = document) => k.querySelector(s);
const $$ = (s, k = document) => [...k.querySelectorAll(s)];
const e = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const koy = (s, html) => { const el = $(s); if (el) el.innerHTML = html; };
const sayfa = document.body.dataset.sayfa;
const sorgu = new URLSearchParams(location.search);

// ---- Veri yardımcıları ----
const barinakBul = h => BARINAKLAR.find(b => b.barinak_id === Number(h.barinak_id)) || { ad: h.barinak_adi || "", sehir: h.sehir || "", adres: "", kapasite: 1, mevcut_doluluk: 0, toplam_sahiplendirme: 0 };
const hayvanBul = id => HAYVANLAR.find(h => h.hayvan_id === Number(id));
const yuvaArar = h => h.durum === "Barinakta";
const gunFarki = t => Math.round((new Date(String(t).slice(0, 10) + "T00:00") - new Date().setHours(0, 0, 0, 0)) / 864e5);
const tarih = (t, ay = "long") => {
  if (!t) return "—";
  const s = String(t);
  return new Date(s.length > 10 ? s : s + "T00:00").toLocaleDateString("tr-TR", { day: "numeric", month: ay, year: "numeric" });
};
const saat = t => t ? `${tarih(t, "short")}, ${String(t).slice(11, 16)}` : "—";
const yas = h => Number(h.yas) === 0 ? "1 yaş altı" : `${h.yas} yaş`;
const cinsiyet = h => h.cinsiyet === "D" ? "Dişi" : "Erkek";
const say = n => Number(n || 0).toLocaleString("tr-TR");
const topla = k => BARINAKLAR.reduce((t, b) => t + Number(b[k] || 0), 0);
const oran = b => b.kapasite ? Math.round(Number(b.mevcut_doluluk) / Number(b.kapasite) * 100) : 0;
const FOTO_YOK = "data:image/svg+xml," + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="#8ba5d3"/></svg>`);
const gorsel = (h, w, y) => {
  if (!h?.foto_url) return e(FOTO_YOK);
  if (!h.foto_url.startsWith("https://images.unsplash.com/")) return e(h.foto_url);
  try {
    const u = new URL(h.foto_url);
    u.searchParams.delete("h");
    u.searchParams.delete("fit");
    u.searchParams.delete("crop");
    u.searchParams.set("auto", "format");
    u.searchParams.set("w", String(Math.max(Number(w) || 600, 720)));
    u.searchParams.set("q", "78");
    return e(u.toString());
  } catch {
    return e(h.foto_url);
  }
};
const enYeni = (a, b) => String(b.giris_tarihi || "").localeCompare(String(a.giris_tarihi || ""));

// Veritabanındaki ASCII değerlerin ekrandaki karşılığı ve simgesi
const ETIKET = {
  Saglikli: ["Sağlıklı", "heartbeat"],
  Tedavide: ["Tedavide", "first-aid-kit"],
  "Ozel Bakim": ["Özel bakım", "heart-half"],
  Tam: ["Aşısı tam", "syringe"],
  Eksik: ["Aşısı eksik", "syringe"],
  Asili: ["Aşılı", "syringe"],
  Asisiz: ["Aşı bekliyor", "syringe"],
  Barinakta: ["Yuva arıyor", "house-line"],
  Sahiplenildi: ["Sahiplenildi", "heart"],
  Sahiplendirildi: ["Sahiplenildi", "heart"],
  Beklemede: ["Beklemede", "clock"],
  Onaylandi: ["Onaylandı", "check-circle"],
  Reddedildi: ["Reddedildi", "x-circle"],
};
const TUR_ETIKET = { Kopek: "Köpek", Kedi: "Kedi", Tavsan: "Tavşan", Kus: "Kuş" };
const SEHIR_ETIKET = { Istanbul: "İstanbul", Izmir: "İzmir", Eskisehir: "Eskişehir" };
const turAdi = t => TUR_ETIKET[t] ?? t;
const sehirAdi = s => SEHIR_ETIKET[s] ?? s;
const etiket = v => ETIKET[v]?.[0] ?? v;
const rozetSinif = v => String(v ?? "").toLowerCase().replace(/\s+/g, "-");
const ikon = (ad, agirlik = "fill") => `<i class="ph-${agirlik} ph-${ad}" aria-hidden="true"></i>`;
const ok = `<i class="ph-bold ph-arrow-right" aria-hidden="true"></i>`;
const durumRozeti = v => `<span class="rozet ${e(rozetSinif(v))}">${ikon(ETIKET[v]?.[1] ?? "circle")}${e(etiket(v))}</span>`;
const turIkonu = t => ({ Kopek: "dog", "Köpek": "dog", Kedi: "cat", Tavsan: "rabbit", "Tavşan": "rabbit", Kus: "bird", "Kuş": "bird" })[t] ?? "paw-print";
const cinsiyetIkonu = h => h.cinsiyet === "D" ? "gender-female" : "gender-male";

// ---- Hayvan kartı ----
const kart = (h, { etiketAdi = "a" } = {}) => {
  const b = barinakBul(h);
  const asiBilgi = ETIKET[h.asi_durumu] || ["Aşı", "syringe"];
  const sagBilgi = ETIKET[h.saglik_durumu] || ["Sağlık", "heartbeat"];
  return `<${etiketAdi} class="kart${yuvaArar(h) ? "" : " sahipli"}" ${etiketAdi === "a" ? `href="hayvan.html?id=${h.hayvan_id}" data-id="${h.hayvan_id}"` : ""}>
  <img src="${gorsel(h, 480, 760)}" alt="" loading="lazy" width="480" height="760">
  <span class="kart-sehir">${ikon("map-pin")}${e(sehirAdi(b.sehir))}</span>
  ${yuvaArar(h) ? "" : `<span class="serit">${h.durum === "Tedavide" ? "Tedavide" : "Sahiplenildi"}</span>`}
  <div class="kart-ic"><h3>${e(h.ad)}</h3><ul>
    <li>${ikon(turIkonu(h.tur))}${e(h.cins || turAdi(h.tur))}</li>
    <li>${ikon("cake")}${yas(h)}</li>
    <li>${ikon(cinsiyetIkonu(h))}${cinsiyet(h)}</li>
    <li>${ikon(asiBilgi[1])}${asiBilgi[0]}</li>
    <li>${ikon(sagBilgi[1])}${sagBilgi[0]}</li></ul>
    <span class="kart-dugme">${yuvaArar(h) ? "Tanışın" : "Kaydını görün"}${ok}</span></div></${etiketAdi}>`;
};

// Doluluk halkası ve çubuğu: %90 ve üzeri uyarı rengine geçer, yazıyla da belirtilir.
const halka = b => `<svg class="halka${oran(b) >= 90 ? " dolu" : ""}" viewBox="0 0 100 100" role="img" aria-label="Yüzde ${oran(b)} dolu"><circle cx="50" cy="50" r="43" pathLength="100"/><circle cx="50" cy="50" r="43" pathLength="100" stroke-dasharray="${oran(b)} 100"/><text x="50" y="51">%${oran(b)}</text></svg>`;
const cubuk = b => `<div class="cubuk${oran(b) >= 90 ? " dolu" : ""}"><span style="width:${oran(b)}%"></span></div>`;
const yerYazisi = b => {
  const bos = Math.max(0, Number(b.kapasite) - Number(b.mevcut_doluluk));
  if (bos === 0) return "Barınak tamamen dolu";
  return oran(b) >= 90 ? `Yer kalmak üzere, ${bos} boş yer` : `${bos} boş yer`;
};

// ---- Çerçevesinden taşan hayvan görseli ----
const DAMLA = [
  [1, .9, 1.03, .94, 1.04, .9, 1.02, .95],
  [.95, 1.03, .92, 1.02, .93, 1.05, .9, 1.02],
  [1.03, .93, 1, .92, 1.03, .95, 1.03, .9],
];
function damla(cx, cy, rx, ry, bicim = 0, buyut = 1) {
  const k = DAMLA[bicim], n = k.length;
  const p = k.map((r, i) => { const a = i / n * 2 * Math.PI - .4; return [cx + Math.cos(a) * rx * r * buyut, cy + Math.sin(a) * ry * r * buyut]; });
  const f = v => v.toFixed(1), al = i => p[(i + n) % n];
  let d = `M${p[0].map(f).join(" ")}`;
  for (let i = 0; i < n; i++) {
    const [a, b, c, g] = [al(i - 1), al(i), al(i + 1), al(i + 2)];
    d += `C${[b[0] + (c[0] - a[0]) / 5.4, b[1] + (c[1] - a[1]) / 5.4, c[0] - (g[0] - b[0]) / 5.4, c[1] - (g[1] - b[1]) / 5.4, c[0], c[1]].map(f).join(" ")}`;
  }
  return d + "Z";
}
const TASAN = {
  badem: { vb: "190 62 470 430", d: [424, 318, 206, 146, 0], ust: 330 },
  yavru: { vb: "36 214 668 836", d: [368, 726, 296, 292, 1], ust: 740 },
  zeytin: { vb: "92 16 516 476", d: [350, 292, 236, 182, 2], ust: 320 },
  corgi: { vb: "8 236 664 796", d: [336, 702, 300, 300, 1], ust: 720 },
};
let kesimNo = 0;
function tasan(ad) {
  const { vb, d, ust } = TASAN[ad], k = KESIM[ad], no = ++kesimNo, [cx, cy, rx, ry, b] = d;
  const src = `https://images.unsplash.com/photo-${k.id}?w=900&q=75&auto=format`;
  const resim = `<image href="${src}" width="${k.w}" height="${k.h}" preserveAspectRatio="none"`;
  return `<svg class="tasan" viewBox="${vb}" aria-hidden="true">
    <defs><clipPath id="dm${no}"><path d="${damla(...d)}"/></clipPath><clipPath id="hy${no}"><path d="${k.yol}"/></clipPath><clipPath id="us${no}"><rect width="${k.w}" height="${ust}"/></clipPath></defs>
    <path class="golge" d="${damla(cx, cy, rx, ry, (b + 1) % 3, 1.07)}" transform="rotate(-14 ${cx} ${cy})"/>
    <path class="kontur" d="${damla(cx, cy, rx, ry, (b + 2) % 3, 1.05)}"/>
    <g clip-path="url(#dm${no})">${resim}/></g>
    <g clip-path="url(#us${no})">${resim} clip-path="url(#hy${no})"/></g></svg>`;
}
function kesik(ad, vb, sinif = "") {
  const k = KESIM[ad], no = ++kesimNo;
  return `<svg class="kesik ${sinif}" viewBox="${vb}" aria-hidden="true"><defs><clipPath id="hy${no}"><path d="${k.yol}"/></clipPath></defs><image href="https://images.unsplash.com/photo-${k.id}?w=700&q=75&auto=format" width="${k.w}" height="${k.h}" preserveAspectRatio="none" clip-path="url(#hy${no})"/>${ad === "pug" ? `<ellipse cx="543" cy="562" rx="15" ry="38" transform="rotate(-8 543 562)" fill="#0d1519" clip-path="url(#hy${no})"/>` : ""}</svg>`;
}

// ---- Logo, üst menü, alt bölüm ----
const logo = `<svg viewBox="0 0 32 32" aria-hidden="true"><g class="parmak"><ellipse cx="6" cy="14.200" rx="3.100" ry="4.100" transform="rotate(-24 6 14.200)"/><ellipse cx="12.200" cy="7.600" rx="3.200" ry="4.500" transform="rotate(-7 12.200 7.600)"/><ellipse cx="19.800" cy="7.600" rx="3.200" ry="4.500" transform="rotate(7 19.800 7.600)"/><ellipse cx="26" cy="14.200" rx="3.100" ry="4.100" transform="rotate(24 26 14.200)"/></g><path class="kalp" d="M16 29c-5.600-3.600-8.800-6.500-8.800-9.900 0-2.600 1.900-4.500 4.300-4.500 2 0 3.600 1.100 4.500 2.800.9-1.700 2.500-2.800 4.500-2.800 2.400 0 4.300 1.900 4.300 4.500 0 3.400-3.200 6.300-8.800 9.900z"/></svg>`;
const logoBagi = `<a class="logo" href="index.html" aria-label="PawMatch ana sayfa">${logo}<span>PawMatch<small>Sahiplendirme platformu</small></span></a>`;
const MENU = [
  ["hayvanlar", "paw-print", "Hayvanlar", "Yuva arayanlarla tanışın"],
  ["barinaklar", "house-line", "Barınaklar", "Şehirleri ve doluluğu görün"],
  ["basvurularim", "clipboard-text", "Başvurularım", "Durumunu takip edin"],
];
const aktifMenu = { hayvan: "hayvanlar", basvuru: "hayvanlar" }[sayfa] ?? sayfa;

async function cikisYap() {
  await api("/api/auth/logout", { method: "POST" });
  location.href = "index.html";
}

function ustCiz() {
  const ust = $("#ust");
  if (!ust) return;
  const basHarfler = OTURUM ? OTURUM.ad_soyad.split(" ").map(s => s[0]).join("").slice(0, 2).toUpperCase() : "";
  const hesapDugmesi = OTURUM
    ? `<a class="hesap" href="${OTURUM.rol === "admin" ? "yonetim.html" : "basvurularim.html"}"><span class="bas-harf">${e(basHarfler)}</span>${e(OTURUM.ad_soyad)}</a><button type="button" class="ust-cikis" data-cikis>Çıkış</button>`
    : `<a class="dugme cizgili" href="giris.html">Giriş yap</a>`;
  const sagCta = OTURUM?.rol === "admin"
    ? `<a class="dugme" href="yonetim.html">${ikon("squares-four")}Yönetim</a>`
    : `<a class="dugme" href="hayvanlar.html">${ikon("heart")}Sahiplenin</a>`;

  koy("#ust", `<div class="ilerleme" aria-hidden="true"></div><div class="kap">${logoBagi}
    <nav id="menu" aria-label="Ana menü">${MENU.map(([k, i, a, alt]) => `<a href="${k}.html" ${k === aktifMenu ? 'aria-current="page"' : ""}>${ikon(i)}<span><b>${a}</b><small>${alt}</small></span></a>`).join("")}
      <div class="menu-alt">${hesapDugmesi}</div></nav>
    <div class="ust-sag">${hesapDugmesi}${sagCta}</div>
    <button type="button" class="menu-ac" aria-controls="menu" aria-expanded="false" aria-label="Menüyü aç">${ikon("list", "bold")}</button></div>`);

  $$("[data-cikis]", ust).forEach(b => b.addEventListener("click", cikisYap));
  const ac = $(".menu-ac", ust), menuYaz = acik => {
    document.body.classList.toggle("menu-acik", acik);
    ac.setAttribute("aria-expanded", acik); ac.setAttribute("aria-label", acik ? "Menüyü kapat" : "Menüyü aç");
    ac.innerHTML = ikon(acik ? "x" : "list", "bold");
  };
  ac?.addEventListener("click", () => menuYaz(!document.body.classList.contains("menu-acik")));
}

ustCiz();

koy("#alt", `<div class="alt-kivrim">${kesik("limon", "100 46 500 598", "alt-kedi")}</div>
  <img class="alt-foto" src="https://images.unsplash.com/photo-1623387641168-d9803ddd3f35?w=1600&h=700&fit=crop&q=60&auto=format" alt="" loading="lazy">
  <div class="kap"><div class="alt-izgara"><div>${logoBagi}<p>Barınaklardaki hayvanları yeni ailelerine ulaştıran sahiplendirme platformu.</p></div>
  <nav aria-label="Sahiplenin"><b>Sahiplenin</b><a href="hayvanlar.html?tur=Kopek">Köpekler</a><a href="hayvanlar.html?tur=Kedi">Kediler</a><a href="hayvanlar.html">Tüm hayvanlar</a></nav>
  <nav aria-label="Platform"><b>Platform</b><a href="barinaklar.html">Barınaklar</a><a href="index.html#nasil">Nasıl sahiplenilir?</a><a href="index.html#sorgula">Başvuru sorgula</a></nav>
  <nav aria-label="Hesap"><b>Hesap</b><a href="giris.html">Giriş yap</a><a href="kayit.html">Üye ol</a><a href="yonetim.html">Yönetim paneli</a></nav></div>
  <p class="alt-not">PawMatch — YTÜ Veritabanı Yönetimi Projesi (PostgreSQL).</p></div>`);

if ($("#ust")) {
  let rAF = 0, sonKucuk = false;
  const guncelleKaydir = () => {
    rAF = 0;
    const ustEl = $("#ust"), cubukEl = $(".ilerleme");
    if (!ustEl || !cubukEl) return;
    const uz = document.documentElement.scrollHeight - innerHeight;
    cubukEl.style.transform = `scaleX(${uz > 0 ? Math.min(1, scrollY / uz) : 0})`;
    const kucuk = sonKucuk ? scrollY > 16 : scrollY > 56;
    if (kucuk !== sonKucuk) { sonKucuk = kucuk; ustEl.classList.toggle("kucuk", kucuk); }
  };
  const kaydir = () => { if (!rAF) rAF = requestAnimationFrame(guncelleKaydir); };
  addEventListener("scroll", kaydir, { passive: true }); guncelleKaydir();
  addEventListener("keydown", o => { if (o.key === "Escape") document.body.classList.remove("menu-acik"); });
}

function seritKur(serit) {
  if (!serit) return;
  const oklar = $$(`[data-serit="#${serit.id}"]`);
  const guncelle = () => oklar.forEach(o => { o.disabled = Number(o.dataset.yon) < 0 ? serit.scrollLeft < 8 : serit.scrollLeft > serit.scrollWidth - serit.clientWidth - 8; });
  oklar.forEach(o => o.addEventListener("click", () => serit.scrollBy({ left: o.dataset.yon * serit.clientWidth * .7, behavior: "smooth" })));
  serit.addEventListener("scroll", guncelle, { passive: true });
  new ResizeObserver(guncelle).observe(serit); guncelle();
}

const bildir = (yazi, tur = "") => {
  let b = $("#bildirim");
  if (!b) { b = document.createElement("div"); b.id = "bildirim"; b.setAttribute("role", "status"); document.body.append(b); }
  b.className = tur ? `acik ${tur}` : "acik";
  b.textContent = yazi;
  clearTimeout(b.sayac);
  b.sayac = setTimeout(() => b.classList.remove("acik"), tur ? 6000 : 3500);
};

addEventListener("pageswap", o => {
  const url = o.activation?.entry?.url; if (!o.viewTransition || !url?.includes("hayvan.html")) return;
  const img = $(`.kart[data-id="${new URL(url).searchParams.get("id")}"] img`);
  if (img) { img.style.viewTransitionName = "hayvan-foto"; o.viewTransition.finished.finally(() => img.style.viewTransitionName = ""); }
});
