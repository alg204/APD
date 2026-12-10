# Apartado 3 · Diseño del almacén de datos

Proyecto: vehículo eléctrico y recarga en la provincia de Alicante.

## Diseño conceptual

![Modelo conceptual](01_modelo_conceptual.svg)

El problema exige comparar oferta de recarga y parque electrificado por municipio y periodo, localizar déficits y estudiar potencia y acceso. La estación contiene conectores o grupos de tomas; el operador gestiona estaciones; la fuente identifica la procedencia de las observaciones. El parque se registra agregado por municipio y año. La calidad del aire se contempla como ampliación, sin afirmar que se haya cargado o analizado. Las cardinalidades representan el modelo de dominio, no tablas independientes de estaciones de recarga.

## Diseño lógico

![Modelo lógico](02_modelo_logico.svg)

Se emplea una constelación con tres hechos y nueve dimensiones. Municipio y tiempo son dimensiones conformadas. Separar granos evita multiplicar el parque anual al unirlo directamente con conectores individuales.

| Hecho | Granularidad | Medidas principales |
|---|---|---|
| `fact_punto_recarga` | Conector o grupo de conectores iguales de una estación, fecha y fuente | Potencia kW, tomas, potencia total, indicador rápido |
| `fact_parque_municipio` | Municipio a 31 de diciembre de cada año | Población, parque, distintivos, BEV/PHEV estimados |
| `fact_calidad_aire` | Estación de aire, contaminante y año | Media anual y porcentaje de horas válidas |

Las dimensiones son tiempo, municipio, fuente, acceso, operador, conector, rango de potencia, estación de aire y contaminante. El código INE es clave natural municipal; se usan claves sustitutas para catálogos y municipio, y fecha_id codifica AAAAMMDD. Los identificadores de origen de estación y conector permanecen en el hecho. El parque y el aire tienen claves primarias compuestas; recarga tiene hecho_id y una restricción de unicidad por fecha, fuente y ambos identificadores de origen.

## Diseño físico

![Modelo físico](03_modelo_fisico.svg)

PostgreSQL 16 y PostGIS 3 según los scripts. `stg` separa los datos intermedios de Pentaho, `dw` contiene los hechos, dimensiones y vistas, y `etl.log_calidad` registra métricas de carga. El diagrama muestra las tablas de los scripts 02–03 y las vistas principales; no enumera tablas staging. Las flechas continuas son claves ajenas, de dimensión a hecho (o dimensión relacionada); las discontinuas indican dependencias de vistas. Los tipos SERIAL representan la declaración SQL, no el tipo devuelto por el catálogo PostgreSQL.

Se usan geometrías MultiPolygon y Point con SRID 4326, índices GiST para operaciones espaciales y B-tree para filtrado y agrupación por claves. Se utilizan tipos NUMERIC para potencia y medidas decimales, restricciones CHECK para dominios y claves foráneas para integridad referencial. Potencia total se calcula como potencia por número de tomas; recarga rápida se define desde 50 kW. Las vistas agregan antes de combinar hechos; la vista materializada municipal facilita el análisis y requiere refresco tras la carga. El ratio AFIR municipal es un indicador analítico, no una certificación de cumplimiento normativo.

## Implementación y evidencia

Scripts en [../sql](../sql): 01 esquema, 02 dimensiones, 03 hechos, 04 índices, 05 vistas, 06–10 cargas/correcciones y 11 validación. La estructura de las tablas y vista materializada se contrasta con los CSV de [evidencias](../../documentacion/evidencias/). El diseño físico incluye estructuras declaradas aunque no se haya acreditado su carga (especialmente aire y log ETL).

El informe de validación disponible contiene 51 controles, 45 OK y 6 ERROR: dimensión municipio (139 de 142), parque (834 de 852), vista municipal (828 de 846), un código INE ausente en staging respecto a la dimensión, un hecho OCM asignado al municipio técnico 03000 y dos años sin recarga pública en la serie provincial 2020–2025. No se presentan estas incidencias como resueltas. Las fechas OCM no equivalen necesariamente a la fecha de puesta en servicio; debe documentarse la limitación temporal y el uso de estimaciones BEV/PHEV.

Documentación reconstruida a partir del SQL existente y las evidencias del almacén, sin cambios en la base de datos. El documento de seguimiento de noviembre es una propuesta previa, no la descripción definitiva.
