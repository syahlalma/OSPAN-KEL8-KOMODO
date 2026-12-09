"""
Cek rentang waktu semua dataset Copernicus Marine terhadap PERIODE di config.py, sebelum mengunduh.
Jalankan:  python scripts/cek_ketersediaan.py
"""
import sys, pathlib
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import config as C
from cmems_util import buka, rentang

CEK = [
    ("D2 SMOC pasut", "cmems_mod_glo_phy_anfc_merged-uv_PT1H-i", ["utide", "vtide"], None),
    ("D5 klorofil MY", "cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km_P1D", ["CHL"], None),
    ("D5 klorofil NRT", "cmems_obs-oc_glo_bgc-plankton_nrt_l4-gapfree-multi-4km_P1D", ["CHL"], None),
    ("D6 GLORYS my", "cmems_mod_glo_phy_my_0.083deg_P1M-m", ["thetao"], (0.5, 1)),
    ("D6 GLORYS myint", "cmems_mod_glo_phy_myint_0.083deg_P1M-m", ["thetao"], (0.5, 1)),
]
p0, p1 = pd.Timestamp(C.PERIODE[0]), pd.Timestamp(C.PERIODE[1])
print(f"PERIODE: {p0:%Y-%m-%d} s.d. {p1:%Y-%m-%d}\n")
for nama, did, var, dep in CEK:
    try:
        a, b = rentang(buka(did, var, C.DOMAIN, dep))
    except Exception as e:
        print(f"{nama:18s} GAGAL DIBUKA: {str(e)[:150]}"); continue
    if a <= p0 and b >= p1:
        st = "lengkap"
    elif b < p0 or a > p1:
        st = "TIDAK ADA di periode"
    else:
        st = f"sebagian ({max(a, p0):%Y-%m-%d} s.d. {min(b, p1):%Y-%m-%d})"
    print(f"{nama:18s} {a:%Y-%m-%d} s.d. {b:%Y-%m-%d}  ->  {st}")
print("\nMUR (ERDDAP) dan ERA5 (CDS) tersedia sampai beberapa hari terakhir; tidak dicek di sini.")
