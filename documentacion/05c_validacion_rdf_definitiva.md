# 05c — Adaptación de la validación al grafo real

Responsable: Adrián. Complemento a la documentación de pruebas ficticias.

## Modelo
El grafo entregado por Oussama utiliza schema:Place para los registros de recarga, identificadores enteros, schema:provider para operadores y schema:containedInPlace para municipios. Las URI pertenecen a https://apd-recarga.es/recurso/. Los registros no deben interpretarse automáticamente como estaciones físicas únicas: el almacén define el grano como conector o grupo de conectores por fecha y fuente.

## Controles
- SHACL: clases, cardinalidad, referencias, tipos de identificadores y coordenadas, rangos y propiedades.
- SPARQL: ocho consultas sobre recuentos, fuentes, referencias, coordenadas, duplicados y Wikidata.
- Python: igualdad de grafos Turtle y JSON-LD, coherencia URI/identificador, potencia, número de tomas, indicador de recarga rápida y propiedades ausentes.
- PostgreSQL (opcional): comparación de conjuntos de identificadores bajo la hipótesis identifier = hecho_id, que deberá confirmarse con el generador. No equivale a comparar todos los atributos.

## Resultados preliminares comprobados
Los dos formatos contienen 108.292 tripletas y son exactamente iguales como conjuntos. Hay 2.000 recursos de recarga (1.330 OCM y 670 DGT), 124 municipios, 46 operadores y 21.988 propiedades técnicas. Los 2.000 identificadores son distintos. La comprobación directa de potencia, producto potencia por tomas e indicador rápido no detectó incoherencias. Doce recursos carecen de corriente. Las potencias son textos convertibles a números en las comprobaciones; se recomienda tiparlas en el generador. No hay registros OSM ni enlaces sameAs en esta versión.

## Reproducción
Desde semantica, con las dependencias del proyecto instaladas y los dos archivos originales presentes:

```powershell
python validar_definitivo.py
python validar_definitivo.py --bd
python validar_definitivo.py --enlaces enlaces_wikidata.ttl --bd
```

El último comando presupone que el archivo de Nico tiene ese nombre. El programa solicita credenciales localmente si no se han definido las variables de entorno. No las guarda. El informe se escribe en resultados_rdf_definitivo.txt. Puede conservarse cada ejecución mediante --salida seguido de otro nombre.

## Pendientes
No se ha ejecutado SHACL en el entorno de revisión por ausencia de PySHACL; tampoco se ha completado la ejecución integral del nuevo script dentro del límite de tiempo. El diagnóstico preliminar recoge exclusivamente controles directos realmente ejecutados. Falta ejecutar las validaciones en el equipo del proyecto, comprobar el origen y cobertura de los 2.000 registros con el generador y PostgreSQL, integrar Wikidata y comprobar la identidad de los enlaces. Las pruebas ficticias originales se conservan. No se modifican los RDF originales.
