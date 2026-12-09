# 05c — Validación del grafo RDF mediante SHACL y SPARQL

**Proyecto:** APD — Infraestructura de recarga y movilidad eléctrica en la provincia de Alicante  
**Responsable:** Adrián  
**Fecha:** 09/12/2026

## 1. Objetivo

El objetivo de esta fase es garantizar la calidad estructural y semántica de las tripletas RDF generadas a partir del almacén de datos del proyecto.

Para ello, se ha desarrollado un sistema de validación que combina restricciones SHACL y consultas SPARQL, permitiendo detectar inconsistencias, valores incorrectos, identificadores duplicados y relaciones inválidas entre entidades.

## 2. Herramientas utilizadas

- Python 3.11.
- RDFLib 7.6.0: carga, procesamiento y consulta de grafos RDF.
- PySHACL 0.40.2: validación de restricciones SHACL.
- SPARQL: consultas y controles de calidad semántica.
- Turtle: formato de representación de tripletas RDF.

## 3. Modelo semántico

Se ha utilizado un modelo provisional basado en el vocabulario schema.org:

| Entidad | Clase |
|---|---|
| Estación de recarga | schema:CivicStructure |
| Municipio | schema:AdministrativeArea |
| Operador | schema:Organization |
| Coordenadas | schema:GeoCoordinates |
| Características técnicas | schema:PropertyValue |

Las entidades principales se identifican mediante URI individuales bajo el espacio de nombres https://example.org/apd/.

Este modelo deberá contrastarse con el utilizado en la generación definitiva de tripletas.

## 4. Validación mediante SHACL

El archivo `shapes.ttl` contiene cinco restricciones de tipo NodeShape destinadas a validar:

- La existencia de identificadores y nombres.
- El formato de los códigos INE municipales.
- La relación entre estaciones y municipios.
- La estructura de las coordenadas geográficas.
- Los rangos válidos de latitud y longitud.
- La existencia de nombres y valores en las características técnicas.
- La coherencia de las relaciones entre operadores y estaciones.

El script `validar_rdf.py` automatiza la carga de uno o varios archivos RDF, ejecuta las restricciones y genera un informe con las estadísticas del grafo y el resultado de la validación.

## 5. Validación mediante SPARQL

Se han desarrollado ocho consultas:

1. Recuento total de tripletas.
2. Recuento de entidades por clase.
3. Distribución de estaciones por municipio.
4. Detección de estaciones sin municipio válido.
5. Detección de coordenadas fuera de rango.
6. Detección de identificadores duplicados.
7. Identificación de enlaces a Wikidata.
8. Identificación de municipios sin enlaces a Wikidata.

Las consultas se almacenan en `consultas_validacion.sparql` y se ejecutan automáticamente mediante `ejecutar_sparql.py`.

## 6. Pruebas realizadas

### 6.1. Prueba positiva

Se ha creado un grafo ficticio compuesto por 24 tripletas RDF, que representa una estación de recarga, un municipio, un operador y sus relaciones.

Resultados:

- Validación SHACL: Conforms: True.
- Infracciones SHACL: 0.
- Estaciones sin municipio válido: 0.
- Coordenadas incorrectas: 0.
- Identificadores duplicados: 0.
- Consultas SPARQL ejecutadas correctamente: 8.
- Errores de ejecución: 0.

La ausencia de enlaces a Wikidata es intencionada en este grafo de prueba.

### 6.2. Prueba negativa

Se ha generado un segundo grafo ficticio introduciendo deliberadamente seis tipos de inconsistencias:

- Código INE incorrecto.
- Estación sin nombre.
- Referencia a un municipio inexistente.
- Latitud fuera de rango.
- Característica técnica sin valor.
- Identificador de estación duplicado.

Resultados:

| Control | Resultado |
|---|---|
| Validación SHACL | Conforms: False |
| Infracciones SHACL | 5 |
| Estaciones sin municipio válido | 1 |
| Coordenadas incorrectas | 1 |
| Identificadores duplicados | 1 |
| Consultas SPARQL correctas | 8 |
| Errores de ejecución | 0 |

La combinación de ambos mecanismos ha permitido detectar los seis tipos de errores introducidos en esta prueba controlada.

## 7. Archivos generados

Todos los archivos se encuentran en la carpeta `semantica/` del proyecto.

| Archivo | Descripción |
|---|---|
| shapes.ttl | Restricciones SHACL |
| validar_rdf.py | Script de validación automática |
| consultas_validacion.sparql | Consultas de comprobación |
| ejecutar_sparql.py | Ejecución automática de consultas |
| prueba_rdf.ttl | Grafo ficticio válido |
| prueba_rdf_incorrecta.ttl | Grafo ficticio con errores |
| resultados_validacion.txt | Informe SHACL positivo |
| resultados_validacion_negativa.txt | Informe SHACL negativo |
| resultados_sparql.txt | Informe SPARQL positivo |
| resultados_sparql_negativa.txt | Informe SPARQL negativo |

## 8. Reproducibilidad

Desde la carpeta `semantica/`, ejecutar:

**Pruebas positivas:**

```powershell
python validar_rdf.py
python ejecutar_sparql.py
```

**Pruebas negativas:**

```powershell
python validar_rdf.py prueba_rdf_incorrecta.ttl --salida resultados_validacion_negativa.txt
python ejecutar_sparql.py prueba_rdf_incorrecta.ttl --salida resultados_sparql_negativa.txt
```

La validación SHACL negativa devuelve intencionadamente un código de salida distinto de cero.

## 9. Limitaciones y trabajo pendiente

Las pruebas realizadas corresponden a grafos ficticios controlados y no al conjunto definitivo de datos del proyecto.

Las restricciones actuales verifican la estructura semántica y determinados criterios de calidad, pero no garantizan por sí solas la cobertura completa del almacén de datos, la pertenencia geográfica a la provincia de Alicante ni la identidad real de las entidades enlazadas con Wikidata.

La integración final requerirá comprobar la compatibilidad del vocabulario, las URI, los tipos de datos y la correspondencia con los registros de PostgreSQL.

Los grafos de prueba no deben incorporarse al grafo definitivo.

## 10. Conclusiones

Se ha desarrollado y probado satisfactoriamente un sistema automatizado de validación RDF basado en SHACL y SPARQL.

Las pruebas positivas y negativas demuestran que los mecanismos implementados aceptan el grafo válido y detectan las inconsistencias introducidas deliberadamente.

El sistema queda preparado para su adaptación, integración y ejecución sobre las tripletas definitivas del proyecto.