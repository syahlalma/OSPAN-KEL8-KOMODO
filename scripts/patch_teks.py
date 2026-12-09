"""
Bangun ulang HANYA kalimat (bukti klaim, catatan B3-1, ringkasan) di data/*.json dari angka yang
sudah tersimpan di sana, memakai scripts/teks.py. Tidak butuh data mentah atau scipy/gsw.
Dipakai bila rumusan kalimat di teks.py/config.py diubah tanpa menghitung ulang data.
Hasil identik dengan menjalankan process.py (angka tidak diubah).
Jalankan:  python scripts/patch_teks.py
"""
import sys, json, re, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import config as C
import teks as TK

D = ROOT / "data"
rd = lambda n: json.loads((D / n).read_text(encoding="utf-8"))
wr = lambda n, o: (D / n).write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
num = lambda t: float(t.replace(",", "."))

an, su, ca, sp, g = rd("analysis.json"), rd("summary.json"), rd("calculator.json"), rd("spectral.json"), rd("grid.json")
b3 = {b["kode"]: b for b in an["b3"]}

M_jja = b3["B3-3"]["hasil"]
M_djf = num(re.search(r"DJF: (-?[\d,]+)", b3["B3-3"]["catatan"]).group(1))
beda_djf = an["klaim"]["bukti"][0]["nilai"]
pend_sel = num(an["klaim"]["bukti"][2]["mudah_angka"].split()[0])

# jumlah sel >= 0,5 °C lebih dingin dari Laut Flores di musim barat (sama dengan process.py)
lat, lon = np.array(g["lat"]), np.array(g["lon"])
V = np.array([[np.nan if v is None else v for v in r] for r in g["layers"]["sst_DJF"]["values"]])
iu = (np.abs(lat - C.TITIK["utara"]["lat"]).argmin(), np.abs(lon - C.TITIK["utara"]["lon"]).argmin())
dingin = (V - V[iu]) <= -0.5
zona = np.array([[np.nan if v is None else v for v in r] for r in g["layers"]["zona"]["values"]])
n_dingin = int(np.nansum(dingin))
frac = np.nansum(dingin & ((zona == 1) | (zona == 2))) / max(1, n_dingin)

an["klaim"]["bukti"] = TK.bukti_klaim(M_djf, beda_djf, frac, n_dingin, M_jja, pend_sel, C.S_KRITIS)
ft = an["front_teori"]["T-utara"]
b3["B3-1"]["catatan"] = TK.catatan_front(ft)
wr("analysis.json", an)

pv = {p["besaran"]: p for p in an["prediksi_vs_hasil"]}
front_obs = pv["Letak front teramati di SST (rata-rata semua hari)"]["hasil"]
geser_obs = pv["Pergeseran front purnama–perbani (teramati di SST, komposit)"]["hasil"]
f1 = lambda x: f"{x:.1f}".replace(".", ",")
nilai = dict(u_linta_purnama=f1(ca["preset"][0]["U"]),
             beda_sst_djf=f"{abs(beda_djf):.2f}".replace(".", ","),
             pendinginan_selatan_jja=f1(pend_sel),
             front_jarak_km=f"{front_obs:.0f}", geser_front_km=f1(geser_obs),
             buffer_km=f"{front_obs + geser_obs / 2:.0f}",
             r_front=f"{sp['lag']['r_terbaik']:.2f}".replace(".", ","))
teks = TK.ringkasan(C.RINGKASAN_TEMPLAT, C.RINGKASAN_TEMPLAT_TAK_JELAS, beda_djf, nilai)
su["teks"] = teks; su["jumlah_kata"] = len(teks.split())
wr("summary.json", su)
print(f"selat dingin nyata: {TK.selat_dingin(beda_djf)} | sel dingin musim barat: {n_dingin} | kata ringkasan: {su['jumlah_kata']}")
print(teks)
