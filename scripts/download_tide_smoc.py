"""
D2 · Arus pasut dari Copernicus Marine SMOC (GLOBAL_ANALYSISFORECAST_PHY_001_024,
dataset cmems_mod_glo_phy_anfc_merged-uv_PT1H-i, variabel utide/vtide, 1/12°, per jam, permukaan).
Pengganti download_tide_constants.py (pyTMD); tidak butuh berkas model pasut atau akun AVISO.

Keluaran (format sama dengan yang dibaca scripts/process.py):
  data_raw/tide_constants.nc : amplitudo (m/s) & fase (derajat) u, v per konstituen di grid SMOC.
                               Hasil kuadrat terkecil dari deret per jam (≤ 1 tahun). Sel darat diisi
                               nilai sel laut terdekat (seperti opsi extrapolate di pyTMD).
  data_raw/tide_points.nc    : u, v per jam di titik virtual sepanjang PERIODE (waktu sungguhan).
                               Bagian periode yang tidak tersedia di arsip SMOC diisi prediksi
                               harmonik dari konstanta titik itu (tanpa koreksi nodal).
Jalankan:  python scripts/download_tide_smoc.py
Prasyarat: pip install copernicusmarine scipy ; kredensial Copernicus Marine (lihat cmems_util.py).

Keterbatasan (tulis di dashboard): grid 1/12° (~9 km) lebih kasar dari lebar Selat Linta, sehingga
arus puncak di selat kemungkinan diremehkan; utide/vtide adalah arus pasut di permukaan, bukan
rata-rata kedalaman (untuk pasut barotropik perbedaannya kecil).
"""
import sys, json, pathlib, datetime
import numpy as np, pandas as pd, xarray as xr

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import config as C

DATASET_ID = "cmems_mod_glo_phy_anfc_merged-uv_PT1H-i"
PRODUK = "GLOBAL_ANALYSISFORECAST_PHY_001_024 (SMOC)"
EPOCH = pd.Timestamp("2000-01-01")      # acuan fase untuk deret titik
PAD = 0.2                               # derajat di luar domain, agar interpolasi tepi aman


def matriks(t_jam, cons):
    w = [2 * np.pi / C.KONSTITUEN[c] for c in cons]          # rad per jam
    return np.column_stack([f(wi * t_jam) for wi in w for f in (np.cos, np.sin)] + [np.ones_like(t_jam)])


def konstituen_layak(n_jam):
    """K2 baru terpisah dari S2 setelah ~183 hari, N2 dari M2 setelah ~28 hari."""
    cons = list(C.KONSTITUEN)
    if n_jam < 183 * 24:
        cons.remove("K2")
    if n_jam < 28 * 24:
        cons.remove("N2")
    return cons


def fit(t_jam, Y, cons):
    """Y (nt, n). Kembalikan koefisien cos (a) dan sin (b) per konstituen: (ncons, n)."""
    A = matriks(t_jam, cons)
    good = np.all(np.isfinite(Y), axis=0)
    coef = np.full((A.shape[1], Y.shape[1]), np.nan)
    if good.any():
        coef[:, good] = np.linalg.lstsq(A, Y[:, good], rcond=None)[0]
    return coef[0:-1:2], coef[1:-1:2]


def isi_terdekat(a2d):
    """Isi NaN (darat) dengan nilai sel laut terdekat."""
    from scipy import ndimage
    nan = ~np.isfinite(a2d)
    if not nan.any() or nan.all():
        return a2d
    idx = ndimage.distance_transform_edt(nan, return_distances=False, return_indices=True)
    return a2d[tuple(idx)]


def olah(ds, periode=C.PERIODE, sumber_teks=None):
    """ds: Dataset dengan utide, vtide (time, lat, lon) yang SUDAH dimuat. Menulis dua berkas keluaran."""
    RAW = ROOT / "data_raw"; RAW.mkdir(exist_ok=True)
    ds = ds.squeeze(drop=True)
    t = pd.DatetimeIndex(ds.time.values)
    lat, lon = ds.lat.values, ds.lon.values

    # 1) Konstanta di grid dari ≤ 1 tahun pertama yang tersedia
    n = min(len(t), 365 * 24)
    cons = konstituen_layak(n)
    tj = ((t[:n] - t[0]) / pd.Timedelta(hours=1)).values.astype(float)
    # grid kerja (sama dengan process.py). Interpolasi dilakukan pada koefisien cos/sin,
    # bukan pada fase, supaya lompatan 360°→0° tidak merusak hasil.
    D = C.DOMAIN
    glon = np.round(np.arange(D["lon_min"], D["lon_max"] + 1e-9, C.GRID_RES), 4)
    glat = np.round(np.arange(D["lat_min"], D["lat_max"] + 1e-9, C.GRID_RES), 4)
    res = {}
    for nm in ("u", "v"):
        arr = ds[nm + "tide"].values[:n]                       # (nt, ny, nx)
        a, b = fit(tj, arr.reshape(n, -1), cons)
        ab = {}
        for key, x in (("a", a), ("b", b)):
            x = np.stack([isi_terdekat(y.reshape(len(lat), len(lon))) for y in x])
            ab[key] = xr.DataArray(x, dims=("c", "lat", "lon"), coords={"lat": lat, "lon": lon}) \
                .interp(lat=glat, lon=glon, kwargs={"fill_value": "extrapolate"}).values
        res[nm + "_amp"] = np.hypot(ab["a"], ab["b"])
        res[nm + "_ph"] = np.degrees(np.arctan2(ab["b"], ab["a"])) % 360
    xr.Dataset({k: (("constituent", "lat", "lon"), v.astype("float32")) for k, v in res.items()},
               coords={"constituent": cons, "lat": glat, "lon": glon},
               attrs={"title": f"Konstanta arus pasut dari SMOC utide/vtide (m/s; derajat relatif {t[0]:%Y-%m-%d %H:%M})",
                      "jam_dipakai": int(n)}).to_netcdf(RAW / "tide_constants.nc")

    # 2) Deret per jam di titik virtual, sepanjang PERIODE
    th = pd.date_range(periode[0], pd.Timestamp(periode[1]) + pd.Timedelta(hours=23), freq="h")
    cons_t = konstituen_layak(len(t))
    laut = np.isfinite(ds.utide.values[0])
    LON, LAT = np.meshgrid(lon, lat)
    U, V, porsi = [], [], {}
    for k, p in C.TITIK.items():
        d = np.hypot((LON - p["lon"]) * np.cos(np.deg2rad(p["lat"])), LAT - p["lat"])
        d[~laut] = np.inf
        i, j = np.unravel_index(np.argmin(d), d.shape)
        su = ds.utide.isel(lat=i, lon=j).to_series()
        sv = ds.vtide.isel(lat=i, lon=j).to_series()
        tj_all = ((t - EPOCH) / pd.Timedelta(hours=1)).values.astype(float)
        ok = np.isfinite(su.values) & np.isfinite(sv.values)
        a_u, b_u = fit(tj_all[ok], su.values[ok][:, None], cons_t)
        a_v, b_v = fit(tj_all[ok], sv.values[ok][:, None], cons_t)
        A = matriks(((th - EPOCH) / pd.Timedelta(hours=1)).values.astype(float), cons_t)[:, :-1]
        pu = A @ np.column_stack([a_u[:, 0], b_u[:, 0]]).ravel()
        pv = A @ np.column_stack([a_v[:, 0], b_v[:, 0]]).ravel()
        ou, ov = su.reindex(th).values, sv.reindex(th).values
        ada = np.isfinite(ou) & np.isfinite(ov)
        U.append(np.where(ada, ou, pu)); V.append(np.where(ada, ov, pv))
        porsi[k] = round(float(ada.mean()) * 100, 1)
    sumber = sumber_teks or (f"SMOC utide/vtide per jam di titik ({DATASET_ID}); "
                             f"{porsi['linta']}% periode dari arsip, sisanya prediksi harmonik")
    xr.Dataset({"u": (("point", "time"), np.array(U, "float32")), "v": (("point", "time"), np.array(V, "float32"))},
               coords={"point": list(C.TITIK), "time": th},
               attrs={"title": "Arus pasut per jam di titik virtual (m/s)", "sumber": sumber,
                      "persen_dari_arsip": json.dumps(porsi)}).to_netcdf(RAW / "tide_points.nc")
    return cons, n, porsi


if __name__ == "__main__":
    from cmems_util import buka, rentang, potong
    print("Membuka", DATASET_ID)
    ds = buka(DATASET_ID, ["utide", "vtide"], C.DOMAIN, pad=PAD)
    a, b = rentang(ds)
    print(f"  arsip tersedia: {a:%Y-%m-%d} s.d. {b:%Y-%m-%d}")
    sub, t0, t1 = potong(ds, C.PERIODE)
    if sub is None:
        # periode di luar arsip bergulir: ambil 1 tahun terakhir yang ada, lalu prediksi ke PERIODE
        t1 = b; t0 = max(a, b - pd.Timedelta(days=365))
        sub = ds.sel(time=slice(t0, t1))
        print(f"  ! PERIODE {C.PERIODE} tidak ada di arsip; pakai {t0:%Y-%m-%d} s.d. {t1:%Y-%m-%d} untuk konstanta")
    print(f"  unduh {t0:%Y-%m-%d} s.d. {t1:%Y-%m-%d} ({sub.sizes['time']} jam, {sub.sizes['lat']}×{sub.sizes['lon']} sel)")
    sub = sub.load()
    cons, n, porsi = olah(sub)
    print(f"  konstituen: {', '.join(cons)} (dari {n} jam); porsi arsip di titik: {porsi}")
    RAW = ROOT / "data_raw"
    for f in ("tide_constants", "tide_points"):
        (RAW / f"{f}.meta.json").write_text(json.dumps(dict(
            mode="real", produk=PRODUK, dataset_id=DATASET_ID,
            versi=f"arsip {t0:%Y-%m-%d}–{t1:%Y-%m-%d}", tgl_unduh=datetime.date.today().isoformat()), indent=1))
    print("selesai")
