# Proyecto APD · Ficheros recuperados y cómo conseguir los que faltan

Actualizado el 13 de noviembre de 2026.

## 1. Lo que va en este zip

| Fichero | Qué es |
|---|---|
| `limpiar_ocm.py` | Limpieza de Open Charge Map y asignación de cada estación a su municipio. Prototipo de las transformaciones de Pentaho |
| `filtrar_ocm_alicante.py` | Sustituye a `import_kagglehub.py`: filtra Alicante a partir del CSV de toda España |
| `graficar_evolucion_puntos_alicante.py` + `.svg` / `.png` | Gráfico de puntos acumulados por año de alta en OCM (visualización 1) |
| `descargar_aire_eea.py` | Ampliación de calidad del aire (EEA). Sin probar con datos reales |
| `municipios_alicante.geojson` | 141 municipios con `cod_ine` y `municipio` |
| `provincias_limitrofes.geojson` | Valencia, Murcia y Albacete; `limpiar_ocm.py` lo usa para no asignar a Alicante puntos que están fuera |
| `salida_ocm/` | Resultado de `limpiar_ocm.py` sobre `puntos_recarga_alicante.csv` |

Uso:

```
pip install pandas geopandas matplotlib pyarrow requests
python limpiar_ocm.py puntos_recarga_alicante.csv municipios_alicante.geojson
python graficar_evolucion_puntos_alicante.py puntos_recarga_alicante.csv
```

### Corrección respecto a la versión del 16 de octubre

La regla "si el punto cae a menos de 2 km de un municipio, se le asigna" metía en Orihuela la
gasolinera **Repsol Santomera, que está en Murcia**. Ahora, si un punto sin CP de Alicante cae
dentro de una provincia limítrofe, queda marcado como `fuera_provincia` (columna `provincia_real`).

| Métrica | Antes | Ahora |
|---|---|---|
| M2 Validez geográfica | 916/917 (99,9 %) | 915/917 (99,8 %) |
| Fuera de la provincia | Torrent | Torrent (Valencia) y Santomera (Murcia) |
| Estaciones públicas operativas | 708 | 707 |

Es un buen ejemplo para la memoria (apartado 4, validar datos): el filtro por texto
("Dir. Alicante" en el nombre) da falsos positivos y el cruce espacial los detecta.

## 2. Lo que hay que descargar

### Fichas municipales de la DGT 2020, 2021, 2023 y 2024 · imprescindible

Misma dirección que las de 2022 y 2025, cambiando el año:

```
https://www.dgt.es/export/sites/web-DGT/.galleries/downloads/dgt-en-cifras/informacion_municipal/Datos-municipales-general/DatosMunicipalesGeneral_2020.xlsx
https://www.dgt.es/export/sites/web-DGT/.galleries/downloads/dgt-en-cifras/informacion_municipal/Datos-municipales-general/DatosMunicipalesGeneral_2021.xlsx
https://www.dgt.es/export/sites/web-DGT/.galleries/downloads/dgt-en-cifras/informacion_municipal/Datos-municipales-general/DatosMunicipalesGeneral_2023.xlsx
https://www.dgt.es/export/sites/web-DGT/.galleries/downloads/dgt-en-cifras/informacion_municipal/Datos-municipales-general/DatosMunicipalesGeneral_2024.xlsx
```

**Ya descargadas (13 nov) y en el Drive.** Comprobaciones hechas:
- En datos.gob.es un usuario avisa de que el parque de 2024 repite el de 2023. En Alicante no se
  cumple: ninguna columna de 2024 es copia de 2023.
- 2021 tiene 56 columnas (falta `Total Campañas`): en Pentaho, *Select values* antes del *Append streams*.
- En 2025 cambian los nombres de 18 municipios (Adsubia → Atzúbia, l'...): la clave es el código INE.
- El código 03000 (municipio sin especificar) no tiene población.

Las fichas incluyen la **población total por municipio** (padrón del INE), así que `29005.csv`
ya no hace falta: la población sale de aquí.

### Parque de vehículos por provincia (sustituye a `03.ALICANTE_ALACANT.txt`)

Microdatos mensuales de la DGT, un ZIP por mes con un TXT por provincia (separador `|`):

Hay que poner el año y el mes en la dirección, por ejemplo junio de 2026:

```
https://www.dgt.es/microdatos/Parque/parque_vehiculos_202606_PROVINCIA.zip
```

Lista de meses: https://www.dgt.es/menusecundario/dgt-en-cifras/matraba-listados/parque-vehiculos-mensual.html

**Ya descargado (13 nov):** `03_ALICANTE_ALACANT.txt`, foto a 30/06/2026, 1.672.685 vehículos,
separador `|`, codificación ISO-8859-1. En el Drive está el subconjunto de eléctricos
`parque_electricos_alicante_202606.txt` (37.546 BEV/PHEV/REEV, mismo formato).

Hallazgos:
- La columna `CATELECT` separa BEV, PHEV, REEV y HEV. En turismos: 16.368 BEV y 14.849 PHEV (52 % BEV).
- La etiqueta CERO coincide con BEV+PHEV en el 98-99 %: `Distintivo 0` de las fichas es una buena medida.
- Solo trae `MUNICIPIO` en los 38 municipios de más de 10.000 habitantes (secreto estadístico);
  el 17,6 % de los vehículos no tiene municipio. Por eso la serie municipal sale de las fichas y
  este fichero solo da la proporción BEV/PHEV (real en los 38 grandes, la del grupo sin municipio
  —44 % BEV— en el resto). También existe la versión
anual en la sección "DGT en cifras" (Microdatos de parque de vehículos anual).

### MATRABA (matriculaciones) · opcional

DGT en cifras → MATRABA y listados → matriculaciones mensuales. Ficheros de ancho fijo de toda
España; si no se usa el parque, con uno o dos meses basta para enseñar el paso *Fixed file input*.

### XML DATEX II de puntos de recarga (DGT) · necesario para `t04_puntos_dgt`

Se publica en el Punto de Acceso Nacional de tráfico de la DGT (formato DATEX II, actualizado
cada 24 h). Basta con un fichero descargado para montar la transformación; para el histórico
habría que programar la descarga diaria.

### OpenStreetMap (sustituye a `export.geojson`)

En https://overpass-turbo.eu pegar esta consulta, ejecutar y exportar como GeoJSON:

```
[out:json][timeout:120];
area["ref:ine"="03"]["admin_level"="6"]->.ali;
(
  node["amenity"="charging_station"](area.ali);
  way["amenity"="charging_station"](area.ali);
);
out center tags;
```

Si no devuelve nada, cambiar la primera línea del área por
`area["name"="Alacant / Alicante"]["admin_level"="6"]->.ali;`.

### PDF de la Fase 1

Descargarlo de la entrega en UACloud. No se puede regenerar.
