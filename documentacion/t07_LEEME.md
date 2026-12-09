# t07 · Parque de vehículos (persona 3)

## Ficheros

| Fichero | Dónde va | Necesita PostgreSQL |
|---|---|---|
| `t07_parque_vehiculos.ktr` | `C:\APD\ETL\transformaciones` | No |
| `t07b_carga_parque_bd.ktr` | `C:\APD\ETL\transformaciones` | Sí (después de t01) |

He separado la carga en la base de datos (t07b) porque Pentaho abre todas las conexiones al arrancar una
transformación: si t07 tuviera el paso de base de datos, no se podría ejecutar en un ordenador sin PostgreSQL.

Las rutas usan el parámetro `APD_DIR` (por defecto `C:/APD`). Si alguien tiene la carpeta en otro sitio,
lo cambia en *Ejecutar → Parámetros*, sin tocar los pasos.

## Qué hace t07_parque_vehiculos

Tres ramas independientes:

**1. Fichas municipales DGT 2020-2025 → `fact_parque_municipio`**
- *Excel input* lee los 6 `DatosMunicipalesGeneral_AAAA.xlsx` con una expresión regular y añade el nombre del fichero.
- Lee 55 columnas por posición, hasta `Distintivo 0`. Como al de 2021 solo le falta la última columna
  (`Total Campañas`), no hace falta *Select values* ni *Append streams* para igualarlo.
- Filtra los códigos INE `03xxx` (142 = 141 municipios + 03000 "sin especificar").
- JavaScript: año a partir del nombre del fichero, `fecha_id = AAAA1231`, código INE de 5 cifras y nombre limpio.
- Busca el % de BEV del municipio (rama 2). Si no lo hay (municipio de menos de 10.000 hab.), usa el del grupo "SIN".
- Calcula `bev_estimado = round(distintivo_0 × %BEV / 100)` y `phev_estimado = distintivo_0 − bev_estimado`.
- Valida las mismas reglas que los `CHECK` de la tabla. Las filas buenas van a
  `datos\intermedios\dgt\fact_parque_municipio.csv`; las malas, a `datos\calidad\rechazos_parque.csv` con el motivo.

**2. Reparto BEV/PHEV (parque de junio de 2026)**
- *CSV input* (`|`, ISO-8859-1) → solo turismos → municipio vacío = "SIN" → ordenar → *Group by* → % BEV.
- Salida: `datos\intermedios\dgt\pct_bev_turismos_202606.csv` (39 filas: 38 municipios + SIN).

**3. MATRABA septiembre de 2026 (matriculaciones y bajas)**
- *Text file input* en modo **ancho fijo** (posiciones del diseño de registro de la DGT, comprobadas con los datos).
- Filtra la provincia `A`, saca el tipo de movimiento del nombre del fichero, el mes del trámite y la categoría eléctrica.
- Cuenta por municipio, mes, movimiento, categoría y si es turismo.
- Salida: `datos\intermedios\dgt\movimientos_mensuales_alicante.csv`. No va al almacén (en el diseño MATRABA es opcional);
  sirve para enseñar la lectura de ancho fijo y como dato de contraste.

## Qué hace t07b_carga_parque_bd

CSV de t07 → busca `municipio_id` en `dw.dim_municipio` por código INE → `TRUNCATE` + carga en
`dw.fact_parque_municipio`. Si algún código no está en la dimensión, la fila va a `rechazos_carga_parque.csv`.

La contraseña **no está en el fichero**. Cada uno la pone en su `C:\Users\<usuario>\.kettle\kettle.properties`:

```
PG_HOST=localhost
PG_PORT=5432
PG_DB=apd_recarga
PG_USER=pentaho
PG_PASS=la_clave_de_cada_uno
```

(Reiniciar Spoon después de editarlo.)

## Resultados esperados (para comparar con las capturas)

Calculados aparte en Python con los mismos datos. La pestaña *Step metrics* de Spoon debería dar:

| Paso | Filas |
|---|---|
| Solo provincia de Alicante | 852 (142 × 6 años) |
| Escribir fact_parque_municipio.csv | 852 |
| Escribir rechazos_parque.csv | 0 |
| Solo turismos | 31.348 |
| Calcular % BEV | 39 |
| Solo vehículos de Alicante | 15.048 (7.469 matriculaciones + 7.579 bajas) |
| Escribir movimientos_mensuales_alicante.csv | 1.028 |

Totales provinciales del CSV del hecho:

| Año | Parque total | Turismos | Etiqueta CERO | ECO | BEV est. | PHEV est. |
|---|---|---|---|---|---|---|
| 2020 | 1.496.191 | 1.023.630 | 2.914 | 16.153 | 1.538 | 1.376 |
| 2021 | 1.515.367 | 1.035.928 | 5.832 | 24.205 | 3.035 | 2.797 |
| 2022 | 1.550.207 | 1.061.058 | 9.441 | 33.416 | 4.919 | 4.522 |
| 2023 | 1.570.870 | 1.070.509 | 14.431 | 46.317 | 7.487 | 6.944 |
| 2024 | 1.578.593 | 1.075.280 | 18.972 | 61.286 | 9.927 | 9.045 |
| 2025 | 1.630.343 | 1.112.366 | 29.977 | 82.034 | 15.828 | 14.149 |

Comprobaciones rápidas: % BEV del grupo SIN = 43,83; Alicante (03014) = 60,84; 38 municipios con
`origen_pct_bev = municipio` y 104 con `grupo <10.000 hab`; población vacía solo en 03000.

MATRABA de Alicante por categoría:

| | BEV | PHEV | REEV | HEV | No eléctrico |
|---|---|---|---|---|---|
| Matriculaciones | 819 | 480 | 12 | 1.463 | 4.695 |
| Bajas | 57 | 96 | 0 | 581 | 6.845 |

## Incidencias encontradas en los datos (para la memoria)

- 2021 tiene 56 columnas en vez de 57: se resuelve leyendo por posición, porque la que falta es la última.
- Entre 2024 y 2025 cambia el nombre de 18 municipios: el cruce se hace siempre por código INE.
- 03000 no tiene población: se permite (el `CHECK` lo admite) y no se rechaza.
- El parque de jun-2026 no trae municipio en el 23 % de los turismos enchufables (7.189 de 31.348):
  secreto estadístico en municipios de menos de 10.000 hab. Se aplica el % del grupo.
- El reparto BEV/PHEV de 2020-2024 usa la proporción de 2026: es una estimación.
- MATRABA: el fichero de matriculaciones empieza con una línea de texto ("Vehículos matriculados...")
  que no es un registro. Se descarta sola en el filtro de provincia porque no tiene ese campo.
- MATRABA usa códigos de provincia en letras (`A` = Alicante) y, a diferencia del parque, sí trae
  el código INE del municipio en todos los registros de Alicante.
- En las bajas de septiembre de Alicante hay 226 trámites con fecha anterior (desde 2015): la fecha de
  trámite no siempre es del mes del fichero, por eso se agrupa por `anio_mes` del trámite.

## Capturas que conviene hacer

1. Vista general de cada transformación en Spoon.
2. *Step metrics* tras ejecutar t07 (las filas de la tabla de arriba).
3. *Preview* de "Calcular BEV y PHEV estimados y validar" mostrando un municipio grande y uno pequeño.
4. Los CSV de salida abiertos.
5. Ejecución de t07b y `SELECT count(*) FROM dw.fact_parque_municipio;` → 852.
