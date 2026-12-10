/* Dashboard Batas Laut Komodo · semua angka dibaca dari data/*.json (ditulis scripts/process.py) */
{
const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (v, d = 2) => (v === null || v === undefined || !isFinite(v)) ? '–' : Number(v).toLocaleString('id-ID', {maximumFractionDigits: d, minimumFractionDigits: 0});
const files = ['manifest.json','grid.json','features.geojson','ekman_vectors.json','series.json','spectral.json','analysis.json','calculator.json','summary.json','h8.json'];
let M, G, F, EK, SE, SP, AN, CA, SU, H8, DEMO = false;
const BULAN = ['Jan','Feb','Mar','Apr','Mei','Jun','Jul','Agu','Sep','Okt','Nov','Des'];
const BULAN_PANJANG = ['Januari','Februari','Maret','April','Mei','Juni','Juli','Agustus','September','Oktober','November','Desember'];
/* warna: biru = dingin, jingga = hangat, hijau = upwelling */
const DINGIN = '#2c7bb6', HANGAT = '#e08a3c', SUBUR = '#1b9e77', ABU = '#8a949e';

const KAMUS = {
  pasut: ['Pasang surut (pasut)', 'Naik-turunnya muka laut karena tarikan Bulan dan Matahari. Gerakan ini juga membuat arus bolak-balik.'],
  front: ['Front (garis batas)', 'Batas tajam antara air yang tercampur rata oleh arus dan air yang berlapis karena dipanasi matahari.'],
  upwelling: ['Upwelling', 'Naiknya air dingin yang kaya zat hara dari bawah ketika air permukaan didorong menjauhi pantai.'],
  purnama: ['Pasang purnama', 'Waktu arus pasang surut paling kuat, sekitar bulan purnama dan bulan baru.'],
  perbani: ['Pasang perbani', 'Waktu arus pasang surut paling lemah, sekitar bulan separuh.'],
  berlapis: ['Berlapis dan teraduk', 'Berlapis: air hangat di atas, air dingin di bawah. Teraduk: keduanya tercampur rata.'],
  hu: ['h/U³ (Simpson–Hunter)', 'Rasio kedalaman terhadap kubik kecepatan arus pasut. Kecil = teraduk, besar = berlapis. Front berada di nilai kritis.'],
  ekman: ['Transpor Ekman', 'Aliran bersih lapisan atas akibat angin, dibelokkan 90° ke kiri dari arah angin di belahan bumi selatan.'],
  phi: ['φ (anomali energi potensial)', 'Energi (J/m³) yang dibutuhkan untuk mengaduk kolom air sampai homogen. 0 = teraduk penuh.'],
  radius: ['Radius deformasi R', 'Lebar pita pantai tempat sinyal upwelling terperangkap, R = c₁/|f|.'],
  elips: ['Elips arus pasut', 'Lintasan ujung vektor arus satu konstituen selama satu periode: sumbu mayor, minor, dan arah putar.'],
};

/* ------------------------------------------------------------------ antarmuka umum */
function istilah() {
  const pop = $('#pop');
  document.querySelectorAll('.istilah').forEach(b => b.addEventListener('click', () => {
    const [judul, isi] = KAMUS[b.dataset.k];
    pop.innerHTML = `<b>${esc(judul)}</b><br>${esc(isi)}`;
    pop.showPopover();
    const r = b.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight;
    pop.style.left = Math.max(16, Math.min(r.left, innerWidth - w - 16)) + 'px';
    pop.style.top = (r.bottom + h + 8 > innerHeight ? r.top - h - 8 : r.bottom + 8) + 'px';
  }));
  addEventListener('scroll', () => pop.hidePopover(), {passive: true});
  $('#kamus').innerHTML = Object.values(KAMUS).map(([j, i]) => `<dt>${esc(j)}</dt><dd>${esc(i)}</dd>`).join('');
}
function navAktif() {
  const links = [...document.querySelectorAll('nav a')];
  const tandai = () => {
    let on = links[0];
    links.forEach(a => { if ($(a.hash).getBoundingClientRect().top <= 140) on = a; });
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) on = links[links.length - 1];
    links.forEach(a => a.setAttribute('aria-current', a === on));
  };
  addEventListener('scroll', tandai, {passive: true}); tandai();
}
const tombol = (box, items, aktif, onPick) => {
  box.innerHTML = items.map(([k, n]) => `<button class="btn" data-k="${esc(k)}" aria-pressed="${k === aktif}">${esc(n)}</button>`).join('');
  box.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
    box.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); onPick(b.dataset.k);
  }));
};
istilah(); navAktif();

Promise.all(files.map(f => fetch('data/' + f).then(r => { if (!r.ok) throw new Error(f); return r.json(); })))
  .then(d => { [M, G, F, EK, SE, SP, AN, CA, SU, H8] = d; DEMO = M.mode === 'demo'; init(); })
  .catch(e => { const b = $('#demo'); b.hidden = false; b.textContent = `Data gagal dimuat (${e.message}). Buka halaman ini lewat server lokal, lihat README.`; });

/* persamaan ditulis dengan tanda $...$ (LaTeX) dan digambar oleh KaTeX */
function renderMath() {
  if (!window.renderMathInElement) return;
  window.renderMathInElement(document.body, {delimiters: [{left: '$', right: '$', display: false}],
    ignoredTags: ['script', 'style', 'textarea', 'pre', 'code', 'option'], throwOnError: false});
}
window.addEventListener('load', renderMath);
function init() {
  if (DEMO) { const b = $('#demo'); b.hidden = false; b.innerHTML = '<b>Data contoh:</b> angka di halaman ini masih buatan untuk uji coba, belum hasil penelitian.'; }
  $('#repo').href = M.repo;
  jawaban(); mapInit(); ceritaInit(); claim(); calcInit(); tables(); h8(); metode(); detailGrafik();
  renderMath();
}

/* ------------------------------------------------------------------ jawaban */
function jawaban() {
  const nilai = i => SU.kartu[i].nilai;
  $('#angka').innerHTML = [[nilai(1), 'jarak batas di utara Selat Linta'], [nilai(2), 'jauhnya batas bergeser tiap siklus 2 minggu'], [nilai(3), 'dorongan angin ke laut lepas di musim timur (transpor Ekman)']]
    .map(([v, l]) => `<div><dt>${esc(l)}</dt><dd>${esc(v)}</dd></div>`).join('');
  $('#ringkasan').innerHTML = '<h2>Penjelasan singkat</h2>' + SU.teks.split('\n\n').map(p => {
    if (!p.startsWith('Rekomendasi\n')) return `<p>${esc(p)}</p>`;
    const butir = p.split('\n').slice(1).map(b => { const i = b.indexOf(': '); return `<li><b>${esc(b.slice(0, i))}:</b> ${esc(b.slice(i + 2))}</li>`; });
    return `<h3>Rekomendasi</h3><ul class="rekom">${butir.join('')}</ul>`;
  }).join('');
}

/* ------------------------------------------------------------------ peta */
const CM = {
  thermal: ['#1f4e8c','#2c7bb6','#a9cfe3','#f7f1dc','#f2bd7e','#e08a3c','#a84d16'],
  algae: ['#f3f6df','#bfe0ae','#78c19a','#1b9e77','#0f6b52','#07412f'],
  deep: ['#eef4f6','#b9d3df','#82aec6','#4f87ac','#2f618c','#1f3f66','#162540'],
  speed: ['#f6f4ea','#d9d3b0','#b3b07c','#868b54','#5c6637','#3a4423','#222a14'],
  grad: ['#f4f2ee','#d9d2e3','#b7a8cc','#927db3','#6e5598','#4c3377','#2d1a52'],
  diverge: ['#2c7bb6','#8cbbd9','#f7f5ef','#f0be8a','#e08a3c'],
};
const ZC = {1: '#2c7bb6', 2: '#6e5598', 3: '#1b9e77', 4: '#e08a3c'};
const LAND = '#5f7d4e', LAND_LINE = '#33472a';  /* hijau tua: jelas beda dari skala biru–jingga laut */
const hex = h => [1,3,5].map(i => parseInt(h.slice(i, i + 2), 16));
function ramp(stops, t) {
  t = Math.max(0, Math.min(1, t)); const x = t * (stops.length - 1), i = Math.min(stops.length - 2, Math.floor(x)), f = x - i;
  const a = hex(stops[i]), b = hex(stops[i + 1]); return a.map((v, k) => Math.round(v + (b[k] - v) * f));
}
const MUSIM = [['DJF','Des–Feb'],['MAM','Mar–Mei'],['JJA','Jun–Agu'],['SON','Sep–Nov']];
const perMusim = p => MUSIM.map(([s, n]) => [p + '_' + s, n]);
const VARS = {
  S: {time: [['S_mean','Rata-rata'],['S_spring','Arus kuat (purnama)'],['S_neap','Arus lemah (perbani)']], lab: 'Kondisi arus:'},
  sst: {time: perMusim('sst'), lab: 'Bulan:'},
  grad: {time: perMusim('grad'), lab: 'Bulan:'},
  chl: {time: perMusim('chl'), lab: 'Bulan:'},
  zona: {time: [['zona','']]}, U_mean: {time: [['U_mean','']]}, depth: {time: [['depth','']]},
};
/* judul legenda dan arti ujung skala dalam bahasa sehari-hari */
const LEGENDA = {
  S: ['Seberapa tercampur airnya', 'tercampur rata', 'berlapis'],
  sst: ['Suhu permukaan laut', 'dingin', 'hangat'],
  grad: ['Seberapa tajam suhu berubah', 'landai', 'tajam'],
  chl: ['Kesuburan (klorofil)', 'sedikit plankton', 'banyak plankton'],
  U_mean: ['Kekuatan arus pasang surut', 'lemah', 'deras'],
  depth: ['Kedalaman laut', 'dangkal', 'dalam'],
};
const TANYA = {batas: ['S', 'S_mean'], dingin: ['sst', 'sst_JJA'], subur: ['chl', 'chl_JJA']};
let map, overlay, cur = {v: 'S', k: 'S_mean'}, LG = {}, L_;
function range(keys) {
  const all = []; keys.forEach(k => G.layers[k].values.forEach(r => r.forEach(v => { if (v !== null) all.push(v); })));
  all.sort((a, b) => a - b); return [all[Math.floor(all.length * .02)], all[Math.floor(all.length * .98)]];
}
function layerRange(k) {
  const L = G.layers[k];
  if (L.center !== undefined) { const [a, b] = range([k]); const d = Math.min(1.5, Math.max(L.center - a, b - L.center)); return [L.center - d, L.center + d]; }
  return range(VARS[cur.v].time.map(t => t[0]));
}
function draw() {
  const L = G.layers[cur.k], ny = G.lat.length, nx = G.lon.length, s = 12;
  const cv = document.createElement('canvas'); cv.width = nx * s; cv.height = ny * s; const ctx = cv.getContext('2d');
  const [lo, hi] = L.cmap === 'kategori' ? [0, 1] : layerRange(cur.k);
  // isi sel darat dengan tetangga laut terdekat (2 langkah) agar tidak ada celah di bawah poligon darat
  let V = L.values.map(r => r.slice());
  for (let it = 0; it < 2; it++) { const W = V.map(r => r.slice());
    for (let i = 0; i < ny; i++) for (let j = 0; j < nx; j++) if (W[i][j] === null) {
      for (const [di, dj] of [[0,1],[1,0],[0,-1],[-1,0]]) { const a = V[i + di]?.[j + dj]; if (a !== null && a !== undefined) { W[i][j] = a; break; } } }
    V = W; }
  /* gambar per piksel: nilai kontinu diinterpolasi bilinear agar halus; zonasi (kategori) tetap per sel */
  const img = ctx.createImageData(nx * s, ny * s), kat = L.cmap === 'kategori';
  for (let py = 0; py < ny * s; py++) for (let px = 0; px < nx * s; px++) {
    const fj = px / s - .5, fi = ny - 1 - (py / s - .5);
    let rgb;
    if (kat) {
      const v = V[Math.min(ny - 1, Math.max(0, Math.round(fi)))][Math.min(nx - 1, Math.max(0, Math.round(fj)))];
      if (v === null) continue; rgb = hex(ZC[v] || '#888888');
    } else {
      const i0 = Math.max(0, Math.min(ny - 2, Math.floor(fi))), j0 = Math.max(0, Math.min(nx - 2, Math.floor(fj)));
      const ti = Math.min(1, Math.max(0, fi - i0)), tj = Math.min(1, Math.max(0, fj - j0));
      let sw = 0, sv = 0;
      for (const [di, dj, w] of [[0, 0, (1 - ti) * (1 - tj)], [0, 1, (1 - ti) * tj], [1, 0, ti * (1 - tj)], [1, 1, ti * tj]]) {
        const a = V[i0 + di][j0 + dj]; if (a !== null && w > 0) { sw += w; sv += w * a; } }
      if (sw === 0) continue;
      rgb = ramp(CM[L.cmap], Math.min(1, Math.max(0, (sv / sw - lo) / (hi - lo))));
    }
    const o = (py * nx * s + px) * 4; img.data[o] = rgb[0]; img.data[o + 1] = rgb[1]; img.data[o + 2] = rgb[2]; img.data[o + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  const h = G.res / 2, bnd = [[G.lat[0] - h, G.lon[0] - h], [G.lat[ny - 1] + h, G.lon[nx - 1] + h]];
  if (overlay) map.removeLayer(overlay);
  overlay = L_.imageOverlay(cv.toDataURL(), bnd, {opacity: 1}).addTo(map); overlay.bringToBack();
  drawFronts(); drawEkman(); legend(L, lo, hi);
}
function legend(L, lo, hi) {
  let html;
  if (L.cmap === 'kategori') {
    html = '<b>Zonasi</b>' + Object.entries(L.kategori).map(([k, n]) =>
      `<div class="baris"><span class="kunci" style="background:${ZC[k]}"></span>${esc(n)} (${fmt(G.luas_zona_km2[n], 0)} km²)</div>`).join('');
  } else {
    const [judul, kiri, kanan] = LEGENDA[cur.v], S = cur.v === 'S';
    const angka = S ? `log₁₀(h/U³): ${fmt(lo)} sampai ${fmt(hi)}, kritis ${fmt(L.center)}` : `${fmt(lo)} sampai ${fmt(hi)} ${L.unit}`;
    html = `<b>${esc(judul)}</b><div class="bar" style="background:linear-gradient(90deg,${CM[L.cmap].join(',')})"></div>
      <div class="ticks"><span>${esc(kiri)}</span><span>${esc(kanan)}</span></div><div class="mute">${esc(angka)}</div>`;
  }
  html += `<div class="baris"><span class="kunci" style="background:${LAND};border:1px solid ${LAND_LINE}"></span>Daratan</div>`;
  if ($('#l-front').checked) html += '<div class="baris"><span class="garis"></span>Garis batas (teori)</div>';
  if ($('#l-sst').checked) html += '<div class="baris"><span class="titik"></span>Batas dilihat dari suhu</div>';
  $('#legend').innerHTML = html;
}
const FASE = {S_mean: 'rata-rata', S_spring: 'purnama', S_neap: 'perbani'};
const seasonOf = () => (cur.k.match(/_(DJF|MAM|JJA|SON)$/) || [])[1];
/* hanya garis untuk kondisi arus terpilih, dan titik untuk musim terpilih, agar peta tidak ramai */
function drawFronts() {
  LG.front.clearLayers(); LG.sst.clearLayers();
  const fase = FASE[cur.k] || 'rata-rata', musim = seasonOf();
  F.features.forEach(f => {
    const p = f.properties;
    if (p.kind === 'front_teori' && p.fase === fase) {
      const ll = f.geometry.coordinates.map(c => [c[1], c[0]]);
      L_.polyline(ll, {color: '#fff', weight: 6, pane: 'lines', interactive: false}).addTo(LG.front);
      L_.polyline(ll, {color: '#111', weight: 3, pane: 'lines'}).bindTooltip('Garis batas menurut teori (h/U³), ' + p.fase).addTo(LG.front);
    } else if (p.kind === 'front_sst' && (!musim || p.musim === musim)) {
      L_.circleMarker([f.geometry.coordinates[1], f.geometry.coordinates[0]], {radius: 5, color: '#111', weight: 3, fillColor: '#fff', fillOpacity: 1})
        .bindTooltip(`Batas dari suhu, ${p.musim}, ${p.transek}: ${fmt(p.jarak_km, 1)} km dari selat`).addTo(LG.sst);
    }
  });
}
function mapInit() {
  L_ = window.L;
  /* batas peta = batas data; bentuk kotak peta mengikuti rasio data (lihat style.css), jadi tidak ada ruang abu-abu */
  const h0 = G.res / 2, dataBounds = L_.latLngBounds([[G.lat[0] - h0, G.lon[0] - h0], [G.lat[G.lat.length - 1] + h0, G.lon[G.lon.length - 1] + h0]]);
  const pa = L_.CRS.EPSG3857.project(dataBounds.getSouthWest()), pb = L_.CRS.EPSG3857.project(dataBounds.getNorthEast());
  const rasio = (pb.x - pa.x) / (pb.y - pa.y);
  /* ukuran peta dihitung dari lebar tersedia: di layar lebar peta di kiri dan panel di kanan, di HP/tablet peta selebar layar dan panel di bawahnya */
  const ukuran = () => {
    const el = $('#map'), W = el.parentElement.clientWidth || document.documentElement.clientWidth, vh = window.innerHeight;
    let w, h;
    if (W < 760) { w = W; h = w / rasio; if (h > vh * .85) { h = vh * .85; w = h * rasio; } }
    else { h = Math.min(vh * .78, 680); w = h * rasio; if (w > W - 296) { w = W - 296; h = w / rasio; } }
    el.style.width = Math.floor(w) + 'px'; el.style.height = Math.floor(h) + 'px';
  };
  ukuran();
  map = L_.map('map', {zoomSnap: 0, zoomDelta: .5, scrollWheelZoom: false, maxBoundsViscosity: 1}).fitBounds(dataBounds, {animate: false});
  map.setMinZoom(map.getZoom()); map.setMaxBounds(dataBounds.pad(0.001));
  const refit = () => { ukuran(); map.invalidateSize(); map.setMinZoom(0); map.fitBounds(dataBounds, {animate: false}); map.setMinZoom(map.getZoom()); };
  let tmr; window.addEventListener('resize', () => { clearTimeout(tmr); tmr = setTimeout(refit, 120); });
  window.addEventListener('orientationchange', () => setTimeout(refit, 300));
  window.addEventListener('load', refit);
  /* layar sentuh: geser halaman tetap bisa dilakukan di atas peta; peta baru bisa digeser setelah diperbesar dengan tombol + */
  if (matchMedia('(pointer: coarse)').matches) {
    map.touchZoom.disable(); map.dragging.disable();
    map.on('zoomend', () => { map.getZoom() > map.getMinZoom() + .01 ? map.dragging.enable() : map.dragging.disable(); });
  }
  map.attributionControl.setPrefix('Leaflet · daratan dari data kedalaman');
  map.createPane('land').style.zIndex = 420; map.createPane('lines').style.zIndex = 450;
  LG.land = L_.layerGroup().addTo(map);
  ['front','sst','ell','ek','pt','nama'].forEach(k => LG[k] = L_.layerGroup().addTo(map));
  F.features.forEach(f => {
    const p = f.properties;
    if (p.kind === 'darat') {
      L_.geoJSON(f, {pane: 'land', style: {color: LAND_LINE, weight: 1.5, fillColor: LAND, fillOpacity: 1}, interactive: false}).addTo(LG.land);
    } else if (p.kind === 'elips') {
      L_.polyline(f.geometry.coordinates.map(c => [c[1], c[0]]), {color: p.konstituen === 'M2' ? '#111' : '#a23b72', weight: 2, pane: 'lines'})
        .bindTooltip(`${p.konstituen} ${p.titik}: mayor ${fmt(p.mayor, 2)} m/s, minor ${fmt(p.minor, 2)} m/s, inklinasi ${fmt(p.inklinasi, 0)}°`).addTo(LG.ell);
    }
  });
  M.titik.forEach(t => L_.tooltip({permanent: true, direction: 'center', className: 'nama'}).setLatLng([t.lat, t.lon]).setContent(esc(t.nama.replace(/ \(.*\)/, ''))).addTo(LG.nama));
  M.transek.forEach(t => L_.polyline([[t.awal[1], t.awal[0]], [t.akhir[1], t.akhir[0]]], {color: '#111', weight: 1.5, dashArray: '4 4', pane: 'lines'}).bindTooltip('Transek ' + t.nama).addTo(LG.pt));
  M.titik.forEach(t => L_.circleMarker([t.lat, t.lon], {radius: 4, color: '#111', weight: 2, fillColor: '#111', fillOpacity: 1}).bindTooltip(`${t.nama}: ${t.peran}`).addTo(LG.pt));
  map.on('click', e => {
    const i = nearest(G.lat, e.latlng.lat), j = nearest(G.lon, e.latlng.lng), L = G.layers[cur.k], v = L.values[i][j];
    if (v === null) { $('#cellinfo').textContent = 'Titik ini daratan atau di luar data.'; return; }
    const s = G.layers.S_mean.values[i][j];
    const nilai = L.cmap === 'kategori' ? L.kategori[v] : cur.v === 'chl' ? `klorofil ${fmt(10 ** v, 2)} mg/m³` : `${L.label}: ${fmt(v, 2)} ${L.unit}`;
    $('#cellinfo').innerHTML = `<b>${fmt(Math.abs(G.lat[i]), 2)}° LS, ${fmt(G.lon[j], 2)}° BT.</b> ${esc(nilai)}. Kedalaman ${fmt(G.layers.depth.values[i][j], 0)} m${s === null ? '' : `, airnya cenderung ${s < M.s_kritis ? 'tercampur rata' : 'berlapis'}`}.`;
  });
  const tog = (id, k) => $(id).addEventListener('change', e => { e.target.checked ? LG[k].addTo(map) : map.removeLayer(LG[k]); draw(); });
  tog('#l-front', 'front'); tog('#l-sst', 'sst'); tog('#l-ell', 'ell'); tog('#l-ek', 'ek'); tog('#l-pt', 'pt');
  ['ell','ek','pt'].forEach(k => map.removeLayer(LG[k]));
  $('#var').addEventListener('change', e => setVar(e.target.value));
  $('#tanya').querySelectorAll('button').forEach(b => b.addEventListener('click', () => setVar(...TANYA[b.dataset.q])));
  setVar('S');
}
const nearest = (arr, x) => arr.reduce((b, v, i) => Math.abs(v - x) < Math.abs(arr[b] - x) ? i : b, 0);
function setVar(v, k) {
  cur.v = v; $('#var').value = v; const T = VARS[v].time; cur.k = k || T[0][0];
  $('#tanya').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', TANYA[b.dataset.q][0] === v));
  $('#timelab').textContent = T.length < 2 ? '' : VARS[v].lab;
  tombol($('#time'), T.length < 2 ? [] : T, cur.k, key => { cur.k = key; draw(); });
  draw();
}
function drawEkman() {
  LG.ek.clearLayers(); const s = seasonOf() === 'DJF' ? 'DJF' : 'JJA', sc = 0.035;
  EK.filter(e => e.musim === s).forEach(e => {
    const a = [e.lat, e.lon], b = [e.lat + e.my * sc, e.lon + e.mx * sc], ang = Math.atan2(e.my, e.mx), hl = 0.02;
    const h1 = [b[0] - hl * Math.sin(ang - .5), b[1] - hl * Math.cos(ang - .5)], h2 = [b[0] - hl * Math.sin(ang + .5), b[1] - hl * Math.cos(ang + .5)];
    L_.polyline([a, b], {color: '#111', weight: 2, pane: 'lines'}).addTo(LG.ek); L_.polyline([h1, b, h2], {color: '#111', weight: 2, pane: 'lines'}).addTo(LG.ek);
    L_.circleMarker(a, {radius: 2, color: '#111'}).bindTooltip(`Transpor Ekman ${s}: (${fmt(e.mx, 2)}, ${fmt(e.my, 2)}) m²/s`).addTo(LG.ek);
  });
}

/* ------------------------------------------------------------------ grafik */
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const ink = () => getComputedStyle(document.body).color;
const garisGrid = () => '#e3e3dd';
function base(extra = {}) {
  const grid = garisGrid(), sumbu = {gridcolor: grid, zerolinecolor: grid, automargin: true};
  const lay = {paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)', font: {family: 'Source Sans 3, sans-serif', color: ink(), size: 13},
    separators: ',.', margin: {l: 52, r: 16, t: 12, b: 48}, showlegend: false, hovermode: 'x unified', ...extra};
  Object.keys({xaxis: 1, yaxis: 1, ...extra}).filter(k => /^[xy]axis/.test(k)).forEach(k => lay[k] = {...sumbu, ...lay[k]});
  if (DEMO) lay.annotations = [...(lay.annotations || []), {text: 'data contoh', xref: 'paper', yref: 'paper', x: .5, y: .5, showarrow: false, font: {size: 30, color: 'rgba(183,121,31,.18)'}}];
  return lay;
}
const CFG = {responsive: true, displaylogo: false, displayModeBar: false};

/* legenda dibuat sebagai HTML agar membungkus rapi di semua lebar layar; ketuk untuk menyembunyikan garis */
function legendaGrafik(box, chartId, data) {
  const butir = data.map((t, i) => ({t, i})).filter(o => o.t.name && o.t.showlegend !== false);
  if (butir.length < 2) { box.innerHTML = ''; return; }
  box.innerHTML = butir.map(({t, i}) => {
    const warna = (t.line && t.line.color) || (t.marker && !Array.isArray(t.marker.color) && t.marker.color) || SUBUR;
    const gaya = t.type === 'bar' ? `height:12px;background:${warna}` : `border-top:3px ${t.line && t.line.dash === 'dot' ? 'dotted' : 'solid'} ${warna}`;
    return `<button type="button" data-i="${i}" aria-pressed="true"><span style="${gaya}"></span>${esc(t.name)}</button>`;
  }).join('');
  box.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
    const tampil = b.getAttribute('aria-pressed') !== 'true', i = +b.dataset.i, grup = data[i].legendgroup;
    b.setAttribute('aria-pressed', tampil);
    const idx = data.map((_, j) => j).filter(j => j === i || (grup && data[j].legendgroup === grup));
    Plotly.restyle(chartId, {visible: tampil ? true : 'legendonly'}, idx);
  }));
}

/* tiga grafik utama: satu grafik satu pesan, judul dihitung dari data */
const rataBulanan = (tgl, val) => BULAN.map((_, m) => {
  const a = val.filter((v, i) => v !== null && +tgl[i].slice(5, 7) === m + 1);
  return a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;
});
const mean = a => { const b = a.filter(v => v !== null); return b.reduce((x, y) => x + y, 0) / b.length; };
const CERITA = {
  batas: ['Pergeseran batas', () => {
    const k = SP.komposit, hari = k.fase_deg.map(d => d / 360 * 14.77);
    return [`Batas maju-mundur sekitar ${fmt(k.geser_obs_km, 1)} km dalam siklus dua minggu`,
      [{x: hari, y: k.front, mode: 'lines+markers', line: {color: css('--link') || DINGIN, width: 3}, hovertemplate: 'hari ke-%{x:.1f}: %{y:.1f} km<extra></extra>'}],
      base({hovermode: 'closest', showlegend: false, xaxis: {title: 'Hari dari pasang purnama (0)'}, yaxis: {title: 'Geser dari posisi biasa (km)'}}),
      `Di atas nol berarti batas lebih jauh dari selat daripada biasanya; di bawah nol berarti lebih dekat. Hubungan geseran ini dengan kuat-lemahnya arus pasang surut tergolong ${SP.lag.r_terbaik >= 0.5 ? 'cukup kuat' : 'lemah'} (korelasi r = ${fmt(SP.lag.r_terbaik, 2)}).`];
  }],
  suhu: ['Suhu', () => {
    const h = SE.harian, linta = mean(h.sst_linta), utara = mean(h.sst_utara), d = utara - linta;
    const garis = (v, n, c) => ({x: BULAN, y: rataBulanan(h.tanggal, v), name: n, mode: 'lines+markers', line: {color: c, width: 3}, hovertemplate: '%{y:.1f} °C'});
    return [`Selat Linta rata-rata ${fmt(Math.abs(d), 1)} °C lebih ${d >= 0 ? 'dingin' : 'hangat'} daripada Laut Flores`,
      [garis(h.sst_utara, 'Laut Flores', HANGAT), garis(h.sst_linta, 'Selat Linta', DINGIN), garis(h.sst_selatan, 'Selatan Komodo', SUBUR)],
      base({yaxis: {title: 'Suhu permukaan (°C)'}}), 'Rata-rata suhu permukaan laut per bulan.'];
  }],
  angin: ['Angin', () => {
    const e = SE.ekman_bulanan, puncak = e.M_off.indexOf(Math.max(...e.M_off));
    return [`Dorongan angin ke laut lepas paling kuat pada bulan ${BULAN_PANJANG[puncak]}`,
      [{x: BULAN, y: e.M_off, type: 'bar', marker: {color: e.M_off.map(v => v > 0 ? SUBUR : ABU)}, hovertemplate: '%{y:.2f} m²/s<extra></extra>'}],
      base({showlegend: false, yaxis: {title: 'Air terdorong (m²/s)'}}),
      'Hijau: angin mendorong air menjauhi pantai selatan sehingga air dingin bisa naik. Abu-abu: sebaliknya.'];
  }],
};
let curCerita = 'batas';
function showCerita(k) {
  curCerita = k;
  const [judul, data, layout, catatan] = CERITA[k][1]();
  $('#judulgrafik').textContent = judul; $('#catatanmudah').textContent = catatan;
  Plotly.react('chartmudah', data, layout, CFG);
  legendaGrafik($('#legmudah'), 'chartmudah', data);
}
function ceritaInit() {
  tombol($('#cerita'), Object.entries(CERITA).map(([k, [n]]) => [k, n]), curCerita, showCerita);
  showCerita(curCerita);
  /* gambar ulang setelah font termuat, agar legenda tidak terpotong */
  document.fonts.ready.then(() => { Plotly.purge('chartmudah'); showCerita(curCerita); });
}

/* grafik lengkap di bagian detail */
const H = () => SE.harian;
const CHARTS = [
  ['front', 'Posisi front harian', () => {
    const h = H();
    return [[{x: h.tanggal, y: h.front, name: 'Posisi front harian', line: {color: '#9cc3de', width: 1}},
             {x: h.tanggal, y: h.front_low, name: 'Rata-rata bergerak 31 hari', line: {color: DINGIN, width: 3}},
             {x: h.tanggal, y: h.front_res, name: 'Residu posisi front', yaxis: 'y2', line: {color: HANGAT, width: 1}},
             {x: h.tanggal, y: h.u3_linta, name: 'Kekuatan arus Linta ⟨|u|³⟩', yaxis: 'y3', line: {color: SUBUR, width: 1}}],
      base({yaxis: {title: 'Jarak (km)', domain: [.7, 1]}, yaxis2: {title: 'Residu (km)', domain: [.35, .65]}, yaxis3: {title: '⟨|u|³⟩ (m³/s³)', domain: [0, .3]}}),
      `Posisi front dari SST MUR harian di transek ${esc(M.transek[0].nama)}: titik pertama tempat SST melewati isoterm tengah antara air selat dan air jauh, dengan gradien ≥ ${fmt(M.ambang_grad, 2)} °C/km. Residu dibandingkan dengan kekuatan arus pasut (sumber: ${esc(M.u3_sumber)}).`];
  }],
  ['sst', 'SST titik virtual', () => {
    const h = H();
    return [[{x: h.tanggal, y: h.sst_utara, name: 'Laut Flores', line: {color: HANGAT, width: 1}},
             {x: h.tanggal, y: h.sst_selatan, name: 'Selatan Komodo', line: {color: SUBUR, width: 1}},
             {x: h.tanggal, y: h.sst_linta, name: 'Selat Linta (harian)', line: {color: '#9cc3de', width: 1}},
             {x: h.tanggal, y: h.sst_linta_low, name: 'Selat Linta (31 hari)', line: {color: DINGIN, width: 3}},
             {x: h.tanggal, y: h.sst_linta_res, name: 'Residu Selat Linta', yaxis: 'y2', line: {color: DINGIN, width: 1}}],
      base({yaxis: {title: 'SST (°C)', domain: [.4, 1]}, yaxis2: {title: 'Residu (°C)', domain: [0, .32]}}),
      'SST MUR harian di tiga titik virtual.'];
  }],
  ['spek', 'Spektrum', () => {
    const s = SP.spektrum, mx = a => Math.max(...a.filter(v => v !== null));
    const nf = s.psd_front.map(v => v / mx(s.psd_front)), nu = s.psd_u3.map(v => v / mx(s.psd_u3));
    return [[{x: s.periode_front, y: nf, name: 'Residu posisi front', line: {color: HANGAT, width: 2.5}},
             {x: s.periode_u3, y: nu, name: 'Residu kekuatan arus ⟨|u|³⟩', line: {color: SUBUR, width: 1.5, dash: 'dot'}}],
      base({hovermode: 'closest', xaxis: {type: 'log', title: 'Periode (hari)', range: [Math.log10(3), Math.log10(120)]}, yaxis: {type: 'log', title: 'PSD ternormalisasi'},
        shapes: [14.77, 13.66].map(p => ({type: 'line', x0: p, x1: p, yref: 'paper', y0: 0, y1: 1, line: {color: ABU, dash: 'dash', width: 1}}))}),
      `Spektrum Welch dari residu posisi front dan residu kekuatan arus. Puncak residu front di pita 12–17 hari: <b>${fmt(s.puncak_periode, 2)} hari</b>. Garis putus: periode purnama–perbani M2–S2 (14,77 hari) dan K1–O1 (13,66 hari).`];
  }],
  ['lag', 'Lag-korelasi', () => {
    const l = SP.lag;
    return [[{x: l.lag, y: l.r, type: 'bar', name: 'r', marker: {color: l.lag.map(x => x === l.lag_terbaik ? HANGAT : DINGIN)}}],
      base({hovermode: 'closest', xaxis: {title: 'Lag (hari; positif = front tertinggal)'}, yaxis: {title: 'Koefisien korelasi r'}}),
      `Korelasi residu <|u|³> dengan residu posisi front. Puncak r = <b>${fmt(l.r_terbaik, 2)}</b> pada lag <b>${l.lag_terbaik} hari</b>.`];
  }],
  ['komp', 'Komposit purnama–perbani', () => {
    const k = SP.komposit;
    return [[{x: k.fase_deg, y: k.front, name: 'Front (residu, km)', mode: 'lines+markers', line: {color: HANGAT, width: 3}},
             {x: k.fase_deg, y: k.sst, name: 'SST Linta (residu, °C)', yaxis: 'y2', mode: 'lines+markers', line: {color: DINGIN, width: 2}}],
      base({hovermode: 'closest', xaxis: {title: 'Fase siklus (°; 0 = puncak purnama)', tickvals: [-180, -90, 0, 90, 180]}, yaxis: {title: 'Residu front (km)'},
            yaxis2: {title: 'Residu SST (°C)', overlaying: 'y', side: 'right', showgrid: false}, margin: {l: 52, r: 56, t: 12, b: 48}}),
      `Hari dikelompokkan menurut fase siklus purnama–perbani (transformasi Hilbert <|u|³> terfilter 10–20 hari). Rentang posisi front dalam komposit = <b>${fmt(k.geser_obs_km, 1)} km</b>.`];
  }],
  ['ekman', 'Ekman & angin', () => {
    const e = SE.ekman_bulanan;
    return [[{x: BULAN, y: e.M_off, type: 'bar', name: 'Ekman menjauhi pantai (m²/s)', marker: {color: e.M_off.map(v => v > 0 ? SUBUR : ABU)}},
             {x: BULAN, y: e.u10, name: 'u₁₀ (m/s)', yaxis: 'y2', line: {color: DINGIN, width: 2}}, {x: BULAN, y: e.v10, name: 'v₁₀ (m/s)', yaxis: 'y2', line: {color: HANGAT, width: 2, dash: 'dot'}}],
      base({yaxis: {title: 'M (m² s⁻¹)'}, yaxis2: {title: 'Angin (m s⁻¹)', overlaying: 'y', side: 'right', showgrid: false}, margin: {l: 52, r: 56, t: 12, b: 48}}),
      'Klimatologi bulanan ERA5 di pantai selatan Flores–Komodo. M = τ/(ρ|f|), τ = ρₐC_D|U₁₀|U₁₀; ke kiri dari arah angin di belahan bumi selatan.'];
  }],
  ['phi', 'φ & lapisan campuran', () => {
    const b = SE.bulanan;
    return [[{x: b.tanggal, y: b.phi_utara, name: 'φ Laut Flores', line: {color: HANGAT, width: 2}}, {x: b.tanggal, y: b.phi_selatan, name: 'φ selatan', line: {color: SUBUR, width: 2}},
             {x: b.tanggal, y: b.phi_linta, name: 'φ Linta (tanpa pasut)', line: {color: DINGIN, width: 1.5, dash: 'dot'}},
             {x: b.tanggal, y: b.mld_utara, name: 'MLD Flores', yaxis: 'y2', line: {color: HANGAT, width: 1}}, {x: b.tanggal, y: b.mld_selatan, name: 'MLD selatan', yaxis: 'y2', line: {color: SUBUR, width: 1}}],
      base({yaxis: {title: 'φ (J m⁻³)', domain: [.45, 1]}, yaxis2: {title: 'MLD (m)', domain: [0, .38], autorange: 'reversed'}}),
      'Anomali energi potensial φ (200 m teratas) dan kedalaman lapisan campuran (ΔT = 0,5 °C) dari GLORYS12 bulanan. φ di Selat Linta tetap besar karena GLORYS tidak memuat aduk pasut (B4-d).'];
  }],
  ['prof', 'Profil T & N²', () => {
    const P = SE.profil, tr = [];
    [['utara', HANGAT], ['selatan', SUBUR]].forEach(([k, c]) => ['DJF', 'JJA'].forEach(s => {
      tr.push({x: P[k].T[s], y: P[k].depth, name: `${k === 'utara' ? 'Utara' : 'Selatan'}, musim ${s === 'DJF' ? 'barat' : 'timur'}`, legendgroup: k + s, line: {color: c, width: 2, dash: s === 'DJF' ? 'dot' : 'solid'}});
      tr.push({x: P[k].N2[s], y: P[k].zmid, name: `N² ${k} ${s}`, xaxis: 'x2', showlegend: false, legendgroup: k + s, line: {color: c, width: 2, dash: s === 'DJF' ? 'dot' : 'solid'}});
    }));
    return [tr, base({hovermode: 'closest', xaxis: {title: 'T (°C)', domain: [0, .47]}, xaxis2: {title: 'N² (10⁻⁴ s⁻²)', domain: [.53, 1]},
      yaxis: {title: 'Kedalaman (m)', range: [300, 0]}}),
      'Profil musiman GLORYS di titik utara dan selatan (garis putus = musim barat, utuh = musim timur).'];
  }],
  ['tabel', 'Tabel harmonik & gradien', () => null],
];
let curChart = 'front';
function showChart(k) {
  curChart = k; $('#tabs').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k));
  const spec = CHARTS.find(c => c[0] === k)[2]();
  if (!spec) {
    Plotly.purge('chart'); $('#chart').style.display = 'none'; $('#chartnote').innerHTML = ''; $('#legchart').innerHTML = '';
    const hm = SE.harmonik, tg = SE.tabel_grad;
    $('#charttable').innerHTML = `<h3>Konstanta harmonik arus & elips pasut (D2)</h3><table class="stack"><thead><tr><th>Titik</th><th>Konstituen</th><th>Periode (jam)</th><th>u amp (m/s)</th><th>v amp (m/s)</th><th>Mayor (m/s)</th><th>Minor (m/s)</th><th>Inklinasi (°)</th><th>Rotasi</th></tr></thead><tbody>` +
      hm.map(r => `<tr><td>${esc(r.titik)}</td><td>${esc(r.konstituen)}</td><td class="n">${fmt(r.periode_jam, 2)}</td><td class="n">${fmt(r.u_amp, 3)}</td><td class="n">${fmt(r.v_amp, 3)}</td><td class="n">${fmt(r.mayor, 3)}</td><td class="n">${fmt(r.minor, 3)}</td><td class="n">${fmt(r.inklinasi, 1)}</td><td>${esc(r.rotasi)}</td></tr>`).join('') + '</tbody></table>' +
      `<h3>Gradien SST lintas front per musim (B3-4, D4)</h3><table class="stack"><thead><tr><th>Transek</th><th>Musim</th><th>Gradien (°C/km)</th><th>ΔT jauh − selat (°C)</th><th>Posisi (km)</th><th>Hari terdeteksi</th></tr></thead><tbody>` +
      tg.map(r => `<tr><td>${esc(r.transek)}</td><td>${esc(r.musim)}</td><td class="n">${fmt(r.grad, 3)}</td><td class="n">${fmt(r.dT, 2)}</td><td class="n">${fmt(r.posisi_km, 1)}</td><td class="n">${r.hari_terdeteksi}/${r.hari_total}</td></tr>`).join('') + '</tbody></table>';
    return;
  }
  $('#charttable').innerHTML = ''; $('#chart').style.display = 'block';
  Plotly.react('chart', spec[0], spec[1], CFG);
  legendaGrafik($('#legchart'), 'chart', spec[0]);
  $('#chartnote').innerHTML = spec[2];
}
function detailGrafik() {
  tombol($('#tabs'), CHARTS.map(c => [c[0], c[1]]), curChart, showChart);
  /* digambar saat dibuka, karena grafik di dalam lipatan tertutup tidak punya ukuran */
  $('#d-grafik').addEventListener('toggle', () => { if ($('#d-grafik').open) showChart(curChart); });
}

/* ------------------------------------------------------------------ tabel */
const rapikan = s => String(s).replace(/\(ISI:.*\)\)/, '(sumber rujukan belum dicantumkan)').replace(/^ISI:.*/, 'sumber rujukan belum dicantumkan');
function tables() {
  $('#predtab tbody').innerHTML = AN.prediksi_vs_hasil.map(p => `<tr><td>${esc(p.besaran)}</td><td class="n">${fmt(p.prediksi, 3)} ${esc(p.satuan)}</td><td class="n"><b>${fmt(p.hasil, 3)}</b> ${esc(p.satuan)}</td>
    <td class="n">${p.selisih === null ? '–' : (p.selisih > 0 ? '+' : '') + fmt(p.selisih, 2)}${p.selisih_persen === null ? '' : ` (${p.selisih_persen > 0 ? '+' : ''}${fmt(p.selisih_persen, 0)}%)`}</td><td>${esc(p.dasar)}</td></tr>`).join('');
  $('#b3tab tbody').innerHTML = AN.b3.map(b => `<tr><td><b>${esc(b.kode)}</b><br><span class="mute">${esc(b.topik)}</span></td><td>${esc(b.judul)}</td><td class="rumus">${esc(b.rumus)}</td>
    <td>${esc(rapikan(b.masukan))}</td><td><b>${fmt(b.hasil, 3)}</b> ${esc(b.satuan)}<br><span class="mute">${esc(b.catatan)}</span></td></tr>`).join('');
}

/* ------------------------------------------------------------------ klaim */
const PUTUSAN = {'BENAR': 'Benar.', 'SALAH': 'Salah.', 'BENAR SEBAGIAN': 'Benar sebagian: air dingin di selatan Komodo terutama berasal dari upwelling musim timur, dan arus pasang surut masih mungkin ikut berperan.'};
function claim() {
  const K = AN.klaim;
  $('#klaimteks').textContent = '“' + K.teks + '”';
  $('#putusan').textContent = PUTUSAN[K.putusan] || K.putusan;
  $('#putusannote').textContent = K.otomatis ? 'Kesimpulan sementara, dihitung otomatis dari tiga bukti di bawah.' : 'Kesimpulan kelompok, berdasarkan tiga bukti di bawah.';
  $('#bukti').innerHTML = K.bukti.map((b, i) => `<li><div class="num">${esc(b.mudah_angka)}</div><div><h3>${esc(b.mudah_judul)}</h3><p>${esc(b.mudah_teks)}</p>
    <button class="btn" data-i="${i}">${b.tautan.panel === 'peta' ? 'Lihat di peta' : 'Lihat grafik'}</button></div></li>`).join('');
  $('#bukti').querySelectorAll('button').forEach(btn => btn.addEventListener('click', () => {
    const t = K.bukti[btn.dataset.i].tautan;
    if (t.panel === 'peta') { const k = t.layer, v = k.startsWith('sst') ? 'sst' : k.startsWith('S_') ? 'S' : k; setVar(v, k); $('#peta').scrollIntoView(); }
    else {
      curCerita = 'angin';
      $('#cerita').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === 'angin'));
      showCerita('angin'); $('.grafikutama').scrollIntoView();
    }
  }));
  $('#buktiteknis').innerHTML = K.bukti.map(b => `<li><b>${esc(b.judul)}.</b> ${esc(b.teks)}</li>`).join('');
}

/* ------------------------------------------------------------------ kalkulator */
const IN = [['U', 'Derasnya arus (U)', 'm/s', .05, 3, .01], ['h', 'Dalamnya laut (h)', 'm', 5, 800, 1]];
const IN2 = [['U10', 'Kecepatan angin sejajar pantai U₁₀', 'm/s', 0, 15, .1], ['lat', 'Lintang (° LS)', '°', 1, 12, .1],
  ['sk', 'S kritis', '', 1, 3, .05], ['c1', 'Kecepatan gelombang internal c₁', 'm/s', .5, 3.5, .05]];
let CV = {};
function calcInit() {
  const p0 = CA.preset[0];
  CV = {U: p0.U, h: p0.h, U10: p0.U10, lat: Math.abs(p0.lat), sk: CA.s_kritis, c1: CA.c1};
  tombol($('#presets'), CA.preset.map((p, i) => [String(i), p.nama]), '0', i => {
    const p = CA.preset[i]; Object.assign(CV, {U: p.U, h: p.h, U10: p.U10, lat: Math.abs(p.lat)}); syncInputs(); calc();
  });
  const slider = list => list.map(([k, n, , a, b, s]) => `<label for="in-${k}"><span>${esc(n)}</span><output id="o-${k}"></output></label><input type="range" id="in-${k}" min="${a}" max="${b}" step="${s}">`).join('');
  $('#inputs').innerHTML = slider(IN);
  $('#inputs2').innerHTML = slider(IN2) + `<p class="mute">Rasio U purnama/perbani di Selat Linta dari data: ${fmt(CA.rasio_purnama_perbani, 2)} (U³: ${fmt(CA.rasio_purnama_perbani ** 3, 1)}×).</p>`;
  [...IN, ...IN2].forEach(([k]) => $('#in-' + k).addEventListener('input', e => { CV[k] = +e.target.value; calc(); }));
  syncInputs(); calc();
}
function syncInputs() { [...IN, ...IN2].forEach(([k]) => { $('#in-' + k).value = CV[k]; }); }
function calc() {
  [...IN, ...IN2].forEach(([k, , u]) => $('#o-' + k).textContent = fmt(CV[k], k === 'h' ? 0 : 2) + ' ' + u);
  const S = Math.log10(CV.h / CV.U ** 3), mixed = S < CV.sk;
  const hk = 10 ** CV.sk * CV.U ** 3, Up = Math.cbrt(CV.h / 10 ** CV.sk);
  const f = 2 * 7.2921e-5 * Math.sin(CV.lat * Math.PI / 180), tau = CA.rho_a * CA.cd * CV.U10 ** 2, Mk = tau / (CA.rho_w * f), R = CV.c1 / f / 1000;
  /* posisi relatif terhadap nilai kritis, supaya garis tengah skala = titik batas */
  const pos = Math.max(0, Math.min(100, 50 + (S - CV.sk) * 25));
  const buka = $('#outputs details')?.open ? ' open' : '';
  $('#outputs').innerHTML = `<p class="hasil" aria-live="polite">${mixed ? 'Airnya tercampur rata' : 'Airnya berlapis'}</p>
    <p class="mute">${mixed ? 'Arus cukup deras untuk mengaduk laut sedalam ini.' : 'Arus kurang deras, jadi air hangat tetap di atas.'}</p>
    <div class="scale"><span class="mk" style="left:${pos}%"></span></div>
    <div class="ticks"><span>tercampur</span><span>titik batas</span><span>berlapis</span></div>
    <div class="kv"><div>Arus segini bisa mengaduk sampai kedalaman<b>${fmt(hk, 0)} m</b></div><div>Untuk mengaduk laut sedalam ini perlu arus<b>${fmt(Up, 2)} m/s</b></div></div>
    <details class="opsi"${buka}><summary>Angka teknis</summary>
      <div class="kv"><div>log₁₀(h/U³)<b>${fmt(S, 2)}</b></div><div>Tegangan angin τ<b>${fmt(tau, 3)} N/m²</b></div><div>Transpor Ekman M<b>${fmt(Mk, 2)} m²/s</b></div>
      <div>|f| di ${fmt(CV.lat, 1)}° LS<b>${fmt(f * 1e5, 2)}×10⁻⁵ s⁻¹</b></div><div>Radius deformasi R<b>${fmt(R, 0)} km</b></div></div>
      <p class="mute">h_krit = 10^S_krit · U³ ; M = ρₐC_D U₁₀² / (ρ|f|) dengan angin sejajar pantai ; R = c₁/|f|.</p></details>`;
}

/* ------------------------------------------------------------------ detail */
function h8() {
  const el = $('#h8');
  if (!H8 || H8.status === 'menunggu') { el.innerHTML = '<p>Skenario tambahan belum diberikan dosen.</p>'; return; }
  el.innerHTML = `<h3>Skenario</h3><p>${esc(H8.skenario)}</p><h3>Jawaban</h3><p>${esc(H8.jawaban)}</p>` +
    (H8.angka ? '<table class="stack"><thead><tr><th>Besaran</th><th>Nilai</th><th>Satuan</th></tr></thead><tbody>' + H8.angka.map(a => `<tr><td>${esc(a.besaran)}</td><td class="n">${fmt(a.nilai, 3)}</td><td>${esc(a.satuan)}</td></tr>`).join('') + '</tbody></table>' : '');
}
function metode() {
  $('#dstab tbody').innerHTML = M.dataset.map(d => `<tr><td><b>${esc(d.kode)}</b></td><td>${esc(d.nama)}</td><td>${esc(d.produk)}</td><td>${esc(d.versi || '–')}</td><td class="n">${esc(d.tgl_unduh || '–')}</td>
    <td><code>${esc(d.berkas)}</code><br><code>${esc(d.skrip)}</code></td></tr>`).join('');
  const L = [
    `Domain ${fmt(M.domain.lon_min, 1)}–${fmt(M.domain.lon_max, 1)}° BT; ${fmt(-M.domain.lat_max, 1)}–${fmt(-M.domain.lat_min, 1)}° LS, grid kerja ${fmt(G.res, 2)}°, periode ${M.periode[0]} s.d. ${M.periode[1]}.`,
    'QC: konversi satuan (K → °C), masking darat dari batimetri dan 1 piksel pesisir untuk gradien, interpolasi ke grid kerja.',
    `Pasut: sintesis harmonik 6 konstituen per jam selama 1 tahun → <|u|³> harian → U setara amplitudo; purnama/perbani = 10% hari dengan <|u|³> tertinggi/terendah. Konvensi S = log₁₀(h/U³) SI, S_krit = ${fmt(M.s_kritis, 2)} (${rapikan(M.s_kritis_sumber)}).`,
    `Front SST: isoterm tengah sepanjang transek, ambang gradien ${fmt(M.ambang_grad, 2)} °C/km; filter rata-rata bergerak 31 hari; spektrum Welch; lag-korelasi ±10 hari; komposit 8 kelas fase (Hilbert, pita 10–20 hari).`,
    'Ekman: τ bulk (ρₐ, C_D), M = τ/(ρ|f|) diproyeksikan ke arah menjauhi pantai selatan; w_E = divergensi transpor Ekman.',
    'GLORYS: TEOS-10 (gsw) untuk ρ dan N²; MLD dengan kriteria ΔT = 0,5 °C; φ di 200 m teratas; c₁ ≈ (1/π)∫N dz.',
    'Zonasi: teraduk pasut (S < S_krit), front (S_krit ≤ S < S_krit+0,35 atau |∇SST| ≥ persentil-85), upwelling (pendinginan JJA−DJF ≥ 0,8 °C relatif Laut Flores), sisanya berlapis.',
  ];
  $('#langkah').innerHTML = L.map(x => `<li>${esc(x)}</li>`).join('');
  $('#timtab tbody').innerHTML = M.tim.map(t => `<tr><td><b>${esc(t.kode)}</b></td><td>${esc(t.nama)}</td><td>${esc(t.peran)}</td></tr>`).join('');
  $('#gen').innerHTML = `Data diproses ${esc(M.dibuat)}. Untuk membuat ulang: jalankan <code>python scripts/process.py</code>, lalu buka <code>index.html</code> lewat server lokal. Semua angka dibaca dari <code>data/*.json</code>.`;
}
}
