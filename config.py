"""
Konfigurasi tunggal kajian Kelompok 8 · Komodo.

Semua skrip (unduh, olah, demo) membaca berkas ini. Ubah di sini, bukan di skrip.
Angka yang ada di sini hanya PARAMETER (domain, konstanta fisis, prediksi H3 yang
dikunci di proposal). Semua HASIL dihitung oleh scripts/process.py dari data.
"""

# ---------------------------------------------------------------------------
# Mode: "demo" = data mentah sintetis dari scripts/make_demo_raw.py
#       "real" = data mentah hasil skrip download_*.py
# process.py menulis mode ini ke data/manifest.json; dashboard menampilkan
# spanduk DEMO selama mode == "demo".
# ---------------------------------------------------------------------------
MODE = "demo"

KELOMPOK = "Kelompok 8"
JUDUL = "Komodo: di mana batas air hangat dan air dingin?"
REPO_URL = "https://github.com/USERNAME/ospan-kel8-komodo"   # ganti

# Domain kasus (kartu kasus) dan domain unduh (sedikit lebih luas)
DOMAIN = dict(lon_min=119.2, lon_max=120.0, lat_min=-9.0, lat_max=-8.0)
DOMAIN_UNDUH = dict(lon_min=118.9, lon_max=120.3, lat_min=-11.0, lat_max=-7.8)
GRID_RES = 0.02          # derajat, grid kerja bersama
PERIODE = ("2021-01-01", "2023-12-31")

# Titik virtual (bujur, lintang) dan transek (awal -> akhir, menjauhi selat)
TITIK = {
    "linta":  dict(nama="Selat Linta",          lon=119.60, lat=-8.60, peran="zona teraduk pasut"),
    "sape":   dict(nama="Selat Sape",           lon=119.26, lat=-8.56, peran="zona teraduk pasut"),
    "utara":  dict(nama="Laut Flores (utara)",  lon=119.60, lat=-8.15, peran="referensi berlapis"),
    "selatan": dict(nama="Selatan Komodo",      lon=119.50, lat=-8.95, peran="zona upwelling musim timur"),
}
TRANSEK = {
    # awal transek HARUS di dalam zona teraduk (poros selat); jarak diukur dari sini
    "T-utara":  dict(nama="Utara Selat Linta",   awal=(119.60, -8.60), akhir=(119.60, -8.12)),
    "T-sape":   dict(nama="Utara Selat Sape",    awal=(119.26, -8.56), akhir=(119.26, -8.12)),
    "T-selatan": dict(nama="Selatan Selat Linta", awal=(119.58, -8.66), akhir=(119.58, -9.00)),
}

# Garis pantai selatan Flores–Komodo: arah garis pantai (derajat dari timur,
# berlawanan jarum jam) dan arah laut lepas. Pantai kira-kira timur–barat,
# laut di selatan.
PANTAI_SELATAN = dict(sudut_pantai_deg=0.0, arah_laut_lepas_deg=-90.0,
                      lon=119.60, lat=-8.90)

# ---------------------------------------------------------------------------
# Konstanta fisis dan konvensi
# ---------------------------------------------------------------------------
RHO_AIR = 1.2          # kg m-3
RHO_W = 1025.0         # kg m-3
CD_ANGIN = 1.3e-3      # koefisien seret angin (bulk)
OMEGA = 7.2921e-5      # s-1
G = 9.81

# Simpson–Hunter. Konvensi yang dipakai: S = log10(h / U^3), satuan SI,
# U = amplitudo arus pasut rata-rata kedalaman (setara sinusoid), dihitung dari
# <|u|^3> lewat U = (<|u|^3> / 0.4244)^(1/3)  [untuk sinusoid <|u|^3> = 4/(3*pi) U^3].
# NILAI KRITIS: isi dari referensi yang kalian sitasi dan cek konvensinya.
S_KRITIS = 1.85
S_KRITIS_SUMBER = "ISI: referensi + halaman (cek konvensi SI dan definisi U)"

KONSTITUEN = {  # periode dalam jam
    "M2": 12.4206012, "S2": 12.0, "N2": 12.65834751, "K2": 11.96723606,
    "K1": 23.93447213, "O1": 25.81933871,
}

# Musim (bulan)
MUSIM = {"DJF": [12, 1, 2], "MAM": [3, 4, 5], "JJA": [6, 7, 8], "SON": [9, 10, 11]}
NAMA_MUSIM = {"DJF": "Musim barat (DJF)", "MAM": "Peralihan I (MAM)",
              "JJA": "Musim timur (JJA)", "SON": "Peralihan II (SON)"}

# ---------------------------------------------------------------------------
# PREDIKSI H3 (dikunci di proposal). Isi dari proposal kalian; jangan diubah
# setelah melihat data. Nilai di bawah adalah CONTOH format untuk mode demo.
# ---------------------------------------------------------------------------
PREDIKSI_H3 = {
    "front_jarak_km":   dict(nilai=8.0,  satuan="km",
                             dasar="Kontur S kritis dari U pasut tipikal 1,0 m/s di selat dan batimetri (P1, T11)"),
    "geser_front_km":   dict(nilai=3.0,  satuan="km",
                             dasar="Rasio ((U_M2+U_S2)/(U_M2-U_S2))^3 diterapkan ke kemiringan dasar (P1, T12)"),
    "ekman_jja":        dict(nilai=3.4,  satuan="m² s⁻¹",
                             dasar="Angin tenggara 7 m/s, f di 8,7° LS (P3, T13)"),
    "grad_sst_jja":     dict(nilai=0.15, satuan="°C km⁻¹",
                             dasar="Beda SST ~1,5 °C melintasi front selebar ~10 km (P2)"),
    "radius_R":         dict(nilai=110., satuan="km",
                             dasar="c1 = 2,5 m/s, f di 8,7° LS (P3, T13)"),
}

# Putusan klaim. None = pakai saran otomatis dari process.py.
# Setelah diskusi kelompok, isi dengan "BENAR", "SALAH", atau "BENAR SEBAGIAN".
PUTUSAN_KLAIM = None

# Templat ringkasan pemangku kepentingan (<= 300 kata). {nama} diisi otomatis
# oleh process.py dari hasil hitungan, jadi tidak ada angka yang diketik tangan.
RINGKASAN_TEMPLAT = (
    "Perairan Komodo punya dua sumber air dingin, bukan satu. "
    "Yang pertama bekerja sepanjang tahun: arus pasang surut di Selat Linta dan Selat Sape "
    "sangat kuat (hingga sekitar {u_linta_purnama} m/s saat purnama) sehingga mengaduk air dari dasar ke permukaan. "
    "Akibatnya permukaan di selat lebih dingin sekitar {beda_sst_djf} °C daripada Laut Flores, bahkan pada musim barat. "
    "Yang kedua musiman: pada musim timur (Juni–Agustus) angin tenggara mendorong air permukaan menjauhi pantai selatan "
    "dan air dingin kaya hara naik, sehingga perairan selatan mendingin sekitar {pendinginan_selatan_jja} °C dan menghijau.\n\n"
    "Batas air hangat-jernih dan air dingin-hijau berada sekitar {front_jarak_km} km dari poros Selat Linta ke arah utara. "
    "Batas ini tidak diam: ia bergeser sekitar {geser_front_km} km mengikuti siklus purnama–perbani (dua mingguan) "
    "dan lebih tajam pada musim timur.\n\n"
    "Rekomendasi: (1) tempatkan lokasi selam air hangat-jernih di utara garis batas, lebih dari {buffer_km} km dari poros Selat Linta; "
    "(2) jangan menaruh titik pantau karang tetap tepat di garis batas, tetapi pasang pasangan titik di kedua sisinya; "
    "(3) beri peringatan arus kuat dan air dingin mendadak bagi penyelam di sekitar selat saat purnama."
)

# Peran tim (panel 8)
TIM = [
    ("P1", "Anggota 1", "Koordinator · Pasut & Mixing (h/U³, front Simpson–Hunter, zonasi)"),
    ("P2", "Anggota 2", "SST & Klorofil (MUR, deteksi front, uji purnama–perbani)"),
    ("P3", "Anggota 3", "Upwelling & Atmosfer–Laut (ERA5, GLORYS, Ekman, φ, uji klaim)"),
    ("P4", "Anggota 4", "Dashboard, Repo & Reprodusibilitas"),
    ("P5", "Anggota 5", "Sintesis & Dokumen (proposal, prediksi vs hasil, H8, ringkasan teknis)"),
]

# Inventaris dataset (panel 8). versi & tgl_unduh diisi skrip unduh ke data_raw/*.meta.json
DATASET = [
    dict(kode="D2", nama="Arus pasut model", produk="TPXO9-atlas v5 (atau FES2014) via pyTMD",
         berkas="data_raw/tide_constants.nc", skrip="scripts/download_tide_constants.py"),
    dict(kode="D4", nama="SST harian", produk="NASA JPL MUR L4 (MUR-JPL-L4-GLOB-v4.1)",
         berkas="data_raw/sst_mur.nc", skrip="scripts/download_mur.py"),
    dict(kode="D5", nama="Klorofil-a", produk="CMEMS OCEANCOLOUR_GLO_BGC_L4_MY_009_104",
         berkas="data_raw/chl.nc", skrip="scripts/download_cmems.py"),
    dict(kode="D6", nama="Reanalisis laut 3D", produk="CMEMS GLOBAL_MULTIYEAR_PHY_001_030 (GLORYS12)",
         berkas="data_raw/glorys.nc", skrip="scripts/download_cmems.py"),
    dict(kode="D7", nama="Angin 10 m", produk="ERA5 reanalysis-era5-single-levels",
         berkas="data_raw/era5.nc", skrip="scripts/download_era5.py"),
    dict(kode="D8", nama="Batimetri", produk="BATNAS (BIG) atau GEBCO grid",
         berkas="data_raw/bathy.nc", skrip="scripts/prepare_bathy.py"),
]
