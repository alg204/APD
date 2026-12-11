# APD — Infraestructura de recarga y movilidad eléctrica en Alicante

## 1. Descripción del proyecto

Proyecto académico de Ingeniería en Inteligencia Artificial de la Universidad de Alicante, centrado en el análisis de la infraestructura pública de recarga de vehículos eléctricos y su relación con la evolución del parque de vehículos eléctricos en la provincia de Alicante.

La pregunta principal del proyecto es:

**¿Crece la infraestructura pública de recarga al mismo ritmo que el parque de vehículos eléctricos en la provincia de Alicante y en qué municipios existe un mayor déficit de infraestructura?**

## 2. Integrantes

- Adrián
- Nico
- Oussama

## 3. Objetivos

- Integrar datos procedentes de diferentes fuentes heterogéneas.
- Diseñar e implementar un almacén de datos dimensional.
- Automatizar procesos de extracción, transformación y carga mediante Pentaho Data Integration.
- Aplicar controles de calidad y mecanismos de deduplicación.
- Analizar la evolución del parque de vehículos eléctricos.
- Estudiar la distribución territorial de la infraestructura de recarga.
- Representar información mediante tripletas RDF y schema.org.
- Enriquecer semánticamente los datos mediante Wikidata.
- Validar los grafos RDF mediante SHACL y SPARQL.
- Generar visualizaciones que faciliten la interpretación de los resultados.

## 4. Fuentes de datos

| Fuente | Información |
|---|---|
| Dirección General de Tráfico (DGT) | Parque municipal, matriculaciones, bajas e infraestructura de recarga |
| Open Charge Map (OCM) | Estaciones, conectores y características de recarga |
| OpenStreetMap (OSM) | Localización de infraestructura de recarga |
| Instituto Nacional de Estadística (INE) | Información estadística complementaria |
| Límites administrativos municipales | Información geográfica |
| Wikidata | Enriquecimiento semántico de entidades |

Los datos se organizan en archivos originales, intermedios y procesados.

Las condiciones de uso y redistribución dependen de la licencia de cada fuente.

## 5. Tecnologías utilizadas

- PostgreSQL.
- PostGIS.
- SQL.
- Pentaho Data Integration (Spoon).
- Python 3.11.
- Pandas y GeoPandas.
- Matplotlib.
- RDFLib.
- RDF y Turtle.
- JSON-LD.
- Schema.org.
- SPARQL.
- SHACL y PySHACL.
- Wikidata.
- Git y Git LFS.
- GitHub.

## 6. Estructura del repositorio

```text
APD/
├── almacen/
│   ├── diseno/
│   └── sql/
├── datos/
│   ├── origen/
│   ├── intermedios/
│   ├── procesados/
│   └── calidad/
├── ETL/
│   ├── scripts_auxiliares/
│   ├── trabajos/
│   └── transformaciones/
├── documentacion/
├── semantica/
│   ├── extraer_dw.py
│   ├── generar_rdf.py
│   ├── integrar_wikidata.py
│   └── wikidata/
├── visualizaciones/
│   ├── scripts/
│   ├── figuras/
│   └── resultados/
├── .gitattributes
├── .gitignore
├── requirements.txt
├── LICENSE
├── LICENSE-DATA.md
├── Memoria_APD.pdf
└── README.md
```

| Carpeta | Contenido |
|---|---|
| almacen | Diseño, creación, carga y validación del almacén de datos |
| datos | Datasets originales, intermedios y procesados |
| ETL | Transformaciones y trabajos de Pentaho |
| documentacion | Documentación técnica y evidencias |
| semantica | Generación, enriquecimiento y validación RDF |
| visualizaciones | Scripts y resultados gráficos |

### Diseños del almacén

- [Modelo conceptual](almacen/diseno/01_modelo_conceptual.svg).
- [Modelo lógico](almacen/diseno/02_modelo_logico.svg).
- [Modelo físico](almacen/diseno/03_modelo_fisico.svg).
- [Justificación y granularidades](almacen/diseno/03_diseno_almacen.md).

## 7. Instalación y configuración

### 7.1. Requisitos previos

Es necesario disponer de:

- Git y Git LFS.
- Python 3.11.
- PostgreSQL con la extensión PostGIS.
- Pentaho Data Integration y una versión compatible de Java.

### 7.2. Descargar el repositorio

Clonar el repositorio desde [GitHub](https://github.com/alg204/APD):

```powershell
git clone https://github.com/alg204/APD.git
cd APD
```

Tras la clonación, recuperar los archivos gestionados mediante Git LFS:

```powershell
git lfs install
git lfs pull
```

La configuración actual del proyecto utiliza la ruta `C:\APD`. Se recomienda mantener esta ubicación mientras existan referencias a rutas absolutas.

### 7.3. Instalar las dependencias de Python

Desde la carpeta raíz del proyecto:

```powershell
python -m pip install -r requirements.txt
```

Comprobar las dependencias:

```powershell
python -m pip check
```

### 7.4. Configurar PostgreSQL y Pentaho

Crear y configurar la base de datos PostgreSQL, habilitando PostGIS.

Consultar los scripts disponibles en `almacen/sql/` y la documentación técnica antes de ejecutar la carga inicial.

Las credenciales de conexión deben configurarse localmente mediante las variables de Pentaho correspondientes:

| Variable | Descripción |
|---|---|
| PG_HOST | Servidor PostgreSQL, cuando sea utilizado por la conexión |
| PG_PORT | Puerto |
| PG_DB | Nombre de la base de datos |
| PG_USER | Usuario |
| PG_PASS | Contraseña |

Estas variables pueden configurarse en el archivo local `kettle.properties`.

Las contraseñas no deben incorporarse al repositorio.

## 8. Ejecución del proceso ETL

Abrir Pentaho Spoon y cargar el trabajo principal:

`ETL/trabajos/j00_carga_almacen.kjb`

Configurar los parámetros de ejecución:

| Parámetro | Valor |
|---|---|
| APD_DIR | C:/APD |
| CARGAR_BD | S |
| UMBRAL_VARIACION | 25 |

El trabajo principal coordina los procesos de extracción, transformación, validación, carga y actualización de indicadores.

La documentación detallada del ETL se encuentra en la carpeta `documentacion/`.

## 9. Representación semántica y validación RDF

El grafo original emplea schema.org y contiene 108.292 tripletas: 2.000 recursos de recarga (1.330 OCM y 670 DGT), 124 municipios y 46 operadores. Los registros de recarga no equivalen necesariamente a estaciones físicas únicas.

El enriquecimiento de Wikidata genera 164 enlaces `schema:sameAs` (141 municipios y 23 operadores). El script de integración adapta las URI al espacio de nombres del grafo original, `https://apd-recarga.es/recurso/`, y añade 146 enlaces (123 municipios y 23 operadores). Los 18 municipios no presentes en el grafo original se conservan aparte (54 tripletas complementarias). No se alteran los archivos originales.

| Archivo | Función |
|---|---|
| `semantica/extraer_dw.py` | Extracción desde PostgreSQL a CSV y JSON |
| `semantica/generar_rdf.py` | Generación del grafo original mediante RDFLib |
| `semantica/puntos_recarga.ttl` y `.jsonld` | Grafo original |
| `semantica/wikidata/enriquecer_wikidata.py` | Enriquecimiento externo |
| `semantica/integrar_wikidata.py` | Integración reproducible |
| `semantica/puntos_recarga_enriquecido.ttl` y `.jsonld` | Grafo final de 108.438 tripletas |
| `semantica/wikidata/resultados/enlaces_integrados.ttl` | Enlaces incorporados |
| `semantica/wikidata/resultados/enlaces_complementarios.ttl` | Municipios complementarios |
| `semantica/wikidata/resultados/integracion_wikidata.txt` | Informe de integración |

Desde la raíz, con las dependencias instaladas y los RDF originales disponibles:

```powershell
python semantica/integrar_wikidata.py
python -m pyshacl -s semantica/shapes_definitivo.ttl -f human semantica/puntos_recarga_enriquecido.ttl
```

Resultado del 10/12/2026: equivalencia Turtle/JSON-LD confirmada y validación SHACL `Conforms: True`. Evidencia: [informe SHACL](documentacion/evidencias/05_validacion_shacl_enriquecido.txt).

Para reproducir las comprobaciones del grafo original y las pruebas ficticias, desde `semantica/`:

```powershell
python validar_definitivo.py
python validar_rdf.py
python ejecutar_sparql.py
python validar_rdf.py prueba_rdf_incorrecta.ttl --salida resultados_validacion_negativa.txt
python ejecutar_sparql.py prueba_rdf_incorrecta.ttl --salida resultados_sparql_negativa.txt
```

Los grafos ficticios no forman parte del grafo definitivo. Véanse [validación original](documentacion/05c_validacion_rdf_definitiva.md) y [enriquecimiento Wikidata](documentacion/05_enriquecimiento_wikidata.md). La validación SHACL verifica restricciones estructurales, no certifica por sí sola la identidad de todos los enlaces externos. El código de extracción y generación original está incorporado al repositorio.

### 9.1. Reproducción de la extracción y generación

Desde la raíz, configurar la conexión y ejecutar la extracción:

```powershell
$env:PGHOST = "localhost"
$env:PGPORT = "5432"
$env:PGDATABASE = "apd_recarga"
$env:PGUSER = "postgres"
python semantica/extraer_dw.py
```

El script solicita la contraseña si no se ha establecido `PGPASSWORD`. La prueba en Windows del 10/12/2026 extrajo 1.324 registros y 43 columnas. Los archivos `semantica/puntos_recarga_dw.csv` y `.json` se regeneran localmente y están excluidos por `.gitignore`.

Para generar un RDF a partir de esa extracción sin sobrescribir los resultados entregados, copiar el generador y el JSON a una carpeta temporal:

```powershell
$prueba = Join-Path $env:TEMP ("APD_RDF_" + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $prueba | Out-Null
Copy-Item semantica/generar_rdf.py, semantica/puntos_recarga_dw.json -Destination $prueba
python (Join-Path $prueba "generar_rdf.py")
```

**Advertencia de reproducibilidad:** la extracción actual tiene 1.324 registros, mientras que el RDF original conservado contiene 2.000 recursos de recarga. No se ha comprobado que la extracción actual reproduzca exactamente el grafo entregado. Se conservan las versiones originales y enriquecidas ya validadas; la prueba de generación completa no se ha ejecutado de nuevo.

## 10. Control de calidad

El ETL incorpora normalización, gestión de incidencias, comprobaciones de campos obligatorios, relaciones, duplicados y coordenadas. La transformación `t11_validacion_bd.ktr` se ejecuta tras el refresco de indicadores.

| Control | Resultado |
|---|---|
| Ejecución completa ETL (09/12/2026) | 45,7 segundos |
| Controles del almacén | 51 |
| Controles superados | 45 (88,24 %) |
| Incidencias de calidad | 6 |
| Errores de ejecución de t11 | 0 |
| SHACL del grafo enriquecido (10/12/2026) | Conforms: True |
| Equivalencia Turtle/JSON-LD enriquecidos | True |

Las siete métricas de t08 alcanzaron el 100 %; se documentaron 14 avisos de anomalías, conservados sin eliminación automática.

Las seis incidencias del almacén se mantienen sin corregir como limitaciones explícitas:

| Control | Esperado | Obtenido |
|---|---:|---:|
| Municipios (incluido 03000) | 142 | 139 |
| Registros del parque municipal | 852 | 834 |
| Registros de la vista materializada | 846 | 828 |
| Estaciones con código INE inexistente | 0 | 1 |
| Registros OCM asignados a 03000 | 0 | 1 |
| Años sin puntos públicos registrados | 0 | 2 |

Las incidencias del almacén no implican fallo de ejecución del ETL. Se mantienen documentadas en [integración y validación del almacén](documentacion/04_integracion_validacion_almacen.md). Las pruebas RDF ficticias ejecutaron ocho consultas SPARQL y detectaron los seis tipos de inconsistencias introducidas. El informe del grafo original registra cero errores y cinco advertencias; no debe confundirse con una nueva ejecución de todas las consultas sobre el grafo enriquecido.

## 11. Visualizaciones

Se han generado 12 visualizaciones (V01–V12) en PNG y SVG, junto con resultados CSV, para estudiar la evolución temporal, la distribución territorial, la composición de la red y la relación entre demanda y cobertura. Los resultados se obtienen del almacén PostgreSQL mediante consultas de solo lectura.

Para reproducirlas desde la raíz:

```powershell
cd visualizaciones/scripts
python generar_visualizaciones_apd.py
```

La conexión emplea variables de entorno `PG_HOST`, `PG_PORT`, `PG_DB`, `PG_USER`, `PG_PASS` o solicita las credenciales necesarias de forma interactiva.

Resultados de la ejecución del 10/12/2026 (138 municipios incluidos):

- En 2025: 29.890 vehículos enchufables estimados y 2.010 tomas públicas registradas.
- Entre 2022 y 2025: crecimiento del 895,0 % de las tomas registradas y del 217,4 % del parque estimado.
- En 2025: 43 municipios sin tomas públicas registradas; Polop presenta 115 vehículos estimados por toma.
- Ratio provincial orientativo M8: 2,24 en 2025; no certifica cumplimiento jurídico de AFIR.

Los resultados indican una mejora de la cobertura registrada, con desequilibrios municipales. No demuestran por sí solos un aumento equivalente de instalaciones físicas ni suficiencia de la red.

- [Documentación y análisis de visualizaciones](documentacion/06_visualizaciones_analisis.md).
- [Figuras](visualizaciones/figuras/apartado6/).
- [Resultados CSV](visualizaciones/resultados/apartado6/).

## 12. Limitaciones

- La serie histórica de recarga se basa en OCM y acumula registros sin bajas; las fechas disponibles no equivalen necesariamente a fechas de instalación. Los ceros de 2020 y 2021 no demuestran ausencia física de recarga.
- El parque BEV/PHEV es estimado; se utiliza el distintivo CERO como aproximación al parque enchufable.
- Tres municipios y 18 registros municipio-año quedaron excluidos por incidencias de carga. El análisis temporal abarca 138 municipios.
- La deduplicación exacta no elimina necesariamente todas las coincidencias aproximadas entre fuentes.
- Estaciones, registros de conectores y tomas tienen granularidades diferentes.
- El grafo original incluye OCM y DGT, no OSM; doce recursos carecen de corriente y las potencias se expresan como texto convertible a número.
- El código generador original está disponible; queda pendiente verificar la equivalencia del grafo entregado con una nueva extracción del almacén actual (1.324 registros frente a 2.000 recursos del grafo original). La coincidencia de URI y la validación SHACL no constituyen una auditoría independiente de identidad de Wikidata.
- Algunos procesos utilizan rutas absolutas y requieren configuración local.
- No se dispone de ocupación efectiva, demanda turística ni desplazamientos intermunicipales; los indicadores son descriptivos y no acreditan cumplimiento normativo.

## 13. Gestión de archivos de gran tamaño

El repositorio utiliza Git LFS para almacenar los archivos de mayor tamaño, especialmente los ficheros de matriculaciones y bajas de la DGT y el XML de infraestructura de recarga.

La configuración se encuentra en `.gitattributes`.

## 14. Licencias y atribuciones

Proyecto desarrollado con fines académicos en la Universidad de Alicante. Los datos originales pertenecen a sus respectivos organismos y proveedores. Las condiciones de uso y redistribución dependen de cada fuente; la [licencia MIT](LICENSE) del código y documentación técnica originales no sustituye esas condiciones. Véase [LICENSE-DATA.md](LICENSE-DATA.md).

Referencias de los recursos empleados:

- [DGT](https://www.dgt.es/)
- [Open Charge Map](https://openchargemap.org/)
- [OpenStreetMap](https://www.openstreetmap.org/)
- [INE](https://www.ine.es/)
- [Wikidata](https://www.wikidata.org/)
- [Schema.org](https://schema.org/)

Las referencias de descarga y recuperación de fuentes se recogen también en [la documentación de fuentes](documentacion/fuentes/LEEME_ficheros_que_faltan.md). Queda pendiente verificar individualmente las condiciones de redistribución de los datasets externos y sus derivados.

## 15. Estado del proyecto

Estado a 11/12/2026: almacén dimensional implementado, ETL ejecutado y controles de calidad documentados, grafo RDF enriquecido con Wikidata y validado mediante SHACL, y visualizaciones generadas. Se conservan los resultados y las evidencias en el repositorio.

Se han incorporado los tres diseños del almacén, los scripts originales de generación RDF, la adaptación de la extracción a Windows y los archivos de licencia.

La [memoria final del proyecto](Memoria_APD.pdf) está incorporada en la raíz del repositorio. La última ejecución completa del ETL, documentada en la memoria, se realizó el 11/12/2026 en 50,4 segundos. Las siete métricas de t08 se mantienen al 100 %. Se conservan las seis incidencias del almacén como limitaciones conocidas.

La documentación y los resultados están preparados para la entrega académica. Queda pendiente verificar individualmente las condiciones de redistribución de fuentes externas y comprobar la reproducción integral del grafo RDF original desde el almacén actual.
