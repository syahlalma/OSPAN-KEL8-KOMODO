"""
MODE DEMO: membuat data MENTAH SINTETIS dengan format yang sama seperti data asli,
supaya seluruh pipeline (process.py) dan dashboard bisa diuji sebelum data asli
selesai diunduh.

!!! Data ini BUKAN observasi. Jangan dipakai untuk kesimpulan atau dikumpulkan. !!!
Garis pantai memakai global-land-mask (nyata); batimetri, arus, SST, klorofil,
angin, dan profil dibangkitkan dari rumus sederhana + derau.

Jalankan:  python scripts/make_demo_raw.py
"""
import sys, json, pathlib
import numpy as np
import pandas as pd
import xarray as xr
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config as C

RAW = ROOT / "data_raw"
RAW.mkdir(exist_ok=True)
rng = np.random.default_rng(8)

D = C.DOMAIN
lon = np.round(np.arange(D["lon_min"], D["lon_max"] + 1e-9, C.GRID_RES), 4)
lat = np.round(np.arange(D["lat_min"], D["lat_max"] + 1e-9, C.GRID_RES), 4)
LON, LAT = np.meshgrid(lon, lat)


def land_mask(lon2d, lat2d, res):
    from global_land_mask import globe
    sub = np.zeros_like(lon2d, dtype=float)
    offs = [-res / 3, 0, res / 3]
    for dy in offs:
        for dx in offs:
            sub += globe.is_land(lat2d + dy, lon2d + dx)
    return sub >= 5


land = land_mask(LON, LAT, C.GRID_RES)
dy_km = 111.32 * C.GRID_RES
dx_km = 111.32 * np.cos(np.deg2rad(-8.5)) * C.GRID_RES
d_km = ndimage.distance_transform_edt(~land, sampling=(dy_km, dx_km))

# ---------------- Batimetri (gaya GEBCO: elevation, negatif = laut) -----------
cap = np.where(LAT > -8.45, 1500.0, 3000.0)
h = np.minimum(8.0 + 20.0 * d_km, cap)
# batimetri ditulis pada resolusi halus (0,005°) agar garis pantai di peta realistis
fr = 0.005
flon = np.round(np.arange(D["lon_min"] - 0.05, D["lon_max"] + 0.05 + 1e-9, fr), 4)
flat = np.round(np.arange(D["lat_min"] - 0.05, D["lat_max"] + 0.05 + 1e-9, fr), 4)
FLON, FLAT = np.meshgrid(flon, flat)
from global_land_mask import globe
fland = globe.is_land(FLAT, FLON)
fd = ndimage.distance_transform_edt(~fland, sampling=(111.32 * fr, 111.32 * np.cos(np.deg2rad(-8.5)) * fr))
fh = np.minimum(8.0 + 20.0 * fd, np.where(FLAT > -8.45, 1500.0, 3000.0))
elev = np.where(fland, 50.0, -fh)
xr.Dataset({"elevation": (("lat", "lon"), elev.astype("float32"))},
           coords={"lat": flat, "lon": flon},
           attrs={"title": "DEMO batimetri sintetis", "demo": 1}).to_netcdf(RAW / "bathy.nc")

# ---------------- Konstanta pasut (format keluaran download_tide_constants.py) --
def bump(lo, la, L):
    r = np.hypot((LON - lo) * 111.32 * np.cos(np.deg2rad(la)), (LAT - la) * 111.32)
    return np.exp(-(r / L) ** 2)

Um2 = 0.12 + 1.10 * bump(119.60, -8.60, 10) + 0.80 * bump(119.26, -8.56, 14) + 0.70 * bump(119.80, -8.68, 6)
ratio = {"M2": 1.0, "S2": 0.42, "N2": 0.19, "K2": 0.11, "K1": 0.38, "O1": 0.27}
phase0 = {"M2": 40, "S2": 85, "N2": 20, "K2": 80, "K1": 150, "O1": 130}
consts = list(C.KONSTITUEN)
u_amp = np.stack([0.25 * ratio[c] * Um2 for c in consts])
v_amp = np.stack([1.00 * ratio[c] * Um2 for c in consts])
grad = (LON - 119.6) * 15 + (LAT + 8.6) * 10
v_ph = np.stack([(phase0[c] + grad) % 360 for c in consts])
u_ph = (v_ph + 25) % 360
for a in (u_amp, v_amp):
    a[:, land] = np.nan
xr.Dataset(
    {"u_amp": (("constituent", "lat", "lon"), u_amp.astype("float32")),
     "u_ph": (("constituent", "lat", "lon"), u_ph.astype("float32")),
     "v_amp": (("constituent", "lat", "lon"), v_amp.astype("float32")),
     "v_ph": (("constituent", "lat", "lon"), v_ph.astype("float32"))},
    coords={"constituent": consts, "lat": lat, "lon": lon},
    attrs={"title": "DEMO konstanta arus pasut sintetis (m/s, derajat)", "demo": 1},
).to_netcdf(RAW / "tide_constants.nc")

# ---------------- Waktu harian ------------------------------------------------
t = pd.date_range(*C.PERIODE, freq="D")
days = np.arange(len(t), dtype=float)
doy = t.dayofyear.values.astype(float)
w_timur = np.exp(-((doy - 205) / 42.0) ** 2)                     # musim timur
w_barat = np.exp(-((((doy + 182) % 365) - 182 - 15) / 40.0) ** 2)  # musim barat

# siklus purnama–perbani (M2–S2 ~14,77 h) + K1–O1 (13,66 h)
env = (1 + 0.42 * np.cos(2 * np.pi * days / 14.765)) * (1 + 0.12 * np.cos(2 * np.pi * days / 13.661 + 1.0))
env_lag = np.roll(env, 2)  # kolom air butuh ~2 hari untuk merespons

# ---------------- SST harian (gaya MUR: analysed_sst, Kelvin) ------------------
T_bg = 28.8 + 1.0 * np.cos(2 * np.pi * (doy - 95) / 365.0)
Hh = np.where(land, np.nan, h)
S_t = np.log10(Hh[None] / (Um2[None] * env_lag[:, None, None]) ** 3)
frac_mix = 1.0 / (1.0 + np.exp((S_t - C.S_KRITIS) / 0.12))
selatan = 1.0 / (1.0 + np.exp((LAT + 8.74) / 0.04))
upw = w_timur[:, None, None] * selatan[None] * (0.55 + 0.45 * np.exp(-d_km / 25.0))[None]
noise_big = ndimage.gaussian_filter(rng.normal(0, 1, (len(t), *LON.shape)), (3, 6, 6)) * 4.0
sst = (T_bg[:, None, None] - 1.8 * frac_mix - 2.4 * upw + 0.18 * noise_big
       + rng.normal(0, 0.04, (len(t), *LON.shape)))
sst[:, land] = np.nan
xr.Dataset({"analysed_sst": (("time", "lat", "lon"), (sst + 273.15).astype("float32"))},
           coords={"time": t, "lat": lat, "lon": lon},
           attrs={"title": "DEMO SST sintetis (format MUR)", "demo": 1}).to_netcdf(RAW / "sst_mur.nc")

# ---------------- Klorofil (gaya CMEMS: CHL, mg m-3) ---------------------------
logchl = -0.75 + 0.45 * frac_mix + 0.85 * upw + 0.08 * noise_big + rng.normal(0, 0.05, sst.shape)
chl = 10 ** logchl
chl[:, land] = np.nan
xr.Dataset({"CHL": (("time", "latitude", "longitude"), chl.astype("float32"))},
           coords={"time": t, "latitude": lat, "longitude": lon},
           attrs={"title": "DEMO klorofil sintetis", "demo": 1}).to_netcdf(RAW / "chl.nc")

# ---------------- ERA5 harian (u10, v10; dimensi valid_time seperti CDS baru) ---
DU = C.DOMAIN_UNDUH
elon = np.arange(DU["lon_min"], DU["lon_max"] + 1e-9, 0.25)
elat = np.arange(DU["lat_max"], DU["lat_min"] - 1e-9, -0.25)   # ERA5: lintang menurun
ELON, ELAT = np.meshgrid(elon, elat)
amp = 1 + 0.06 * (-8.9 - ELAT)
nz = ndimage.gaussian_filter1d(rng.normal(0, 1.6, (len(t), 2)), 2, axis=0)
u10 = (-6.6 * w_timur + 3.6 * w_barat - 0.8)[:, None, None] * amp[None] + nz[:, 0, None, None]
v10 = (3.3 * w_timur - 2.2 * w_barat + 0.4)[:, None, None] * amp[None] + nz[:, 1, None, None]
xr.Dataset({"u10": (("valid_time", "latitude", "longitude"), u10.astype("float32")),
            "v10": (("valid_time", "latitude", "longitude"), v10.astype("float32"))},
           coords={"valid_time": t, "latitude": elat, "longitude": elon},
           attrs={"title": "DEMO angin sintetis (format ERA5)", "demo": 1}).to_netcdf(RAW / "era5.nc")

# ---------------- GLORYS bulanan (thetao, so) ----------------------------------
tm = pd.date_range(C.PERIODE[0], C.PERIODE[1], freq="MS")
glon = np.round(np.arange(DU["lon_min"], DU["lon_max"] + 1e-9, 1 / 12), 4)
glat = np.round(np.arange(DU["lat_min"], DU["lat_max"] + 1e-9, 1 / 12), 4)
GLON, GLAT = np.meshgrid(glon, glat)
depth = np.array([0.5, 2.6, 5.1, 8.0, 11.4, 15.8, 21.6, 29.4, 40.3, 55.8, 77.9,
                  109.7, 155.9, 222.5, 318.1, 453.9])
mdoy = tm.dayofyear.values.astype(float) + 14
wt_m = np.exp(-((mdoy - 205) / 42.0) ** 2)
Ts = 28.8 + 1.0 * np.cos(2 * np.pi * (mdoy - 95) / 365.0)
sel_g = 1.0 / (1.0 + np.exp((GLAT + 8.74) / 0.06))
Ts3 = Ts[:, None, None] - 1.6 * wt_m[:, None, None] * sel_g[None]
mld = 45 - 25 * wt_m[:, None, None] * sel_g[None] + 8 * np.cos(2 * np.pi * mdoy / 365)[:, None, None]
Tdeep = 10.0
z = depth[None, :, None, None]
th = np.where(z <= mld[:, None], Ts3[:, None],
              Tdeep + (Ts3[:, None] - Tdeep) * np.exp(-(z - mld[:, None]) / 140.0))
so = 34.0 + 0.6 * (1 - np.exp(-z / 150.0)) + 0 * th
xr.Dataset({"thetao": (("time", "depth", "latitude", "longitude"), th.astype("float32")),
            "so": (("time", "depth", "latitude", "longitude"), so.astype("float32"))},
           coords={"time": tm, "depth": depth, "latitude": glat, "longitude": glon},
           attrs={"title": "DEMO profil sintetis (format GLORYS12, tanpa pasut)", "demo": 1}).to_netcdf(RAW / "glorys.nc")

# ---------------- Prediksi arus per jam di titik (format keluaran pyTMD) -------
th_ = pd.date_range(C.PERIODE[0], pd.Timestamp(C.PERIODE[1]) + pd.Timedelta(hours=23), freq="h")
ts_ = (th_ - th_[0]).total_seconds().values
om = {c: 2 * np.pi / (C.KONSTITUEN[c] * 3600.0) for c in consts}
U_pts, V_pts = [], []
for key, p in C.TITIK.items():
    i = int(np.argmin(np.abs(lat - p["lat"]))); j = int(np.argmin(np.abs(lon - p["lon"])))
    A = float(Um2[i, j])
    vv = sum(ratio[c] * A * np.cos(om[c] * ts_ + (1.0 if c == "K1" else 0.0)) for c in consts)
    U_pts.append(0.25 * vv); V_pts.append(vv)
xr.Dataset({"u": (("point", "time"), np.array(U_pts, "float32")),
            "v": (("point", "time"), np.array(V_pts, "float32"))},
           coords={"point": list(C.TITIK), "time": th_},
           attrs={"title": "DEMO prediksi arus pasut per jam di titik", "demo": 1}).to_netcdf(RAW / "tide_points.nc")

for k in ["bathy", "tide_constants", "sst_mur", "chl", "era5", "glorys"]:
    (RAW / f"{k}.meta.json").write_text(json.dumps(
        {"mode": "demo", "versi": "sintetis", "tgl_unduh": pd.Timestamp.now().strftime("%Y-%m-%d")}, indent=1))
print("Data mentah DEMO ditulis ke", RAW)
