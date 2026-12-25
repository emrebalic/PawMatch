// Canli PostgreSQL API veri katmani (backend/server.py ile konusur).
let BARINAKLAR = [];
let HAYVANLAR = [];
let MUSAIT_HAYVANLAR = [];
let BASVURUSUZ_IDS = [];
let ASI_KAYITLARI = [];
let KULLANICILAR = [];
let SAHIPLENME_BASVURULARI = [];
let BASVURULARIM = [];
let SISTEM_LOGLARI = [];
let OTURUM = null;

async function api(url, opts = {}) {
  const init = {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  };
  if (init.body && typeof init.body !== "string") {
    init.body = JSON.stringify(init.body);
  }
  const resp = await fetch(url, init);
  let data = {};
  try {
    data = await resp.json();
  } catch {
    data = { ok: false, error: `Sunucu yanıtı okunamadı (${resp.status})` };
  }
  if (!resp.ok && data.ok !== false) {
    data.ok = false;
    data.error = data.error || `İstek hatası (${resp.status})`;
  }
  return data;
}

async function veriYukle() {
  const res = await api("/api/bootstrap");
  if (!res.ok) {
    if (typeof bildir === "function") bildir(res.error || "Veritabanı bağlantısı kurulamadı.", "hata");
    return res;
  }
  BARINAKLAR = res.barinaklar || [];
  HAYVANLAR = res.hayvanlar || [];
  MUSAIT_HAYVANLAR = res.musait_hayvanlar || [];
  BASVURUSUZ_IDS = res.basvurusuz_ids || [];
  ASI_KAYITLARI = res.asi_kayitlari || [];
  OTURUM = res.user || null;
  BASVURULARIM = res.basvurularim || [];
  KULLANICILAR = res.kullanicilar || [];
  SAHIPLENME_BASVURULARI = res.sahiplenme_basvurulari || [];
  SISTEM_LOGLARI = res.sistem_loglari || [];
  if (typeof ustCiz === "function") ustCiz();
  return res;
}
