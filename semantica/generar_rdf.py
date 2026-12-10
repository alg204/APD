import json
from decimal import Decimal
from pathlib import Path

from rdflib import Graph, Namespace, URIRef, Literal, RDF, XSD
from rdflib.namespace import DefinedNamespace
SCHEMA = Namespace("https://schema.org/")

CARPETA = Path(__file__).parent
ARCHIVO_JSON = CARPETA / "puntos_recarga_dw.json"

BASE = "https://apd-recarga.es/recurso/"

g = Graph()
g.bind("schema", SCHEMA)
g.bind("apd", Namespace(BASE))

APD = Namespace(BASE)


def agregar_propiedad(punto, nombre, valor, unidad=None):
    """Añade una característica mediante schema:PropertyValue."""
    if valor is None:
        return

    propiedad = URIRef(str(punto) + "/propiedad/" + nombre)

    g.add((punto, SCHEMA.additionalProperty, propiedad))
    g.add((propiedad, RDF.type, SCHEMA.PropertyValue))
    g.add((propiedad, SCHEMA.name, Literal(nombre)))
    g.add((propiedad, SCHEMA.value, Literal(valor)))

    if unidad:
        g.add((propiedad, SCHEMA.unitText, Literal(unidad)))


with open(ARCHIVO_JSON, encoding="utf-8") as archivo:
    datos = json.load(archivo)

for d in datos:
    # URI única del punto basada en su clave primaria
    punto = APD[f"punto/{d['hecho_id']}"]

    g.add((punto, RDF.type, SCHEMA.Place))
    g.add((punto, SCHEMA.identifier, Literal(d["hecho_id"])))

    # Coordenadas geográficas
    if d["latitud"] is not None and d["longitud"] is not None:
        geo = URIRef(str(punto) + "/coordenadas")

        g.add((punto, SCHEMA.geo, geo))
        g.add((geo, RDF.type, SCHEMA.GeoCoordinates))
        g.add((geo, SCHEMA.latitude, Literal(
            Decimal(str(d["latitud"])), datatype=XSD.decimal
        )))
        g.add((geo, SCHEMA.longitude, Literal(
            Decimal(str(d["longitud"])), datatype=XSD.decimal
        )))

    # Municipio
    if d["municipio_id"] is not None:
        codigo = d["cod_ine"] or d["municipio_id"]
        municipio = APD[f"municipio/{codigo}"]

        g.add((municipio, RDF.type, SCHEMA.AdministrativeArea))

        if d["municipio"]:
            g.add((municipio, SCHEMA.name, Literal(d["municipio"])))

        g.add((punto, SCHEMA.containedInPlace, municipio))

    # Operador
    if d["operador_id"] is not None:
        identificador = d["id_ocm"] or d["operador_id"]
        operador = APD[f"operador/{identificador}"]

        g.add((operador, RDF.type, SCHEMA.Organization))

        if d["operador"]:
            g.add((operador, SCHEMA.name, Literal(d["operador"])))

        g.add((punto, SCHEMA.provider, operador))

    # Características del punto
    agregar_propiedad(punto, "potencia_kw", d["potencia_kw"], "kW")
    agregar_propiedad(punto, "potencia_total_kw", d["potencia_total_kw"], "kW")
    agregar_propiedad(punto, "numero_tomas", d["num_tomas"])
    agregar_propiedad(punto, "operativo", d["es_operativo"])
    agregar_propiedad(punto, "recarga_rapida", d["es_rapido"])
    agregar_propiedad(punto, "tipo_conector", d["conector_tipo"])
    agregar_propiedad(punto, "corriente", d["corriente"])
    agregar_propiedad(punto, "tipo_acceso", d["acceso_tipo"])
    agregar_propiedad(punto, "acceso_publico", d["es_publico"])
    agregar_propiedad(punto, "de_pago", d["de_pago"])
    agregar_propiedad(punto, "fuente", d["fuente"])
    agregar_propiedad(punto, "id_origen", d["id_origen"])

# Exportación
archivo_ttl = CARPETA / "puntos_recarga.ttl"
archivo_jsonld = CARPETA / "puntos_recarga.jsonld"

g.serialize(destination=str(archivo_ttl), format="turtle")
g.serialize(destination=str(archivo_jsonld), format="json-ld", indent=2)

print("GENERACIÓN RDF COMPLETADA")
print("Registros de origen:", len(datos))
print("Tripletas generadas:", len(g))
print("Turtle:", archivo_ttl)
print("JSON-LD:", archivo_jsonld)
