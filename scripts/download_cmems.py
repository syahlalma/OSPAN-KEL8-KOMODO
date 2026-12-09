"""
D5 klorofil-a + D6 GLORYS12 via Copernicus Marine Toolbox.
Prasyarat:  pip install copernicusmarine ; kredensial (lihat scripts/cmems_util.py).
Jalankan:   python scripts/download_cmems.py

GLORYS12: arsip reanalisis utama (my) tidak selalu sampai tahun terakhir. Bulan yang tidak ada di
'my' diambil dari dataset interim (myint) produk yang sama, lalu keduanya digabung.
Klorofil: produk multi-year (MY) gapfree 4 km harian; bila belum mencakup akhir PERIODE, sisanya
diambil dari produk NRT (OCEANCOLOUR_GLO_BGC_L4_NRT_009_102) dan dicatat di meta.
ID dataset di bawah: cek ulang di katalog marine.copernicus.eu bila ada galat.
"""
import sys, json, pathlib, datetime
import pandas as pd, xarray as xr
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import config as C
from cmems_util import buka, rentang, potong
RAW = ROOT / "data_raw"; RAW.mkdir(exist_ok=True)

JOBS = [
    dict(nama="chl", variables=["CHL"], dom=C.DOMAIN, depth=None,
         sumber=[("cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km_P1D", "OCEANCOLOUR_GLO_BGC_L4_MY_009_104"),
                 ("cmems_obs-oc_glo_bgc-plankton_nrt_l4-gapfree-multi-4km_P1D", "OCEANCOLOUR_GLO_BGC_L4_NRT_009_102")]),
    dict(nama="glorys", variables=["thetao", "so", "mlotst"], dom=C.DOMAIN_UNDUH, depth=(0.5, 500),
         sumber=[("cmems_mod_glo_phy_my_0.083deg_P1M-m", "GLOBAL_MULTIYEAR_PHY_001_030 (my)"),
                 ("cmems_mod_glo_phy_myint_0.083deg_P1M-m", "GLOBAL_MULTIYEAR_PHY_001_030 (myint)")]),
]


def unduh(job):
    out = RAW / f"{job['nama']}.nc"
    bagian, catatan = [], []
    sisa0 = pd.Timestamp(C.PERIODE[0])                      # awal bagian periode yang belum terisi
    for did, produk in job["sumber"]:
        if sisa0 > pd.Timestamp(C.PERIODE[1]):
            break
        try:
            ds = buka(did, job["variables"], job["dom"], job["depth"])
        except Exception as e:                              # dataset tidak ada / ID berubah
            print(f"  ! {did}: {e}"); continue
        a, b = rentang(ds)
        print(f"  {did}: tersedia {a:%Y-%m-%d} s.d. {b:%Y-%m-%d}")
        sub, t0, t1 = potong(ds, (sisa0.strftime("%Y-%m-%d"), C.PERIODE[1]))
        if sub is None:
            continue
        print(f"    ambil {t0:%Y-%m-%d} s.d. {t1:%Y-%m-%d} ({sub.sizes['time']} langkah waktu)")
        bagian.append(sub.load())
        catatan.append(dict(dataset_id=did, produk=produk, dari=f"{t0:%Y-%m-%d}", sampai=f"{t1:%Y-%m-%d}"))
        sisa0 = t1 + pd.Timedelta(days=1)
    if not bagian:
        raise SystemExit(f"Tidak ada data {job['nama']} untuk PERIODE {C.PERIODE}")
    ds = xr.concat(bagian, "time") if len(bagian) > 1 else bagian[0]
    ds = ds.sortby("time").drop_duplicates("time")
    ds.to_netcdf(out)
    if sisa0 <= pd.Timestamp(C.PERIODE[1]):
        print(f"  ! {job['nama']}: data hanya sampai {sisa0 - pd.Timedelta(days=1):%Y-%m-%d}")
    (RAW / f"{job['nama']}.meta.json").write_text(json.dumps(dict(
        mode="real", produk=" + ".join(c["produk"] for c in catatan),
        dataset_id=" + ".join(c["dataset_id"] for c in catatan),
        versi="; ".join(f"{c['dataset_id']} {c['dari']}–{c['sampai']}" for c in catatan),
        tgl_unduh=datetime.date.today().isoformat(), bagian=catatan), indent=1))
    print(f"  tulis {out.name} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    pilih = sys.argv[1:] or [j["nama"] for j in JOBS]
    for j in JOBS:
        if j["nama"] in pilih:
            print("==", j["nama"]); unduh(j)
    print("selesai")
