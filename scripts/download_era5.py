"""
D7 · ERA5 angin 10 m (6-jam) via CDS API.
Prasyarat: akun CDS + setujui lisensi ERA5 di situsnya; pip install cdsapi.
Kredensial: ~/.cdsapirc, ATAU variabel lingkungan CDSAPI_URL (https://cds.climate.copernicus.eu/api)
dan CDSAPI_KEY (token pribadi) — di Colab diisi notebook dari Secrets.
Jalankan:  python scripts/download_era5.py   (process.py merata-ratakan ke harian)
Diunduh per tahun; tahun yang berkasnya sudah ada dilewati.
"""
import sys, json, pathlib, datetime
import cdsapi, xarray as xr
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); import config as C
RAW = ROOT / "data_raw"; RAW.mkdir(exist_ok=True)
DU = C.DOMAIN_UNDUH
c = cdsapi.Client()
parts = []
for y in range(int(C.PERIODE[0][:4]), int(C.PERIODE[1][:4]) + 1):
    f = RAW / f"era5_{y}.nc"
    if not f.exists():
        print("unduh ERA5", y, "(permintaan bisa mengantre beberapa menit di server CDS)")
        c.retrieve("reanalysis-era5-single-levels", {
            "product_type": ["reanalysis"],
            "variable": ["10m_u_component_of_wind", "10m_v_component_of_wind", "mean_sea_level_pressure"],
            "year": [str(y)], "month": [f"{m:02d}" for m in range(1, 13)],
            "day": [f"{d:02d}" for d in range(1, 32)], "time": ["00:00", "06:00", "12:00", "18:00"],
            "area": [DU["lat_max"], DU["lon_min"], DU["lat_min"], DU["lon_max"]],
            "data_format": "netcdf", "download_format": "unarchived"}, str(f))
    parts.append(f)
ds = xr.open_mfdataset(parts, combine="by_coords")
ds = ds.drop_vars([v for v in ("expver", "number") if v in ds.variables])
if "valid_time" in ds.dims:
    ds = ds.rename({"valid_time": "time"})
ds.to_netcdf(RAW / "era5.nc")
(RAW / "era5.meta.json").write_text(json.dumps(dict(
    mode="real", produk="reanalysis-era5-single-levels", versi="ERA5 (CDS)",
    tgl_unduh=datetime.date.today().isoformat()), indent=1))
print("selesai")
