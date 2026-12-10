# Apartado 5 · Enriquecimiento semántico con Wikidata (Nico)

## Objetivo

Enlazar los municipios y los operadores de recarga del almacén con sus entidades de Wikidata
mediante `schema:sameAs`, para que el grafo RDF del proyecto se pueda cruzar con datos externos
(población oficial, superficie, web municipal, datos de las empresas…).

## Ficheros (`semantica/wikidata/`)

| Fichero | Qué es |
|---|---|
| `enriquecer_wikidata.py` | Script completo: consulta Wikidata, comprueba las coincidencias y genera el RDF |
| `operadores_revision.csv` | Revisión manual de los 46 operadores: QID elegido, confianza y motivo |
| `consultas/01_municipios_por_codigo_ine.rq` | Municipios de Alicante por código INE (P772) |
| `consultas/02_verificar_entidades.rq` | Verificación de los QID de operadores (existen, tipo, país, web) |
| `consultas/03_municipios_sin_tipo_municipio.rq` | Control: municipios sin el tipo "municipio de España" |
| `consultas/04_poblacion_wikidata_municipios.rq` | Población de Wikidata para comprobar los enlaces |
| `consultas/05_consulta_local_sameas.rq` | Consulta local (RDFLib) sobre el Turtle generado |
| `resultados/municipios_wikidata.csv` | 141 municipios con su QID y el estado de la comprobación |
| `resultados/operadores_wikidata.csv` | 46 operadores con QID, confianza y si se enlazan |
| `resultados/comprobacion_poblacion.csv` | Población Wikidata frente a fichas DGT 2025 (se genera con red) |
| `resultados/enlaces_sameas.ttl` / `.jsonld` | Tripletas `schema:sameAs` en Turtle y JSON-LD |
| `resultados/cache_*.json` | Respuestas de Wikidata guardadas, para ejecutar sin red |
| `resultados/evidencias/` | Log de cada ejecución y respuestas JSON completas de Wikidata |

## Cómo se ejecuta

```
pip install rdflib requests
cd C:\APD
python semantica\wikidata\enriquecer_wikidata.py             (consulta Wikidata: necesita internet)
python semantica\wikidata\enriquecer_wikidata.py --sin-red   (usa la caché: no necesita internet)
```

Tarda menos de un minuto. Devuelve código 0 si todos los municipios quedan enlazados.

## Proceso

### 1. Municipios: por código INE, no por nombre

Wikidata guarda el código INE de cada municipio en la propiedad **P772**. Enlazar por código evita
los problemas de nombres bilingües ("Alicante/Alacant", "Xàbia/Jávea") y de homónimos.

La consulta 01 filtra los códigos de **exactamente 5 cifras** que empiezan por `03`, porque P772
también aparece en otras entidades:
- en la propia provincia (código `03`);
- en las entidades de población y núcleos (códigos de 11 cifras, por ejemplo Benidorm `03031000102`).

No se filtra por tipo, porque dos municipios no tienen en Wikidata `P31 = municipio de España (Q2074737)`:
**Elche (Q10509)** y **Biar (Q1763764)** (consulta 03). Elche, además, no tiene etiqueta en español,
solo en valenciano ("Elx").

**Resultado: 141 entidades, una por código INE**, sin duplicados ni huecos. Coinciden exactamente con
los 141 códigos del GeoJSON del proyecto, también con los 3 municipios que faltan en `dim_municipio`
(l'Alqueria d'Asnar, Granja de Rocamora y Rafal; ver informe de validación del apartado 4).

### 2. Comprobación de las coincidencias de municipios

Se hacen dos controles independientes:

1. **Nombre.** Se compara el nombre del proyecto con las etiquetas de Wikidata en español y valenciano,
   sin tildes ni artículos. Los 141 superan el umbral de similitud (0,85).
2. **Población.** Si un enlace estuviera mal, la población no cuadraría. Se compara la población oficial
   de Wikidata (valor preferente, 1-1-2025) con la de las fichas DGT 2025:

| Indicador | Valor |
|---|---|
| Municipios comparados | 141 |
| Población total Wikidata / DGT | 2.030.037 / 2.033.566 (−0,17 %) |
| Diferencia mediana por municipio | 0,43 % |
| Percentil 90 | 1,55 % |
| Municipios con diferencia > 5 % | 2: Llíber (882 frente a 952, −7,4 %) y Tollos (32 frente a 34, −5,9 %) |

Las diferencias son las esperables entre dos fuentes (padrón del INE frente a la ficha de la DGT).
Los dos casos de más del 5 % son pueblos muy pequeños, donde pocas personas suponen mucho porcentaje.
**Ningún enlace es erróneo.**

### 3. Operadores: búsqueda y revisión manual

El CSV de OCM solo trae el identificador del operador. Los nombres son los de la lista de referencia de OCM.
Para cada uno de los 46 se buscó en Wikidata con la API `wbsearchentities` (en español e inglés) y se
revisaron los candidatos (descripción, país, web oficial). Criterio: **solo se enlaza con `sameAs` cuando
la entidad de Wikidata es la misma organización**, no su empresa matriz ni una marca parecida.

| Confianza | Operadores | Se enlaza | Ejemplos |
|---|---|---|---|
| Alta | 23 | Sí | Zunder, Wenea, Ionity, Ibil, Electra, Moeve, Mercadona, Tesla, Powerdot… |
| Media | 9 | No | Iberdrola \| BP Pulse (empresa conjunta sin entidad propia), Acciona-Cargacoches, PowerGo (hay dos empresas con ese nombre), Carrefour (ES), Interparking (ES), Telpark… |
| Sin entidad | 12 | No | Electromaps, BarterGo, Place To Plug, POWY, Atlante, Yawatt, GSS Power, Umbrella, REMO, ChargeGuru, emovili, Pavapark |
| No aplica | 2 | No | "(Unknown Operator)" y "(Business Owner at Location)": no son organizaciones |

La consulta 02 confirma que los 33 QID revisados existen. Casos a tener en cuenta:
- **Tesla:** los dos operadores de OCM (Tesla-only e including non-tesla) apuntan a Tesla, Inc. (Q478214).
- **Powerdot:** en Wikidata la etiqueta en español tiene una errata ("Poerdot"). Se ha identificado por su web, powerdot.eu.
- **ALDI SÜD (DE):** se enlaza con Aldi Süd porque así lo nombra OCM, pero en España las tiendas Aldi son
  del grupo Aldi Nord. Es probable que OCM tenga mal atribuido ese operador.
- **TotalEnergies (ES):** se usa la entidad de la filial española (Q94820486), no la del grupo.

Los de confianza media no se enlazan con `sameAs`. Si el grupo lo prefiere, se podrían relacionar con
otra propiedad más débil (por ejemplo `schema:parentOrganization` para Acciona o Porsche).

### 4. Tripletas

Se generan con RDFLib:

```turtle
@prefix mun: <http://apd.ua.es/recarga/municipio/> .
@prefix op: <http://apd.ua.es/recarga/operador/> .
@prefix schema: <https://schema.org/> .
@prefix wd: <http://www.wikidata.org/entity/> .

mun:03014 a schema:City ;
    schema:identifier "03014" ;
    schema:sameAs wd:Q11959 .

op:3324 a schema:Organization ;
    schema:identifier "3324" ;
    schema:sameAs wd:Q126870872 .
```

- Se enlaza con la URI de **entidad** de Wikidata (`http://www.wikidata.org/entity/Q…`), no con la página web (`/wiki/Q…`).
- **492 tripletas:** 141 municipios y 23 operadores, cada uno con su tipo, identificador y `sameAs`.
- El script vuelve a leer el Turtle y lanza la consulta 05 para comprobar que se ha generado bien:
  141 `schema:City` y 23 `schema:Organization` con `sameAs`.

## Acuerdo pendiente con Oussama y Adrián

El formato de las URI y las clases están en la cabecera del script (`BASE_URI`, `URI_MUNICIPIO`,
`URI_OPERADOR`, `CLASE_MUNICIPIO`, `CLASE_OPERADOR`). Esta es mi propuesta; si se acuerda otra, basta con
cambiar esas líneas y volver a ejecutar:

| Recurso | URI | Clase schema.org |
|---|---|---|
| Municipio | `http://apd.ua.es/recarga/municipio/{cod_ine}` | `schema:City` |
| Operador | `http://apd.ua.es/recarga/operador/{id_ocm}` | `schema:Organization` |

Usar el **código INE** y el **ID de OCM** (no el `municipio_id` ni el `operador_id` de PostgreSQL) hace
que las URI no cambien aunque se recargue la base de datos.

## Limitaciones

- Wikidata cambia: un QID puede fusionarse o una etiqueta corregirse. Por eso se guardan las respuestas
  con su fecha (`resultados/cache_*.json` y `evidencias/`).
- La revisión de operadores es manual y está documentada en `operadores_revision.csv`. Si aparece un
  operador nuevo en OCM, hay que añadirlo allí.
