"""
Pembantu Copernicus Marine (dipakai download_cmems.py, download_tide_smoc.py, cek_ketersediaan.py).

Kredensial dibaca otomatis oleh copernicusmarine dari variabel lingkungan
COPERNICUSMARINE_SERVICE_USERNAME dan COPERNICUSMARINE_SERVICE_PASSWORD
(di Colab diisi dari Secrets oleh notebook), atau dari `copernicusmarine login`.
"""
import pandas as pd


def buka(dataset_id, variables, dom, depth=None, pad=0.1):
    """Buka dataset secara malas (belum diunduh) untuk domain tertentu, seluruh rentang waktunya."""
    import copernicusmarine as cm
    kw = dict(dataset_id=dataset_id, variables=list(variables),
              minimum_longitude=dom["lon_min"] - pad, maximum_longitude=dom["lon_max"] + pad,
              minimum_latitude=dom["lat_min"] - pad, maximum_latitude=dom["lat_max"] + pad)
    if depth:
        kw.update(minimum_depth=depth[0], maximum_depth=depth[1])
    ds = cm.open_dataset(**kw)
    ren = {a: b for a, b in [("latitude", "lat"), ("longitude", "lon")] if a in ds.coords}
    return ds.rename(ren)


def rentang(ds):
    t = pd.DatetimeIndex(ds["time"].values)
    return t.min(), t.max()


def potong(ds, periode):
    """Ambil irisan waktu di dalam periode; kembalikan (ds_irisan, awal, akhir) atau (None, ...) bila kosong."""
    t0, t1 = pd.Timestamp(periode[0]), pd.Timestamp(periode[1]) + pd.Timedelta(hours=23, minutes=59)
    sub = ds.sel(time=slice(t0, t1))
    if sub.sizes.get("time", 0) == 0:
        return None, None, None
    t = pd.DatetimeIndex(sub["time"].values)
    return sub, t.min(), t.max()
