"""
Construye processed/dataset_temporal_morelos.csv y processed/municipio_estaciones.csv
a partir de los datos crudos de raw/ (CLICOM de CONAGUA y ONI/RONI de NOAA).

Uso (desde la raíz del repo):
    python scripts/construir_dataset.py
"""
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
RAW = RAIZ / "raw"
OUT = RAIZ / "processed"
ANIOS = range(1955, 2026)
MESES = [(3, "p_mar"), (4, "p_abr"), (5, "p_may"), (6, "p_jun"), (7, "p_jul"), (8, "p_ago"), (9, "p_sep")]
JJAS = ["p_jun", "p_jul", "p_ago", "p_sep"]

# Coordenadas aproximadas de la cabecera, solo para municipios sin estación propia
CABECERAS = {"COATETELCO": (18.729, -99.326), "EMILIANO ZAPATA": (18.842, -99.183)}
MIN_TEMPORADAS_MUNICIPIO = 15   # si sus estaciones suman menos, se agregan vecinas
MIN_TEMPORADAS_VECINA = 20      # una vecina debe tener al menos esto
MAX_KM_VECINA = 25


def norm(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper().strip()


def leer_estacion(ruta):
    """Ficha de la estación y datos diarios (lluvia y temperatura máxima)."""
    lineas = ruta.read_text(encoding="utf-8", errors="replace").splitlines()
    ficha = {}
    for l in lineas[:25]:
        if ":" in l:
            k, v = l.split(":", 1)
            ficha[k.strip()] = v.strip()
    filas = [l.split("\t")[:5] for l in lineas if re.match(r"^\d{4}-\d{2}-\d{2}", l)]
    t = pd.DataFrame(filas, columns=["fecha", "p", "evap", "tmax", "tmin"])
    t["fecha"] = pd.to_datetime(t["fecha"])
    for c in ["p", "tmax"]:
        t[c] = pd.to_numeric(t[c], errors="coerce")          # "NULO" -> NaN
    t.loc[~t["p"].between(0, 400), "p"] = np.nan              # límites físicos
    t.loc[~t["tmax"].between(0, 45), "tmax"] = np.nan
    meta = dict(
        clave=int(ruta.stem[3:]),
        estacion=ficha["NOMBRE"],
        municipio=ficha["MUNICIPIO"],
        lat=float(ficha["LATITUD"].split()[0]),
        lon=float(ficha["LONGITUD"].split()[0]),
        altitud_m=pd.to_numeric(ficha["ALTITUD"].split()[0], errors="coerce"),
    )
    return meta, t.set_index("fecha")


def lluvia_mensual(p, anio, mes):
    """Suma del mes; NaN si falta más del 20% de los días."""
    x = p[(p.index.year == anio) & (p.index.month == mes)]
    dias = pd.Timestamp(anio, mes, 1).days_in_month
    return x.sum() if x.notna().sum() >= 0.8 * dias else np.nan


def racha_seca(valores):
    """Máximo de días seguidos con menos de 1 mm."""
    maximo = actual = 0
    for v in valores:
        actual = actual + 1 if (not np.isnan(v) and v < 1) else 0
        maximo = max(maximo, actual)
    return maximo


def inicio_lluvias(p, anio):
    """Día del año en que 3 días seguidos suman 25 mm o más (desde el 15 de mayo)."""
    acum = p[f"{anio}-05-15":f"{anio}-09-30"].fillna(0).rolling(3).sum()
    dias = acum[acum >= 25]
    return dias.index[0].day_of_year if len(dias) else np.nan

def leer_enso(ruta):
    o = pd.read_csv(ruta, sep=r"\s+")
    o.columns = [c.upper() for c in o.columns]
    return o.set_index(["SEAS", "YR"])["ANOM"]


def construir_dataset():
    oni = leer_enso(RAW / "noaa_enso" / "oni.ascii.txt")
    roni = leer_enso(RAW / "noaa_enso" / "RONI.ascii.txt")
    filas = []
    for ruta in sorted((RAW / "clicom_diarios").glob("dia*.txt")):
        meta, t = leer_estacion(ruta)
        for anio in ANIOS:
            mam = t["p"][f"{anio}-03-01":f"{anio}-05-31"]
            jj = t["p"][f"{anio}-06-01":f"{anio}-09-30"]
            if jj.notna().sum() == 0 and mam.notna().sum() == 0:
                continue
            r = dict(meta, anio=anio,
                     comp_mar_may=round(mam.notna().sum() / 92, 3),
                     comp_jjas=round(jj.notna().sum() / 122, 3))
            for mes, col in MESES:
                r[col] = lluvia_mensual(t["p"], anio, mes)
            r["tmax_may"] = t["tmax"][f"{anio}-05-01":f"{anio}-05-31"].mean()
            for s, col in [("DJF", "djf"), ("FMA", "fma"), ("MAM", "mam"), ("JJA", "jja_obs")]:
                r["oni_" + col] = oni.get((s, anio), np.nan)
                r["roni_" + col] = roni.get((s, anio), np.nan)
            r["p_jjas"] = sum(r[c] for c in JJAS)
            r["inicio_doy"] = inicio_lluvias(t["p"], anio)
            r["racha_seca_max"] = racha_seca(jj.values)
            r["dias_lluvia_jjas"] = (jj >= 1).sum()
            r["tmax_jjas"] = t["tmax"][f"{anio}-06-01":f"{anio}-09-30"].mean()
            r["mes_cero_jjas"] = int(any(r[c] == 0 for c in JJAS))
            filas.append(r)
    d = pd.DataFrame(filas)
    for c in ["inicio_doy", "racha_seca_max", "dias_lluvia_jjas"]:
        d.loc[d["p_jjas"].isna(), c] = np.nan

    d["calidad_ok"] = ((d["comp_jjas"] >= 0.9) & (d["comp_mar_may"] >= 0.8)
                       & (d["mes_cero_jjas"] == 0) & d["p_jjas"].notna()).astype(int)

    # Climatología de cada estación sin contar el propio año (evita fuga de información)
    valida = d["p_jjas"].notna() & (d["mes_cero_jjas"] == 0)
    tot = d[valida].groupby("clave")["p_jjas"].agg(["sum", "count"])
    d = d.join(tot, on="clave")
    d["clim_jjas_loo"] = np.where(valida, (d["sum"] - d["p_jjas"]) / (d["count"] - 1), d["sum"] / d["count"])
    d.loc[d["count"] < 2, "clim_jjas_loo"] = np.nan
    d = d.drop(columns=["sum", "count"])

    d["anom_jjas_pct"] = (100 * (d["p_jjas"] / d["clim_jjas_loo"] - 1)).round(1)
    d["temporal_seco"] = (d["anom_jjas_pct"] <= -15).astype(float).where(d["anom_jjas_pct"].notna())
    q = d[valida].groupby("clave")["p_jjas"].quantile([1 / 3, 2 / 3]).unstack()
    d = d.join(q, on="clave")
    d["tercil_jjas"] = np.select([d["p_jjas"] <= d[1 / 3], d["p_jjas"] <= d[2 / 3]], ["seco", "normal"], "lluvioso")
    d.loc[d["p_jjas"].isna(), "tercil_jjas"] = np.nan
    d = d.drop(columns=[1 / 3, 2 / 3])

    # Clave INEGI del municipio (tomada del SIAP)
    siap = pd.read_csv(OUT / "siap_morelos_temporal_pv.csv")
    cv = siap.assign(k=siap["municipio"].map(norm)).drop_duplicates("k").set_index("k")["cvegeo"]
    d["cvegeo"] = d["municipio"].map(norm).map(cv).astype("Int64")
    faltan = d.loc[d["cvegeo"].isna(), "municipio"].unique()
    assert len(faltan) == 0, f"Municipios sin clave INEGI: {faltan}"
    return d, siap


def construir_mapa(d, siap):
    """Qué estaciones usa cada municipio: propias y, si no alcanzan, las vecinas más cercanas."""
    buenas = d[d["calidad_ok"] == 1]
    est = d.groupby("clave").agg(estacion=("estacion", "first"), cvegeo=("cvegeo", "first"),
                                 lat=("lat", "first"), lon=("lon", "first"))
    est["temporadas"] = buenas.groupby("clave").size().reindex(est.index).fillna(0).astype(int)
    nombres = d.groupby("cvegeo")["municipio"].first()
    munis = siap.drop_duplicates("cvegeo")[["cvegeo", "municipio"]]

    filas = []
    for _, m in munis.sort_values("cvegeo").iterrows():
        c = m["cvegeo"]
        nombre = nombres.get(c, norm(m["municipio"]))
        propias = est[(est["cvegeo"] == c) & (est["temporadas"] > 0)]
        if len(propias):
            lat, lon = propias["lat"].mean(), propias["lon"].mean()
        else:
            lat, lon = CABECERAS[norm(m["municipio"])]
        for clave, e in propias.iterrows():
            filas.append(dict(cvegeo=c, municipio=nombre, clave=clave, estacion=e["estacion"],
                              distancia_km=0.0, tipo="propia", temporadas=e["temporadas"]))
        total, n_vecinas = propias["temporadas"].sum(), 0
        if total < MIN_TEMPORADAS_MUNICIPIO:
            otras = est[(est["cvegeo"] != c) & (est["temporadas"] >= MIN_TEMPORADAS_VECINA)].copy()
            otras["km"] = np.hypot((otras["lat"] - lat) * 111, (otras["lon"] - lon) * 105)
            for clave, e in otras.sort_values("km").head(3).iterrows():
                if e["km"] > MAX_KM_VECINA:
                    break
                filas.append(dict(cvegeo=c, municipio=nombre, clave=clave, estacion=e["estacion"],
                                  distancia_km=round(e["km"], 1), tipo="vecina", temporadas=e["temporadas"]))
                total += e["temporadas"]
                n_vecinas += 1
                if total >= MIN_TEMPORADAS_MUNICIPIO and n_vecinas >= 2:
                    break
    return pd.DataFrame(filas)


if __name__ == "__main__":
    d, siap = construir_dataset()
    columnas = ["clave", "estacion", "municipio", "cvegeo", "lat", "lon", "altitud_m", "anio",
                "comp_mar_may", "comp_jjas", "calidad_ok", "mes_cero_jjas",
                "p_mar", "p_abr", "p_may", "tmax_may",
                "oni_djf", "oni_fma", "oni_mam", "roni_djf", "roni_fma", "roni_mam",
                "clim_jjas_loo", "oni_jja_obs", "roni_jja_obs",
                "p_jun", "p_jul", "p_ago", "p_sep", "p_jjas", "anom_jjas_pct", "temporal_seco", "tercil_jjas",
                "inicio_doy", "racha_seca_max", "dias_lluvia_jjas", "tmax_jjas"]
    d[columnas].to_csv(OUT / "dataset_temporal_morelos.csv", index=False)
    mapa = construir_mapa(d, siap)
    mapa.to_csv(OUT / "municipio_estaciones.csv", index=False)
    print(f"dataset_temporal_morelos.csv: {len(d)} filas, {d['clave'].nunique()} estaciones, "
          f"{d['calidad_ok'].sum()} temporadas buenas")
    print(f"municipio_estaciones.csv: {mapa['cvegeo'].nunique()} municipios, "
          f"{(mapa['tipo'] == 'vecina').sum()} estaciones vecinas asignadas")