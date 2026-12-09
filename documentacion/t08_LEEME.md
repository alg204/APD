# t08 · Validación de la calidad (persona 3)

Fichero: `t08_validacion.ktr` → `C:\APD\ETL\transformaciones`. No necesita PostgreSQL.
**Ejecutar después de t07**, porque lee sus salidas.

## Qué hace

Lee `fact_parque_municipio.csv` y `movimientos_mensuales_alicante.csv` (salidas de t07) y aplica las métricas
de calidad del proyecto:

| Métrica | Qué mide | Umbral |
|---|---|---|
| M1 Parseo (MATRABA) | Vehículos con fecha de trámite válida (AAAAMM) | ≥ 99 % |
| M3 Completitud | Campos obligatorios informados (a 03000 no se le exige población) | ≥ 99 % |
| M4 Cobertura | Pares (año, municipio) presentes / 142 × nº de años | 100 % |
| M5 Duplicados | Filas con clave (año, municipio) única | 100 % |
| M6 Asignación INE (fichas) | Códigos con formato `03xxx` | 100 % |
| M6 Asignación INE (MATRABA) | Vehículos cuyo municipio existe en las fichas | ≥ 99 % |
| M7 Concordancia | BEV + PHEV = CERO, turismos ≤ total y % BEV entre 0 y 100 | 100 % |

M2 (validez geográfica) se aplicará a los puntos de recarga cuando estén t03-t05.

Además genera **avisos**, que no invalidan la fila pero conviene revisar:
- El parque total varía más de un 25 % respecto al año anterior (parámetro `UMBRAL_VARIACION`).
- Los vehículos CERO bajan respecto al año anterior.
- Parque total, turismos y CERO son idénticos al año anterior (posible fichero repetido; es lo que avisaban
  en datos.gob.es sobre 2024).

Pasos clave para la memoria: *Sort rows* + JavaScript con memoria entre filas (script de inicio) para detectar
duplicados y comparar con el año anterior; *Group by* sin campos de agrupación para los totales;
*Row normaliser* para pasar de una fila con todas las métricas a una fila por métrica; *Stream lookup* para
comprobar los municipios de MATRABA contra las fichas.

## Salidas (`C:\APD\datos\calidad`)

- `t08_metricas_calidad.csv`: una fila por métrica, con las mismas columnas que `etl.log_calidad`
  (`ejecucion_id`, `fecha_carga`, `transformacion`, `metrica`, `descripcion`, `numerador`, `denominador`,
  `valor`, `umbral`, `cumple`) y además `ambito`. Así, cuando tengamos la base de datos, se carga sin cambios.
- `t08_incidencias.csv`: una fila por municipio-año con ERROR o AVISO y el motivo.

## Resultados esperados

| Paso | Filas escritas |
|---|---|
| Leer fact_parque_municipio.csv | 852 |
| ¿Tiene incidencia? | 14 |
| Una fila por métrica (parque) | 5 |
| Una fila por métrica (MATRABA) | 2 |
| Escribir t08_metricas_calidad.csv | 7 |

Las 7 métricas salen al 100 % (`cumple = S`). Los datos de t07 están limpios; las 14 incidencias son avisos:

| Municipio | Año | Aviso |
|---|---|---|
| 03030 Benidoleig | 2022 | parque total +107,9 % |
| 03030 Benidoleig | 2023 | parque total +36 % |
| 03069 Finestrat | 2022 | parque total +50,7 % |
| 03112 Relleu | 2022 | parque total −49,7 % y CERO de 382 a 88 |
| 03112 Relleu | 2024 | parque total −47,2 % y CERO de 89 a 25 |
| 03135 Vall d'Ebo | 2023 | parque idéntico a 2022 |
| + 8 más | | vehículos CERO que bajan (03030, 03035, 03037, 03040, 03052, 03069, 03112) |

Interpretación probable: en pueblos pequeños, una empresa de *renting* que domicilia allí su flota
(o la traslada) mueve miles de vehículos de golpe. Es un dato real de la DGT, no un error del ETL,
pero afecta a los indicadores por habitante de esos municipios: hay que mencionarlo en la memoria.

## Prueba de que la validación detecta errores

Para enseñar que las reglas funcionan, haz una copia de `fact_parque_municipio.csv` y estropéala a mano
(duplica una fila, cambia un código a `3002`, cambia un `bev_estimado` y borra una población).
Ejecuta t08 sobre la copia (o sustitúyela temporalmente) y saldrán, entre otros:
- `ERROR: clave (anio, municipio) duplicada`
- `ERROR: codigo INE no valido`
- `ERROR: campos obligatorios vacios; BEV+PHEV distinto de CERO...`
- M4, M5, M6 y M7 con `cumple = N`.

Después vuelve a ejecutar t07 para regenerar el fichero bueno.

## Capturas

1. El lienzo de t08.
2. *Step Metrics*.
3. `t08_metricas_calidad.csv` abierto.
4. `t08_incidencias.csv` abierto.
5. (Opcional) La prueba con errores.
