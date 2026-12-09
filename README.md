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
│   └── sql/
├── datos/
│   ├── origen/
│   ├── intermedios/
│   └── procesados/
├── ETL/
│   ├── trabajos/
│   └── transformaciones/
├── documentacion/
├── semantica/
├── visualizaciones/
├── .gitattributes
├── .gitignore
├── requirements.txt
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

## 7. Instalación y configuración

### 7.1. Requisitos previos

Es necesario disponer de:

- Git y Git LFS.
- Python 3.11.
- PostgreSQL con la extensión PostGIS.
- Pentaho Data Integration y una versión compatible de Java.

### 7.2. Descargar el repositorio

Clonar el repositorio utilizando la URL proporcionada por GitHub.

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

La carpeta `semantica/` contiene los recursos relacionados con la representación semántica del proyecto.

La validación combina restricciones SHACL y consultas SPARQL para comprobar la estructura y coherencia de las entidades RDF.

Para ejecutar las pruebas positivas:

```powershell
cd semantica
python validar_rdf.py
python ejecutar_sparql.py
```

Para ejecutar las pruebas negativas:

```powershell
python validar_rdf.py prueba_rdf_incorrecta.ttl --salida resultados_validacion_negativa.txt
python ejecutar_sparql.py prueba_rdf_incorrecta.ttl --salida resultados_sparql_negativa.txt
```

Los grafos de prueba contienen datos ficticios y no deben incorporarse al grafo definitivo.

La integración y validación del conjunto definitivo de tripletas se encuentra en desarrollo.

## 10. Control de calidad

El proyecto incorpora mecanismos de:

- Validación de campos obligatorios.
- Normalización de datos.
- Detección de valores incorrectos.
- Detección de duplicados exactos.
- Comprobación de relaciones entre entidades.
- Validación de coordenadas geográficas.
- Registro de incidencias.
- Validación semántica mediante SHACL y SPARQL.

Las pruebas realizadas sobre los grafos RDF ficticios han permitido ejecutar correctamente ocho consultas SPARQL y detectar los seis tipos de inconsistencias introducidos deliberadamente.

## 11. Visualizaciones

Las visualizaciones tienen como finalidad analizar:

- La evolución temporal de la infraestructura de recarga.
- La evolución del parque de vehículos eléctricos.
- La distribución territorial de las estaciones.
- Los posibles déficits municipales de infraestructura.

Los scripts y resultados disponibles se almacenan en `visualizaciones/`.

## 12. Limitaciones

- La fecha de registro de una estación en OCM no equivale necesariamente a su fecha de instalación.
- Parte de los valores históricos de vehículos BEV y PHEV se obtiene mediante estimaciones.
- Existen posibles coincidencias geográficas entre estaciones procedentes de distintas fuentes que requieren una deduplicación adicional.
- La carga del parque municipal presenta registros rechazados asociados a tres municipios.
- Algunos procesos utilizan rutas absolutas.
- La validación semántica definitiva requiere la integración de los archivos RDF finales.

Estas limitaciones se tienen en cuenta al interpretar los resultados del proyecto.

## 13. Gestión de archivos de gran tamaño

El repositorio utiliza Git LFS para almacenar los archivos de mayor tamaño, especialmente los ficheros de matriculaciones y bajas de la DGT y el XML de infraestructura de recarga.

La configuración se encuentra en `.gitattributes`.

## 14. Licencias y atribuciones

Los datos originales pertenecen a sus respectivos organismos y proveedores.

Su utilización y redistribución están sujetas a las condiciones de licencia de cada fuente.

Proyecto desarrollado con fines académicos.

## 15. Estado del proyecto

Proyecto en desarrollo.

La estructura del almacén, el proceso ETL y las herramientas de validación semántica se encuentran implementados. La integración semántica definitiva, las visualizaciones y la documentación final están pendientes de cierre.