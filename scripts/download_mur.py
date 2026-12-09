"""
D4 · Unduh SST MUR harian lewat ERDDAP NOAA (subset, tanpa unduh berkas global, tanpa akun).
Dataset ERDDAP: jplMURSST41 (MUR-JPL-L4-GLOB-v4.1, 0,01°, harian).
Jalankan:  python scripts/download_mur.py
Diunduh per bulan (permintaan kecil, jarang gagal) dengan beberapa server cadangan. Bulan yang
berkasnya sudah ada dilewati, jadi aman dijalankan ulang bila terputus.
"""
import sys, json, time, pathlib, urllib.request, datetime
import xarray as xr, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); import config as C
RAW = ROOT / "data_raw"; PART = RAW / "mur_bulanan"; PART.mkdir(parents=True, exist_ok=True)
D = C.DOMAIN
SERVER = ["https://coastwatch.pfeg.noaa.gov/erddap", "https://upwell.pfeg.noaa.gov/erddap"]
DSID = "jplMURSST41"


def ambil(t0, t1, f):
    q = (f"?analysed_sst[({t0:%Y-%m-%d}T09:00:00Z):1:({t1:%Y-%m-%d}T09:00:00Z)]"
         f"[({D['lat_min'] - 0.1}):1:({D['lat_max'] + 0.1})][({D['lon_min'] - 0.1}):1:({D['lon_max'] + 0.1})]")
    for coba in range(3):
        for s in SERVER:
            try:
                tmp = f.with_suffix(".tmp")
                urllib.request.urlretrieve(f"{s}/griddap/{DSID}.nc{q}", tmp)
                xr.open_dataset(tmp).close()                  # pastikan berkas utuh
                tmp.replace(f)
                return s
            except Exception as e:
                print(f"    gagal {s} ({e}); coba lagi")
                time.sleep(5 * (coba + 1))
    raise SystemExit(f"MUR {t0:%Y-%m} gagal diunduh dari semua server")


parts, server_dipakai = [], set()
for awal in pd.date_range(C.PERIODE[0], C.PERIODE[1], freq="MS"):
    akhir = min(awal + pd.offsets.MonthEnd(0), pd.Timestamp(C.PERIODE[1]))
    f = PART / f"sst_mur_{awal:%Y%m}.nc"
    if not f.exists():
        print("unduh", f"{awal:%Y-%m}")
        server_dipakai.add(ambil(awal, akhir, f))
    parts.append(f)
ds = xr.open_mfdataset(parts, combine="by_coords").rename({"latitude": "lat", "longitude": "lon"})
ds.to_netcdf(RAW / "sst_mur.nc")
(RAW / "sst_mur.meta.json").write_text(json.dumps(dict(
    mode="real", produk="MUR-JPL-L4-GLOB-v4.1 via ERDDAP jplMURSST41", versi="v4.1",
    tgl_unduh=datetime.date.today().isoformat(), url=sorted(server_dipakai) or SERVER[:1]), indent=1))
print("selesai")
