# Integración de la validación automática del almacén

**Proyecto:** APD — Infraestructura de recarga y movilidad eléctrica en Alicante  
**Fecha:** 09/12/2026

## Objetivo

Automatizar los controles técnicos de calidad del almacén de datos PostgreSQL al finalizar el proceso ETL.

## Implementación

Se ha integrado la transformación `t11_validacion_bd.ktr` en el trabajo principal `j00_carga_almacen.kjb`.

La transformación se ejecuta después del refresco de los indicadores y antes de la finalización del trabajo.

Se han establecido dos rutas de salida:

- Ejecución satisfactoria: finalización del trabajo.
- Fallo de ejecución: aborto del trabajo.

La transformación es de solo lectura respecto al almacén y no modifica las tablas de PostgreSQL.

Las incidencias de calidad se registran en los informes CSV sin provocar automáticamente el aborto del ETL.

## Archivos utilizados

- `almacen/sql/11_validacion_almacen.sql`
- `ETL/transformaciones/t11_validacion_bd.ktr`
- `ETL/trabajos/j00_carga_almacen.kjb`

## Archivos generados

- `datos/calidad/t11_validacion_bd.csv`
- `datos/calidad/t11_errores_bd.csv`

El primer archivo contiene todos los controles ejecutados. El segundo contiene únicamente los controles cuyo estado es ERROR.

## Resultados

La ejecución completa del trabajo principal realizada el 9 de diciembre de 2026 finalizó satisfactoriamente.

| Indicador | Resultado |
|---|---:|
| Duración total | 45,7 segundos |
| Controles ejecutados | 51 |
| Controles superados | 45 |
| Incidencias de calidad | 6 |
| Porcentaje de cumplimiento | 88,24 % |
| Errores de ejecución de t11 | 0 |

## Incidencias y limitaciones

- Ausencia de tres municipios en la dimensión municipal.
- Rechazo de 18 registros del parque municipal.
- Diferencia de 18 registros en la vista materializada del parque.
- Una estación con código INE inexistente en la dimensión municipio.
- Un hecho OCM asignado al municipio desconocido.
- Dos años sin puntos públicos de recarga registrados en la vista anual.

La ausencia de los tres municipios y los correspondientes registros rechazados se mantiene como una limitación conocida, aceptada por la profesora.

La incidencia temporal debe tenerse en cuenta en la interpretación de la evolución histórica de la infraestructura.

## Seguridad y reproducibilidad

Las conexiones a PostgreSQL utilizan variables de configuración locales de Pentaho. Las contraseñas no se incluyen en el repositorio GitHub.

## Conclusión

Se ha integrado y comprobado satisfactoriamente la validación automatizada del almacén dentro del proceso ETL principal.

El sistema permite ejecutar de forma reproducible los 51 controles técnicos y conservar evidencias de las incidencias detectadas después de cada carga.