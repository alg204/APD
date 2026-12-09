# j00 · Job principal (persona 3)

Fichero: `j00_carga_almacen.kjb` → `C:\APD\ETL\trabajos` (los `.ktr` siguen en `C:\APD\ETL\transformaciones`).

## Orden de ejecución

```
START → t07 (parque, ficheros) → t08 (validación) → ¿CARGAR_BD = S?
                                                       │ no → Carga terminada
                                                       │ sí
        t01 dim_municipio → t02 dim_tiempo → t03 OCM → t04 DGT → t05 OSM → t06 deduplicar
        → t07b cargar fact_parque_municipio → REFRESH MATERIALIZED VIEW → Carga terminada
```

Cualquier paso que falle va a "Abortar" y el job termina con error.

Por qué este orden:
- t07 y t08 solo trabajan con ficheros: van primero y se pueden ejecutar en cualquier ordenador.
- Las dimensiones (t01, t02) antes que los hechos, porque los hechos buscan sus claves.
- t06 después de t03-t05, porque deduplica entre las tres fuentes.
- t07b necesita `dim_municipio` (t01).
- La vista materializada de indicadores se refresca al final, cuando ya están todos los hechos.

## Parámetros

| Parámetro | Por defecto | Uso |
|---|---|---|
| `APD_DIR` | `C:/APD` | Carpeta raíz. Se pasa a todas las transformaciones |
| `CARGAR_BD` | `N` | `S` = ejecutar también la parte de base de datos |
| `UMBRAL_VARIACION` | `25` | Umbral de avisos de t08 |

Con `CARGAR_BD = N` solo se ejecutan t07 y t08. Los ficheros t01-t06 todavía no existen, pero no se
llegan a abrir. Con `S`, cada uno necesita su `kettle.properties` con `PG_HOST`, `PG_PORT`, `PG_DB`,
`PG_USER` y `PG_PASS` (la contraseña no está en el job).

## Para la integración

- Los nombres de fichero que espera el job son los del reparto: `t01_dim_municipio.ktr`,
  `t02_dim_tiempo.ktr`, `t03_puntos_ocm.ktr`, `t04_puntos_dgt.ktr`, `t05_puntos_osm.ktr`,
  `t06_dedup_fuentes.ktr`. Si alguien usa otro nombre, se cambia con doble clic en la entrada.
- Si t04 o t05 no están listos (faltan los datos DATEX II y OSM), se puede desactivar su salto
  (clic derecho sobre la flecha → *Disable hop*) y unir t03 directamente con t06.
- Pendiente: cargar `t08_metricas_calidad.csv` en `etl.log_calidad` cuando exista la base de datos.

## Prueba

Ejecutar con los valores por defecto (`CARGAR_BD = N`). Deben quedar en verde START, t07, t08,
"¿Cargar en la base de datos?" (sale por la flecha roja, porque la respuesta es "no") y "Carga terminada".
