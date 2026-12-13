# CHIRPS v3 mensual en las coordenadas de las estaciones CLICOM

`chirps_estaciones_2022_2026.csv`: lluvia mensual (mm) jun-sep 2022-2026 de CHIRPS v3
(Climate Hazards Center, UCSB), muestreada en la ubicación de cada estación.
Se regenera con `scripts/descargar_chirps.py`.

Fuente: https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/

Validación contra 58 estaciones CLICOM (jun-sep 2022-2025, 194 temporadas):
r mensual 0.77 | r temporada 0.82 | sesgo +6 % | error medio 18 % | temporadas con error >25 %: 13 %.
(Open-Meteo / ERA5 en las mismas estaciones: r temporada 0.41, error medio 40 %.)
