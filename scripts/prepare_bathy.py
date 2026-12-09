"""
D8 · Siapkan batimetri ke data_raw/bathy.nc (variabel 'elevation', negatif = laut, dim lat/lon).

Dua cara:
  A. Otomatis (default, cocok di Colab):  python scripts/prepare_bathy.py
     Mengunduh GEBCO_2026 global (zip ~4 GB, isi ~7 GB) dari CEDA ke folder sementara,
     memotong ke DOMAIN_UNDUH, lalu menghapus berkas besar. Butuh ruang disk ~12 GB.
  B. Berkas sendiri:  python scripts/prepare_bathy.py path/ke/berkas.nc   (atau .tif)
     Misalnya subset dari download.gebco.net, atau BATNAS (GeoTIFF, perlu rioxarray).
Opsi: --tmp /content/tmp_gebco  (folder sementara untuk cara A; jangan di Google Drive)
"""
import sys, json, shutil, zipfile, pathlib, datetime, urllib.request, argparse
import xarray as xr
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); import config as C
RAW = ROOT / "data_raw"; RAW.mkdir(exist_ok=True)
DU = C.DOMAIN_UNDUH
GEBCO_URL = "https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.zip?download=1"

ap = argparse.ArgumentParser()
ap.add_argument("berkas", nargs="?")
ap.add_argument("--tmp", default="/tmp/gebco")
arg = ap.parse_args()


def unduh_gebco(tmp):
    tmp = pathlib.Path(tmp); tmp.mkdir(parents=True, exist_ok=True)
    z = tmp / "GEBCO_2026.zip"
    if not z.exists():
        print("unduh GEBCO_2026 (~4 GB) ...")
        def prog(n, bs, tot):
            if n % 2000 == 0:
                print(f"  {n * bs / 1e9:.2f} / {tot / 1e9:.2f} GB", flush=True)
        urllib.request.urlretrieve(GEBCO_URL, z.with_suffix(".part"), prog)
        z.with_suffix(".part").replace(z)
    with zipfile.ZipFile(z) as zf:
        nc = [n for n in zf.namelist() if n.lower().endswith(".nc")]
        if not nc:
            raise SystemExit(f"Tidak ada .nc di dalam zip: {zf.namelist()[:10]}")
        print("ekstrak", nc[0]); zf.extract(nc[0], tmp)
    return tmp / nc[0], "GEBCO_2026 Grid (ice surface elevation), CEDA/BODC", tmp


hapus = None
if arg.berkas:
    src = pathlib.Path(arg.berkas)
    produk = "BATNAS (BIG)" if src.suffix.lower() in (".tif", ".tiff") else "GEBCO (subset pengguna)"
else:
    src, produk, hapus = unduh_gebco(arg.tmp)

if src.suffix.lower() in (".tif", ".tiff"):
    import rioxarray  # pip install rioxarray
    da = rioxarray.open_rasterio(src).squeeze(drop=True).rename({"x": "lon", "y": "lat"})
else:
    ds = xr.open_dataset(src)
    da = ds["elevation"] if "elevation" in ds else ds[[v for v in ds.data_vars][0]]
    da = da.rename({k: v for k, v in {"latitude": "lat", "longitude": "lon"}.items() if k in da.dims})
da = da.sortby("lat").sel(lat=slice(DU["lat_min"], DU["lat_max"]), lon=slice(DU["lon_min"], DU["lon_max"])).load()
da.astype("float32").to_dataset(name="elevation").to_netcdf(RAW / "bathy.nc")
(RAW / "bathy.meta.json").write_text(json.dumps(dict(mode="real", produk=produk, berkas=src.name,
    url=None if arg.berkas else GEBCO_URL, versi="GEBCO_2026" if not arg.berkas else "(isi)",
    tgl_unduh=datetime.date.today().isoformat()), indent=1))
print(f"tulis bathy.nc: {da.sizes['lat']}×{da.sizes['lon']} sel")
if hapus:
    shutil.rmtree(hapus, ignore_errors=True); print("berkas GEBCO global dihapus dari folder sementara")
print("selesai")
