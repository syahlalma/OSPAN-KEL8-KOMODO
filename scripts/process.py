"""
Pipeline olah: data_raw/*.nc  ->  data/*.json (dibaca dashboard).

Setiap angka di dashboard berasal dari berkas yang ditulis skrip ini.
Jalankan:  python scripts/process.py

Blok kajian yang dihasilkan:
  B2  QC & pengolahan  : regrid, klimatologi musiman, anomali, filter, spektrum
  B3  Perhitungan      : (1) peta h/U^3 + front Simpson–Hunter
                         (2) pergeseran front purnama–perbani dari amplitudo arus
                         (3) transpor Ekman musim timur di pantai selatan
                         (4) gradien SST lintas front per musim
                         + tambahan: radius deformasi R, anomali energi potensial phi, elips pasut
  B4  Analisis         : prediksi vs data, zonasi, uji purnama–perbani di SST, uji klaim
"""
import sys, json, pathlib, datetime, warnings
import numpy as np
import pandas as pd
import xarray as xr
from scipy import signal, ndimage
from scipy.ndimage import map_coordinates

warnings.filterwarnings("ignore", category=RuntimeWarning)
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import config as C

RAW = ROOT / "data_raw"
OUT = ROOT / "data"
OUT.mkdir(exist_ok=True)
U3_SINUS = 4.0 / (3.0 * np.pi)       # <|cos|^3> untuk sinusoid
DEMO_FLAGS = []


# ============================================================================ util
def r(x, nd=3):
    """Bulatkan dan ubah NaN -> None (JSON)."""
    if isinstance(x, (list, tuple)):
        return [r(v, nd) for v in x]
    if isinstance(x, np.ndarray):
        return [r(v, nd) for v in x.tolist()]
    if x is None:
        return None
    try:
        xf = float(x)
    except (TypeError, ValueError):
        return x
    if not np.isfinite(xf):
        return None
    return round(xf, nd)


def dump(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))
    print(f"  tulis data/{name}  ({(OUT / name).stat().st_size / 1024:.0f} KB)")


def open_raw(name):
    ds = xr.open_dataset(RAW / name)
    if ds.attrs.get("demo"):
        DEMO_FLAGS.append(name)
    ren = {}
    for a, b in [("latitude", "lat"), ("longitude", "lon"), ("valid_time", "time"),
                 ("x", "lon"), ("y", "lat")]:
        if a in ds.dims or a in ds.coords:
            if b not in ds.coords:
                ren[a] = b
    ds = ds.rename(ren)
    if "lat" in ds.coords and ds.lat.size > 1 and ds.lat[0] > ds.lat[-1]:
        ds = ds.sortby("lat")
    return ds


def coriolis(lat_deg):
    return 2 * C.OMEGA * np.sin(np.deg2rad(lat_deg))


def km_per_deg(lat_deg):
    return 111.32 * np.cos(np.deg2rad(lat_deg)), 111.32


def season_of(months):
    out = np.empty(len(months), dtype=object)
    for s, ms in C.MUSIM.items():
        out[np.isin(months, ms)] = s
    return out


def contour_geojson(x, y, z, level, props):
    import contourpy
    gen = contourpy.contour_generator(x, y, np.where(np.isfinite(z), z, np.nan))
    feats = []
    for line in gen.lines(level):
        if len(line) < 4:
            continue
        feats.append({"type": "Feature", "properties": props,
                      "geometry": {"type": "LineString",
                                   "coordinates": [[round(float(a), 4), round(float(b), 4)] for a, b in line]}})
    return feats


# ============================================================================ grid
print("1) Grid & batimetri (D8)")
D = C.DOMAIN
lon = np.round(np.arange(D["lon_min"], D["lon_max"] + 1e-9, C.GRID_RES), 4)
lat = np.round(np.arange(D["lat_min"], D["lat_max"] + 1e-9, C.GRID_RES), 4)
LON, LAT = np.meshgrid(lon, lat)
bathy = open_raw("bathy.nc")
elev = bathy["elevation"].interp(lat=lat, lon=lon).values
# poligon darat dari batimetri resolusi asli (dikasarkan ke ~0,005° bila lebih halus)
_b = bathy["elevation"].sel(lat=slice(D["lat_min"] - 0.05, D["lat_max"] + 0.05), lon=slice(D["lon_min"] - 0.05, D["lon_max"] + 0.05))
_f = max(1, int(round(0.005 / abs(float(_b.lon[1] - _b.lon[0])))))
if _f > 1:
    _b = _b.coarsen(lat=_f, lon=_f, boundary="trim").mean()


def land_geojson(da):
    import contourpy
    z = np.nan_to_num(da.values, nan=-1.0)
    gen = contourpy.contour_generator(da.lon.values, da.lat.values, z, fill_type="OuterOffset")
    polys, offs = gen.filled(0.0, 1e6)
    feats = []
    for pts, of in zip(polys, offs):
        rings = [[[round(float(x), 4), round(float(y), 4)] for x, y in pts[of[k]:of[k + 1]]] for k in range(len(of) - 1)]
        feats.append({"type": "Feature", "properties": {"kind": "darat"}, "geometry": {"type": "Polygon", "coordinates": rings}})
    return feats


DARAT = land_geojson(_b)
land = ~(elev < 0)
h = np.where(land, np.nan, -elev)
h_mask = np.where(h < 5, np.nan, h)          # sel sangat dangkal tidak dipakai di h/U^3
kx, ky = km_per_deg(LAT.mean())
dx_km, dy_km = kx * C.GRID_RES, ky * C.GRID_RES


def ij(lo, la):
    return int(np.argmin(np.abs(lat - la))), int(np.argmin(np.abs(lon - lo)))


def nearest_water(lo, la):
    i, j = ij(lo, la)
    if not land[i, j]:
        return i, j
    d = np.hypot((LON - lo) * kx, (LAT - la) * ky)
    d[land] = np.inf
    return np.unravel_index(np.argmin(d), d.shape)


PT = {k: nearest_water(v["lon"], v["lat"]) for k, v in C.TITIK.items()}

# ============================================================================ pasut
print("2) Pasut (D2): sintesis harmonik, <|u|^3>, purnama vs perbani")
tc = open_raw("tide_constants.nc").interp(lat=lat, lon=lon)
consts = [str(c) for c in tc.constituent.values]
omega = {c: 2 * np.pi / (C.KONSTITUEN[c] * 3600.0) for c in consts}
th = np.arange(0, 365 * 24, 1.0) * 3600.0          # 1 tahun per jam (statistik amplitudo)
water = ~land
nw = int(water.sum())
u = np.zeros((th.size, nw), dtype="float32")
v = np.zeros_like(u)
for c in consts:
    ua = tc.u_amp.sel(constituent=c).values[water]; up = np.deg2rad(tc.u_ph.sel(constituent=c).values[water])
    va = tc.v_amp.sel(constituent=c).values[water]; vp = np.deg2rad(tc.v_ph.sel(constituent=c).values[water])
    wt = (omega[c] * th)[:, None]
    u += (np.nan_to_num(ua) * np.cos(wt - up)).astype("float32")
    v += (np.nan_to_num(va) * np.cos(wt - vp)).astype("float32")
spd3 = (u.astype("float64") ** 2 + v ** 2) ** 1.5
del u, v
daily = spd3.reshape(365, 24, nw).mean(axis=1)          # <|u|^3> harian per sel
del spd3
# indeks purnama–perbani: rata-rata rolling 3 hari di sel-sel arus terkuat
strong = np.argsort(daily.mean(0))[-max(10, nw // 50):]
idx = pd.Series(daily[:, strong].mean(1)).rolling(3, center=True, min_periods=1).mean().values
spring_days = idx >= np.quantile(idx, 0.9)
neap_days = idx <= np.quantile(idx, 0.1)


def to_grid(vec):
    g = np.full(LON.shape, np.nan)
    g[water] = vec
    return g


def U_equiv(mean_u3):
    return (mean_u3 / U3_SINUS) ** (1 / 3)


U_mean = to_grid(U_equiv(daily.mean(0)))
U_spr = to_grid(U_equiv(daily[spring_days].mean(0)))
U_nep = to_grid(U_equiv(daily[neap_days].mean(0)))
S_mean = np.log10(h_mask / U_mean ** 3)
S_spr = np.log10(h_mask / U_spr ** 3)
S_nep = np.log10(h_mask / U_nep ** 3)

# Deret waktu U^3 di titik (waktu sungguhan): pakai prediksi pyTMD di tide_points.nc bila ada
t_all = pd.date_range(*C.PERIODE, freq="D")
tp_file = RAW / "tide_points.nc"
if tp_file.exists():
    tp = open_raw("tide_points.nc")
    sp3 = ((tp.u ** 2 + tp.v ** 2) ** 1.5).sel(point="linta").to_series()
    u3_linta = sp3.resample("D").mean().reindex(t_all).interpolate().values
    u3_sumber = tp.attrs.get("sumber", "prediksi arus pasut per jam di titik (tide_points.nc)")
else:
    i, j = PT["linta"]
    ts = (t_all - t_all[0]).total_seconds().values
    hh = np.arange(0, ts[-1] + 86400, 3600.0)
    uu = sum(tc.u_amp.sel(constituent=c).values[i, j] * np.cos(omega[c] * hh - np.deg2rad(tc.u_ph.sel(constituent=c).values[i, j])) for c in consts)
    vv = sum(tc.v_amp.sel(constituent=c).values[i, j] * np.cos(omega[c] * hh - np.deg2rad(tc.v_ph.sel(constituent=c).values[i, j])) for c in consts)
    u3_linta = ((uu ** 2 + vv ** 2) ** 1.5).reshape(-1, 24).mean(1)[: len(t_all)]
    u3_sumber = "sintesis harmonik tanpa argumen astronomis (fase waktu tidak akurat; jalankan download_tide_smoc.py)"
    print("  ! tide_points.nc tidak ada:", u3_sumber)

# Elips pasut di titik selat
def ellipse(ua, up, va, vp):
    ph = np.linspace(0, 2 * np.pi, 361)
    uu = ua * np.cos(ph - np.deg2rad(up)); vv = va * np.cos(ph - np.deg2rad(vp))
    sp = np.hypot(uu, vv); k = int(np.argmax(sp))
    major, minor = sp.max(), sp.min()
    inc = np.degrees(np.arctan2(vv[k], uu[k])) % 180
    cross = np.mean(uu[:-1] * np.diff(vv) - vv[:-1] * np.diff(uu))
    return major, minor * np.sign(cross), inc, ("berlawanan jarum jam" if cross > 0 else "searah jarum jam")


harm, ell_feats = [], []
for key in ["linta", "sape"]:
    i, j = PT[key]
    for c in consts:
        ua, up = float(tc.u_amp.sel(constituent=c)[i, j]), float(tc.u_ph.sel(constituent=c)[i, j])
        va, vp = float(tc.v_amp.sel(constituent=c)[i, j]), float(tc.v_ph.sel(constituent=c)[i, j])
        M, m, inc, sense = ellipse(ua, up, va, vp)
        harm.append(dict(titik=C.TITIK[key]["nama"], konstituen=c, periode_jam=r(C.KONSTITUEN[c], 2),
                         u_amp=r(ua), u_fase=r(up, 1), v_amp=r(va), v_fase=r(vp, 1),
                         mayor=r(M), minor=r(m), inklinasi=r(inc, 1), rotasi=sense))
        if c in ("M2", "K1"):
            ph = np.linspace(0, 2 * np.pi, 49)
            sc = 0.03 / max(M, 1e-6)          # skala tampilan: sumbu mayor = 0,03°
            xs = lon[j] + sc * ua * np.cos(ph - np.deg2rad(up))
            ys = lat[i] + sc * va * np.cos(ph - np.deg2rad(vp))
            ell_feats.append({"type": "Feature",
                              "properties": dict(kind="elips", titik=C.TITIK[key]["nama"], konstituen=c,
                                                 mayor=r(M), minor=r(m), inklinasi=r(inc, 1)),
                              "geometry": {"type": "LineString", "coordinates": [[r(a, 4), r(b, 4)] for a, b in zip(xs, ys)]}})


def crossing_km(S, tr, level):
    """Jarak (km, dari ujung selat) tempat S pertama kali melewati level sepanjang transek."""
    (x0, y0), (x1, y1) = tr["awal"], tr["akhir"]
    n = 200
    xs, ys = np.linspace(x0, x1, n), np.linspace(y0, y1, n)
    jj = (xs - lon[0]) / C.GRID_RES; ii = (ys - lat[0]) / C.GRID_RES
    vals = map_coordinates(np.nan_to_num(S, nan=np.nanmax(S)), [ii, jj], order=1)
    dist = np.hypot((xs - x0) * kx, (ys - y0) * ky)
    above = vals >= level
    if not above.any():
        return np.nan, np.nan
    k = int(np.argmax(above))
    if k == 0:                      # ujung selat sudah berlapis: zona teraduk lenyap
        return 0.0, map_coordinates(np.nan_to_num(h, nan=0), [[ii[0]], [jj[0]]], order=1)[0]
    f = (level - vals[k - 1]) / (vals[k] - vals[k - 1])
    d = dist[k - 1] + f * (dist[k] - dist[k - 1])
    hh = map_coordinates(np.nan_to_num(h, nan=0), [[np.interp(d, dist, ii)], [np.interp(d, dist, jj)]], order=1)[0]
    return d, hh


front_teori = {}
for key, tr in C.TRANSEK.items():
    dm, hm = crossing_km(S_mean, tr, C.S_KRITIS)
    ds_, _ = crossing_km(S_spr, tr, C.S_KRITIS)
    dn, _ = crossing_km(S_nep, tr, C.S_KRITIS)
    front_teori[key] = dict(nama=tr["nama"], jarak_rata=r(dm, 2), isobat_m=r(hm, 0),
                            jarak_purnama=r(ds_, 2), jarak_perbani=r(dn, 2), geser_km=r(ds_ - dn, 2))
i, j = PT["linta"]
rasio_u = U_spr[i, j] / U_nep[i, j]

# ============================================================================ SST
print("3) SST (D4): klimatologi musiman, gradien, posisi front harian")
sst = open_raw("sst_mur.nc")["analysed_sst"]
if float(sst.mean()) > 100:
    sst = sst - 273.15
sst = sst.sel(time=slice(*C.PERIODE)).interp(lat=lat, lon=lon)
sst = sst.where(~xr.DataArray(land, dims=("lat", "lon")))
T = sst.values
times = pd.DatetimeIndex(sst.time.values).normalize()   # MUR bertanda 09:00 UTC; samakan ke 00:00 agar cocok dengan deret pasut harian
seas = season_of(times.month.values)
sst_seas = {s: np.nanmean(T[seas == s], axis=0) for s in C.MUSIM}
dTdy, dTdx = np.gradient(T, dy_km, dx_km, axis=(1, 2))
grad = np.hypot(dTdx, dTdy)
coast_buf = ndimage.binary_dilation(land, iterations=1)
grad[:, coast_buf] = np.nan                    # piksel pesisir tidak dipakai (front palsu)
grad_seas = {s: np.nanmean(grad[seas == s], axis=0) for s in C.MUSIM}


def along(tr, n=80):
    (x0, y0), (x1, y1) = tr["awal"], tr["akhir"]
    xs, ys = np.linspace(x0, x1, n), np.linspace(y0, y1, n)
    jj = (xs - lon[0]) / C.GRID_RES; ii = (ys - lat[0]) / C.GRID_RES
    dist = np.hypot((xs - x0) * kx, (ys - y0) * ky)
    return ii, jj, dist


GRAD_MIN = 0.03   # °C/km, ambang minimum agar dihitung sebagai front (dijelaskan di metode)
# Posisi front = titik pertama tempat SST melewati isoterm tengah antara air selat
# (3 titik awal valid) dan air jauh (10 titik terakhir). Lebih stabil daripada argmax gradien.
# Gradien lintas front = |dT/ds| maksimum dalam jendela ±5 km di sekitar posisi itu.
front_pos, front_grad, front_dT = {}, {}, {}
for key, tr in C.TRANSEK.items():
    ii, jj, dist = along(tr)
    prof = np.array([map_coordinates(np.nan_to_num(T[k], nan=np.nan), [ii, jj], order=1, cval=np.nan) for k in range(len(T))])
    prof = pd.DataFrame(prof).T.interpolate(limit_direction="both").T.values
    g = np.abs(np.gradient(prof, dist, axis=1))
    near = np.nanmean(prof[:, 1:4], axis=1)
    far = np.nanmean(prof[:, -10:], axis=1)
    mid = 0.5 * (near + far)
    sgn = np.sign(far - near)[:, None]
    passed = (sgn * (prof - mid[:, None])) >= 0
    passed[:, :2] = False
    k = np.argmax(passed, axis=1)
    ok = passed.any(axis=1)
    pos = np.where(ok, dist[k], np.nan)
    gwin = np.array([np.nanmax(g[n, max(0, k[n] - 6):k[n] + 7]) if ok[n] else np.nan for n in range(len(g))])
    valid = ok & (gwin >= GRAD_MIN)
    front_pos[key] = np.where(valid, pos, np.nan)
    front_grad[key] = np.where(valid, gwin, np.nan)
    front_dT[key] = far - near

tabel_grad = []
for key in C.TRANSEK:
    for s in C.MUSIM:
        m = seas == s
        tabel_grad.append(dict(transek=C.TRANSEK[key]["nama"], musim=C.NAMA_MUSIM[s],
                               grad=r(np.nanmean(front_grad[key][m]), 3),
                               dT=r(np.nanmean(front_dT[key][m]), 2),
                               posisi_km=r(np.nanmean(front_pos[key][m]), 1),
                               hari_terdeteksi=int(np.isfinite(front_pos[key][m]).sum()), hari_total=int(m.sum())))

# titik front musiman untuk peta
front_pts = []
for key, tr in C.TRANSEK.items():
    (x0, y0), (x1, y1) = tr["awal"], tr["akhir"]
    L = np.hypot((x1 - x0) * kx, (y1 - y0) * ky)
    for s in C.MUSIM:
        d = np.nanmean(front_pos[key][seas == s])
        if np.isfinite(d):
            f = d / L
            front_pts.append({"type": "Feature", "properties": dict(kind="front_sst", transek=tr["nama"], musim=s,
                                                                      jarak_km=r(d, 1)),
                              "geometry": {"type": "Point", "coordinates": [r(x0 + f * (x1 - x0), 4), r(y0 + f * (y1 - y0), 4)]}})

# ---------------- deret waktu, filter, spektrum, lag-korelasi, komposit --------
print("4) Analisis purnama–perbani pada front SST (B4 kunci)")
key0 = "T-utara"
fp = pd.Series(front_pos[key0], index=times).interpolate(limit=3)
fp_low = fp.rolling(31, center=True, min_periods=10).mean()
fp_res = fp - fp_low
ilin = PT["linta"]
sst_lin = pd.Series(T[:, ilin[0], ilin[1]], index=times)
sst_lin_low = sst_lin.rolling(31, center=True, min_periods=10).mean()
sst_lin_res = sst_lin - sst_lin_low
u3 = pd.Series(u3_linta, index=t_all).reindex(times)
u3_low = u3.rolling(31, center=True, min_periods=10).mean()
u3_res = u3 - u3_low


def welch(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    f, p = signal.welch(x - x.mean(), fs=1.0, nperseg=min(512, len(x) // 2), detrend="linear")
    k = f > 0
    return 1 / f[k], p[k]


per_fp, psd_fp = welch(fp_res)
per_u3, psd_u3 = welch(u3_res)
band = (per_fp > 12) & (per_fp < 17)
puncak_periode = per_fp[band][np.argmax(psd_fp[band])] if band.any() else np.nan


def lagcorr(a, b, maxlag=10):
    out = []
    for L in range(-maxlag, maxlag + 1):
        s = pd.concat([a, b.shift(-L)], axis=1).dropna()
        out.append(np.corrcoef(s.iloc[:, 0], s.iloc[:, 1])[0, 1] if len(s) > 30 else np.nan)
    return np.arange(-maxlag, maxlag + 1), np.array(out)


lags, cc = lagcorr(u3_res, fp_res)
if not np.isfinite(cc).any():
    raise SystemExit(f"Lag-korelasi tak bisa dihitung: hari front terdeteksi = {int(fp.notna().sum())}/{len(fp)}, "
                     f"hari u3 valid = {int(u3.notna().sum())}/{len(u3)}. Periksa rentang waktu SST/pasut dan ambang gradien.")
lag_best = int(lags[np.nanargmax(cc)])
# fase siklus purnama–perbani dari U^3 (bandpass 10–20 hari + Hilbert)
bb, aa = signal.butter(3, [1 / 20, 1 / 10], btype="band", fs=1.0)
u3f = signal.filtfilt(bb, aa, u3.interpolate(limit_direction="both").values)
fase = np.angle(signal.hilbert(u3f))           # 0 = puncak purnama
nb = 8
bins = np.linspace(-np.pi, np.pi, nb + 1)
kb = np.clip(np.digitize(fase, bins) - 1, 0, nb - 1)
komp_fp = [np.nanmean(fp_res.values[kb == b]) for b in range(nb)]
komp_sst = [np.nanmean(sst_lin_res.values[kb == b]) for b in range(nb)]
komp_u3 = [np.nanmean(u3_res.values[kb == b]) for b in range(nb)]
geser_obs = np.nanmax(komp_fp) - np.nanmin(komp_fp)

# ============================================================================ klorofil
print("5) Klorofil (D5)")
chl = open_raw("chl.nc")["CHL"].sel(time=slice(*C.PERIODE)).interp(lat=lat, lon=lon)
lchl = np.log10(chl.where(chl > 0)).values
tc_ = pd.DatetimeIndex(chl.time.values)
sc_ = season_of(tc_.month.values)
chl_seas = {s: np.nanmean(lchl[sc_ == s], axis=0) for s in C.MUSIM}

# ============================================================================ ERA5
print("6) Angin ERA5 (D7): tegangan angin, transpor Ekman, w_E")
era = open_raw("era5.nc").sel(time=slice(C.PERIODE[0], C.PERIODE[1] + " 23:59"))
era = era.resample(time="1D").mean()
spd = np.hypot(era.u10, era.v10)
taux = C.RHO_AIR * C.CD_ANGIN * spd * era.u10
tauy = C.RHO_AIR * C.CD_ANGIN * spd * era.v10
f2 = coriolis(era.lat)
Mx = tauy / (C.RHO_W * f2)
My = -taux / (C.RHO_W * f2)
ps = C.PANTAI_SELATAN
a_off = np.deg2rad(ps["arah_laut_lepas_deg"]); a_c = np.deg2rad(ps["sudut_pantai_deg"])
pt = dict(lat=ps["lat"], lon=ps["lon"])
M_off = (Mx * np.cos(a_off) + My * np.sin(a_off)).interp(**pt).to_series()
tau_al = (taux * np.cos(a_c) + tauy * np.sin(a_c)).interp(**pt).to_series()
u10_s = era.u10.interp(**pt).to_series(); v10_s = era.v10.interp(**pt).to_series()
# Ekman pumping w_E = curl(tau / (rho f)) [m/s]
eklon, eklat = era.lon.values, era.lat.values
mx = Mx.values; my = My.values
# Ekman pumping: w_E = div(M_E) = dMx/dx + dMy/dy = curl(tau/(rho f))  [m/s, positif = naik]
wE = xr.DataArray(np.gradient(mx, eklon * 111320 * np.cos(np.deg2rad(eklat.mean())), axis=2)
                  + np.gradient(my, eklat * 111320, axis=1), coords=Mx.coords)
wE_s = (wE * 86400).interp(**pt).to_series()   # m/hari

mon = lambda s: s.groupby(s.index.month).mean()
ekman_bulanan = dict(bulan=list(range(1, 13)), M_off=r(mon(M_off).values), tau_along=r(mon(tau_al).values, 4),
                     u10=r(mon(u10_s).values, 2), v10=r(mon(v10_s).values, 2), wE=r(mon(wE_s).values, 3))
M_jja = float(M_off[M_off.index.month.isin(C.MUSIM["JJA"])].mean())
M_djf = float(M_off[M_off.index.month.isin(C.MUSIM["DJF"])].mean())
U10_jja = float(np.hypot(u10_s, v10_s)[u10_s.index.month.isin(C.MUSIM["JJA"])].mean())
# vektor transpor Ekman musiman untuk peta
vek = []
for s in ["JJA", "DJF"]:
    m = era.time.dt.month.isin(C.MUSIM[s])
    mxs, mys = Mx.where(m).mean("time"), My.where(m).mean("time")
    for a in range(len(eklat)):
        for b in range(len(eklon)):
            la_, lo_ = float(eklat[a]), float(eklon[b])
            if D["lat_min"] - 0.3 <= la_ <= D["lat_max"] + 0.1 and D["lon_min"] - 0.1 <= lo_ <= D["lon_max"] + 0.1:
                vek.append(dict(musim=s, lon=r(lo_, 3), lat=r(la_, 3), mx=r(float(mxs[a, b]), 3), my=r(float(mys[a, b]), 3)))

# ============================================================================ GLORYS
print("7) GLORYS (D6): N², MLD, phi, radius deformasi")
import gsw
gl = open_raw("glorys.nc").sel(time=slice(*C.PERIODE))
prof_out, phi_ser, mld_ser, c1_list = {}, {}, {}, []
for key in ["utara", "selatan", "linta"]:
    p = C.TITIK[key]
    g = gl.sel(lat=p["lat"], lon=p["lon"], method="nearest")
    z = g.depth.values
    pres = gsw.p_from_z(-z, p["lat"])
    TT, SS = g.thetao.values, g.so.values
    SA = gsw.SA_from_SP(SS, pres[None], p["lon"], p["lat"])
    CT = gsw.CT_from_pt(SA, TT)
    rho = gsw.rho(SA, CT, pres[None])
    N2, pmid = gsw.Nsquared(SA, CT, pres[None], p["lat"], axis=1)
    zmid = -gsw.z_from_p(pmid[0], p["lat"])
    # MLD: kedalaman T turun 0,5 °C dari permukaan
    mld = np.array([np.interp(TT[k, 0] - 0.5, TT[k][::-1], z[::-1]) for k in range(len(TT))])
    # phi di 200 m teratas (atau kolom air bila lebih dangkal)
    H = min(200.0, z.max())
    zz = np.linspace(0, H, 201)
    phi = []
    for k in range(len(TT)):
        rz = np.interp(zz, z, rho[k])
        rbar = np.trapezoid(rz, zz) / H
        phi.append(np.trapezoid((rbar - rz) * C.G * (-zz), zz) / H)
    # c1 WKB ~ (1/pi) * integral N dz ; R = c1/|f|
    Nn = np.sqrt(np.clip(N2, 0, None))
    c1 = np.trapezoid(Nn, zmid, axis=1) / np.pi
    tm = pd.DatetimeIndex(g.time.values)
    phi_ser[key] = pd.Series(phi, index=tm)
    mld_ser[key] = pd.Series(mld, index=tm)
    if key == "selatan":
        c1_list = c1
    sm = season_of(tm.month.values)
    prof_out[key] = dict(depth=r(z, 1), zmid=r(zmid, 1),
                         T={s: r(np.nanmean(TT[sm == s], 0), 2) for s in ["DJF", "JJA"]},
                         N2={s: r(np.nanmean(N2[sm == s], 0) * 1e4, 3) for s in ["DJF", "JJA"]})
c1_mean = float(np.nanmean(c1_list))
R_km = c1_mean / abs(coriolis(C.TITIK["selatan"]["lat"])) / 1000

# ============================================================================ zonasi
print("8) Zonasi (B4-b)")
anom_up = (sst_seas["JJA"] - sst_seas["DJF"])
iu = PT["utara"]
anom_up = anom_up - anom_up[iu]                 # buang pemanasan/pendinginan musiman regional
grad_ann = np.nanmean(np.stack([grad_seas[s] for s in C.MUSIM]), 0)
zona = np.full(LON.shape, 4.0)                  # 4 = berlapis
zona[(S_mean >= C.S_KRITIS) & (S_mean < C.S_KRITIS + 0.35)] = 2
zona[grad_ann >= np.nanquantile(grad_ann, 0.85)] = 2
zona[anom_up <= -0.8] = 3
zona[S_mean < C.S_KRITIS] = 1
zona[land] = np.nan
ZONA = {1: "Teraduk pasut", 2: "Zona front", 3: "Upwelling musim timur", 4: "Berlapis (hangat-jernih)"}
luas = {ZONA[k]: r(float(np.sum(zona == k) * dx_km * dy_km), 0) for k in ZONA}

# ============================================================================ uji klaim
print("9) Uji klaim & B3")
il, iu_, isl = PT["linta"], PT["utara"], PT["selatan"]
beda_djf = sst_seas["DJF"][il] - sst_seas["DJF"][iu_]
beda_jja = sst_seas["JJA"][il] - sst_seas["JJA"][iu_]
dingin_djf = (sst_seas["DJF"] - sst_seas["DJF"][iu_]) <= -0.5
frac_mix_djf = np.nansum(dingin_djf & ((zona == 1) | (zona == 2))) / max(1, np.nansum(dingin_djf))
pend_sel = (sst_seas["DJF"][isl] - sst_seas["JJA"][isl]) - (sst_seas["DJF"][iu_] - sst_seas["JJA"][iu_])
if C.PUTUSAN_KLAIM:
    putusan, otomatis = C.PUTUSAN_KLAIM, False
else:
    otomatis = True
    if beda_djf <= -0.5 and M_jja > 0.5:
        putusan = "BENAR SEBAGIAN"
    elif beda_djf > -0.5 and M_jja > 0.5:
        putusan = "BENAR"
    else:
        putusan = "SALAH"

def idn(x, d=2):
    """Angka berkoma desimal untuk kalimat berbahasa Indonesia."""
    return f"{x:.{d}f}".replace(".", ",")


# "teks" = versi ilmiah (bagian detail); "mudah_*" = versi untuk pembaca umum.
# Rumusan dipilih sesuai hasil (scripts/teks.py), supaya tidak ada klaim yang bertentangan dengan data.
import teks as TK
n_dingin = int(np.nansum(dingin_djf))
bukti = TK.bukti_klaim(M_djf, beda_djf, frac_mix_djf, n_dingin, M_jja, pend_sel, C.S_KRITIS)

ft = front_teori[key0]
b3 = [
    dict(kode="B3-1", topik="T3 Mixing", judul="Letak front Simpson–Hunter (h/U³)",
         rumus=r"$S = \log_{10}(h/U^3)$; front di $S = S_{krit}$", masukan=f"h: D8; U: D2 (<|u|³> 1 tahun); S_krit = {idn(C.S_KRITIS)} ({C.S_KRITIS_SUMBER})",
         hasil=ft["jarak_rata"], satuan="km dari ujung selat", catatan=TK.catatan_front(ft),
         prediksi_kunci="front_jarak_km"),
    dict(kode="B3-2", topik="T1 Pasut / T3", judul="Pergeseran front purnama–perbani (teori)",
         rumus=r"$h_{krit} \propto U^3$; geser $=$ jarak($S_{purnama}=S_{krit}$) $-$ jarak($S_{perbani}=S_{krit}$)",
         masukan=f"U purnama/perbani dari 10% hari teratas/terbawah indeks <|u|³>; rasio U = {idn(rasio_u)}, rasio U³ = {idn(rasio_u ** 3)}",
         hasil=ft["geser_km"], satuan="km", catatan="Positif = zona teraduk melebar saat purnama",
         prediksi_kunci="geser_front_km"),
    dict(kode="B3-3", topik="T4 Upwelling", judul="Transpor Ekman musim timur, pantai selatan Flores–Komodo",
         rumus=r"$M = \tau/(\rho|f|)$, $\tau = \rho_a C_D |U_{10}| U_{10}$; komponen menjauhi pantai",
         masukan=f"D7 harian, titik ({ps['lon']}° BT, {abs(ps['lat'])}° LS), ρₐ={C.RHO_AIR}, C_D={C.CD_ANGIN}, ρ={C.RHO_W}",
         hasil=r(M_jja, 2), satuan="m² s⁻¹ per m pantai", catatan=f"DJF: {idn(M_djf)} m² s⁻¹",
         prediksi_kunci="ekman_jja"),
    dict(kode="B3-4", topik="T3 Mixing", judul="Gradien SST lintas front, musim timur",
         rumus=r"$|\partial T/\partial s|$ maksimum sepanjang transek (°C/km), ambang $\geq %.2f$" % GRAD_MIN,
         masukan="D4 MUR harian, transek tegak lurus front",
         hasil=next(x["grad"] for x in tabel_grad if x["transek"] == ft["nama"] and x["musim"] == C.NAMA_MUSIM["JJA"]),
         satuan="°C km⁻¹", catatan="Tabel per musim di panel deret waktu", prediksi_kunci="grad_sst_jja"),
    dict(kode="Tambahan", topik="T4 Upwelling", judul="Radius deformasi baroklinik R",
         rumus=r"$R = c_1/|f|$, $c_1 \approx (1/\pi)\int N\,dz$", masukan="D6 GLORYS, titik selatan, rata-rata semua bulan",
         hasil=r(R_km, 0), satuan="km", catatan=f"c₁ = {idn(c1_mean)} m/s", prediksi_kunci="radius_R"),
]
pred_vs = []
for b in b3:
    p = C.PREDIKSI_H3.get(b["prediksi_kunci"])
    if p is None:
        continue
    hasil = b["hasil"]
    sel = (hasil - p["nilai"]) if hasil is not None else None
    pred_vs.append(dict(besaran=b["judul"], prediksi=p["nilai"], dasar=p["dasar"], hasil=hasil, satuan=p["satuan"],
                        selisih=r(sel, 3), selisih_persen=r(100 * sel / p["nilai"], 0) if sel is not None else None))
front_obs = float(np.nanmean(front_pos[key0]))
pred_vs.append(dict(besaran="Letak front teramati di SST (rata-rata semua hari)",
                    prediksi=C.PREDIKSI_H3["front_jarak_km"]["nilai"], dasar=C.PREDIKSI_H3["front_jarak_km"]["dasar"],
                    hasil=r(front_obs, 2), satuan="km",
                    selisih=r(front_obs - C.PREDIKSI_H3["front_jarak_km"]["nilai"], 2),
                    selisih_persen=r(100 * (front_obs - C.PREDIKSI_H3["front_jarak_km"]["nilai"]) / C.PREDIKSI_H3["front_jarak_km"]["nilai"], 0)))
pred_vs.append(dict(besaran="Pergeseran front purnama–perbani (teramati di SST, komposit)",
                    prediksi=C.PREDIKSI_H3["geser_front_km"]["nilai"], dasar=C.PREDIKSI_H3["geser_front_km"]["dasar"],
                    hasil=r(geser_obs, 2), satuan="km",
                    selisih=r(geser_obs - C.PREDIKSI_H3["geser_front_km"]["nilai"], 2),
                    selisih_persen=r(100 * (geser_obs - C.PREDIKSI_H3["geser_front_km"]["nilai"]) / C.PREDIKSI_H3["geser_front_km"]["nilai"], 0)))

# ============================================================================ tulis
print("10) Tulis JSON")
mode = "demo" if (C.MODE == "demo" or DEMO_FLAGS) else "real"
meta = {}
for dsd in C.DATASET:
    mf = ROOT / (dsd["berkas"].replace(".nc", ".meta.json"))
    meta[dsd["kode"]] = json.loads(mf.read_text()) if mf.exists() else {}
dump("manifest.json", dict(
    mode=mode, file_demo=DEMO_FLAGS, dibuat=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    kelompok=C.KELOMPOK, judul=C.JUDUL, repo=C.REPO_URL, periode=list(C.PERIODE), domain=C.DOMAIN,
    s_kritis=C.S_KRITIS, s_kritis_sumber=C.S_KRITIS_SUMBER, ambang_grad=GRAD_MIN, u3_sumber=u3_sumber,
    dataset=[dict(**d, versi=meta[d["kode"]].get("versi"), tgl_unduh=meta[d["kode"]].get("tgl_unduh")) for d in C.DATASET],
    tim=[dict(kode=a, nama=b, peran=c) for a, b, c in C.TIM],
    titik=[dict(key=k, **v) for k, v in C.TITIK.items()],
    transek=[dict(key=k, nama=v["nama"], awal=v["awal"], akhir=v["akhir"]) for k, v in C.TRANSEK.items()],
))

layers = {
    "depth": dict(label="Kedalaman (D8)", unit="m", cmap="deep", values=r(h, 0)),
    "S_mean": dict(label="log₁₀(h/U³) rata-rata", unit="log₁₀(m⁻² s³)", cmap="diverge", center=C.S_KRITIS, values=r(S_mean, 2)),
    "S_spring": dict(label="log₁₀(h/U³) purnama", unit="log₁₀(m⁻² s³)", cmap="diverge", center=C.S_KRITIS, values=r(S_spr, 2)),
    "S_neap": dict(label="log₁₀(h/U³) perbani", unit="log₁₀(m⁻² s³)", cmap="diverge", center=C.S_KRITIS, values=r(S_nep, 2)),
    "U_mean": dict(label="Amplitudo arus pasut U", unit="m s⁻¹", cmap="speed", values=r(U_mean, 2)),
    "zona": dict(label="Zonasi (B4-b)", unit="kategori", cmap="kategori", kategori=ZONA, values=r(zona, 0)),
}
for s in C.MUSIM:
    layers[f"sst_{s}"] = dict(label=f"SST {C.NAMA_MUSIM[s]}", unit="°C", cmap="thermal", values=r(sst_seas[s], 2))
    layers[f"grad_{s}"] = dict(label=f"|∇SST| {C.NAMA_MUSIM[s]}", unit="°C km⁻¹", cmap="grad", values=r(grad_seas[s], 3))
    layers[f"chl_{s}"] = dict(label=f"log₁₀ Klorofil-a {C.NAMA_MUSIM[s]}", unit="log₁₀(mg m⁻³)", cmap="algae", values=r(chl_seas[s], 2))
dump("grid.json", dict(lon=r(lon, 4), lat=r(lat, 4), res=C.GRID_RES, layers=layers, luas_zona_km2=luas))

feats = []
for S_, nm in [(S_mean, "rata-rata"), (S_spr, "purnama"), (S_nep, "perbani")]:
    feats += contour_geojson(lon, lat, S_, C.S_KRITIS, dict(kind="front_teori", fase=nm))
feats = DARAT + feats + front_pts + ell_feats
dump("features.geojson", {"type": "FeatureCollection", "features": feats})
dump("ekman_vectors.json", vek)

dump("series.json", dict(
    harian=dict(tanggal=[d.strftime("%Y-%m-%d") for d in times],
                u3_linta=r(u3.values, 4), u3_linta_low=r(u3_low.values, 4),
                front=r(fp.values, 2), front_low=r(fp_low.values, 2), front_res=r(fp_res.values, 2),
                sst_linta=r(sst_lin.values, 2), sst_linta_low=r(sst_lin_low.values, 2), sst_linta_res=r(sst_lin_res.values, 3),
                sst_utara=r(T[:, iu_[0], iu_[1]], 2), sst_selatan=r(T[:, isl[0], isl[1]], 2)),
    ekman_bulanan=ekman_bulanan,
    bulanan=dict(tanggal=[d.strftime("%Y-%m") for d in phi_ser["utara"].index],
                 phi_utara=r(phi_ser["utara"].values, 1), phi_selatan=r(phi_ser["selatan"].values, 1),
                 phi_linta=r(phi_ser["linta"].values, 1),
                 mld_utara=r(mld_ser["utara"].values, 1), mld_selatan=r(mld_ser["selatan"].values, 1)),
    profil=prof_out, tabel_grad=tabel_grad, harmonik=harm,
))
dump("spectral.json", dict(
    spektrum=dict(periode_front=r(per_fp, 2), psd_front=r(psd_fp, 4), periode_u3=r(per_u3, 2), psd_u3=r(psd_u3, 6),
                  puncak_periode=r(puncak_periode, 2)),
    lag=dict(lag=lags.tolist(), r=r(cc, 3), lag_terbaik=lag_best, r_terbaik=r(np.nanmax(cc), 3)),
    komposit=dict(fase_deg=r(np.degrees((bins[:-1] + bins[1:]) / 2), 0), front=r(komp_fp, 2), sst=r(komp_sst, 3),
                  u3=r(komp_u3, 4), geser_obs_km=r(geser_obs, 2)),
))
dump("analysis.json", dict(b3=b3, prediksi_vs_hasil=pred_vs, front_teori=front_teori,
                           klaim=dict(teks="Air dingin di selatan Komodo semata-mata berasal dari upwelling Samudra Hindia pada musim timur.",
                                      putusan=putusan, otomatis=otomatis, bukti=bukti)))

ip = PT["linta"]
dump("calculator.json", dict(
    s_kritis=C.S_KRITIS, cd=C.CD_ANGIN, rho_a=C.RHO_AIR, rho_w=C.RHO_W, c1=r(c1_mean, 2),
    preset=[
        dict(nama="Selat Linta · purnama", U=r(U_spr[ip], 2), h=r(h[ip], 0), U10=r(U10_jja, 1), lat=r(lat[ip[0]], 2)),
        dict(nama="Selat Linta · perbani", U=r(U_nep[ip], 2), h=r(h[ip], 0), U10=r(U10_jja, 1), lat=r(lat[ip[0]], 2)),
        dict(nama="Laut Flores (utara)", U=r(U_mean[iu_], 2), h=r(h[iu_], 0), U10=r(U10_jja, 1), lat=r(lat[iu_[0]], 2)),
        dict(nama="Pantai selatan · musim timur", U=r(U_mean[isl], 2), h=r(h[isl], 0), U10=r(U10_jja, 1), lat=r(ps["lat"], 2)),
    ],
    rasio_purnama_perbani=r(rasio_u, 2),
))

nilai = dict(u_linta_purnama=f"{U_spr[ip]:.1f}".replace(".", ","),
             beda_sst_djf=f"{abs(beda_djf):.1f}".replace(".", ","),
             pendinginan_selatan_jja=f"{pend_sel:.1f}".replace(".", ","),
             front_jarak_km=f"{front_obs:.0f}",
             geser_front_km=f"{geser_obs:.1f}".replace(".", ","),
             buffer_km=f"{front_obs + geser_obs / 2:.0f}")
nilai["r_front"] = f"{np.nanmax(cc):.2f}".replace(".", ",")
teks = TK.ringkasan(C.RINGKASAN_TEMPLAT, C.RINGKASAN_TEMPLAT_TAK_JELAS, beda_djf, nilai)
dump("summary.json", dict(teks=teks, jumlah_kata=len(teks.split()),
                          kartu=[dict(label="Putusan klaim", nilai=putusan),
                                 dict(label="Jarak front dari Selat Linta", nilai=f"{nilai['front_jarak_km']} km"),
                                 dict(label="Geser purnama–perbani (SST)", nilai=f"{nilai['geser_front_km']} km"),
                                 dict(label="Transpor Ekman musim timur", nilai=f"{M_jja:.1f} m²/s".replace(".", ","))]))
h8 = OUT / "h8.json"
if not h8.exists():
    dump("h8.json", dict(status="menunggu", skenario=None, jawaban=None))
print("Selesai. Mode:", mode)
