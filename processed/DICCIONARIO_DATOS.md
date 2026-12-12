# Diccionario de datos: processed/

## dataset_temporal_morelos.csv
Una fila por estación climatológica y año (54 estaciones CONAGUA de Morelos, 1955–2025).
Filtra con `calidad_ok == 1` para entrenar.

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
| calidad_ok | 1 si comp_jjas ≥ 0.9 y comp_mar_may ≥ 0.8 |

### Entradas (se conocen ANTES de sembrar, a inicios de junio)
| Columna | Descripción |
|---|---|
| p_mar, p_abr, p_may | Lluvia mensual en mm (NaN si falta más del 20% del mes) |
| tmax_may | Temperatura máxima media de mayo (°C) |
| oni_djf, oni_fma, oni_mam | Índice El Niño (ONI, NOAA) por trimestre |
| roni_djf, roni_fma, roni_mam | Índice El Niño relativo (RONI, NOAA, índice oficial desde 2026) |
| clim_jjas_loo | Lluvia media jun–sep de la estación SIN contar ese año (evita fuga de información) |

### Proxy de pronóstico (NO es conocido al sembrar)
| Columna | Descripción |
|---|---|
| oni_jja_obs, roni_jja_obs | El Niño observado en jun–ago. En entrenamiento sustituye al pronóstico de NOAA; en producción se reemplaza por el pronóstico publicado en mayo |

### Salidas (describen el temporal)
| Columna | Descripción | Modelo sugerido |
|---|---|---|
| p_jun, p_jul, p_ago, p_sep | Lluvia mensual (mm) | |
| p_jjas | Lluvia total jun–sep (mm) | Regresión lineal múltiple |
| anom_jjas_pct | % respecto a clim_jjas_loo | |
| temporal_seco | 1 si anom_jjas_pct ≤ −15% | Regresión logística |
| tercil_jjas | seco / normal / lluvioso (terciles de la estación) | Logística multiclase |
| inicio_doy | Día del año en que inician las lluvias (≥25 mm en 3 días desde el 15 de mayo) | |
| racha_seca_max | Máximo de días seguidos con <1 mm en jun–sep (canícula) | |
| dias_lluvia_jjas | Días con ≥1 mm en jun–sep | |
| tmax_jjas | Temperatura máxima media jun–sep (°C) | |

## siap_morelos_temporal_pv.csv
Producción agrícola de temporal, ciclo Primavera-Verano, por municipio, cultivo y año (SIAP, 2003–2025; falta 2021).
`rend_efectivo` = producción / superficie sembrada. A diferencia de `rend_siap` (que divide entre lo cosechado), sí refleja las pérdidas.

## cultivos_temporal_por_municipio.csv
Cultivos de temporal PV sembrados al menos 3 años entre 2015 y 2025 en cada municipio. Es la base para sugerir alternativas realistas.

## Fuentes
- CONAGUA / SMN: Base de Datos Climatológica Nacional (CLICOM) y catálogo de estaciones climatológicas.
- NOAA Climate Prediction Center: ONI y RONI.
- SIAP / SADER: Cierre de la producción agrícola por municipio.
- INEGI: claves geoestadísticas municipales.
