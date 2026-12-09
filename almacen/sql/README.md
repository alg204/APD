# Apartado 3 · Scripts del almacén de datos

PostgreSQL 16 + PostGIS 3. Probado el 13 de noviembre de 2026 con los datos reales.

| Script | Contenido |
|---|---|
| `01_schema.sql` | Base `apd_recarga`, extensión PostGIS, esquemas `stg` (staging de Pentaho), `dw` (almacén) y `etl` (control), usuario `pentaho` |
| `02_dimensiones.sql` | 9 dimensiones. Carga los catálogos fijos: calendario 2015–2026, fuentes, tipos de acceso, conectores (one-hot), rangos de potencia (binning), contaminantes y el operador "Desconocido" |
| `03_hechos.sql` | `fact_punto_recarga`, `fact_parque_municipio`, `fact_calidad_aire` (ampliación) y `etl.log_calidad` |
| `04_indices.sql` | B-tree en todas las claves ajenas, GiST en las geometrías |
| `05_vistas.sql` | `v_red_anual`, `mv_indicadores_municipio_anio` (M8–M12) y `v_indicadores_provincia` (M12 y M13) |
| `prueba_carga.py` | Carga de prueba en Python para validar el diseño. **No sustituye a Pentaho** |

## Cómo ejecutarlo

```
psql -U postgres -f 01_schema.sql
psql -U postgres -d apd_recarga -f 02_dimensiones.sql
psql -U postgres -d apd_recarga -f 03_hechos.sql
psql -U postgres -d apd_recarga -f 04_indices.sql
psql -U postgres -d apd_recarga -f 05_vistas.sql
```

En Windows, `psql` está en `C:\Program Files\PostgreSQL\16\bin`. PostGIS se instala con
*Stack Builder* al terminar el instalador de PostgreSQL (Spatial Extensions → PostGIS 3).
En Pentaho, la conexión es PostgreSQL, host `localhost`, puerto `5432`, base `apd_recarga`.

## Decisiones de diseño (para la memoria)

1. **Constelación de hechos.** Tres hechos con granos distintos (conector/fecha/fuente,
   municipio/año, estación/contaminante/año) que comparten las dimensiones conformadas
   `dim_tiempo` y `dim_municipio`. En una sola tabla se duplicarían las medidas.
2. **Claves sustitutas** en todas las dimensiones; las claves naturales (código INE, ID de OCM)
   quedan como `UNIQUE`. Así el almacén no depende de los identificadores de cada fuente.
3. **El código INE es la clave de integración, nunca el nombre.** Entre 2024 y 2025 cambia el
   nombre de 18 municipios (Adsubia → Atzúbia, l'; Alcocer de Planes → Alcosser...).
4. **03000 "municipio sin especificar"** es un miembro más de `dim_municipio` (marcado con
   `es_sin_especificar`), para que los totales provinciales cuadren con la DGT. Se excluye de
   los indicadores por habitante porque no tiene población ni geometría.
5. **Indicadores en vistas, no en hechos.** Son cálculos derivados; la vista materializada se
   refresca al final del job de Pentaho.
6. **PostGIS** para el cruce punto-en-polígono (`ST_Contains`) y la deduplicación entre fuentes
   por proximidad (`ST_DWithin` a 50 m), que Pentaho no hace de forma nativa.
7. **Restricciones `CHECK`** como última barrera de calidad: código INE `03xxx`, potencia entre
   0 y 400 kW, BEV + PHEV = vehículos con etiqueta CERO, turismos ≤ parque total.

## Cambios respecto al diagrama del 6 de noviembre

| Cambio | Motivo |
|---|---|
| `fact_punto_recarga`: nueva columna `id_conector_origen` y `UNIQUE (fecha_id, fuente_id, id_origen, id_conector_origen)` | En OCM, 33 estaciones tienen dos conectores del mismo tipo con potencias distintas (p. ej. la 173926: CCS de 90 y de 360 kW). Con la UNIQUE del diagrama, que usaba `conector_id`, la carga fallaba |
| `fact_punto_recarga`: nueva columna `es_operativo`; `potencia_total_kw` y `es_rapido` calculadas por la base de datos | Filtrar la red operativa sin volver a la fuente, y no poder guardar valores incoherentes |
| `fact_parque_municipio`: nuevas columnas `pct_bev_aplicado` y `origen_pct_bev`; se quitan `matric_bev` y `matric_phev` | El reparto BEV/PHEV sale del parque de junio de 2026 (`CATELECT`), que solo identifica el municipio si tiene más de 10.000 habitantes. Queda registrado qué porcentaje se aplicó a cada fila y de dónde sale. MATRABA es opcional |
| `dim_municipio`: nuevas columnas `mas_10000_hab` y `es_sin_especificar` | Ver punto anterior y decisión 4 |
| `dim_conector.corriente` admite `AC/DC` (conector Tesla) y hay un miembro `Otro` | En OCM aparecen tipos poco frecuentes (IDs 13, 16, 17, 18) |
| `etl_log_calidad` pasa al esquema `etl` como `etl.log_calidad` | Separar el control del ETL del almacén |

## Resultado de la carga de prueba

- `dim_municipio`: 142 filas (141 municipios + 03000).
- `fact_parque_municipio`: 852 filas (142 municipios × 6 años, 2020–2025).
- `fact_punto_recarga`: 1.324 filas (OCM). Se descartan 6 conectores de las dos estaciones
  fuera de la provincia. 1.296 caen dentro del polígono de su municipio; los otros 28 son de
  estaciones de puertos y paseos marítimos asignadas al municipio más cercano (< 2 km), porque
  los límites están simplificados.

Indicadores provinciales (fuente de la red: OCM; ver avisos):

| Año | Enchufables | Puntos públicos | kW públicos | Ratio AFIR | Municipios sin recarga | M13 |
|---|---|---|---|---|---|---|
| 2020 | 2.914 | 106 | 2.895 | 0,93 | 125 | |
| 2021 | 5.832 | 151 | 5.869 | 0,95 | 122 | 1,03 |
| 2022 | 9.441 | 1.174 | 44.659 | 4,46 | 82 | 10,68 |
| 2023 | 14.431 | 1.833 | 70.183 | 4,59 | 44 | 1,08 |
| 2024 | 18.972 | 2.265 | 89.220 | 4,43 | 41 | 0,86 |
| 2025 | 29.977 | 2.399 | 96.825 | 3,04 | 41 | 0,15 |

M13 > 1 significa que la potencia pública crece más deprisa que el parque enchufable.

**Avisos antes de interpretarlo:**
- La fecha de OCM es la de alta en OCM, no la de instalación: el salto de 2022 (M13 = 10,7)
  es probablemente una carga masiva de datos en OCM, no un año de instalaciones récord.
- OCM no registra bajas: la red acumulada es un máximo.
- El reparto BEV/PHEV de 2020–2024 aplica la proporción de 2026, que es una estimación.
- El ratio AFIR por municipio es un indicador propio: el reglamento fija el objetivo para el
  conjunto del Estado.
