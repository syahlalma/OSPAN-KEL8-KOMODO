# Panduan: unduh dan olah data di Google Colab

Notebook: `colab/unduh_dan_olah.ipynb`. Periode: 2023-01-01 s.d. 2025-12-31 (atur di `config.py`).

## 1. Buat akun (sekali saja, isi sendiri)

| Akun | Untuk | Langkah |
|---|---|---|
| Copernicus Marine | D2 SMOC, D5 klorofil, D6 GLORYS | Daftar gratis di https://data.marine.copernicus.eu/register. Catat username dan password. |
| CDS (Climate Data Store) | D7 ERA5 | Daftar di https://cds.climate.copernicus.eu. Buka halaman dataset "ERA5 hourly data on single levels from 1940 to present", tab **Download**, lalu setujui lisensinya (**Terms of use**). Salin **Personal Access Token** dari halaman profil. |

MUR (D4) dan GEBCO (D8) tidak perlu akun.

## 2. Taruh proyek di Google Drive

Unggah seluruh folder `komodo-dashboard` ke `MyDrive/OSPAN/komodo-dashboard`.
Kalau ditaruh di tempat lain, ubah `PROJ` di sel 1 notebook.

## 3. Isi Colab Secrets (password tidak ditulis di notebook)

1. Buka `unduh_dan_olah.ipynb` di Colab (klik dua kali di Drive, lalu "Open with → Google Colaboratory").
2. Klik ikon **kunci** di panel kiri, lalu **Add new secret** tiga kali:

   | Name | Value |
   |---|---|
   | `CMEMS_USERNAME` | username Copernicus Marine |
   | `CMEMS_PASSWORD` | password Copernicus Marine |
   | `CDS_API_KEY` | Personal Access Token CDS |

3. Nyalakan sakelar **Notebook access** untuk ketiganya.

Secrets tersimpan di akun Google kamu, bukan di berkas notebook, jadi aman bila notebook dibagikan.

## 4. Jalankan

**Runtime → Run all.** Perkiraan waktu: MUR 10–20 menit, CMEMS 5–15 menit, ERA5 tergantung antrean CDS
(bisa 5–30 menit per tahun), GEBCO 10–20 menit (unduh 4 GB), olah 2–5 menit.

- Data mentah tersimpan di `data_raw/` di Drive. Bila sesi Colab terputus, jalankan ulang: bagian yang sudah
  selesai dilewati.
- Baca hasil sel 4 (cek ketersediaan). Arsip SMOC bergulir; bila 2023 sudah tidak tersedia, skrip memakai
  data yang ada untuk konstanta pasut dan mengisi sisanya dengan prediksi harmonik. Persentasenya tercatat
  di dashboard (bagian Data dan metode).
- Sel 10 menolak lanjut bila ada berkas yang kurang atau masih berkas demo, lalu mengubah `MODE` ke `"real"`.

## 5. Ambil hasil

Sel terakhir mengunduh `data_dashboard.zip`. Ekstrak isinya ke folder `data/` dashboard di laptop
(atau salin folder `data/` dari Drive), lalu buka dashboard lewat server lokal:

```
python -m http.server 8765 --bind 127.0.0.1 --directory "C:\OSPAN\ospan-kel8-komodo-dashboard\komodo-dashboard"
```

Salin juga `config.py` (MODE sudah "real") dan folder `data_raw/*.meta.json` bila ingin catatan unduhan ikut
ke repo. Berkas `data_raw/*.nc` tidak di-commit.

## Kalau ada galat

- `copernicusmarine` menolak login: cek username/password di Secrets, dan sakelar Notebook access.
- ID dataset tidak ditemukan: katalog Copernicus kadang mengganti ID; salin pesan galatnya dan cek di
  https://data.marine.copernicus.eu.
- CDS `403`/lisensi: lisensi ERA5 belum disetujui di situs CDS.
- MUR gagal dari semua server: server ERDDAP NOAA sedang sibuk; jalankan ulang sel 5 nanti.
