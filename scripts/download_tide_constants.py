"""
D2 · Arus pasut dari model global (TPXO9-atlas atau FES2014) dengan pyTMD.
Prasyarat: berkas model sudah diunduh (TPXO: minta akses ke OSU; FES: akun AVISO) ke TIDE_DIR.

Keluaran:
  data_raw/tide_constants.nc : amplitudo & fase u, v per konstituen di grid kerja
                               (hasil kuadrat terkecil dari prediksi pyTMD 1 tahun per jam)
  data_raw/tide_points.nc    : prediksi u, v per jam di titik virtual sepanjang PERIODE
                               (fase waktu benar, dipakai untuk uji purnama–perbani)
Jalankan:  python scripts/download_tide_constants.py
CATATAN: ditulis untuk pyTMD 3.x (pyTMD.compute.tide_currents). Belum diuji dengan berkas
model asli; cek dokumentasi pyTMD versi terpasang bila ada galat argumen.
"""
import sys, json, pathlib, datetime
import numpy as np, pandas as pd, xarray as xr
import pyTMD
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); import config as C
RAW = ROOT / "data_raw"; RAW.mkdir(exist_ok=True)
TIDE_DIR = pathlib.Path.home() / "tide_models"     # ganti sesuai lokasi berkas model
MODEL = "TPXO9-atlas-v5"                            # atau "FES2014"

D = C.DOMAIN
lon = np.round(np.arange(D["lon_min"], D["lon_max"] + 1e-9, C.GRID_RES), 4)
lat = np.round(np.arange(D["lat_min"], D["lat_max"] + 1e-9, C.GRID_RES), 4)


def currents(x, y, times, kind):
    out = pyTMD.compute.tide_currents(x, y, times.values.astype("datetime64[ns]"), directory=TIDE_DIR,
                                      model=MODEL, type=kind, standard="datetime", extrapolate=True, cutoff=5.0)
    return np.asarray(out["u"]) / 100.0, np.asarray(out["v"]) / 100.0   # cm/s -> m/s


# 1) Konstanta di grid: prediksi 1 tahun per jam lalu fit 6 konstituen
t = pd.date_range(C.PERIODE[0], periods=365 * 24, freq="h")
LON, LAT = np.meshgrid(lon, lat)
u, v = currents(LON, LAT, t, "grid")                  # (ny, nx, nt)
ts = (t - t[0]).total_seconds().values
cons = list(C.KONSTITUEN)
A = np.column_stack([f(2 * np.pi / (C.KONSTITUEN[c] * 3600) * ts) for c in cons for f in (np.cos, np.sin)])
res = {}
for nm, arr in (("u", u), ("v", v)):
    Y = arr.reshape(-1, arr.shape[-1]).T
    good = np.all(np.isfinite(Y), axis=0)
    coef = np.full((A.shape[1], Y.shape[1]), np.nan)
    coef[:, good] = np.linalg.lstsq(A, Y[:, good], rcond=None)[0]
    a, b = coef[0::2], coef[1::2]
    res[nm + "_amp"] = np.hypot(a, b).reshape(len(cons), *LON.shape)
    res[nm + "_ph"] = (np.degrees(np.arctan2(b, a)) % 360).reshape(len(cons), *LON.shape)
xr.Dataset({k: (("constituent", "lat", "lon"), v_.astype("float32")) for k, v_ in res.items()},
           coords={"constituent": cons, "lat": lat, "lon": lon},
           attrs={"title": f"Konstanta arus pasut {MODEL} (m/s, derajat relatif awal deret)"}).to_netcdf(RAW / "tide_constants.nc")

# 2) Deret per jam di titik virtual (waktu sungguhan)
th = pd.date_range(C.PERIODE[0], pd.Timestamp(C.PERIODE[1]) + pd.Timedelta(hours=23), freq="h")
U, V = [], []
for k, p in C.TITIK.items():
    uu, vv = currents(np.array([p["lon"]]), np.array([p["lat"]]), th, "time series")
    U.append(np.ravel(uu)); V.append(np.ravel(vv))
xr.Dataset({"u": (("point", "time"), np.array(U, "float32")), "v": (("point", "time"), np.array(V, "float32"))},
           coords={"point": list(C.TITIK), "time": th}).to_netcdf(RAW / "tide_points.nc")
for f in ("tide_constants", "tide_points"):
    (RAW / f"{f}.meta.json").write_text(json.dumps(dict(mode="real", produk=MODEL + " via pyTMD " + pyTMD.version.version,
        versi=MODEL, tgl_unduh=datetime.date.today().isoformat()), indent=1))
print("selesai")
