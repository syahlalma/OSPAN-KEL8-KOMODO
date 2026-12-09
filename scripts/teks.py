"""
Pembangun kalimat dashboard yang bergantung pada HASIL data (satu sumber untuk process.py dan
patch_teks.py). Kalimat memilih rumusan sesuai tanda dan besar angka, supaya tidak ada klaim yang
bertentangan dengan datanya. Angkanya sendiri tetap dihitung di process.py.
"""

AMBANG_SELAT_DINGIN = 0.3   # °C; selisih SST Selat Linta - Laut Flores (musim barat) yang dianggap nyata


def idn(x, d=2):
    """Angka berkoma desimal untuk kalimat berbahasa Indonesia."""
    return f"{x:.{d}f}".replace(".", ",")


def selat_dingin(beda_djf):
    return beda_djf <= -AMBANG_SELAT_DINGIN


def bukti_klaim(M_djf, beda_djf, frac_mix_djf, n_dingin, M_jja, pend_sel, s_kritis):
    b1_arah = "lebih dingin" if beda_djf < 0 else "lebih hangat"
    if selat_dingin(beda_djf):
        b1 = dict(judul="Selat tetap dingin saat tidak ada upwelling",
                  teks=f"Pada musim barat (DJF), saat transpor Ekman di pantai selatan bernilai {idn(M_djf)} m² s⁻¹ "
                       f"(tidak mendukung upwelling), SST Selat Linta {idn(beda_djf)} °C dibanding Laut Flores.",
                  mudah_judul="Selat tetap dingin walau tidak ada upwelling", mudah_angka=f"{idn(abs(beda_djf))} °C",
                  mudah_teks=f"Pada musim barat (Desember–Februari) angin tidak menaikkan air dingin di pantai selatan. "
                             f"Permukaan Selat Linta tetap {idn(abs(beda_djf))} °C {b1_arah} daripada Laut Flores.")
    else:
        b1 = dict(judul="Di musim barat suhu selat hampir sama dengan Laut Flores",
                  teks=f"Pada musim barat (DJF), saat transpor Ekman di pantai selatan bernilai {idn(M_djf)} m² s⁻¹ "
                       f"(tidak mendukung upwelling), SST Selat Linta berbeda {idn(abs(beda_djf))} °C dari Laut Flores, "
                       f"sehingga pendinginan khas selat belum terlihat pada data suhu.",
                  mudah_judul="Di musim barat, selat tidak jelas lebih dingin", mudah_angka=f"{idn(abs(beda_djf))} °C",
                  mudah_teks=f"Pada musim barat (Desember–Februari) angin tidak menaikkan air dingin di pantai selatan, "
                             f"dan permukaan Selat Linta hanya berbeda {idn(abs(beda_djf))} °C dari Laut Flores, "
                             f"sehingga arus selat belum terlihat sebagai sumber air dingin tersendiri pada data suhu.")
    b1.update(nilai=round(beda_djf, 2), satuan="°C", tautan=dict(panel="peta", layer="sst_DJF"))

    if n_dingin > 0:
        b2 = dict(judul="Air dingin musim barat berimpit dengan zona teraduk pasut",
                  teks=f"Pada musim barat, {frac_mix_djf * 100:.0f}% sel yang ≥0,5 °C lebih dingin dari Laut Flores berada di zona "
                       f"teraduk pasut atau zona front menurut kriteria h/U³ (S_krit = {idn(s_kritis)}).",
                  mudah_judul="Air dinginnya ada di tempat arus mengaduk laut", mudah_angka=f"{frac_mix_djf * 100:.0f}%",
                  mudah_teks=f"Pada musim barat, {frac_mix_djf * 100:.0f}% area yang jelas lebih dingin berada di tempat yang "
                             f"arusnya cukup kuat untuk mengaduk laut, atau di dekat batasnya.")
    else:
        b2 = dict(judul="Tidak ada area yang jelas lebih dingin di musim barat",
                  teks=f"Pada musim barat tidak ada sel yang ≥0,5 °C lebih dingin dari Laut Flores, sehingga tidak ada air "
                       f"dingin yang bisa dikaitkan dengan zona teraduk pasut (kriteria h/U³, S_krit = {idn(s_kritis)}).",
                  mudah_judul="Musim barat: tidak ada area yang jelas lebih dingin", mudah_angka="0 area",
                  mudah_teks="Pada musim barat (Desember–Februari) tidak ada bagian perairan yang jelas lebih dingin "
                             "daripada Laut Flores, jadi tidak ada air dingin yang bisa dikaitkan dengan arus yang mengaduk laut.")
    b2.update(nilai=round(frac_mix_djf * 100, 0), satuan="%", tautan=dict(panel="peta", layer="S_mean"))

    b3 = dict(judul="Upwelling nyata di selatan pada musim timur",
              teks=f"Transpor Ekman menjauhi pantai selatan rata-rata {idn(M_jja)} m² s⁻¹ pada musim timur; perairan selatan "
                   f"mendingin {idn(pend_sel)} °C lebih banyak daripada Laut Flores.",
              nilai=round(M_jja, 2), satuan="m² s⁻¹", tautan=dict(panel="grafik", chart="chart-ekman"),
              mudah_judul="Upwelling muncul musiman di selatan", mudah_angka=f"{idn(pend_sel)} °C",
              mudah_teks=f"Pada musim timur (Juni–Agustus), angin mendorong air permukaan menjauhi pantai selatan. "
                         f"Perairan di sana mendingin {idn(pend_sel)} °C lebih banyak daripada Laut Flores.")
    return [b1, b2, b3]


def catatan_front(ft, rasio_u3=None):
    c = f"Transek {ft['nama']}, isobat ±{ft['isobat_m']} m"
    if ft["jarak_rata"] is not None and ft["jarak_rata"] < 0.5:
        c += (". Front teori jatuh di ujung selat (0 km): pada rata-rata, grid arus model (±9 km) memberi S di atas S_krit "
              "di titik awal transek. Arus selat di model kemungkinan terlalu kecil, sehingga letak front ini perlu dibaca bersama front dari data suhu")
    return c


def ringkasan(templat_selat_dingin, templat_tak_jelas, beda_djf, nilai):
    t = templat_selat_dingin if selat_dingin(beda_djf) else templat_tak_jelas
    return t.format(**nilai)
