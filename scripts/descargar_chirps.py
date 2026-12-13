"""Descarga CHIRPS v3 mensual (jun-sep) y lo muestrea en las estaciones CLICOM.
Uso (raíz del repo): python scripts/descargar_chirps.py 2022 2026
Requiere: pip install rasterio requests pandas"""
import os, sys, requests, numpy as np, pandas as pd, rasterio
ini, fin = (int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (2022, 2026)
URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/chirps-v3.0.{a}.{m:02d}.tif"
est = pd.read_csv("processed/dataset_temporal_morelos.csv").groupby("clave")[["lat", "lon"]].first()
os.makedirs("/tmp/chirps", exist_ok=True)
filas = []
for a in range(ini, fin + 1):
    for m in [6, 7, 8, 9]:
        ruta = f"/tmp/chirps/{a}_{m:02d}.tif"
        if not os.path.exists(ruta):
            r = requests.get(URL.format(a=a, m=m), timeout=300)
            if r.status_code != 200:
                print(f"{a}-{m:02d}: no disponible ({r.status_code})"); continue
            open(ruta, "wb").write(r.content)
        with rasterio.open(ruta) as tif:
            for clave, (v,) in zip(est.index, tif.sample(zip(est.lon, est.lat))):
                filas.append({"clave": clave, "anio": a, "mes": m, "chirps": float(v) if v >= 0 else np.nan})
        print(f"{a}-{m:02d} listo")
pd.DataFrame(filas).to_csv("raw/chirps_v3/chirps_estaciones_2022_2026.csv", index=False)
