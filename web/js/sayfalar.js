// Halka açık sayfaların çizimi — canlı PostgreSQL API (backend/server.py) ile çalışır.
const secenekler = (liste, secili, goster = v => v) =>
  liste.map(v => `<option value="${e(v)}" ${v === secili ? "selected" : ""}>${e(goster(v))}</option>`).join("");
const YASLAR = [["", "Tüm yaşlar"], ["0-1", "Yavru (0-1 yaş)"], ["2-6", "Yetişkin (2-6 yaş)"], ["7-30", "Olgun (7 yaş ve üzeri)"]];
const yasSecenek = secili => YASLAR.map(([d, a]) => `<option value="${d}" ${d === secili ? "selected" : ""}>${a}</option>`).join("");
const formVeri = f => Object.fromEntries(new FormData(f));

const turlerAl = () => [...new Set(HAYVANLAR.map(h => h.tur))];
const sehirlerAl = () => [...new Set(BARINAKLAR.map(b => b.sehir))];
const adet = t => MUSAIT_HAYVANLAR.filter(h => !t || h.tur === t).length;
const turSecici = (secili, sayili = true) =>
  `<legend>Kimi arıyorsunuz?</legend>` +
  [["", "Tümü", "paw-print"], ...turlerAl().map(t => [t, turAdi(t), turIkonu(t)])]
    .map(([d, a, i]) => `<label><input type="radio" name="tur" value="${e(d)}" ${d === (secili ?? "") ? "checked" : ""}><span>${ikon(i)}${e(a)}${sayili ? ` <small>${adet(d)}</small>` : ""}</span></label>`)
    .join("");

const suzYerel = d => {
  const [az, cok] = (d.yas || "0-30").split("-").map(Number);
  return HAYVANLAR.filter(h =>
    (!d.tur || h.tur === d.tur) &&
    (!d.sehir || barinakBul(h).sehir === d.sehir) &&
    (!d.cinsiyet || h.cinsiyet === d.cinsiyet) &&
    Number(h.yas) >= az && Number(h.yas) <= cok
  );
};

const SAYFALAR = {
  anasayfa() {
    // Tanıtım slaytları (canlı veritabanındaki müsait dostlara bağlanır)
    const musaitListe = HAYVANLAR.filter(yuvaArar);
    const slaytHayvanlari = [
      musaitListe.find(h => h.tur === "Kopek") || musaitListe[0] || HAYVANLAR[0],
      musaitListe.find(h => h.tur === "Kedi") || musaitListe[1] || HAYVANLAR[0],
      musaitListe[2] || musaitListe[0] || HAYVANLAR[0],
    ];
    $$("[data-tasan]").forEach((k, idx) => {
      const h = slaytHayvanlari[idx];
      if (!h) return;
      k.innerHTML = tasan(k.dataset.tasan) +
        `<a class="isimlik" href="hayvan.html?id=${h.hayvan_id}">${ikon(turIkonu(h.tur))}<span><b>${e(h.ad)}</b><small>${yas(h)}, ${e(sehirAdi(barinakBul(h).sehir))}</small></span>${ok}</a>`;
    });
    if (slaytHayvanlari[1]) {
      const l2 = $("#slayt-link-2");
      if (l2) { l2.href = `hayvan.html?id=${slaytHayvanlari[1].hayvan_id}`; l2.innerHTML = `${ikon("syringe")}${e(slaytHayvanlari[1].ad)}’in kaydını görün`; }
    }
    if (slaytHayvanlari[2]) {
      const l3 = $("#slayt-link-3");
      if (l3) { l3.href = `basvuru.html?id=${slaytHayvanlari[2].hayvan_id}`; l3.innerHTML = `${ikon("paper-plane-tilt")}${e(slaytHayvanlari[2].ad)} için başvurun`; }
    }

    const slayt = $$(".slayt"), nokta = $("#noktalar");
    nokta.innerHTML = slayt.map((s, i) => `<button type="button" class="nokta" aria-label="${i + 1}. tanıtım"></button>`).join("");
    let su = 0, zaman; const kutu = $(".tanitim");
    const goster = i => {
      su = (i + slayt.length) % slayt.length;
      slayt.forEach((s, j) => { s.classList.toggle("acik", j === su); s.inert = j !== su; });
      $$(".nokta").forEach((n, j) => n.setAttribute("aria-current", j === su));
    };
    const dur = () => clearInterval(zaman), basla = () => { dur(); if (!matchMedia("(prefers-reduced-motion:reduce)").matches) zaman = setInterval(() => goster(su + 1), 7000); };
    $$(".nokta").forEach((n, i) => n.addEventListener("click", () => goster(i)));
    $("#geri").addEventListener("click", () => goster(su - 1)); $("#ileri").addEventListener("click", () => goster(su + 1));
    kutu.addEventListener("pointerenter", dur); kutu.addEventListener("pointerleave", basla); kutu.addEventListener("focusin", dur);
    let x0; kutu.addEventListener("touchstart", o => x0 = o.touches[0].clientX, { passive: true });
    kutu.addEventListener("touchend", o => { const f = o.changedTouches[0].clientX - x0; if (Math.abs(f) > 50) goster(su + (f < 0 ? 1 : -1)); });
    goster(0); basla();

    // Arama formu
    const f = $("#ara");
    koy("#ara-tur", turSecici("", false));
    $("#ara-sehir").innerHTML += secenekler(sehirlerAl(), "", sehirAdi);
    koy("#ara-yas", yasSecenek());
    const sayi = () => {
      const n = suzYerel(formVeri(f)).filter(yuvaArar).length;
      koy("#ara-dugme", ikon("magnifying-glass", "bold") + (n ? `${n} dostu göster` : "Uygun dost yok"));
      $("#ara-dugme").disabled = !n;
    };
    f.addEventListener("change", sayi); sayi();

    // Yeni gelenler (VIEW verisiyle)
    koy("#yeniler", [...HAYVANLAR].filter(yuvaArar).sort(enYeni).slice(0, 10).map(h => kart(h)).join(""));
    seritKur($("#yeniler"));

    koy("#toplam", say(topla("toplam_sahiplendirme")));
    koy("#toplam2", say(topla("toplam_sahiplendirme")));
    // En dolu / öne çıkan barınak halkaları (4–8 arası temiz görünüm)
    const oneCikanBarinaklar = [...BARINAKLAR].sort((a, b) => oran(b) - oran(a)).slice(0, 4);
    koy("#halkalar", oneCikanBarinaklar.map(b =>
      `<a class="belir" href="hayvanlar.html?sehir=${encodeURIComponent(b.sehir)}">${halka(b)}<h3>${e(b.ad)}</h3><small>${e(sehirAdi(b.sehir))}</small><small class="${oran(b) >= 90 ? "uyari" : ""}">${yerYazisi(b)}</small></a>`
    ).join(""));

    // Canlı başvuru sorgulama (/api/basvuru/sorgula)
    koy("#gozcu", kesik("pug", "104 326 520 352", "gri"));
    $("#sorgu").addEventListener("submit", async o => {
      o.preventDefault();
      const no = $("#basvuru_no").value.trim();
      if (!no) {
        koy("#sorgu-sonuc", `<div class="sonuc-kutu"><span><b>Başvuru numarası yazın</b>Numara dört hanelidir (ör. 1005).</span></div>`);
        return;
      }
      const res = await api(`/api/basvuru/sorgula?no=${encodeURIComponent(no)}`);
      const b = res.ok ? res.data : null;
      koy("#sorgu-sonuc", b
        ? `<div class="sonuc-kutu"><img src="${gorsel(b, 160, 160)}" alt=""><div><b>${e(b.hayvan_adi)}</b><small>Başvuru #${b.basvuru_id}, ${tarih(b.basvuru_tarihi)}</small></div>${durumRozeti(b.durum)}</div>`
        : `<div class="sonuc-kutu"><span><b>${e(no)} numaralı başvuru bulunamadı</b>Numarayı kontrol edip yeniden deneyin.</span></div>`
      );
    });
  },

  hayvanlar() {
    const f = $("#suzgec"), ADIM = 12; let sinir = ADIM;
    koy("#tur", turSecici(sorgu.get("tur")));
    $("#sehir").innerHTML += secenekler(sehirlerAl(), sorgu.get("sehir") || "", sehirAdi);
    koy("#yas", yasSecenek(sorgu.get("yas") ?? ""));
    if (sorgu.get("cinsiyet")) f.elements.cinsiyet.value = sorgu.get("cinsiyet");
    if (sorgu.get("mikrocip")) $("#mikrocip").value = sorgu.get("mikrocip");
    if (sorgu.get("basvurusuz") === "1") $("#basvurusuz").checked = true;

    const SIRA = { yeni: enYeni, bekleyen: (a, b) => -enYeni(a, b), genc: (a, b) => a.yas - b.yas, yasli: (a, b) => b.yas - a.yas };
    let sonListe = [];

    const cizListe = (liste, kaynak) => {
      const arayan = liste.filter(yuvaArar).length;
      const l = [...liste].sort((a, b) => Number(yuvaArar(b)) - Number(yuvaArar(a)) || SIRA[$("#sirala").value](a, b));
      const ek = kaynak === "EXCEPT" ? " · henüz başvuru almadı" : "";
      koy("#sayi", l.length ? `${arayan || l.length} dost listeleniyor${ek}` : "Uygun dost bulunamadı");
      koy("#liste", l.length
        ? l.slice(0, sinir).map(h => kart(h)).join("")
        : `<div class="bos">${kesik("limon", "100 46 500 598")}<h3>Bu ölçülere uyan bir dost yok</h3><p>Şehir, yaş ya da mikroçip seçimini değiştirmeyi deneyin.</p><a class="dugme" href="hayvanlar.html">Seçimleri temizle</a></div>`
      );
      const kalan = l.length - sinir;
      $("#daha").hidden = kalan <= 0;
      koy("#daha button", `${Math.min(ADIM, kalan)} dost daha göster`);
    };

    const getir = async () => {
      const d = formVeri(f);
      const [min_yas, max_yas] = (d.yas || "0-30").split("-");
      const params = new URLSearchParams();
      if (d.tur) params.set("tur", d.tur);
      if (d.sehir) params.set("sehir", d.sehir);
      if (d.cinsiyet) params.set("cinsiyet", d.cinsiyet);
      if (d.mikrocip?.trim()) params.set("mikrocip", d.mikrocip.trim());
      params.set("min_yas", min_yas);
      params.set("max_yas", max_yas);
      if ($("#basvurusuz").checked) params.set("basvurusuz", "1");
      if ($("#sahipli").checked) params.set("sahipli", "1");

      const res = await api(`/api/hayvanlar/ara?${params.toString()}`);
      sonListe = res.ok ? res.data : [];
      cizListe(sonListe, res.kaynak || "");

      const u = new URLSearchParams(Object.entries(d).filter(([, v]) => v));
      if ($("#basvurusuz").checked) u.set("basvurusuz", "1");
      history.replaceState(null, "", u.size ? `?${u}` : location.pathname);
    };

    const bastan = () => { sinir = ADIM; getir(); };
    f.addEventListener("change", bastan);
    f.addEventListener("submit", o => { o.preventDefault(); bastan(); });
    let araZaman;
    $("#mikrocip").addEventListener("input", () => { clearTimeout(araZaman); araZaman = setTimeout(bastan, 200); });
    $("#sirala").addEventListener("change", () => cizListe(sonListe, $("#basvurusuz").checked ? "EXCEPT" : ""));
    $("#sahipli").addEventListener("change", bastan);
    $("#basvurusuz").addEventListener("change", bastan);
    $("#daha button").addEventListener("click", () => { sinir += ADIM; cizListe(sonListe, $("#basvurusuz").checked ? "EXCEPT" : ""); });
    getir();
  },

  hayvan() {
    const h = hayvanBul(sorgu.get("id")) ?? HAYVANLAR[0];
    if (!h) return;
    const b = barinakBul(h), arar = yuvaArar(h);
    const sira = [...HAYVANLAR].filter(yuvaArar).sort(enYeni);
    const i = Math.max(0, sira.indexOf(h));
    const git = n => sira.length ? `hayvan.html?id=${sira[(i + n + sira.length) % sira.length].hayvan_id}` : "hayvanlar.html";
    const gun = Math.max(0, -gunFarki(h.giris_tarihi));
    document.title = `${h.ad} | PawMatch`;
    koy("#gezinti", `<a href="hayvanlar.html">${ikon("arrow-left", "bold")}Tüm hayvanlar</a>${arar && sira.length > 1 ? `<div class="oklar"><a class="ok-dugme" href="${git(-1)}" aria-label="Önceki hayvan">${ikon("caret-left", "bold")}</a><a class="ok-dugme" href="${git(1)}" aria-label="Sonraki hayvan">${ikon("caret-right", "bold")}</a></div>` : ""}`);
    const kutu = [
      [turIkonu(h.tur), "Cins", h.cins ?? "Belirtilmedi"],
      ["cake", "Yaş", yas(h)],
      [cinsiyetIkonu(h), "Cinsiyet", cinsiyet(h)],
      ["heartbeat", "Sağlık", etiket(h.saglik_durumu)],
      ["syringe", "Aşı", etiket(h.asi_durumu)],
      ["calendar-blank", "Barınağa geliş", tarih(h.giris_tarihi, "short")],
    ];
    koy("#kunye", `<div class="kunye-foto"><img src="${gorsel(h, 1000, 1180)}" alt="${e(h.ad)}">${arar ? "" : `<span class="serit">${h.durum === "Tedavide" ? "Tedavide" : "Sahiplenildi"}</span>`}</div>
      <div><p class="ust-yazi">${e(turAdi(h.tur))}, ${e(sehirAdi(b.sehir))}</p><h1 class="cizgi">${e(h.ad)}</h1>
      <div class="kunye-ust">${durumRozeti(h.durum)}${arar ? `<span class="rozet">${ikon("clock")}${gun ? `${gun} gündür barınakta` : "Bugün geldi"}</span>` : ""}</div>
      <dl class="ozellik">${kutu.map(([ik, k, v]) => `<div>${ikon(ik)}<dt>${k}</dt><dd>${e(v)}</dd></div>`).join("")}</dl>
      <p class="cip">${ikon("barcode")}<span>Mikroçip no <b>${e(h.mikrocip_no)}</b></span></p>
      <div class="eylem">${arar ? `<a class="dugme" href="basvuru.html?id=${h.hayvan_id}">${ikon("heart")}${e(h.ad)} için başvurun</a><small>Son kararı barınak verir.</small>` : `<a class="dugme" href="hayvanlar.html">Yuva arayanları görün</a>`}</div></div>`);
    koy("#alt-eylem", arar ? `<div><b>${e(h.ad)}</b><small>${e(sehirAdi(b.sehir))}</small></div><a class="dugme" href="basvuru.html?id=${h.hayvan_id}">${ikon("heart")}Başvurun</a>` : `<b>${e(h.ad)} şu an müsait değil</b><a class="dugme" href="hayvanlar.html">Diğerleri</a>`);

    const asi = ASI_KAYITLARI.filter(a => a.hayvan_id === h.hayvan_id);
    koy("#asilar", asi.length ? asi.map(a => {
      const g = a.sonraki_tarih && gunFarki(a.sonraki_tarih);
      const [s, y, ik] = !a.sonraki_tarih ? ["gecerli", "Tamamlandı", "check-circle"] : g < 0 ? ["gecmis", "Tarihi geçti", "warning-circle"] : g <= 30 ? ["yaklasan", g ? `${g} gün kaldı` : "Bugün", "clock"] : ["gecerli", "Geçerli", "check-circle"];
      return `<li>${ikon("syringe")}<div><h3>${e(a.asi_adi)}</h3><small>${tarih(a.uygulama_tarihi)}${a.veteriner_adi ? `, ${e(a.veteriner_adi)}` : ""}</small></div><div><small>Sonraki doz</small><b>${a.sonraki_tarih ? tarih(a.sonraki_tarih) : "Gerekmiyor"}</b></div><span class="rozet ${s}">${ikon(ik)}${y}</span></li>`;
    }).join("") : `<li>${ikon("syringe")}<div><h3>Henüz aşı kaydı yok</h3><small>Aşı takvimini barınağa sorabilirsiniz.</small></div></li>`);

    koy("#ev", `<p class="ust-yazi">Şu an burada</p><h3>${e(b.ad)}</h3><p>${ikon("map-pin")}<span>${e(b.adres)}, ${e(sehirAdi(b.sehir))}</span></p>${cubuk(b)}<div class="cubuk-yazi"><span>${yerYazisi(b)}</span><b>${b.mevcut_doluluk} / ${b.kapasite}</b></div><a class="dugme cizgili" href="hayvanlar.html?sehir=${encodeURIComponent(b.sehir)}">Bu şehirdeki dostlar</a>`);
    const diger = sira.filter(x => x.hayvan_id !== h.hayvan_id);
    koy("#benzer", [...diger.filter(x => x.tur === h.tur), ...diger.filter(x => x.tur !== h.tur)].slice(0, 8).map(x => kart(x)).join(""));
    seritKur($("#benzer"));
  },

  barinaklar() {
    koy("#barinaklar", BARINAKLAR.map(b => {
      const l = HAYVANLAR.filter(h => h.barinak_id === b.barinak_id && yuvaArar(h)).sort(enYeni);
      const g = `hayvanlar.html?sehir=${encodeURIComponent(b.sehir)}`;
      const gosterilen = l.slice(0, 3);
      const [fw, fh] = gosterilen.length === 1 ? [760, 480] : gosterilen.length === 2 ? [460, 520] : [400, 620];
      return `<article class="kutu barinak belir"><div class="barinak-foto">${gosterilen.map(h => `<a href="hayvan.html?id=${h.hayvan_id}"><img src="${gorsel(h, fw, fh)}" alt="" loading="lazy"><span>${e(h.ad)}</span></a>`).join("") || `<div style="display:grid;place-items:center;height:100%;background:var(--buz);color:var(--soluk);padding:16px">Şu an müsait dost yok</div>`}</div>
        <div class="barinak-yazi"><p class="ust-yazi">${e(sehirAdi(b.sehir))}</p><h2>${e(b.ad)}</h2><p>${ikon("map-pin")}<span>${e(b.adres)}</span></p>${cubuk(b)}<div class="cubuk-yazi"><span>${yerYazisi(b)}</span><b>${b.mevcut_doluluk} / ${b.kapasite}</b></div>
        <div class="barinak-alt"><span><b>${say(b.toplam_sahiplendirme)}</b> dost yuva buldu</span><a class="dugme cizgili" href="${g}">Dostları görün${ok}</a></div></div></article>`;
    }).join(""));
  },

  basvuru() {
    const h = hayvanBul(sorgu.get("id")) ?? HAYVANLAR.find(yuvaArar) ?? HAYVANLAR[0];
    if (!h) return;
    const f = $("#basvuru-form"), n = $("#basvuru_notu"), SINIR = 600;
    koy("#secilen", kart(h));
    koy("#baslik", `${e(h.ad)} için başvuru`);

    if (!OTURUM) {
      f.hidden = true;
      $("#basarili").hidden = false;
      koy("#basarili", `<div><p class="ust-yazi">Giriş gerekli</p><h1 class="cizgi">Başvuru için oturum açın</h1><p style="margin:22px 0 28px">${e(h.ad)} için başvuru oluşturmak adına üye hesabınızla giriş yapmanız gerekiyor.</p><div class="slayt-dugme"><a class="dugme" href="giris.html">Giriş yap</a><a class="dugme cizgili" href="kayit.html">Üye ol</a></div></div>${kesik("yavru", "200 236 350 700")}`);
      return;
    }

    for (const ad of ["ad_soyad", "email", "telefon"]) $("#" + ad).value = OTURUM[ad] ?? "";
    const sayac = () => koy("#sayac", `${n.value.length} / ${SINIR}`);
    n.maxLength = SINIR; n.addEventListener("input", sayac); sayac();
    $$("#ipuclari button").forEach(b => b.addEventListener("click", () => { n.value += (n.value.trim() ? "\n" : "") + b.dataset.metin + " "; n.focus(); sayac(); }));

    f.addEventListener("submit", async o => {
      o.preventDefault();
      if (!n.value.trim()) { bildir("Lütfen kısa bir başvuru notu yazın.", "hata"); n.focus(); return; }
      const res = await api("/api/basvurular", { method: "POST", body: { hayvan_id: h.hayvan_id, basvuru_notu: n.value.trim() } });
      if (!res.ok) { bildir(res.error || "Başvuru oluşturulamadı.", "hata"); return; }
      const yeniId = res.data.basvuru_id;
      f.hidden = true; $("#basarili").hidden = false;
      koy("#basarili", `<div><p class="ust-yazi">Başvurunuz alındı · No #${yeniId}</p><h1 class="cizgi">${e(h.ad)} haberinizi bekliyor</h1><p style="margin:22px 0 28px">Otomatik atanan başvuru numaranız <b>#${yeniId}</b>. ${e(barinakBul(h).ad)} notunuzu değerlendirecek; durumu Başvurularım sayfasından takip edebilirsiniz.</p><div class="slayt-dugme"><a class="dugme" href="basvurularim.html">Başvurularım</a><a class="dugme cizgili" href="hayvanlar.html">Diğer dostlar</a></div></div>${kesik("yavru", "200 236 350 700")}`);
      scrollTo({ top: 0 });
    });
  },

  basvurularim() {
    if (!OTURUM) {
      koy("#merhaba", "Başvurularınızı görmek için hesabınızla giriş yapın.");
      koy("#basvurular", `<li class="bos"><h3>Oturum açmanız gerekiyor</h3><p style="margin:10px 0 20px">Demo aday hesabı: user@pawmatch.com / 123456</p><a class="dugme" href="giris.html">Giriş yap</a></li>`);
      return;
    }

    let sec = "";
    const mesaj = { Beklemede: "Barınak notunuzu inceliyor.", Onaylandi: "Teslim için barınağa gidebilirsiniz.", Reddedildi: "Bu kez olmadı, yuva arayan başka dostlar var." };
    const ciz = () => {
      const l = BASVURULARIM;
      koy("#merhaba", `Merhaba ${e(OTURUM.ad_soyad.split(" ")[0])}, ${l.length} başvurunuz var.`);
      koy("#sekmeler", [["", "Tümü"], ["Beklemede"], ["Onaylandi"], ["Reddedildi"]]
        .map(([d, a]) => `<button type="button" data-d="${d}" aria-pressed="${d === sec}">${a ?? etiket(d)} <small>${l.filter(b => !d || b.durum === d).length}</small></button>`).join(""));
      koy("#basvurular", l.filter(b => !sec || b.durum === sec).map(b => {
        const h = hayvanBul(b.hayvan_id) || { hayvan_id: b.hayvan_id, ad: `Hayvan #${b.hayvan_id}` };
        const bitti = b.durum !== "Beklemede", sinif = b.durum === "Onaylandi" ? "olumlu" : "olumsuz";
        return `<li class="kutu"><img src="${gorsel(h, 320, 376)}" alt="${e(h.ad)}"><div><h2><a href="hayvan.html?id=${h.hayvan_id}">${e(h.ad)}</a></h2><small>Başvuru #${b.basvuru_id}, ${tarih(b.basvuru_tarihi)}</small><p class="not-metni">${e(b.basvuru_notu)}</p>
          ${!bitti ? `<div class="basvuru-eylem"><button type="button" class="dugme cizgili mini" data-not-duzenle="${b.basvuru_id}">${ikon("note-pencil")}Notu düzenle</button><button type="button" class="dugme cizgili mini" data-iptal="${b.basvuru_id}">${ikon("trash")}Başvuruyu iptal et</button></div>` : ""}
        </div>
        <div><ol class="surec"><li class="tamam">${ikon("paper-plane-tilt")}Gönderildi</li><li class="tamam ${bitti ? "" : "simdi"}">${ikon("magnifying-glass")}İnceleniyor</li><li class="${bitti ? `tamam ${sinif}` : ""}">${ikon(bitti ? ETIKET[b.durum][1] : "flag")}${bitti ? etiket(b.durum) : "Sonuç"}</li></ol>
        <div class="sonuc-yazi">${durumRozeti(b.durum)}<span>${mesaj[b.durum]}</span></div></div></li>`;
      }).join("") || `<li class="bos"><h3>Bu durumda başvurunuz yok</h3></li>`);
    };

    $("#sekmeler").addEventListener("click", o => { const b = o.target.closest("button"); if (b) { sec = b.dataset.d; ciz(); } });
    $("#basvurular").addEventListener("click", async o => {
      const duzBtn = o.target.closest("[data-not-duzenle]");
      if (duzBtn) {
        const id = Number(duzBtn.dataset.notDuzenle);
        const mevcut = BASVURULARIM.find(x => x.basvuru_id === id);
        const yeniNot = prompt("Yeni başvuru notunuzu girin:", mevcut?.basvuru_notu || "");
        if (!yeniNot || !yeniNot.trim()) return;
        const res = await api(`/api/basvurular/${id}`, { method: "PUT", body: { basvuru_notu: yeniNot.trim() } });
        if (!res.ok) { bildir(res.error, "hata"); return; }
        await veriYukle(); ciz(); bildir(`Başvuru #${id} notu güncellendi.`);
        return;
      }
      const iptBtn = o.target.closest("[data-iptal]");
      if (iptBtn) {
        const id = Number(iptBtn.dataset.iptal);
        if (!confirm(`#${id} numaralı başvurunuzu iptal etmek istediğinize emin misiniz?`)) return;
        const res = await api(`/api/basvurular/${id}`, { method: "DELETE" });
        if (!res.ok) { bildir(res.error, "hata"); return; }
        await veriYukle(); ciz(); bildir(`Başvuru #${id} iptal edildi.`);
      }
    });
    ciz();
  },

  giris() {
    hesapSayfasi();
    const f = $("#giris-form"), hata = $("#form-hata");
    f?.addEventListener("submit", async o => {
      o.preventDefault(); hata.hidden = true;
      const d = formVeri(f);
      const res = await api("/api/auth/login", { method: "POST", body: d });
      if (!res.ok) { hata.textContent = res.error || "Giriş başarısız."; hata.hidden = false; return; }
      location.href = res.user.rol === "admin" ? "yonetim.html" : "basvurularim.html";
    });
  },

  kayit() {
    hesapSayfasi();
    const f = $("#kayit-form"), hata = $("#form-hata");
    f?.addEventListener("submit", async o => {
      o.preventDefault(); hata.hidden = true;
      const d = formVeri(f);
      const res = await api("/api/auth/register", { method: "POST", body: d });
      if (!res.ok) { hata.textContent = res.error || "Kayıt oluşturulamadı."; hata.hidden = false; return; }
      location.href = "hayvanlar.html";
    });
  },
};

function hesapSayfasi() {
  $$("[data-tasan]").forEach(k => k.innerHTML = tasan(k.dataset.tasan));
  $$("[data-goster]").forEach(d => d.addEventListener("click", () => {
    const g = $("#" + d.dataset.goster), acik = g.type === "text";
    g.type = acik ? "password" : "text";
    d.innerHTML = ikon(acik ? "eye" : "eye-slash");
    d.setAttribute("aria-label", acik ? "Şifreyi göster" : "Şifreyi gizle");
  }));
}

veriYukle().then(() => SAYFALAR[sayfa]?.());
