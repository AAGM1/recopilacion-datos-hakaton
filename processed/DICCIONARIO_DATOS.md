# Diccionario de datos: processed/

Todos los archivos de esta carpeta, salvo `siap_morelos_temporal_pv.csv`, `cultivos_temporal_por_municipio.csv` y `requerimientos_cultivos.csv`, se generan desde `raw/` con:

    python scripts/construir_dataset.py

## dataset_temporal_morelos.csv
Una fila por estación climatológica y año (80 estaciones CONAGUA de Morelos, 1955–2025).
Filtra con `calidad_ok == 1` para entrenar. Para el modelo se recomienda usar solo estaciones con 15 o más temporadas buenas.

### Identificación
| Columna | Descripción |
|---|---|
| clave | Clave CONAGUA de la estación |
| estacion, municipio, cvegeo | Nombre de la estación, municipio y clave INEGI del municipio |
| lat, lon, altitud_m | Ubicación de la estación |
| anio | Año del temporal |

### Calidad
| Columna | Descripción |
|---|---|
| comp_mar_may, comp_jjas | Fracción de días con dato de lluvia (mar–may y jun–sep) |
| calidad_ok | 1 si comp_jjas ≥ 0.9, comp_mar_may ≥ 0.8, los 4 meses de jun–sep tienen dato y ninguno reporta 0 mm |
| mes_cero_jjas | 1 si algún mes de jun–sep reporta exactamente 0 mm (casi siempre es un dato faltante capturado como cero) |

### Entradas (se conocen antes de sembrar)
| Columna | Descripción |
|---|---|
| p_mar, p_abr, p_may | Lluvia mensual en mm (NaN si falta más del 20% del mes) |
| tmax_may | Temperatura máxima media de mayo (°C) |
| oni_djf, oni_fma, oni_mam | Índice El Niño (ONI, NOAA) por trimestre |
| roni_djf, roni_fma, roni_mam | Índice El Niño relativo (RONI, NOAA, índice oficial desde 2026) |
| clim_jjas_loo | Lluvia media jun–sep de la estación SIN contar ese año (evita fuga de información). Excluye años con meses de 0 mm |

### Proxy de pronóstico (no se conoce al sembrar)
| Columna | Descripción |
|---|---|
| oni_jja_obs, roni_jja_obs | El Niño observado en jun–ago. En entrenamiento sustituye al pronóstico de NOAA; en producción se reemplaza por las probabilidades publicadas por NOAA/IRI |

### Salidas (describen el temporal)
| Columna | Descripción |
|---|---|
| p_jun, p_jul, p_ago, p_sep | Lluvia mensual (mm) |
| p_jjas | Lluvia total jun–sep (mm) |
| anom_jjas_pct | % respecto a clim_jjas_loo |
| temporal_seco | 1 si anom_jjas_pct ≤ −15% |
| tercil_jjas | seco / normal / lluvioso (terciles de la estación) |
| inicio_doy | Día del año en que inician las lluvias: primer día, desde el 15 de mayo, en que 3 días seguidos suman 25 mm o más |
| racha_seca_max | Máximo de días seguidos con <1 mm en jun–sep (canícula) |
| dias_lluvia_jjas | Días con ≥1 mm en jun–sep |
| tmax_jjas | Temperatura máxima media jun–sep (°C) |

## municipio_estaciones.csv
Qué estaciones usa cada uno de los 36 municipios de Morelos para la recomendación.
| Columna | Descripción |
|---|---|
| cvegeo, municipio | Clave INEGI y nombre del municipio |
| clave, estacion | Estación CONAGUA asignada |
| distancia_km | 0 si es propia; si es vecina, distancia al municipio |
| tipo | `propia` (está en el municipio) o `vecina` (se usa porque las propias suman menos de 15 temporadas) |
| temporadas | Temporadas con calidad_ok de esa estación |

Reglas: se agregan las vecinas más cercanas (máx. 25 km, con al menos 20 temporadas) hasta sumar 15 temporadas y 2 vecinas. Coatetelco y Emiliano Zapata no tienen estación propia; se usa la ubicación aproximada de su cabecera. Para combinar varias estaciones se recomienda ponderar por distancia inversa (IDW, peso = 1/d², con d mínima de 1 km).

## siap_morelos_temporal_pv.csv
Producción agrícola de temporal, ciclo Primavera-Verano, por municipio, cultivo y año (SIAP, 2003–2025; falta 2021).
`rend_efectivo` = producción / superficie sembrada. A diferencia de `rend_siap` (que divide entre lo cosechado), sí refleja las pérdidas.

## cultivos_temporal_por_municipio.csv
Cultivos de temporal PV sembrados al menos 3 años entre 2015 y 2025 en cada municipio. Es la base para sugerir alternativas realistas.

## requerimientos_cultivos.csv
Agua que necesita cada cultivo en su ciclo (mínima y máxima, en mm) y duración del ciclo, según FAO Land & Water. El agua recomendada es el punto medio del rango.

## Fuentes
- CONAGUA / SMN: Base de Datos Climatológica Nacional (CLICOM) y catálogo de estaciones climatológicas (80 estaciones de Morelos).
- NOAA Climate Prediction Center: ONI y RONI.
- SIAP / SADER: Cierre de la producción agrícola por municipio.
- FAO Land & Water: requerimientos de agua de los cultivos.
- INEGI: claves geoestadísticas municipales.


## suelo_temporal_morelos.csv

Una fila por municipio (36). Generado con `scripts/construir_suelo.py` a partir de INEGI Edafología 1:250k Serie II (no incluida en el repo por tamaño), USV Serie VIII y Marco Geoestadístico 2025. Superficies medidas en Albers de igual área.

| Columna | Descripción |
|---|---|
| cvegeo | Clave municipal INEGI (texto, 5 dígitos) |
| municipio | Nombre del Marco Geoestadístico 2025 |
| mascara | `temporal` (solo agricultura de temporal, Serie VIII) o `municipio completo` (cuando hay < 10 ha de temporal; solo Jiutepec) |
| ha_temporal | Hectáreas de agricultura de temporal en el municipio |
| suelo_1..3, pct_suelo_1..3 | Tres grupos de suelo principales y su % (asociaciones repartidas 60/25/15 o 70/30) |
| pct_textura_fina/media/gruesa | % por clase textural del suelo dominante |
| pct_grueso | % arenosol, regosol o textura gruesa |
| pct_somero | % leptosol, durisol o calificador lítico/epiléptico/paralítico (roca a ≤ 50 cm) |
| pct_grueso_o_somero | Unión de los dos anteriores (clases excluyentes) |
| pct_pedregoso | % con fase rúdica (piedras o gravas) |
| predominio_suelo_grueso_o_somero | `pct_grueso_o_somero >= 50`. El corte se eligió por validación cruzada contra el SIAP (maíz: 33 de 34 pliegues), pero **no mejoró la predicción fuera de muestra**: es informativo, no modifica la probabilidad del modelo |
| fuente | Fuentes utilizadas |

SoilGrids e INIFAP se evaluaron y se excluyeron: la capacidad de campo de SoilGrids no varía con la textura (ADT invertida respecto a FAO 56 y al laboratorio de INEGI) y los valores de INIFAP no son físicamente interpretables con las unidades disponibles.