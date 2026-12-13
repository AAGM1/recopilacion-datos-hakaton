# Reportes del Clima en México (SMN-CONAGUA)

No se guardan los PDF (~190 MB). Se descargan de:
https://smn.conagua.gob.mx/es/climatologia/diagnostico-climatico/reporte-del-clima-en-mexico

| Documento | Año / mes en la página |
|---|---|
| Reporte Anual 2022, 2023, 2024, 2025 | Año → "Anual" |
| Reporte del Clima Junio, Julio, Agosto, Septiembre 2026 | 2026 → mes |

De cada uno se tomó la fila de **Morelos** del anexo "Precipitación por Entidad Federativa"
(lluvia mensual en mm). Resultado: `processed/smn_morelos_lluvia_mensual.csv`.

## Para qué se usa
Verificación independiente de la lluvia 2026 de CHIRPS (fuente en vivo del copiloto).

- El valor estatal del SMN es sistemáticamente ~1.54 veces el promedio de nuestras estaciones
  CLICOM (2022-2025, jun-sep; mes a mes entre 1.35 y 1.69): distinta red y método de promedio.
- Llevado a escala CLICOM (÷ 1.54), jun-sep 2026 = ~612 mm; CHIRPS da 653 mm (+7 %, igual a su
  sesgo de +6 % contra estaciones en 2022-2025). Normal CLICOM: 843 mm.
