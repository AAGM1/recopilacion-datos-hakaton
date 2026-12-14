"""Construye data/suelo_temporal_morelos.csv (una fila por municipio de Morelos).

Fuentes:
  - INEGI Edafología 1:250,000 Serie II, continuo nacional (sin .prj; Lambert ITRF92 = EPSG:6362)
  - INEGI Uso de Suelo y Vegetación Serie VIII (máscara: Tipages == "Temporal")
  - INEGI Marco Geoestadístico 2025 (límites municipales)

Uso:
  python construir_suelo.py RUTA_EDAFOLOGIA_SHP RUTA_REPO_DATOS SALIDA_CSV

El suelo NO modifica la probabilidad del modelo: en las pruebas fuera de muestra
contra el SIAP no mejoró la predicción. Estas columnas son informativas.
"""
import sys

import geopandas as gpd
import pandas as pd

EDAF, REPO, SALIDA = sys.argv[1:4]
USV = f"{REPO}/raw/cartografia/inegi_usv_serie_viii/conjunto_de_datos/usv250s8_morelos.shp"
MUN = f"{REPO}/raw/cartografia/inegi_marco_geoestadistico_2025/17mun.shp"

UMBRAL_PREDOMINIO = 50      # % elegido dentro de cada pliegue de validación cruzada (maíz: 33 de 34); no mejora la predicción
MIN_HA_TEMPORAL = 10        # debajo de esto se usa el municipio completo (Jiutepec)
PESOS = {1: [1.0], 2: [0.7, 0.3], 3: [0.6, 0.25, 0.15]}   # dominante >=60%, secundario >=20%, terciario <=20%
SOMERO_CALIF = {"Lítico", "Epiléptico", "Paralítico"}   # roca a <=50 cm (WRB); Endoléptico = 50-100 cm, no cuenta

# --- Cartografía (todo en la Albers de igual área de la Serie VIII para medir superficies)
usv = gpd.read_file(USV)
crs_area = usv.crs
mun = gpd.read_file(MUN).to_crs(crs_area)[["CVEGEO", "NOMGEO", "geometry"]]
mun["CVEGEO"] = mun["CVEGEO"].astype(str).str.zfill(5)

usv["geometry"] = usv.geometry.make_valid()          # 1 polígono TA con autointersección
temporal = usv[usv["Tipages"] == "Temporal"]
temporal = gpd.GeoDataFrame(geometry=[temporal.union_all()], crs=crs_area)

caja = tuple(mun.to_crs(6362).total_bounds)
edaf = gpd.read_file(EDAF, bbox=caja, encoding="latin1").set_crs(6362, allow_override=True).to_crs(crs_area)
edaf = edaf[edaf["TIP_INFO"] == "UNIDAD EDAFOLOGICA"]     # fuera agua, zona urbana, etc.
edaf["geometry"] = edaf.geometry.make_valid()

edaf_mun = gpd.overlay(edaf, mun, how="intersection", keep_geom_type=True)
edaf_tem = gpd.overlay(edaf_mun, temporal, how="intersection", keep_geom_type=True)
for g in (edaf_mun, edaf_tem):
    g["ha"] = g.area / 1e4


def componentes(df):
    """Reparte cada polígono entre sus suelos (dominante, secundario, terciario)."""
    filas = []
    for _, r in df.iterrows():
        suelos = [(r[f"GRUPO{i}"], r[f"N_G{i}"], r[f"N_CS_G{i}"], r[f"N_CP_G{i}"]) for i in (1, 2, 3)]
        suelos = [s for s in suelos if s[0] not in ("N", None)]
        for i, (cod, nombre, cs, cp) in enumerate(suelos):
            if cod in ("LP", "DU") or cs in SOMERO_CALIF or cp in SOMERO_CALIF:
                clase = "somero"
            elif cod in ("AR", "RG") or (i == 0 and r["TEXTURA"] == "GRUESA"):
                clase = "grueso"
            else:
                clase = "otro"
            filas.append((r["CVEGEO"], nombre.title(), clase, r["ha"] * PESOS[len(suelos)][i]))
    return pd.DataFrame(filas, columns=["cvegeo", "suelo", "clase", "ha"])


def resumen(df):
    comp = componentes(df)
    tot = comp.groupby("cvegeo").ha.sum()
    out = pd.DataFrame(index=tot.index)
    # Suelos principales
    top = (comp.groupby(["cvegeo", "suelo"]).ha.sum().div(tot, level="cvegeo") * 100).reset_index(name="pct")
    top = top.sort_values(["cvegeo", "pct"], ascending=[True, False]).groupby("cvegeo").head(3)
    top["n"] = top.groupby("cvegeo").cumcount() + 1
    for n in (1, 2, 3):
        t = top[top.n == n].set_index("cvegeo")
        out[f"suelo_{n}"] = t.suelo
        out[f"pct_suelo_{n}"] = t.pct
    # Clases (excluyentes: la suma es la unión)
    cl = comp.pivot_table(index="cvegeo", columns="clase", values="ha", aggfunc="sum").reindex(columns=["grueso", "somero"]).fillna(0)
    out["pct_grueso"] = cl.grueso / tot * 100
    out["pct_somero"] = cl.somero / tot * 100
    # Textura y pedregosidad: son atributos del polígono (suelo dominante)
    ha = df.groupby("CVEGEO").ha.sum()
    for tex in ("FINA", "MEDIA", "GRUESA"):
        out[f"pct_textura_{tex.lower()}"] = df[df.TEXTURA == tex].groupby("CVEGEO").ha.sum().reindex(ha.index).fillna(0) / ha * 100
    out["pct_pedregoso"] = df[df.FRUDICA.isin(["R", "r"])].groupby("CVEGEO").ha.sum().reindex(ha.index).fillna(0) / ha * 100
    out["ha_con_suelo"] = ha
    return out


r_tem, r_mun = resumen(edaf_tem), resumen(edaf_mun)
ha_tem = gpd.overlay(mun, temporal, how="intersection", keep_geom_type=True)
ha_tem = ha_tem.set_index("CVEGEO").area.div(1e4)

filas = []
for _, m in mun.sort_values("CVEGEO").iterrows():
    c = m.CVEGEO
    usar_tem = c in r_tem.index and r_tem.loc[c, "ha_con_suelo"] >= MIN_HA_TEMPORAL
    r = (r_tem if usar_tem else r_mun).loc[c]
    fila = {"cvegeo": c, "municipio": m.NOMGEO, "mascara": "temporal" if usar_tem else "municipio completo",
            "ha_temporal": float(ha_tem.get(c, 0.0))}
    fila.update(r.drop("ha_con_suelo").to_dict())
    filas.append(fila)

df = pd.DataFrame(filas)
df["pct_grueso_o_somero"] = df.pct_grueso + df.pct_somero          # clases excluyentes = unión
df["predominio_suelo_grueso_o_somero"] = df.pct_grueso_o_somero >= UMBRAL_PREDOMINIO
df["fuente"] = "INEGI Edafologia Serie II 1:250k + USV Serie VIII (temporal) + Marco Geoestadistico 2025"

cols_pct = [c for c in df.columns if c.startswith("pct_")] + ["ha_temporal"]
df[cols_pct] = df[cols_pct].astype(float).round(1)
orden = ["cvegeo", "municipio", "mascara", "ha_temporal", "suelo_1", "pct_suelo_1", "suelo_2", "pct_suelo_2",
         "suelo_3", "pct_suelo_3", "pct_textura_fina", "pct_textura_media", "pct_textura_gruesa",
         "pct_grueso", "pct_somero", "pct_grueso_o_somero", "pct_pedregoso",
         "predominio_suelo_grueso_o_somero", "fuente"]
df[orden].to_csv(SALIDA, index=False, encoding="utf-8")
print(f"{len(df)} municipios -> {SALIDA}")
print(df[["municipio", "mascara", "suelo_1", "pct_grueso_o_somero", "predominio_suelo_grueso_o_somero"]].to_string(index=False))