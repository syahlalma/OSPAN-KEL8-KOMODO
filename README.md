# Front Komodo · Tugas Besar OSPAN Kelompok 8

Dashboard kajian **"Komodo: di mana batas air hangat dan air dingin?"** (T3 Mixing · T4 Upwelling · T1 Pasut).
Situs statis (GitHub Pages): `index.html` + `assets/app.js` membaca **hanya** berkas `data/*.json`
yang ditulis `scripts/process.py`. Tidak ada angka yang diketik tangan di halaman.

## Struktur
```
config.py                  domain, titik virtual, transek, konstanta, PREDIKSI H3, templat ringkasan, tim
scripts/download_*.py      unduh D2 (pyTMD), D4 (MUR/ERDDAP), D5+D6 (CMEMS), D7 (ERA5); prepare_bathy.py untuk D8
scripts/make_demo_raw.py   data mentah SINTETIS untuk menguji pipeline (mode demo)
scripts/process.py         QC -> B3 -> B4 -> data/*.json
data_raw/                  data mentah (TIDAK di-commit, lihat .gitignore)
data/                      data turunan kecil yang dibaca dashboard (di-commit)
index.html, assets/        dashboard dua lapis: versi mudah di depan, "Detail ilmiah" dilipat
```

## Menjalankan
```bash
conda env create -f environment.yml && conda activate ospan-komodo
# A. uji cepat dengan data sintetis
python scripts/make_demo_raw.py && python scripts/process.py
# B. data asli (urutan bebas, lalu olah). Cara termudah: Google Colab, lihat colab/PANDUAN_COLAB.md
python scripts/cek_ketersediaan.py            # rentang waktu dataset Copernicus vs PERIODE
python scripts/prepare_bathy.py               # GEBCO_2026 otomatis (atau: prepare_bathy.py path/ke/berkas)
python scripts/download_tide_smoc.py          # D2 SMOC (Copernicus Marine)
python scripts/download_mur.py
python scripts/download_cmems.py              # perlu `copernicusmarine login` atau variabel lingkungan
python scripts/download_era5.py               # perlu ~/.cdsapirc atau CDSAPI_URL/CDSAPI_KEY
python scripts/process.py
# lihat dashboard
python -m http.server 8000   # buka http://localhost:8000
```
Setelah data asli dipakai, ubah `MODE = "real"` di `config.py`. Spanduk DEMO hilang otomatis bila tidak ada
berkas mentah berlabel demo.

## Yang wajib diisi kelompok sebelum freeze H14
- `PREDIKSI_H3` di `config.py` = angka dari proposal H3 (jangan diubah setelah melihat data).
- `S_KRITIS` dan `S_KRITIS_SUMBER` dari referensi yang benar-benar dibaca (cek konvensi SI/cgs dan definisi U).
- `PUTUSAN_KLAIM` setelah diskusi (pipeline hanya memberi saran otomatis).
- `TIM` (nama), `REPO_URL`, `RINGKASAN_TEMPLAT` (bila perlu), `data/h8.json` untuk skenario H8.
- Freeze: `git tag -a v1.0-final -m "final" && git push origin v1.0-final`.

## Catatan jujur
- Skrip unduh ditulis untuk API yang berlaku (copernicusmarine, cdsapi, ERDDAP, pyTMD 3.x) tetapi belum
  dijalankan terhadap server aslinya; cek ID dataset di katalog bila ada galat.
- `scripts/process.py` sudah diuji end-to-end dengan data sintetis berformat sama.
