# Apartado 4. Implementación de los procesos ETL y carga del almacén de datos

## 4.1. Introducción

En este apartado se describe la implementación de los procesos de extracción, transformación y carga (ETL) desarrollados para el proyecto APD, orientado al análisis de la infraestructura de recarga y su relación con el parque de vehículos eléctricos en la provincia de Alicante.

El objetivo de esta fase ha sido integrar fuentes de datos heterogéneas en un almacén de datos centralizado, garantizando la normalización de la información, la correspondencia con las dimensiones del modelo y la ejecución controlada de los procesos.

## 4.2. Herramientas utilizadas

Para implementar los procesos se han utilizado las siguientes herramientas:

- **Pentaho Data Integration 10.2 (Spoon):** diseño y ejecución de transformaciones y trabajos ETL.
- **PostgreSQL 19:** almacenamiento de las dimensiones, tablas de hechos y datos intermedios.
- **PostGIS:** gestión de información geográfica y geometrías de los puntos de recarga.
- **pgAdmin 4:** administración de la base de datos y ejecución de consultas de validación.
- **Visual Studio Code:** edición y mantenimiento de los scripts SQL.

La base de datos utilizada se denomina `apd_recarga`. Los datos intermedios se almacenan principalmente en el esquema `stg`, mientras que el almacén analítico utiliza el esquema `dw`.

## 4.3. Organización de los procesos ETL

Los procesos se organizan mediante un trabajo principal denominado `j00_carga_almacen.kjb`, que coordina las distintas transformaciones y trabajos auxiliares.

El flujo de ejecución validado comprende:

1. Preparación de los datos del parque de vehículos (`t07`).
2. Validación de calidad de los datos (`t08`).
3. Evaluación del parámetro `CARGAR_BD`.
4. Carga de la dimensión municipio (`j01`).
5. Comprobación de la dimensión tiempo (`t02`).
6. Carga de estaciones OCM en staging (`t09`).
7. Carga de conectores OCM en staging (`t10`).
8. Carga de hechos OCM en el almacén (`j02`).
9. Procesamiento de las fuentes OCM, DGT y OSM (`t03`, `t04` y `t05`).
10. Deduplicación e integración de fuentes (`t06`).
11. Carga de los hechos del parque municipal (`t07b`).
12. Actualización de los indicadores analíticos.
13. Finalización del trabajo.

El trabajo incorpora conexiones de éxito y rutas de error que permiten controlar la secuencia de ejecución.

El parámetro `CARGAR_BD` determina si se continúa con la fase de carga en PostgreSQL. La ejecución completa se ha validado utilizando el valor `S`.

## 4.4. Resultado de la ejecución general

El 7 de diciembre de 2026 se ejecutó el trabajo `j00_carga_almacen.kjb` utilizando Pentaho local.

El registro de ejecución confirma que las entradas principales finalizaron correctamente, incluida la carga de hechos OCM, la deduplicación de fuentes, la carga del parque municipal y la actualización de indicadores.

La evidencia se conserva en:

`C:\APD\documentacion\evidencias\j00_ejecucion_completa_20261207.log`

Los resultados cuantitativos, las pruebas de integridad, el tratamiento de duplicados y las incidencias de calidad se documentarán en las siguientes secciones.

## 4.5. Integración de los datos de Open Charge Map (OCM)

### 4.5.1. Preparación y carga de datos en staging

Para integrar la información sobre infraestructura de recarga eléctrica procedente de Open Charge Map (OCM), se implementaron dos transformaciones en Pentaho Data Integration:

- `t09_staging_ocm.ktr`: carga de estaciones de recarga.
- `t10_staging_ocm_conectores.ktr`: carga de los conectores asociados a las estaciones.

Ambas transformaciones leen archivos CSV previamente preparados y almacenan la información en el esquema `stg` de PostgreSQL.

La ejecución permitió procesar:

| Tabla de destino | Registros |
|---|---:|
| `stg.ocm_estaciones` | 917 |
| `stg.ocm_conectores` | 1.330 |

El uso del esquema staging permite separar los datos de origen de las estructuras analíticas del almacén, facilitando su tratamiento y validación.

### 4.5.2. Carga de la tabla de hechos

La carga de la infraestructura OCM en el almacén se implementó mediante el trabajo `j02_carga_fact_punto_recarga.kjb`.

Este trabajo ejecuta el script SQL `08_ejecutar_carga_fact_punto_recarga.sql`, que inserta los datos de los conectores en `dw.fact_punto_recarga`.

Durante la carga se realizan las siguientes operaciones:

- Selección de registros pertenecientes a la provincia de Alicante mediante su código INE.
- Correspondencia de cada registro con las dimensiones de municipio, tiempo, fuente, acceso, operador, conector y rango de potencia.
- Construcción de geometrías espaciales de tipo `POINT` utilizando PostGIS y el sistema de referencia EPSG:4326.
- Determinación del estado operativo de los conectores, evitando valores nulos.
- Clasificación de conectores no reconocidos en la categoría genérica «Otro».
- Utilización del municipio técnico `03000` cuando no es posible establecer una correspondencia municipal.
- Prevención de duplicados mediante `ON CONFLICT DO NOTHING`.

Los atributos derivados `potencia_total_kw` y `es_rapido` se calculan automáticamente en PostgreSQL mediante columnas generadas.

### 4.5.3. Resultados de la carga

La ejecución individual de `j02` permitió cargar correctamente **1.324 conectores OCM correspondientes a 915 estaciones distintas de la provincia de Alicante**.

Los resultados obtenidos fueron:

| Indicador | Resultado |
|---|---:|
| Conectores cargados | 1.324 |
| Estaciones distintas | 915 |
| Conectores operativos | 1.216 |
| Conectores rápidos (≥ 50 kW) | 445 |
| Registros sin geometría | 0 |
| Conectores sin operador identificado | 0 |

Estos resultados permiten disponer de información estructurada sobre la infraestructura de recarga, sus características técnicas y su localización geográfica.

### 4.5.4. Validación de integridad e idempotencia

Una vez realizada la carga, se ejecutaron consultas SQL destinadas a comprobar la integridad de las relaciones con las dimensiones y la calidad de la información almacenada.

Las comprobaciones de municipios, fechas, operadores, conectores, accesos, rangos de potencia y sistemas de referencia espacial no detectaron referencias inválidas.

También se volvió a ejecutar el trabajo de carga para verificar su comportamiento ante una ejecución repetida.

La comprobación posterior confirmó que la tabla conservaba los 1.324 registros OCM y que no existían duplicados según la clave compuesta por fecha, fuente, estación y conector de origen.

Por tanto, el proceso de carga OCM demostró ser idempotente para los datos utilizados en las pruebas.

### 4.5.5. Integración con el trabajo principal

Las transformaciones `t09` y `t10`, junto con el trabajo `j02`, se incorporaron al trabajo general `j00_carga_almacen.kjb`.

La secuencia utilizada fue:

`t02 → t09 → t10 → j02 → t03`

Durante la ejecución general del 7 de diciembre de 2026 se comprobó que los tres nuevos componentes finalizaron correctamente y que los registros OCM permanecían íntegros después de ejecutar toda la cadena ETL.

## 4.6. Procesamiento de las fuentes DGT y OSM

### 4.6.1. Procesamiento de los datos DGT

La Dirección General de Tráfico (DGT) constituye una de las fuentes utilizadas para analizar la presencia de vehículos eléctricos y su relación con la infraestructura de recarga.

El procesamiento se organizó mediante las siguientes transformaciones:

- `t07_parque_vehiculos.ktr`: preparación de la información del parque de vehículos y de los movimientos de matriculación y baja.
- `t04_dgt.ktr`: procesamiento de los puntos procedentes de la fuente DGT.
- `t07b_carga_parque_bd.ktr`: carga de los registros del parque municipal en PostgreSQL.

Durante la ejecución general se procesaron 321.590 registros de movimientos de matriculación y baja, de los cuales 15.048 correspondían al ámbito territorial seleccionado mediante los filtros de la transformación.

También se procesaron 852 registros municipales del parque correspondientes a la provincia de Alicante.

La transformación `t07b` permitió procesar 834 registros en el paso de carga de `dw.fact_parque_municipio`. Otros 18 registros fueron enviados al archivo de rechazos al no superar la comprobación de correspondencia municipal.

Estos rechazos quedaron registrados para su posterior análisis.

### 4.6.2. Procesamiento de los puntos OSM

OpenStreetMap (OSM) se incorporó como fuente complementaria de información geográfica sobre infraestructura de recarga.

La transformación `t05_osm.ktr` forma parte del trabajo general y precede al proceso de integración y deduplicación.

En la ejecución de `t06` se leyeron 223 registros procedentes del archivo de puntos OSM previamente preparado.

Su utilización permite incorporar una fuente geográfica adicional al proceso de comparación de estaciones.

## 4.7. Integración y deduplicación de fuentes

La transformación `t06_dedup_fuentes.ktr` integra registros procedentes de OCM, DGT y OSM.

El proceso realiza la preparación y normalización de campos, la incorporación del identificador de fuente, la unificación de estructuras y la identificación de registros duplicados.

Los datos procesados durante la ejecución fueron:

| Fuente | Registros |
|---|---:|
| OCM | 916 |
| DGT | 670 |
| OSM | 223 |
| **Total integrado** | **1.809** |

Tras ordenar los registros por coordenadas y aplicar la detección de duplicados exactos, se obtuvieron:

| Resultado | Registros |
|---|---:|
| Estaciones únicas | 1.789 |
| Duplicados exactos detectados | 20 |
| Total analizado | 1.809 |

Las estaciones únicas y los duplicados se almacenaron en archivos de salida diferenciados.

Esta operación permitió disponer de un conjunto consolidado de estaciones, evitando contabilizar repetidamente los registros identificados como duplicados exactos.

El proceso de deduplicación por coincidencia exacta no garantiza la detección de todos los duplicados geográficos posibles, por lo que este aspecto constituye una limitación metodológica.

## 4.8. Validación de calidad de los datos

La transformación `t08_validacion.ktr` realiza comprobaciones de calidad sobre los datos del parque de vehículos y los movimientos DGT.

Durante la ejecución general se procesaron:

- 852 registros del parque municipal.
- 1.028 registros agregados de movimientos.
- 7 métricas de calidad.
- 14 registros de incidencias detectadas.

Los resultados se exportaron a los archivos:

- `t08_metricas_calidad.csv`
- `t08_incidencias.csv`

La ejecución de las transformaciones finalizó sin errores técnicos, aunque se conservaron las incidencias identificadas para su interpretación y documentación.

Debe distinguirse entre una ejecución ETL correcta y la ausencia completa de problemas de calidad en los datos.

## 4.9. Incidencias y limitaciones identificadas

Durante las pruebas de integración se identificaron los siguientes resultados que requieren consideración:

| Tipo de incidencia | Registros |
|---|---:|
| Incidencias de calidad del parque | 14 |
| Duplicados exactos detectados en la integración de fuentes | 20 |
| Registros rechazados en la carga del parque municipal | 18 |

Los 14 registros de incidencias fueron detectados en la fase de validación. Los 20 duplicados corresponden al proceso de consolidación de fuentes. Los 18 rechazos fueron identificados durante la correspondencia con la dimensión municipio.

Estas cifras representan controles distintos y no deben interpretarse como un único conjunto de errores.

En conjunto, las validaciones permiten conocer las limitaciones de los datos originales y conservar evidencias de las decisiones tomadas durante el proceso ETL.

## 4.10. Pruebas de ejecución e integración

Para verificar el funcionamiento de los procesos ETL se realizaron pruebas individuales y una prueba de integración del trabajo general.

### 4.10.1. Pruebas individuales de carga OCM

Se ejecutó el trabajo `j02_carga_fact_punto_recarga.kjb` para comprobar la inserción de conectores en `dw.fact_punto_recarga`.

Durante las primeras ejecuciones se identificaron incompatibilidades entre las instrucciones SQL y las restricciones del esquema del almacén de datos.

En concreto, se corrigieron los intentos de insertar valores explícitos en las columnas generadas `potencia_total_kw` y `es_rapido`. También se modificó el cálculo de `es_operativo` para garantizar un valor booleano no nulo.

Tras aplicar las correcciones, el trabajo finalizó correctamente.

### 4.10.2. Validación de datos cargados

Se realizaron consultas SQL sobre el almacén para comprobar la integridad y consistencia de los registros OCM.

Los resultados fueron:

| Comprobación | Resultado |
|---|---:|
| Hechos OCM cargados | 1.324 |
| Conectores distintos | 1.324 |
| Registros duplicados | 0 |
| Referencias municipales inválidas | 0 |
| Referencias temporales inválidas | 0 |
| Referencias de operadores inválidas | 0 |
| Referencias de conectores inválidas | 0 |
| Referencias de acceso inválidas | 0 |
| Referencias de rango de potencia inválidas | 0 |
| Geometrías nulas | 0 |
| Geometrías con SRID incorrecto | 0 |

Estas comprobaciones verificaron la correspondencia de los hechos con las dimensiones del modelo y el correcto tratamiento de la información espacial.

### 4.10.3. Prueba de idempotencia

Se repitió la ejecución del trabajo de carga OCM sobre datos previamente insertados.

La consulta posterior confirmó que el número de hechos permanecía en 1.324 y que no existían duplicados según la clave compuesta utilizada por el almacén.

El proceso demostró así un comportamiento idempotente para el conjunto de datos utilizado durante las pruebas.

### 4.10.4. Prueba de integración general

El 7 de diciembre de 2026 se ejecutó el trabajo principal `j00_carga_almacen.kjb` con el parámetro `CARGAR_BD = S`.

La ejecución comenzó a las 17:26:56 y finalizó a las 17:27:38.

El registro confirmó la ejecución satisfactoria de las transformaciones y trabajos integrados:

- Preparación y validación de datos DGT.
- Carga de la dimensión municipio.
- Comprobación de la dimensión tiempo.
- Carga de estaciones y conectores OCM en staging.
- Carga de los hechos OCM.
- Procesamiento de las fuentes OCM, DGT y OSM.
- Deduplicación e integración de estaciones.
- Carga del parque municipal.
- Refresco de los indicadores analíticos.

Las entradas principales finalizaron con resultado satisfactorio (`result=[true]`).

Después de esta ejecución se comprobó nuevamente que el almacén conservaba 1.324 hechos OCM, con 1.324 identificadores de conector distintos y sin duplicados, geometrías nulas ni operadores sin identificar.

La evidencia completa de ejecución se conserva en:

`C:\APD\documentacion\evidencias\j00_ejecucion_completa_20261207.log`

## 4.11. Conclusiones del apartado

La implementación de los procesos ETL ha permitido integrar fuentes de información heterogéneas sobre infraestructura de recarga y vehículos eléctricos en un almacén de datos PostgreSQL.

Pentaho Data Integration se ha utilizado para organizar las transformaciones, automatizar las cargas y controlar el orden de ejecución de los diferentes componentes.

La utilización de esquemas de staging y de almacén analítico permite separar los datos de entrada de la información estructurada utilizada para el análisis.

Los resultados de las pruebas han confirmado el funcionamiento de la carga OCM, la integridad de sus relaciones dimensionales y la prevención de duplicados en ejecuciones repetidas.

Asimismo, la ejecución general ha demostrado que las transformaciones y los trabajos desarrollados pueden ejecutarse de manera coordinada.

Se han documentado las incidencias de calidad, los registros rechazados y las limitaciones de la deduplicación, que deberán considerarse al interpretar los resultados analíticos.

En conclusión, se dispone de una infraestructura ETL funcional y validada para los conjuntos de datos procesados, que constituye la base para la siguiente fase de explotación y análisis del almacén de datos.