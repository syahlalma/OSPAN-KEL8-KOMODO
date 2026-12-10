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
MODE = "real"

KELOMPOK = "Kelompok 8"
JUDUL = "Komodo: di mana batas air hangat dan air dingin?"
REPO_URL = "https://github.com/syahlalma/OSPAN-KEL8-KOMODO"

# Domain kasus (kartu kasus) dan domain unduh (sedikit lebih luas)
DOMAIN = dict(lon_min=119.2, lon_max=120.0, lat_min=-9.0, lat_max=-8.0)
DOMAIN_UNDUH = dict(lon_min=118.9, lon_max=120.3, lat_min=-11.0, lat_max=-7.8)
GRID_RES = 0.02          # derajat, grid kerja bersama
PERIODE = ("2023-01-01", "2025-12-31")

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
S_KRITIS = 2.7
S_KRITIS_SUMBER = (
    "log10(h/U^3) = 2,7 ± 0,4 (h dalam m, U dalam m/s, U = amplitudo arus pasut M2) untuk paparan "
    "barat laut Eropa: Simpson & Sharples (1994, J. Geophys. Res. 99, 3315–3319, doi:10.1029/93JC03281), "
    "dikutip dari Sheehan & Berx (2018, Ocean Sci. 14, 225–236, doi:10.5194/os-14-225-2018). "
    "Kriteria asal: Simpson & Hunter (1974, Nature 250, 404–406, doi:10.1038/250404a0); "
    "pembanding 2,2 (Elliott 1979; Zhou dkk. 2008, kisaran 1,8–2,4). Nilai ini dari perairan beriklim sedang, "
    "belum diuji di tropis; definisi U di sini (dari <|u|^3>) berbeda dari amplitudo M2, sehingga nilai kritis "
    "diperlakukan sebagai kisaran 2,3–3,1 karena angka pastinya bergantung pada definisi U. Angka diambil dari kutipan sekunder."
)

KONSTITUEN = {  # periode dalam jam
    "M2": 12.4206012, "S2": 12.0, "N2": 12.65834751, "K2": 11.96723606,
    "K1": 23.93447213, "O1": 25.81933871,
}

# Musim (bulan)
MUSIM = {"DJF": [12, 1, 2], "MAM": [3, 4, 5], "JJA": [6, 7, 8], "SON": [9, 10, 11]}
NAMA_MUSIM = {"DJF": "Musim barat (DJF)", "MAM": "Peralihan I (MAM)",
              "JJA": "Musim timur (JJA)", "SON": "Peralihan II (SON)"}

# ---------------------------------------------------------------------------
# PREDIKSI H3. PERHATIAN: proposal dilewati, jadi angka ini BUKAN prediksi yang
# dikunci sebelum melihat data. Angka diturunkan dari rumus teori dengan
# masukan dari literatur (angin ~6–7 m/s: Utama dkk. 2017; arus pasut selat ~1 m/s:
# Hatayama dkk. 1996; Ekman JJA selatan Sumbawa: Taufikurahman & Hidayat 2017,
# 0,72 m2/s pada angin lebih lemah), dan harus disebut "perkiraan teoretis
# pasca-hasil" di laporan.
# ---------------------------------------------------------------------------
PREDIKSI_H3 = {
    "front_jarak_km":   dict(nilai=8.0,  satuan="km",
                             dasar="Kontur $S_{krit}$ dari $U$ pasut tipikal 1,0 m/s di selat dan batimetri (P1, T11)"),
    "geser_front_km":   dict(nilai=3.0,  satuan="km",
                             dasar="Rasio $\left(\frac{U_{M2}+U_{S2}}{U_{M2}-U_{S2}}\right)^3$ diterapkan ke kemiringan dasar (P1, T12)"),
    "ekman_jja":        dict(nilai=3.4,  satuan="m² s⁻¹",
                             dasar="Angin tenggara 7 m/s, $f$ di 8,7° LS (P3, T13)"),
    "grad_sst_jja":     dict(nilai=0.15, satuan="°C km⁻¹",
                             dasar="Beda SST ≈ 1,5 °C melintasi front selebar ≈ 10 km (P2)"),
    "radius_R":         dict(nilai=110., satuan="km",
                             dasar="$c_1 = 2{,}5$ m/s, $f$ di 8,7° LS (P3, T13)"),
}

# Putusan klaim. None = pakai saran otomatis dari process.py.
# Setelah diskusi kelompok, isi dengan "BENAR", "SALAH", atau "BENAR SEBAGIAN".
PUTUSAN_KLAIM = "BENAR SEBAGIAN"

# Templat ringkasan pemangku kepentingan (<= 300 kata). {nama} diisi otomatis
# oleh process.py dari hasil hitungan, jadi tidak ada angka yang diketik tangan.
RINGKASAN_TEMPLAT = (
    "Laut di sekitar Komodo memiliki dua sumber air dingin, yaitu arus pasang surut dan angin musim timur.\n\n"
    "Pertama, arus pasang surut. Di Selat Linta dan Selat Sape arusnya sangat deras (sampai sekitar "
    "{u_linta_purnama} m/s saat pasang purnama), sehingga air dingin dari bawah teraduk sampai ke permukaan. "
    "Ini terjadi sepanjang tahun. Bahkan pada musim barat, permukaan selat sekitar {beda_sst_djf} °C lebih dingin "
    "daripada Laut Flores.\n\n"
    "Kedua, angin musim timur (Juni–Agustus). Angin dari tenggara mendorong air permukaan menjauhi pantai selatan, "
    "lalu air dingin yang kaya zat hara naik menggantikannya. Perairan selatan mendingin sekitar "
    "{pendinginan_selatan_jja} °C lebih banyak daripada Laut Flores dan tampak lebih hijau karena plankton tumbuh subur.\n\n"
    "Batas antara air hangat yang jernih dan air dingin yang kehijauan ada sekitar {front_jarak_km} km di utara "
    "tengah Selat Linta. Batas ini bergeser sekitar {geser_front_km} km mengikuti siklus pasang "
    "surut dua mingguan dan paling jelas terlihat pada musim timur.\n\n"
    "Rekomendasi\n"
    "Lokasi selam: pilih lokasi lebih dari {buffer_km} km di utara titik tengah Selat Linta supaya airnya hangat dan jernih.\n"
    "Titik pantau karang: jangan dipasang tepat di garis batas. Pasang sepasang titik di kedua sisinya.\n"
    "Keselamatan penyelam: beri peringatan soal arus deras di sekitar selat saat pasang purnama dan soal air yang tiba-tiba dingin pada musim timur."
)

# Versi bila SST Selat Linta di musim barat TIDAK jelas lebih dingin dari Laut Flores
# (dipilih otomatis oleh scripts/teks.py; tidak ada klaim "selat lebih dingin").
RINGKASAN_TEMPLAT_TAK_JELAS = (
    "Air dingin di sekitar Komodo punya dua kemungkinan sumber: angin musim timur dan arus pasang surut yang deras di selat.\n\n"
    "Yang paling jelas di data adalah angin musim timur (Juni–Agustus). Angin dari tenggara mendorong air permukaan "
    "menjauhi pantai selatan, lalu air dingin yang kaya zat hara naik menggantikannya. Perairan selatan mendingin sekitar "
    "{pendinginan_selatan_jja} °C lebih banyak daripada Laut Flores dan tampak lebih hijau karena plankton tumbuh subur.\n\n"
    "Peran arus pasang surut belum terlihat jelas di data suhu. Pada musim barat, suhu permukaan Selat Linta hanya sekitar "
    "{beda_sst_djf} °C berbeda dari Laut Flores. Arus di selat mencapai sekitar {u_linta_purnama} m/s saat pasang purnama, "
    "dan karena model arus yang kami pakai memiliki sel sekitar 9 km, nilainya di selat yang sempit kemungkinan terlalu kecil.\n\n"
    "Batas antara air hangat dan air dingin di data suhu ada sekitar {front_jarak_km} km di utara tengah Selat Linta. "
    "Geserannya mengikuti siklus pasang surut dua mingguan sebesar sekitar {geser_front_km} km dengan hubungan yang lemah "
    "(korelasi {r_front}), sehingga kepastiannya masih perlu diuji lebih lanjut.\n\n"
    "Rekomendasi\n"
    "Lokasi selam: pilih lokasi lebih dari {buffer_km} km di utara titik tengah Selat Linta supaya airnya hangat dan jernih.\n"
    "Titik pantau karang: jangan dipasang tepat di garis batas. Pasang sepasang titik di kedua sisinya.\n"
    "Keselamatan penyelam: beri peringatan soal arus deras di sekitar selat saat pasang purnama dan soal air yang tiba-tiba dingin pada musim timur."
)

# Peran tim (panel 8)
TIM = [
    ("P1", "Regina Widya Dhana Ganijan (12924005)", "Pasut dan pencampuran: kriteria h/U³, front Simpson–Hunter, zonasi, validasi arus SMOC; menulis bab metode dan hasil pasut"),
    ("P2", "Ilda Meisa Putri (12924023)", "SST dan klorofil: deteksi front MUR, uji purnama–perbani, hubungan front dengan klorofil; menulis bab hasil dan pembahasan SST"),
    ("P3", "Muhammad Wildan Ramadhan (12924056)", "Upwelling dan interaksi atmosfer–laut: angin ERA5, transpor Ekman, GLORYS (N², φ, radius deformasi), uji klaim; menulis bab pembahasan upwelling"),
    ("P4", "Syahla Alma Huwaida Batubara (12924038)", "Pengolahan data dan dashboard: alur unduh–olah di Colab, repositori dan reprodusibilitas, uji sensitivitas S_krit, integrasi hasil keempat modul ke dashboard"),
    ("P5", "Daffa Khoiri Tawakal (12924045)", "Sintesis dan studi pustaka: analisis spektral dan korelasi lag (B4), perkiraan teoretis vs hasil, keterbatasan model dan rencana pengukuran lapangan (B5), pemeriksaan satuan dan orde besaran antarmodul, skenario H8, sitasi dan ringkasan teknis"),
]

# Inventaris dataset (panel 8). versi & tgl_unduh diisi skrip unduh ke data_raw/*.meta.json
DATASET = [
    dict(kode="D2", nama="Arus pasut model",
         produk="CMEMS GLOBAL_ANALYSISFORECAST_PHY_001_024, SMOC cmems_mod_glo_phy_anfc_merged-uv_PT1H-i (utide, vtide; 1/12°, per jam, permukaan)",
         berkas="data_raw/tide_constants.nc", skrip="scripts/download_tide_smoc.py"),
    dict(kode="D4", nama="SST harian", produk="NASA JPL MUR L4 (MUR-JPL-L4-GLOB-v4.1)",
         berkas="data_raw/sst_mur.nc", skrip="scripts/download_mur.py"),
    dict(kode="D5", nama="Klorofil-a", produk="CMEMS OCEANCOLOUR_GLO_BGC_L4_MY_009_104",
         berkas="data_raw/chl.nc", skrip="scripts/download_cmems.py"),
    dict(kode="D6", nama="Reanalisis laut 3D", produk="CMEMS GLOBAL_MULTIYEAR_PHY_001_030 (GLORYS12, my + myint bulanan)",
         berkas="data_raw/glorys.nc", skrip="scripts/download_cmems.py"),
    dict(kode="D7", nama="Angin 10 m", produk="ERA5 reanalysis-era5-single-levels",
         berkas="data_raw/era5.nc", skrip="scripts/download_era5.py"),
    dict(kode="D8", nama="Batimetri", produk="GEBCO_2026 Grid (15 detik busur, ice surface elevation)",
         berkas="data_raw/bathy.nc", skrip="scripts/prepare_bathy.py"),
]
